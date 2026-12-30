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
    from app.models.phase9_operations import NotificationOutbox
    from app.integrations import get_notification_adapter

    db = SessionLocal()
    try:
        notification = db.get(NotificationOutbox, notification_id)
        if notification is None:
            return notification_id
        adapter = get_notification_adapter(notification.channel)
        recipient = str(notification.recipient_user_id or "")
        message_id = adapter.send(recipient, notification.payload)
        notification.provider_message_id = message_id
        notification.status = "sent"
        db.commit()
    finally:
        db.close()
    return notification_id


@celery_app.task(name="sms.process_import_export")
def process_import_export(job_id: str) -> str:
    return job_id
