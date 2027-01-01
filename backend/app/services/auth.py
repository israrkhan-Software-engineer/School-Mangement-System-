from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.auth import LoginOutcome, PlatformLoginHistory, PlatformSession
from app.models.platform import PlatformUser, PlatformUserStatus
from app.security.passwords import verify_password_status


def record_login_attempt(
    db: Session,
    *,
    email: str,
    user: PlatformUser | None,
    outcome: LoginOutcome,
    reason: str | None,
    ip_address: str | None,
    user_agent: str | None,
    mfa_required: bool,
) -> None:
    db.add(
        PlatformLoginHistory(
            user_id=user.id if user else None,
            email=email.lower(),
            outcome=outcome,
            reason=reason,
            ip_address=ip_address,
            user_agent=user_agent,
            mfa_required=mfa_required,
        )
    )
    db.commit()


def create_platform_session(
    db: Session,
    *,
    session_id,
    user_id,
    jti: str,
    expires_at: datetime,
) -> PlatformSession:
    session = PlatformSession(
        id=session_id,
        user_id=user_id,
        jti=jti,
        expires_at=expires_at,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def revoke_platform_session(
    db: Session,
    *,
    session_id,
    user_id,
) -> bool:
    session = db.get(PlatformSession, session_id)
    if session is None or session.user_id != user_id:
        return False
    if session.revoked_at is None:
        session.revoked_at = datetime.now(timezone.utc)
        db.commit()
    return True


def authenticate_platform_user(
    db: Session, email: str, password: str
) -> PlatformUser | None:
    user = db.scalar(select(PlatformUser).where(PlatformUser.email == email.lower()))
    if user is None or user.status != PlatformUserStatus.ACTIVE:
        return None
    valid, needs_rehash = verify_password_status(password, user.password_hash)
    if not valid:
        return None
    if needs_rehash:
        from app.security.passwords import hash_password
        user.password_hash = hash_password(password)
        db.commit()
    return user


def find_platform_user(db: Session, email: str) -> PlatformUser | None:
    return db.scalar(
        select(PlatformUser).where(PlatformUser.email == email.lower())
    )

