from abc import ABC, abstractmethod
from email.message import EmailMessage
import json
from smtplib import SMTP
from urllib.request import Request, urlopen

from app.config import settings


class NotificationAdapter(ABC):
    @abstractmethod
    def send(self, recipient: str, payload: dict) -> str:
        raise NotImplementedError


class ConsoleNotificationAdapter(NotificationAdapter):
    def send(self, recipient: str, payload: dict) -> str:
        return f"queued:{recipient}"


class SMTPEmailAdapter(NotificationAdapter):
    def send(self, recipient: str, payload: dict) -> str:
        if settings.smtp_host is None:
            raise RuntimeError("SMTP is not configured")
        message = EmailMessage()
        message["From"] = settings.smtp_sender
        message["To"] = recipient
        message["Subject"] = str(payload.get("subject") or payload.get("template_code") or "School notification")
        message.set_content(str(payload.get("body") or payload.get("message") or json.dumps(payload)))
        with SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            if settings.smtp_use_tls:
                smtp.starttls()
            if settings.smtp_username:
                smtp.login(
                    settings.smtp_username,
                    settings.smtp_password.get_secret_value()
                    if settings.smtp_password
                    else "",
                )
            smtp.send_message(message)
        return f"smtp:{recipient}"


class PushProviderAdapter(ABC):
    @abstractmethod
    def send(self, device_token: str, payload: dict) -> str:
        raise NotImplementedError


class DisabledPushAdapter(PushProviderAdapter):
    def send(self, device_token: str, payload: dict) -> str:
        return "disabled"


class FirebasePushAdapter(PushProviderAdapter):
    def send(self, device_token: str, payload: dict) -> str:
        if settings.push_api_key is None:
            raise RuntimeError("Push provider is not configured")
        body = json.dumps({
            "to": device_token,
            "notification": {
                "title": str(payload.get("title") or "School notification"),
                "body": str(payload.get("body") or payload.get("message") or "You have a new update"),
            },
            "data": {str(key): str(value) for key, value in payload.items()},
        }).encode("utf-8")
        request = Request(
            "https://fcm.googleapis.com/fcm/send",
            data=body,
            method="POST",
            headers={
                "Authorization": f"key={settings.push_api_key.get_secret_value()}",
                "Content-Type": "application/json",
            },
        )
        with urlopen(request, timeout=10) as response:
            response_body = json.loads(response.read().decode("utf-8"))
        if response_body.get("failure"):
            raise RuntimeError("FCM delivery failed")
        return str(response_body.get("message_id") or f"push:{device_token[-8:]}")


def get_notification_adapter(channel: str) -> NotificationAdapter:
    if channel == "email":
        return SMTPEmailAdapter()
    return ConsoleNotificationAdapter()


def get_push_adapter() -> PushProviderAdapter:
    if settings.push_provider.lower() in {"firebase", "fcm"}:
        return FirebasePushAdapter()
    return DisabledPushAdapter()
