from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit import AuditEvent
from app.models.platform import PlatformUser
from app.models.support_access import SupportAccessGrant


class SupportAccessError(Exception):
    pass


def _audit(
    db: Session,
    *,
    actor: PlatformUser,
    action: str,
    tenant_id: UUID,
    target_id: UUID,
    metadata: dict | None = None,
) -> None:
    db.add(
        AuditEvent(
            actor_id=actor.id,
            actor_type="platform_user",
            tenant_id=tenant_id,
            action=action,
            outcome="success",
            target_type="support_access_grant",
            target_id=str(target_id),
            source="api",
            event_metadata=metadata or {},
        )
    )


def create_support_access(
    db: Session,
    *,
    tenant_id: UUID,
    actor: PlatformUser,
    reason: str,
    expires_in_minutes: int,
) -> SupportAccessGrant:
    grant = SupportAccessGrant(
        tenant_id=tenant_id,
        platform_user_id=actor.id,
        reason=reason,
        expires_at=datetime.now(timezone.utc)
        + timedelta(minutes=expires_in_minutes),
    )
    db.add(grant)
    db.flush()
    _audit(
        db,
        actor=actor,
        action="support_access.granted",
        tenant_id=tenant_id,
        target_id=grant.id,
        metadata={"expires_in_minutes": expires_in_minutes},
    )
    db.commit()
    db.refresh(grant)
    return grant


def revoke_support_access(
    db: Session,
    *,
    tenant_id: UUID,
    grant_id: UUID,
    actor: PlatformUser,
    reason: str,
) -> SupportAccessGrant:
    grant = db.get(SupportAccessGrant, grant_id)
    if (
        grant is None
        or grant.tenant_id != tenant_id
        or grant.platform_user_id != actor.id
    ):
        raise SupportAccessError("Support access grant not found")
    if grant.revoked_at is not None:
        raise SupportAccessError("Support access is already revoked")
    grant.revoked_at = datetime.now(timezone.utc)
    grant.revoked_reason = reason
    _audit(
        db,
        actor=actor,
        action="support_access.revoked",
        tenant_id=tenant_id,
        target_id=grant.id,
        metadata={"reason": reason},
    )
    db.commit()
    db.refresh(grant)
    return grant


def list_support_access(
    db: Session, *, tenant_id: UUID, actor: PlatformUser
) -> list[SupportAccessGrant]:
    return db.scalars(
        select(SupportAccessGrant)
        .where(
            SupportAccessGrant.tenant_id == tenant_id,
            SupportAccessGrant.platform_user_id == actor.id,
        )
        .order_by(SupportAccessGrant.created_at.desc())
    ).all()
