import hashlib
from datetime import datetime, timedelta, timezone

from cryptography.fernet import Fernet, InvalidToken
from base64 import urlsafe_b64encode

from app.config import settings


def _fernet() -> Fernet:
    configured = settings.mfa_encryption_key
    material = (
        configured.get_secret_value()
        if configured
        else settings.jwt_secret.get_secret_value()
    )
    digest = hashlib.sha256(material.encode("utf-8")).digest()
    return Fernet(urlsafe_b64encode(digest))


def encrypt_secret(secret: str) -> str:
    return _fernet().encrypt(secret.encode("utf-8")).decode("ascii")


def decrypt_secret(secret: str) -> str:
    try:
        return _fernet().decrypt(secret.encode("ascii")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Invalid encrypted MFA secret") from exc


def totp_code_hash(code: str) -> str:
    return hashlib.sha256(code.encode("ascii")).hexdigest()
