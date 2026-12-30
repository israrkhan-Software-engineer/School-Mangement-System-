from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import jwt

from app.config import settings


def create_platform_access_token(
    user_id: UUID, session_id: UUID, jti: str
) -> tuple[str, int, datetime]:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=settings.access_token_minutes)
    payload = {
        "sub": str(user_id),
        "sid": str(session_id),
        "type": "platform",
        "iat": now,
        "exp": expires,
        "jti": jti,
    }
    token = jwt.encode(
        payload,
        settings.jwt_secret.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )
    return token, settings.access_token_minutes, expires


def decode_platform_access_token(token: str) -> dict:
    payload = jwt.decode(
        token,
        settings.jwt_secret.get_secret_value(),
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "sid", "type", "exp", "iat", "jti"]},
    )
    if payload.get("type") != "platform":
        raise jwt.InvalidTokenError("Not a platform token")
    return payload


def create_school_access_token(
    *,
    tenant_id: UUID,
    user_id: UUID,
    role_id: UUID,
    session_id: UUID,
    jti: str,
) -> tuple[str, int, datetime]:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=settings.access_token_minutes)
    payload = {
        "sub": str(user_id),
        "tid": str(tenant_id),
        "rid": str(role_id),
        "sid": str(session_id),
        "type": "school",
        "iat": now,
        "exp": expires,
        "jti": jti,
    }
    token = jwt.encode(
        payload,
        settings.jwt_secret.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )
    return token, settings.access_token_minutes, expires


def decode_school_access_token(token: str) -> dict:
    payload = jwt.decode(
        token,
        settings.jwt_secret.get_secret_value(),
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "tid", "rid", "sid", "type", "exp", "iat", "jti"]},
    )
    if payload.get("type") != "school":
        raise jwt.InvalidTokenError("Not a school token")
    return payload

