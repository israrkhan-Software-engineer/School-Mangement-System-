from uuid import UUID, uuid4

import pyotp
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_platform_user
from app.models.platform import PlatformUser
from app.models.auth import LoginOutcome, PlatformSession
from app.schemas.auth import (
    MFASetupResponse,
    MFAVerifyRequest,
    PlatformLoginRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    PlatformSessionRead,
    PlatformTokenResponse,
)
from app.security.rate_limit import client_key, login_limiter, reset_limiter
from app.security.tokens import create_platform_access_token
from app.services.auth import (
    authenticate_platform_user,
    create_platform_session,
    find_platform_user,
    record_login_attempt,
    revoke_platform_session,
)
from app.services.password_reset import (
    PasswordResetError,
    confirm_password_reset,
    request_password_reset,
    send_password_reset_email,
)


router = APIRouter(prefix="/platform/auth", tags=["platform-auth"])


@router.post("/login", response_model=PlatformTokenResponse)
def login(
    payload: PlatformLoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    login_limiter.check(client_key(request))
    ip_address = client_key(request)
    user_agent = request.headers.get("user-agent")
    candidate = find_platform_user(db, payload.email)
    user = authenticate_platform_user(db, payload.email, payload.password)
    if user is None:
        record_login_attempt(
            db,
            email=payload.email,
            user=candidate,
            outcome=LoginOutcome.FAILURE,
            reason="invalid_credentials",
            ip_address=ip_address,
            user_agent=user_agent,
            mfa_required=candidate.mfa_enabled if candidate else False,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )
    if user.mfa_enabled:
        if payload.totp_code is None:
            record_login_attempt(
                db,
                email=payload.email,
                user=user,
                outcome=LoginOutcome.FAILURE,
                reason="mfa_required",
                ip_address=ip_address,
                user_agent=user_agent,
                mfa_required=True,
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="MFA code required",
            )
        if not pyotp.TOTP(user.mfa_secret).verify(payload.totp_code):
            record_login_attempt(
                db,
                email=payload.email,
                user=user,
                outcome=LoginOutcome.FAILURE,
                reason="invalid_mfa",
                ip_address=ip_address,
                user_agent=user_agent,
                mfa_required=True,
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid MFA code",
            )
    session_id = uuid4()
    jti = str(uuid4())
    token, expires_in_minutes, expires_at = create_platform_access_token(
        user.id, session_id, jti
    )
    create_platform_session(
        db,
        session_id=session_id,
        user_id=user.id,
        jti=jti,
        expires_at=expires_at,
    )
    record_login_attempt(
        db,
        email=payload.email,
        user=user,
        outcome=LoginOutcome.SUCCESS,
        reason=None,
        ip_address=ip_address,
        user_agent=user_agent,
        mfa_required=user.mfa_enabled,
    )
    return PlatformTokenResponse(
        access_token=token,
        expires_in_minutes=expires_in_minutes,
    )


@router.post("/password-reset/request", status_code=status.HTTP_202_ACCEPTED)
def password_reset_request(
    payload: PasswordResetRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    reset_limiter.check(client_key(request))
    if settings.smtp_host is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Password reset delivery is unavailable",
        )
    raw_token = request_password_reset(db, str(payload.email))
    if raw_token is not None:
        try:
            send_password_reset_email(str(payload.email), raw_token)
        except PasswordResetError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Password reset delivery is unavailable",
            ) from exc
    return {
        "message": (
            "If the account exists and is verified, reset instructions "
            "have been sent."
        )
    }


@router.post("/password-reset/confirm", status_code=status.HTTP_204_NO_CONTENT)
def password_reset_confirm(
    payload: PasswordResetConfirm,
    request: Request,
    db: Session = Depends(get_db),
):
    reset_limiter.check(client_key(request))
    if not confirm_password_reset(db, payload.token, payload.new_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reset token is invalid or expired",
        )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    user: PlatformUser = Depends(get_current_platform_user),
    db: Session = Depends(get_db),
):
    session_id = request.state.platform_session_id
    if not revoke_platform_session(
        db, session_id=session_id, user_id=user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )


@router.get("/sessions", response_model=list[PlatformSessionRead])
def list_sessions(
    user: PlatformUser = Depends(get_current_platform_user),
    db: Session = Depends(get_db),
):
    return db.scalars(
        select(PlatformSession)
        .where(PlatformSession.user_id == user.id)
        .where(PlatformSession.revoked_at.is_(None))
        .order_by(PlatformSession.created_at.desc())
    ).all()


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_session(
    session_id: UUID,
    user: PlatformUser = Depends(get_current_platform_user),
    db: Session = Depends(get_db),
):
    if not revoke_platform_session(
        db, session_id=session_id, user_id=user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )


@router.post("/mfa/setup", response_model=MFASetupResponse)
def setup_mfa(
    user: PlatformUser = Depends(get_current_platform_user),
    db: Session = Depends(get_db),
):
    secret = pyotp.random_base32()
    user.mfa_secret = secret
    user.mfa_enabled = False
    db.commit()
    uri = pyotp.TOTP(secret).provisioning_uri(
        name=user.email,
        issuer_name="School Management System",
    )
    return MFASetupResponse(secret=secret, provisioning_uri=uri)


@router.post("/mfa/verify", status_code=status.HTTP_204_NO_CONTENT)
def verify_mfa(
    payload: MFAVerifyRequest,
    user: PlatformUser = Depends(get_current_platform_user),
    db: Session = Depends(get_db),
):
    if user.mfa_secret is None or not pyotp.TOTP(user.mfa_secret).verify(
        payload.totp_code
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid MFA code",
        )
    user.mfa_enabled = True
    db.commit()

