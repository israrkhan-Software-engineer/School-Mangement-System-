from abc import ABC, abstractmethod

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
        return f"push:{device_token[-8:]}"


def get_notification_adapter(channel: str) -> NotificationAdapter:
    if channel == "email":
        return SMTPEmailAdapter()
    return ConsoleNotificationAdapter()


def get_push_adapter() -> PushProviderAdapter:
    if settings.push_provider.lower() in {"firebase", "fcm"}:
        return FirebasePushAdapter()
    return DisabledPushAdapter()
