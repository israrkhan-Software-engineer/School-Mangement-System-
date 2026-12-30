from uuid import UUID

from sqlalchemy.orm import Session

from app.models.audit import AuditEvent


def record_audit_event(
    db: Session,
    *,
    actor_id: UUID,
    actor_type: str,
    tenant_id: UUID,
    action: str,
    target_type: str,
    target_id: UUID,
    metadata: dict | None = None,
) -> None:
    db.add(
        AuditEvent(
            actor_id=actor_id,
            actor_type=actor_type,
            tenant_id=tenant_id,
            action=action,
            outcome="success",
            target_type=target_type,
            target_id=str(target_id),
            source="api",
            event_metadata=metadata or {},
        )
    )
