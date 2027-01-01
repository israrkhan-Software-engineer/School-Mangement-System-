from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_super_admin
from app.models.audit import AuditEvent
from app.models.auth import PlatformLoginHistory, PlatformSession
from app.models.platform import PlatformUser, PlatformUserRole, PlatformUserStatus
from app.models.school_identity import SchoolUser
from app.models.superadmin import (
    PlatformSetting,
    SubscriptionPlan,
    SubscriptionStatus,
    TenantSubscription,
)
from app.models.support_access import SupportAccessGrant
from app.models.tenant import Tenant, TenantApplication
from app.schemas.superadmin import (
    PlatformSettingWrite,
    PlatformUserCreate,
    PlatformUserStatusWrite,
    SubscriptionPlanCreate,
    TenantSubscriptionCreate,
)
from app.security.passwords import hash_password
from app.services.audit import record_audit_event
from app.cache import get_cached, set_cached


router = APIRouter(prefix="/platform", tags=["superadmin"])


@router.get("/dashboard")
def dashboard(
    db: Session = Depends(get_db),
    _: PlatformUser = Depends(require_super_admin),
):
    cached = get_cached("superadmin:dashboard")
    if cached is not None:
        return cached
    tenant_count = db.scalar(select(func.count()).select_from(Tenant)) or 0
    application_count = db.scalar(
        select(func.count()).select_from(TenantApplication)
    ) or 0
    school_user_count = db.scalar(
        select(func.count()).select_from(SchoolUser)
    ) or 0
    platform_user_count = db.scalar(
        select(func.count()).select_from(PlatformUser)
    ) or 0
    active_support = db.scalar(
        select(func.count()).select_from(SupportAccessGrant).where(
            SupportAccessGrant.revoked_at.is_(None)
        )
    ) or 0
    active_tenants = db.scalar(
        select(func.count()).select_from(Tenant).where(Tenant.status == "active")
    ) or 0
    suspended_tenants = db.scalar(
        select(func.count()).select_from(Tenant).where(Tenant.status == "suspended")
    ) or 0
    result = {
        "tenant_count": tenant_count,
        "active_tenant_count": active_tenants,
        "suspended_tenant_count": suspended_tenants,
        "application_count": application_count,
        "school_user_count": school_user_count,
        "platform_user_count": platform_user_count,
        "active_support_access_count": active_support,
    }
    set_cached("superadmin:dashboard", result, ttl_seconds=30)
    return result


@router.get("/usage")
def platform_usage(
    db: Session = Depends(get_db),
    _: PlatformUser = Depends(require_super_admin),
):
    rows = db.scalars(select(Tenant).order_by(Tenant.created_at.desc())).all()
    result = []
    for tenant in rows:
        users = db.scalar(
            select(func.count()).select_from(SchoolUser).where(
                SchoolUser.tenant_id == tenant.id
            )
        ) or 0
        subscription = db.scalar(
            select(TenantSubscription).where(
                TenantSubscription.tenant_id == tenant.id
            )
        )
        plan = db.get(SubscriptionPlan, subscription.plan_id) if subscription else None
        result.append(
            {
                "tenant_id": str(tenant.id),
                "tenant_name": tenant.name,
                "tenant_slug": tenant.slug,
                "tenant_status": tenant.status.value,
                "active_users": users,
                "storage_mb": 0,
                "plan_name": plan.name if plan else None,
                "user_limit": plan.user_limit if plan else None,
                "storage_limit_mb": plan.storage_limit_mb if plan else None,
            }
        )
    return result


@router.get("/audit-events")
def audit_events(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    _: PlatformUser = Depends(require_super_admin),
):
    rows = db.scalars(
        select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(limit)
    ).all()
    return [
        {
            "id": str(row.id),
            "actor_id": str(row.actor_id) if row.actor_id else None,
            "actor_type": row.actor_type,
            "tenant_id": str(row.tenant_id) if row.tenant_id else None,
            "action": row.action,
            "outcome": row.outcome,
            "target_type": row.target_type,
            "target_id": row.target_id,
            "source": row.source,
            "metadata": row.event_metadata,
            "created_at": row.created_at,
        }
        for row in rows
    ]


@router.get("/login-history")
def login_history(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    _: PlatformUser = Depends(require_super_admin),
):
    rows = db.scalars(
        select(PlatformLoginHistory)
        .order_by(PlatformLoginHistory.created_at.desc())
        .limit(limit)
    ).all()
    return [
        {
            "id": str(row.id),
            "user_id": str(row.user_id) if row.user_id else None,
            "email": row.email,
            "outcome": row.outcome.value,
            "reason": row.reason,
            "ip_address": row.ip_address,
            "user_agent": row.user_agent,
            "mfa_required": row.mfa_required,
            "created_at": row.created_at,
        }
        for row in rows
    ]


@router.get("/settings")
def list_settings(
    db: Session = Depends(get_db),
    _: PlatformUser = Depends(require_super_admin),
):
    settings = db.scalars(select(PlatformSetting).order_by(PlatformSetting.key)).all()
    return [
        {
            "id": str(setting.id),
            "key": setting.key,
            "value": "********" if setting.is_sensitive else setting.value,
            "description": setting.description,
            "is_sensitive": setting.is_sensitive,
        }
        for setting in settings
    ]


@router.put("/settings/{key}")
def write_setting(
    key: str,
    payload: PlatformSettingWrite,
    db: Session = Depends(get_db),
    _: PlatformUser = Depends(require_super_admin),
):
    setting = db.scalar(
        select(PlatformSetting).where(PlatformSetting.key == key)
    )
    if setting is None:
        setting = PlatformSetting(key=key)
        db.add(setting)
    setting.value = payload.value
    setting.description = payload.description
    db.commit()
    db.refresh(setting)
    return {
        "id": str(setting.id),
        "key": setting.key,
        "value": "********" if setting.is_sensitive else setting.value,
        "description": setting.description,
        "is_sensitive": setting.is_sensitive,
    }


@router.get("/subscription-plans")
def list_plans(
    db: Session = Depends(get_db),
    _: PlatformUser = Depends(require_super_admin),
):
    return db.scalars(
        select(SubscriptionPlan).order_by(SubscriptionPlan.created_at.desc())
    ).all()


@router.post("/subscription-plans", status_code=status.HTTP_201_CREATED)
def create_plan(
    payload: SubscriptionPlanCreate,
    db: Session = Depends(get_db),
    _: PlatformUser = Depends(require_super_admin),
):
    existing = db.scalar(
        select(SubscriptionPlan).where(SubscriptionPlan.code == payload.code)
    )
    if existing:
        raise HTTPException(status_code=400, detail="Plan code already exists")
    plan = SubscriptionPlan(**payload.model_dump())
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


@router.get("/tenants/{tenant_id}/subscription")
def get_subscription(
    tenant_id: UUID,
    db: Session = Depends(get_db),
    _: PlatformUser = Depends(require_super_admin),
):
    subscription = db.scalar(
        select(TenantSubscription).where(
            TenantSubscription.tenant_id == tenant_id
        )
    )
    if subscription is None:
        return None
    plan = db.get(SubscriptionPlan, subscription.plan_id)
    return {
        "id": str(subscription.id),
        "tenant_id": str(subscription.tenant_id),
        "plan_id": str(subscription.plan_id),
        "plan_name": plan.name if plan else None,
        "status": subscription.status.value,
        "billing_period": subscription.billing_period,
        "trial_ends_at": subscription.trial_ends_at,
        "current_period_start": subscription.current_period_start,
        "current_period_end": subscription.current_period_end,
        "grace_period_ends_at": subscription.grace_period_ends_at,
    }


@router.put("/tenants/{tenant_id}/subscription")
def write_subscription(
    tenant_id: UUID,
    payload: TenantSubscriptionCreate,
    db: Session = Depends(get_db),
    _: PlatformUser = Depends(require_super_admin),
):
    from app.cache import delete_cached
    tenant = db.get(Tenant, tenant_id)
    if tenant is None:
        raise HTTPException(status_code=404, detail="Tenant not found")
    plan = db.get(SubscriptionPlan, payload.plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Subscription plan not found")
    subscription = db.scalar(
        select(TenantSubscription).where(
            TenantSubscription.tenant_id == tenant_id
        )
    )
    if subscription is None:
        subscription = TenantSubscription(tenant_id=tenant_id)
        db.add(subscription)
    subscription.plan_id = payload.plan_id
    subscription.status = SubscriptionStatus(payload.status)
    subscription.billing_period = payload.billing_period
    subscription.trial_ends_at = payload.trial_ends_at
    subscription.current_period_start = payload.current_period_start
    subscription.current_period_end = payload.current_period_end
    subscription.grace_period_ends_at = payload.grace_period_ends_at
    db.commit()
    delete_cached("superadmin:dashboard")
    db.refresh(subscription)
    return subscription


@router.get("/users")
def list_platform_users(
    db: Session = Depends(get_db),
    _: PlatformUser = Depends(require_super_admin),
):
    users = db.scalars(
        select(PlatformUser).order_by(PlatformUser.created_at.desc())
    ).all()
    return [
        {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role.value,
            "status": user.status.value,
            "mfa_enabled": user.mfa_enabled,
            "created_at": user.created_at,
        }
        for user in users
    ]


@router.post("/users", status_code=status.HTTP_201_CREATED)
def create_platform_user(
    payload: PlatformUserCreate,
    db: Session = Depends(get_db),
    _: PlatformUser = Depends(require_super_admin),
):
    existing = db.scalar(
        select(PlatformUser).where(PlatformUser.email == payload.email.lower())
    )
    if existing:
        raise HTTPException(status_code=400, detail="Platform user already exists")
    user = PlatformUser(
        email=payload.email.lower(),
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role=PlatformUserRole(payload.role),
        status=PlatformUserStatus.ACTIVE,
        email_verified_at=None,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role.value,
        "status": user.status.value,
        "mfa_enabled": user.mfa_enabled,
        "created_at": user.created_at,
    }


@router.patch("/users/{user_id}/status")
def update_platform_user_status(
    user_id: UUID,
    payload: PlatformUserStatusWrite,
    db: Session = Depends(get_db),
    actor: PlatformUser = Depends(require_super_admin),
):
    user = db.get(PlatformUser, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Platform user not found")
    user.status = PlatformUserStatus(payload.status)
    if user.status != PlatformUserStatus.ACTIVE:
        for session in db.scalars(
            select(PlatformSession).where(
                PlatformSession.user_id == user.id,
                PlatformSession.revoked_at.is_(None),
            )
        ).all():
            session.revoked_at = datetime.now(timezone.utc)
    db.commit()
    record_audit_event(db, actor_id=actor.id, actor_type="platform_user", tenant_id=None, action="platform_user.status_changed", target_type="platform_user", target_id=user.id, metadata={"status": payload.status})
    db.commit()
    db.refresh(user)
    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role.value,
        "status": user.status.value,
        "mfa_enabled": user.mfa_enabled,
        "created_at": user.created_at,
    }
