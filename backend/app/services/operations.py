from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.operations import (
    AsyncJob,
    JobStatus,
    NotificationOutbox,
    NotificationStatus,
)
from app.models.school_identity import SchoolUser


class OperationsError(Exception):
    pass


def queue_notification(
    db: Session,
    *,
    tenant_id: UUID | None,
    recipient_user_id: UUID | None,
    channel: str,
    template_code: str,
    payload: dict,
) -> NotificationOutbox:
    if channel not in {"in_app", "email", "sms", "push"}:
        raise OperationsError("Unsupported notification channel")
    if recipient_user_id is not None and tenant_id is not None:
        recipient = db.get(SchoolUser, recipient_user_id)
        if recipient is None or recipient.tenant_id != tenant_id:
            raise OperationsError("Notification recipient is outside the tenant")
    notification = NotificationOutbox(
        tenant_id=tenant_id,
        recipient_user_id=recipient_user_id,
        channel=channel,
        template_code=template_code,
        payload=payload,
        status=NotificationStatus.QUEUED,
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)
    try:
        from app.tasks import process_notification
        process_notification.delay(str(notification.id))
    except Exception:
        # Keep the durable outbox record queued; the worker retry/monitoring
        # path can process it when the broker is available.
        pass
    return notification


def mark_notification_status(
    db: Session,
    *,
    notification_id: UUID,
    status: NotificationStatus,
    provider_message_id: str | None = None,
    error_message: str | None = None,
) -> NotificationOutbox:
    notification = db.get(NotificationOutbox, notification_id)
    if notification is None:
        raise OperationsError("Notification not found")
    notification.status = status
    notification.provider_message_id = provider_message_id
    notification.error_message = error_message
    if status in {NotificationStatus.SENT, NotificationStatus.DELIVERED}:
        notification.sent_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(notification)
    return notification


def create_async_job(
    db: Session,
    *,
    tenant_id: UUID | None,
    job_type: str,
    parameters: dict,
) -> AsyncJob:
    job = AsyncJob(
        tenant_id=tenant_id,
        job_type=job_type,
        status=JobStatus.QUEUED,
        parameters=parameters,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    try:
        from app.tasks import process_import_export
        process_import_export.delay(str(job.id))
    except Exception:
        # Keep the durable job queued for retry by the worker infrastructure.
        pass
    return job


def list_async_jobs(db: Session, *, tenant_id: UUID | None = None):
    query = select(AsyncJob)
    if tenant_id is not None:
        query = query.where(AsyncJob.tenant_id == tenant_id)
    return db.scalars(query.order_by(AsyncJob.created_at.desc())).all()
