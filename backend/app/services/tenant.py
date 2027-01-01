from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit import AuditEvent
from app.models.platform import PlatformUser
from app.models.school_identity import SchoolSession
from app.models.tenant import (
    Tenant,
    TenantApplication,
    TenantApplicationStatus,
    TenantStatus,
)


class TenantServiceError(Exception):
    pass


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _audit(
    db: Session,
    *,
    actor: PlatformUser | None,
    action: str,
    target_type: str,
    target_id: UUID,
    tenant_id: UUID | None = None,
    metadata: dict | None = None,
) -> None:
    db.add(
        AuditEvent(
            actor_id=actor.id if actor else None,
            actor_type="platform_user" if actor else "public",
            tenant_id=tenant_id,
            action=action,
            outcome="success",
            target_type=target_type,
            target_id=str(target_id),
            source="api",
            event_metadata=metadata or {},
        )
    )


def create_application(
    db: Session,
    *,
    school_name: str,
    slug: str,
    contact_name: str,
    contact_email: str,
    phone: str | None,
    address: str | None,
) -> TenantApplication:
    existing = db.scalar(
        select(TenantApplication).where(TenantApplication.slug == slug)
    )
    if existing:
        raise TenantServiceError("A tenant application with this slug already exists")

    application = TenantApplication(
        school_name=school_name,
        slug=slug,
        contact_name=contact_name,
        contact_email=contact_email.lower(),
        phone=phone,
        address=address,
        status=TenantApplicationStatus.PENDING,
    )
    db.add(application)
    db.flush()
    _audit(
        db,
        actor=None,
        action="tenant_application.created",
        target_type="tenant_application",
        target_id=application.id,
    )
    db.commit()
    db.refresh(application)
    return application


def approve_application(
    db: Session, application_id: UUID, actor: PlatformUser
) -> Tenant:
    application = db.get(TenantApplication, application_id)
    if application is None:
        raise TenantServiceError("Tenant application not found")
    if application.status not in {
        TenantApplicationStatus.PENDING,
        TenantApplicationStatus.CORRECTIONS_REQUESTED,
    }:
        raise TenantServiceError("Tenant application cannot be approved")

    existing_tenant = db.scalar(select(Tenant).where(Tenant.slug == application.slug))
    if existing_tenant:
        raise TenantServiceError("A tenant with this slug already exists")

    tenant = Tenant(
        application_id=application.id,
        name=application.school_name,
        slug=application.slug,
        status=TenantStatus.ACTIVE,
    )
    application.status = TenantApplicationStatus.APPROVED
    application.review_reason = None
    application.reviewed_by_id = actor.id
    application.reviewed_at = _utc_now()
    db.add(tenant)
    db.flush()
    _audit(
        db,
        actor=actor,
        action="tenant_application.approved",
        target_type="tenant_application",
        target_id=application.id,
        tenant_id=tenant.id,
    )
    _audit(
        db,
        actor=actor,
        action="tenant.provisioned",
        target_type="tenant",
        target_id=tenant.id,
        tenant_id=tenant.id,
    )
    db.commit()
    db.refresh(tenant)
    return tenant


def reject_application(
    db: Session,
    application_id: UUID,
    actor: PlatformUser,
    reason: str | None,
) -> TenantApplication:
    application = db.get(TenantApplication, application_id)
    if application is None:
        raise TenantServiceError("Tenant application not found")
    if application.status != TenantApplicationStatus.PENDING:
        raise TenantServiceError("Tenant application cannot be rejected")
    application.status = TenantApplicationStatus.REJECTED
    application.review_reason = reason
    application.reviewed_by_id = actor.id
    application.reviewed_at = _utc_now()
    _audit(
        db,
        actor=actor,
        action="tenant_application.rejected",
        target_type="tenant_application",
        target_id=application.id,
        metadata={"reason": reason},
    )
    db.commit()
    db.refresh(application)
    return application


def request_corrections(
    db: Session,
    application_id: UUID,
    actor: PlatformUser,
    reason: str,
) -> TenantApplication:
    application = db.get(TenantApplication, application_id)
    if application is None:
        raise TenantServiceError("Tenant application not found")
    if application.status != TenantApplicationStatus.PENDING:
        raise TenantServiceError("Corrections cannot be requested")
    application.status = TenantApplicationStatus.CORRECTIONS_REQUESTED
    application.review_reason = reason
    application.reviewed_by_id = actor.id
    application.reviewed_at = _utc_now()
    _audit(
        db,
        actor=actor,
        action="tenant_application.corrections_requested",
        target_type="tenant_application",
        target_id=application.id,
        metadata={"reason": reason},
    )
    db.commit()
    db.refresh(application)
    return application


def transition_tenant(
    db: Session,
    *,
    tenant_id: UUID,
    actor: PlatformUser,
    target_status: TenantStatus,
    reason: str,
) -> Tenant:
    tenant = db.get(Tenant, tenant_id)
    if tenant is None:
        raise TenantServiceError("Tenant not found")

    allowed = {
        TenantStatus.SUSPENDED: tenant.status == TenantStatus.ACTIVE,
        TenantStatus.ACTIVE: tenant.status == TenantStatus.SUSPENDED,
        TenantStatus.ARCHIVED: tenant.status
        in {TenantStatus.ACTIVE, TenantStatus.SUSPENDED},
    }
    if not allowed[target_status]:
        raise TenantServiceError("Tenant lifecycle transition is not allowed")

    tenant.status = target_status
    if target_status == TenantStatus.SUSPENDED:
        tenant.suspension_reason = reason
        tenant.archived_reason = None
    elif target_status == TenantStatus.ACTIVE:
        tenant.suspension_reason = None
        tenant.archived_reason = None
    else:
        tenant.archived_reason = reason

    if target_status != TenantStatus.ACTIVE:
        now = datetime.now(timezone.utc)
        for session in db.scalars(
            select(SchoolSession).where(
                SchoolSession.tenant_id == tenant.id,
                SchoolSession.revoked_at.is_(None),
            )
        ).all():
            session.revoked_at = now

    _audit(
        db,
        actor=actor,
        action=f"tenant.{target_status.value}",
        target_type="tenant",
        target_id=tenant.id,
        tenant_id=tenant.id,
        metadata={"reason": reason},
    )
    db.commit()
    try:
        from app.cache import delete_cached
        delete_cached("superadmin:dashboard")
    except Exception:
        pass
    db.refresh(tenant)
    return tenant

