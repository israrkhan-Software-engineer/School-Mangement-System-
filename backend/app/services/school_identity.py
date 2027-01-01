from datetime import datetime, timedelta, timezone
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.school_identity import (
    SchoolLoginHistory,
    SchoolLoginOutcome,
    SchoolPermission,
    SchoolPasswordResetToken,
    SchoolRole,
    SchoolRolePermission,
    SchoolSession,
    SchoolUser,
    SchoolUserRole,
    SchoolUserStatus,
)
from app.config import settings
from app.database import set_tenant_context
from app.models.tenant import Tenant, TenantStatus
from app.models.superadmin import TenantSubscription, SubscriptionPlan
from app.security.passwords import hash_password, verify_password_status


class SchoolIdentityError(Exception):
    pass


def _active_tenant(db: Session, tenant_slug: str) -> Tenant:
    tenant = db.scalar(select(Tenant).where(Tenant.slug == tenant_slug))
    if tenant is None or tenant.status != TenantStatus.ACTIVE:
        raise SchoolIdentityError("Tenant is unavailable")
    return tenant


def _tenant_for_login(
    db: Session, *, tenant_slug: str | None, email: str
) -> tuple[Tenant, SchoolUser | None]:
    if tenant_slug:
        tenant = _active_tenant(db, tenant_slug)
        set_tenant_context(db, tenant.id)
        user = db.scalar(
            select(SchoolUser).where(
                SchoolUser.tenant_id == tenant.id,
                SchoolUser.email == email.lower(),
            )
        )
        return tenant, user

    active_tenants = db.scalars(
        select(Tenant).where(Tenant.status == TenantStatus.ACTIVE)
    ).all()
    matches: list[tuple[Tenant, SchoolUser]] = []
    for tenant in active_tenants:
        set_tenant_context(db, tenant.id)
        user = db.scalar(
            select(SchoolUser).where(
                SchoolUser.tenant_id == tenant.id,
                SchoolUser.email == email.lower(),
            )
        )
        if user is not None:
            matches.append((tenant, user))

    if len(matches) != 1:
        raise SchoolIdentityError("Invalid credentials")
    tenant, user = matches[0]
    set_tenant_context(db, tenant.id)
    return tenant, user


def find_school_user(
    db: Session, *, tenant_slug: str | None, email: str
) -> tuple[Tenant, SchoolUser | None]:
    return _tenant_for_login(db, tenant_slug=tenant_slug, email=email)


def authenticate_school_user(
    db: Session,
    *,
    tenant_slug: str | None,
    email: str,
    password: str,
    role_code: str | None,
) -> tuple[SchoolUser, SchoolRole]:
    tenant, user = _tenant_for_login(db, tenant_slug=tenant_slug, email=email)
    if user is None or user.status != SchoolUserStatus.ACTIVE:
        raise SchoolIdentityError("Invalid credentials")
    valid, needs_rehash = verify_password_status(password, user.password_hash)
    if not valid:
        raise SchoolIdentityError("Invalid credentials")
    if needs_rehash:
        user.password_hash = hash_password(password)
        db.commit()

    assignments = db.scalars(
        select(SchoolRole)
        .join(SchoolUserRole, SchoolUserRole.role_id == SchoolRole.id)
        .where(
            SchoolUserRole.tenant_id == tenant.id,
            SchoolUserRole.user_id == user.id,
        )
    ).all()
    if role_code:
        role = next((item for item in assignments if item.code == role_code), None)
        if role is None:
            raise SchoolIdentityError("Role is not assigned")
    elif len(assignments) == 1:
        role = assignments[0]
    else:
        raise SchoolIdentityError("Role selection is required")
    return user, role


def record_school_login_attempt(
    db: Session,
    *,
    tenant_id: UUID,
    email: str,
    user: SchoolUser | None,
    outcome: SchoolLoginOutcome,
    reason: str | None,
    ip_address: str | None,
    user_agent: str | None,
) -> None:
    db.add(
        SchoolLoginHistory(
            tenant_id=tenant_id,
            user_id=user.id if user else None,
            email=email.lower(),
            outcome=outcome,
            reason=reason,
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    db.commit()


def _hash_reset_token(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()


def _normalize_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def request_school_password_reset(
    db: Session, *, tenant_slug: str, email: str
) -> str | None:
    tenant, user = find_school_user(
        db, tenant_slug=tenant_slug, email=email
    )
    if user is None or user.status != SchoolUserStatus.ACTIVE:
        return None
    if user.email_verified_at is None:
        return None

    raw_token = token_urlsafe(32)
    db.add(
        SchoolPasswordResetToken(
            tenant_id=tenant.id,
            user_id=user.id,
            token_hash=_hash_reset_token(raw_token),
            expires_at=datetime.now(timezone.utc)
            + timedelta(minutes=settings.password_reset_minutes),
        )
    )
    db.commit()
    return raw_token


def confirm_school_password_reset(
    db: Session,
    *,
    tenant_slug: str,
    token: str,
    new_password: str,
) -> bool:
    tenant = _active_tenant(db, tenant_slug)
    set_tenant_context(db, tenant.id)
    reset = db.scalar(
        select(SchoolPasswordResetToken).where(
            SchoolPasswordResetToken.tenant_id == tenant.id,
            SchoolPasswordResetToken.token_hash == _hash_reset_token(token),
        )
    )
    if reset is None or reset.used_at is not None:
        return False
    if _normalize_datetime(reset.expires_at) <= datetime.now(timezone.utc):
        return False

    user = db.get(SchoolUser, reset.user_id)
    if user is None or user.status != SchoolUserStatus.ACTIVE:
        return False

    user.password_hash = hash_password(new_password)
    reset.used_at = datetime.now(timezone.utc)
    for session in db.scalars(
        select(SchoolSession).where(
            SchoolSession.tenant_id == tenant.id,
            SchoolSession.user_id == user.id,
            SchoolSession.revoked_at.is_(None),
        )
    ).all():
        session.revoked_at = datetime.now(timezone.utc)
    db.commit()
    return True


def create_school_session(
    db: Session,
    *,
    tenant_id: UUID,
    user_id: UUID,
    role_id: UUID,
    session_id: UUID,
    jti: str,
    expires_at: datetime,
) -> SchoolSession:
    session = SchoolSession(
        id=session_id,
        tenant_id=tenant_id,
        user_id=user_id,
        role_id=role_id,
        jti=jti,
        expires_at=expires_at,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def revoke_school_session(
    db: Session,
    *,
    session_id: UUID,
    tenant_id: UUID,
    user_id: UUID,
) -> bool:
    session = db.get(SchoolSession, session_id)
    if (
        session is None
        or session.tenant_id != tenant_id
        or session.user_id != user_id
    ):
        return False
    if session.revoked_at is None:
        session.revoked_at = datetime.now(timezone.utc)
        db.commit()
    return True


def has_permission(
    db: Session,
    *,
    tenant_id: UUID,
    role_id: UUID,
    user_id: UUID | None = None,
    permission_code: str,
) -> bool:
    if user_id is not None:
        from app.models.school_identity import SchoolUserRole
        assignment = db.scalar(
            select(SchoolUserRole).where(
                SchoolUserRole.tenant_id == tenant_id,
                SchoolUserRole.user_id == user_id,
                SchoolUserRole.role_id == role_id,
            )
        )
        if assignment is None:
            return False
    permission = db.scalar(
        select(SchoolPermission)
        .join(
            SchoolRolePermission,
            SchoolRolePermission.permission_id == SchoolPermission.id,
        )
        .where(
            SchoolPermission.tenant_id == tenant_id,
            SchoolRolePermission.tenant_id == tenant_id,
            SchoolRolePermission.role_id == role_id,
            SchoolPermission.code == permission_code,
        )
    )
    return permission is not None


def bootstrap_school_admin(
    db: Session,
    *,
    tenant_id: UUID,
    email: str,
    full_name: str,
    password: str,
) -> SchoolUser:
    tenant = db.get(Tenant, tenant_id)
    if tenant is None or tenant.status != TenantStatus.ACTIVE:
        raise SchoolIdentityError("Tenant is unavailable")
    existing = db.scalar(
        select(SchoolUser).where(
            SchoolUser.tenant_id == tenant_id,
            SchoolUser.email == email.lower(),
        )
    )
    if existing:
        raise SchoolIdentityError("A school user with this email already exists")

    role = db.scalar(
        select(SchoolRole).where(
            SchoolRole.tenant_id == tenant_id,
            SchoolRole.code == "school_admin",
        )
    )
    if role is None:
        role = SchoolRole(
            tenant_id=tenant_id,
            code="school_admin",
            name="School Administrator",
            is_system=True,
        )
        db.add(role)
        db.flush()

    permission_codes = [
        "school.users.manage",
        "school.roles.manage",
        "school.permissions.manage",
        "school.profile.manage",
        "school.settings.manage",
        "school.academic.manage",
        "school.students.manage",
        "school.staff.manage",
        "school.notices.manage",
        "school.portal.accounts.manage",
        "school.attendance.approve",
        "school.marks.approve",
        "teacher.dashboard.view",
        "teacher.roster.view",
        "teacher.attendance.manage",
        "teacher.assignments.manage",
        "teacher.resources.manage",
        "teacher.marks.manage",
        "student.dashboard.view",
        "parent.dashboard.view",
        "admission.enquiries.manage",
        "admission.applications.manage",
        "admission.documents.manage",
        "admission.assessments.manage",
        "admission.decisions.manage",
        "admission.offers.manage",
        "admission.enrollment.convert",
        "finance.fees.manage",
        "finance.invoices.manage",
        "finance.payments.manage",
        "finance.concessions.manage",
        "finance.refunds.manage",
        "finance.expenses.manage",
        "finance.reconciliation.manage",
        "finance.periods.manage",
        "finance.approvals.manage",
        "finance.reports.view",
        "examination.sessions.manage",
        "examination.subjects.manage",
        "examination.schedules.manage",
        "examination.rules.manage",
        "examination.marks.manage",
        "examination.marks.approve",
        "examination.results.manage",
        "examination.results.approve",
        "examination.results.publish",
        "examination.report_cards.manage",
        "examination.recheck.request",
        "examination.recheck.manage",
        "hr.departments.manage",
        "hr.designations.manage",
        "hr.contracts.manage",
        "hr.documents.manage",
        "hr.employees.manage",
        "hr.leave.manage",
        "hr.leave.approve",
        "hr.attendance.manage",
        "hr.payroll.manage",
        "hr.payroll.approve",
        "hr.reports.view",
        "transport.manage",
        "library.manage",
        "inventory.manage",
        "inventory.purchase_requests.manage",
        "inventory.purchase_requests.approve",
        "school.data_jobs.manage",
    ]
    for code in permission_codes:
        permission = db.scalar(
            select(SchoolPermission).where(
                SchoolPermission.tenant_id == tenant_id,
                SchoolPermission.code == code,
            )
        )
        if permission is None:
            permission = SchoolPermission(
                tenant_id=tenant_id,
                code=code,
                name=code,
            )
            db.add(permission)
            db.flush()
        assignment = db.scalar(
            select(SchoolRolePermission).where(
                SchoolRolePermission.tenant_id == tenant_id,
                SchoolRolePermission.role_id == role.id,
                SchoolRolePermission.permission_id == permission.id,
            )
        )
        if assignment is None:
            db.add(
                SchoolRolePermission(
                    tenant_id=tenant_id,
                    role_id=role.id,
                    permission_id=permission.id,
                )
            )

    user = SchoolUser(
        tenant_id=tenant_id,
        email=email.lower(),
        full_name=full_name,
        password_hash=hash_password(password),
        status=SchoolUserStatus.ACTIVE,
        email_verified_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()
    db.add(
        SchoolUserRole(
            tenant_id=tenant_id,
            user_id=user.id,
            role_id=role.id,
        )
    )
    db.commit()
    db.refresh(user)
    return user


def create_school_user(
    db: Session,
    *,
    tenant_id: UUID,
    email: str,
    full_name: str,
    password: str,
    role_code: str,
) -> SchoolUser:
    subscription = db.scalar(
        select(TenantSubscription).where(TenantSubscription.tenant_id == tenant_id)
    )
    if subscription is not None:
        plan = db.get(SubscriptionPlan, subscription.plan_id)
        if plan is not None and plan.user_limit > 0:
            active_count = db.scalar(
                select(func.count(SchoolUser.id)).where(
                    SchoolUser.tenant_id == tenant_id,
                    SchoolUser.status == SchoolUserStatus.ACTIVE,
                )
            )
            if active_count is not None and active_count >= plan.user_limit:
                raise SchoolIdentityError("Tenant user limit has been reached")
    existing = db.scalar(
        select(SchoolUser).where(
            SchoolUser.tenant_id == tenant_id,
            SchoolUser.email == email.lower(),
        )
    )
    if existing:
        raise SchoolIdentityError("A school user with this email already exists")
    role = db.scalar(
        select(SchoolRole).where(
            SchoolRole.tenant_id == tenant_id,
            SchoolRole.code == role_code,
        )
    )
    if role is None:
        raise SchoolIdentityError("Role not found")

    user = SchoolUser(
        tenant_id=tenant_id,
        email=email.lower(),
        full_name=full_name,
        password_hash=hash_password(password),
        status=SchoolUserStatus.ACTIVE,
        email_verified_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()
    db.add(
        SchoolUserRole(
            tenant_id=tenant_id,
            user_id=user.id,
            role_id=role.id,
        )
    )
    db.commit()
    db.refresh(user)
    return user


def create_role(
    db: Session, *, tenant_id: UUID, code: str, name: str
) -> SchoolRole:
    existing = db.scalar(
        select(SchoolRole).where(
            SchoolRole.tenant_id == tenant_id,
            SchoolRole.code == code,
        )
    )
    if existing:
        raise SchoolIdentityError("Role code already exists")
    role = SchoolRole(
        tenant_id=tenant_id,
        code=code,
        name=name,
        is_system=False,
    )
    db.add(role)
    db.commit()
    db.refresh(role)
    return role


def create_permission(
    db: Session,
    *,
    tenant_id: UUID,
    code: str,
    name: str,
    description: str | None,
) -> SchoolPermission:
    existing = db.scalar(
        select(SchoolPermission).where(
            SchoolPermission.tenant_id == tenant_id,
            SchoolPermission.code == code,
        )
    )
    if existing:
        raise SchoolIdentityError("Permission code already exists")
    permission = SchoolPermission(
        tenant_id=tenant_id,
        code=code,
        name=name,
        description=description,
    )
    db.add(permission)
    db.commit()
    db.refresh(permission)
    return permission


def assign_permission(
    db: Session,
    *,
    tenant_id: UUID,
    role_id: UUID,
    permission_id: UUID,
    actor_role_id: UUID | None = None,
) -> SchoolRolePermission:
    role = db.get(SchoolRole, role_id)
    permission = db.get(SchoolPermission, permission_id)
    if (
        role is None
        or permission is None
        or role.tenant_id != tenant_id
        or permission.tenant_id != tenant_id
    ):
        raise SchoolIdentityError("Role or permission not found")
    if actor_role_id is not None:
        delegated = db.scalar(
            select(SchoolRolePermission).join(
                SchoolPermission,
                SchoolPermission.id == SchoolRolePermission.permission_id,
            ).where(
                SchoolRolePermission.tenant_id == tenant_id,
                SchoolRolePermission.role_id == actor_role_id,
                SchoolPermission.tenant_id == tenant_id,
                SchoolPermission.id == permission.id,
            )
        )
        if delegated is None:
            raise SchoolIdentityError("Permission delegation is not allowed")
    existing = db.scalar(
        select(SchoolRolePermission).where(
            SchoolRolePermission.tenant_id == tenant_id,
            SchoolRolePermission.role_id == role_id,
            SchoolRolePermission.permission_id == permission_id,
        )
    )
    if existing:
        raise SchoolIdentityError("Permission is already assigned")
    assignment = SchoolRolePermission(
        tenant_id=tenant_id,
        role_id=role_id,
        permission_id=permission_id,
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    return assignment


def assign_user_role(
    db: Session,
    *,
    tenant_id: UUID,
    user_id: UUID,
    role_id: UUID,
    actor_role_id: UUID | None = None,
) -> SchoolUserRole:
    user = db.get(SchoolUser, user_id)
    role = db.get(SchoolRole, role_id)
    if (
        user is None
        or role is None
        or user.tenant_id != tenant_id
        or role.tenant_id != tenant_id
    ):
        raise SchoolIdentityError("User or role not found")
    if actor_role_id is not None:
        actor_permission_ids = set(db.scalars(
            select(SchoolPermission.id)
            .join(
                SchoolRolePermission,
                SchoolRolePermission.permission_id == SchoolPermission.id,
            )
            .where(
                SchoolPermission.tenant_id == tenant_id,
                SchoolRolePermission.tenant_id == tenant_id,
                SchoolRolePermission.role_id == actor_role_id,
            )
        ).all())
        target_permission_ids = set(db.scalars(
            select(SchoolPermission.id)
            .join(
                SchoolRolePermission,
                SchoolRolePermission.permission_id == SchoolPermission.id,
            )
            .where(
                SchoolPermission.tenant_id == tenant_id,
                SchoolRolePermission.tenant_id == tenant_id,
                SchoolRolePermission.role_id == role_id,
            )
        ).all())
        if not target_permission_ids.issubset(actor_permission_ids):
            raise SchoolIdentityError("Role delegation exceeds assigned permissions")
    existing = db.scalar(
        select(SchoolUserRole).where(
            SchoolUserRole.tenant_id == tenant_id,
            SchoolUserRole.user_id == user_id,
            SchoolUserRole.role_id == role_id,
        )
    )
    if existing:
        raise SchoolIdentityError("Role is already assigned")
    assignment = SchoolUserRole(
        tenant_id=tenant_id,
        user_id=user_id,
        role_id=role_id,
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    return assignment
