from uuid import UUID
from enum import Enum
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.audit import AuditEvent


def record_audit_event(
    db: Session,
    *,
    actor_id: UUID,
    actor_type: str,
    tenant_id: UUID | None,
    action: str,
    target_type: str,
    target_id: UUID,
    metadata: dict | None = None,
) -> None:
    def normalize(value):
        if isinstance(value, Enum):
            return value.value
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        if isinstance(value, UUID):
            return str(value)
        if isinstance(value, Decimal):
            return str(value)
        if isinstance(value, dict):
            return {str(key): normalize(item) for key, item in value.items()}
        if isinstance(value, (list, tuple, set)):
            return [normalize(item) for item in value]
        return value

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
            event_metadata=normalize(metadata or {}),
        )
    )
