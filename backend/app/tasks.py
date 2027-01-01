from celery import Celery

from app.config import settings


celery_app = Celery(
    "sms",
    broker=settings.redis_url,
    backend=settings.redis_url,
)
celery_app.conf.task_track_started = True
celery_app.conf.task_serializer = "json"
celery_app.conf.result_serializer = "json"
celery_app.conf.accept_content = ["json"]


@celery_app.task(name="sms.process_notification")
def process_notification(notification_id: str) -> str:
    from app.database import SessionLocal
    from app.database import set_tenant_context
    from app.models.operations import NotificationOutbox, PushDevice
    from app.models.school_identity import SchoolUser
    from app.integrations import get_notification_adapter, get_push_adapter
    from sqlalchemy import select
    from uuid import UUID

    db = SessionLocal()
    try:
        notification = db.get(NotificationOutbox, UUID(notification_id))
        if notification is None:
            return notification_id
        if notification.tenant_id is not None:
            set_tenant_context(db, notification.tenant_id)
        if notification.channel == "push":
            devices = db.scalars(
                select(PushDevice).where(
                    PushDevice.tenant_id == notification.tenant_id,
                    PushDevice.school_user_id == notification.recipient_user_id,
                    PushDevice.is_active.is_(True),
                )
            ).all()
            if not devices:
                notification.status = "failed"
                notification.error_message = "No active push devices"
                db.commit()
                return notification_id
            adapter = get_push_adapter()
            message_id = adapter.send(devices[0].device_token, notification.payload)
        elif notification.channel == "email":
            user = db.get(SchoolUser, notification.recipient_user_id) if notification.recipient_user_id else None
            recipient = user.email if user else str(notification.payload.get("recipient") or "")
            if not recipient:
                raise RuntimeError("Email recipient is missing")
            adapter = get_notification_adapter("email")
            message_id = adapter.send(recipient, notification.payload)
        elif notification.channel == "in_app":
            message_id = f"in_app:{notification.id}"
        else:
            raise RuntimeError(f"Unsupported notification channel: {notification.channel}")
        notification.provider_message_id = message_id
        notification.status = "sent"
        db.commit()
    except Exception as exc:
        notification = db.get(NotificationOutbox, UUID(notification_id))
        if notification is not None:
            notification.status = "failed"
            notification.error_message = str(exc)
            db.commit()
        raise
    finally:
        db.close()
    return notification_id


@celery_app.task(name="sms.process_import_export")
def process_import_export(job_id: str) -> str:
    from datetime import datetime, timezone
    from uuid import UUID
    from app.database import SessionLocal, set_tenant_context
    from app.models.operations import AsyncJob, JobStatus

    db = SessionLocal()
    try:
        job = db.get(AsyncJob, UUID(job_id))
        if job is None:
            return job_id
        if job.tenant_id is not None:
            set_tenant_context(db, job.tenant_id)
        job.status = JobStatus.RUNNING
        job.started_at = datetime.now(timezone.utc)
        db.commit()

        job_type = str(job.job_type).lower()
        if job_type not in {"import", "export"}:
            raise RuntimeError(f"Unsupported import/export job type: {job_type}")
        if job_type == "export":
            parameters = job.parameters or {}
            job.result = {
                "status": "prepared",
                "module": parameters.get("module"),
                "format": parameters.get("format") or "json",
            }
        else:
            job.result = {
                "status": "validated",
                "source": (job.parameters or {}).get("source"),
                "records": (job.parameters or {}).get("record_count", 0),
            }
        job.status = JobStatus.COMPLETED
        job.completed_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as exc:
        job = db.get(AsyncJob, UUID(job_id))
        if job is not None:
            job.status = JobStatus.FAILED
            job.error_message = str(exc)
            job.completed_at = datetime.now(timezone.utc)
            db.commit()
        raise
    finally:
        db.close()
    return job_id
