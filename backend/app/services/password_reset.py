from datetime import datetime, timedelta, timezone
from hashlib import sha256
from secrets import token_urlsafe
from smtplib import SMTP, SMTP_SSL, SMTPException
from urllib.parse import urlencode

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.auth import PlatformPasswordResetToken
from app.models.auth import PlatformSession
from app.models.platform import PlatformUser, PlatformUserStatus
from app.security.passwords import hash_password


class PasswordResetError(Exception):
    pass


def _hash_token(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()


def _normalize_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def request_password_reset(db: Session, email: str) -> str | None:
    user = db.scalar(
        select(PlatformUser).where(PlatformUser.email == email.lower())
    )
    if (
        user is None
        or user.status != PlatformUserStatus.ACTIVE
        or user.email_verified_at is None
    ):
        return None

    raw_token = token_urlsafe(32)
    reset = PlatformPasswordResetToken(
        user_id=user.id,
        token_hash=_hash_token(raw_token),
        expires_at=datetime.now(timezone.utc)
        + timedelta(minutes=settings.password_reset_minutes),
    )
    db.add(reset)
    db.commit()
    return raw_token


def confirm_password_reset(
    db: Session, token: str, new_password: str
) -> bool:
    token_hash = _hash_token(token)
    reset = db.scalar(
        select(PlatformPasswordResetToken).where(
            PlatformPasswordResetToken.token_hash == token_hash
        )
    )
    if reset is None or reset.used_at is not None:
        return False
    if _normalize_datetime(reset.expires_at) <= datetime.now(timezone.utc):
        return False

    user = db.get(PlatformUser, reset.user_id)
    if user is None or user.status != PlatformUserStatus.ACTIVE:
        return False

    user.password_hash = hash_password(new_password)
    reset.used_at = datetime.now(timezone.utc)
    for session in db.scalars(
        select(PlatformSession).where(
            PlatformSession.user_id == user.id,
            PlatformSession.revoked_at.is_(None),
        )
    ).all():
        session.revoked_at = datetime.now(timezone.utc)
    db.commit()
    return True


def send_password_reset_email(email: str, raw_token: str, tenant_slug: str | None = None) -> None:
    if settings.smtp_host is None:
        raise PasswordResetError("Password reset email delivery is not configured")

    reset_params = {"token": raw_token}
    if tenant_slug:
        reset_params["tenant"] = tenant_slug
    reset_url = f"{settings.password_reset_url}?{urlencode(reset_params)}"
    message = (
        f"From: {settings.smtp_sender}\r\n"
        f"To: {email}\r\n"
        "Subject: Password reset\r\n"
        "Content-Type: text/plain; charset=utf-8\r\n\r\n"
        "A password reset was requested for your account.\r\n"
        f"Use this link within {settings.password_reset_minutes} minutes:\r\n"
        f"{reset_url}\r\n"
        "If you did not request this, ignore this message.\r\n"
    )

    try:
        smtp_client = SMTP_SSL if settings.smtp_use_ssl else SMTP
        with smtp_client(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            if settings.smtp_use_tls and not settings.smtp_use_ssl:
                smtp.starttls()
            if settings.smtp_username:
                smtp.login(
                    settings.smtp_username,
                    settings.smtp_password.get_secret_value()
                    if settings.smtp_password
                    else "",
                )
            smtp.sendmail(settings.smtp_sender, [email], message)
    except (OSError, SMTPException) as exc:
        raise PasswordResetError("Password reset email delivery failed") from exc
