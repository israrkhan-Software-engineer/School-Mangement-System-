from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_school_user
from app.models.school_identity import (
    SchoolLoginOutcome,
    SchoolRole,
    SchoolSession,
    SchoolUserRole,
)
from app.schemas.school_auth import (
    SchoolLoginRequest,
    SchoolPasswordResetConfirm,
    SchoolPasswordResetRequest,
    SchoolRoleSwitchRequest,
    SchoolSessionRead,
    SchoolTokenResponse,
)
from app.security.rate_limit import (
    client_key,
    school_login_limiter,
    school_reset_limiter,
)
from app.security.tokens import create_school_access_token
from app.services.school_identity import (
    SchoolIdentityError,
    authenticate_school_user,
    confirm_school_password_reset,
    create_school_session,
    find_school_user,
    record_school_login_attempt,
    request_school_password_reset,
    revoke_school_session,
)
from app.services.password_reset import (
    PasswordResetError,
    send_password_reset_email,
)


router = APIRouter(prefix="/school/auth", tags=["school-auth"])


@router.post("/login", response_model=SchoolTokenResponse)
def login(
    payload: SchoolLoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    school_login_limiter.check(client_key(request))
    ip_address = client_key(request)
    user_agent = request.headers.get("user-agent")
    try:
        tenant, candidate = find_school_user(
            db,
            tenant_slug=payload.tenant_slug,
            email=str(payload.email),
        )
    except SchoolIdentityError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        ) from exc

    try:
        user, role = authenticate_school_user(
            db,
            tenant_slug=payload.tenant_slug,
            email=str(payload.email),
            password=payload.password,
            role_code=payload.role_code,
        )
    except SchoolIdentityError as exc:
        record_school_login_attempt(
            db,
            tenant_id=tenant.id,
            email=str(payload.email),
            user=candidate,
            outcome=SchoolLoginOutcome.FAILURE,
            reason="invalid_credentials",
            ip_address=ip_address,
            user_agent=user_agent,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        ) from exc

    session_id = uuid4()
    jti = str(uuid4())
    token, expires_in_minutes, expires_at = create_school_access_token(
        tenant_id=user.tenant_id,
        user_id=user.id,
        role_id=role.id,
        session_id=session_id,
        jti=jti,
    )
    create_school_session(
        db,
        tenant_id=user.tenant_id,
        user_id=user.id,
        role_id=role.id,
        session_id=session_id,
        jti=jti,
        expires_at=expires_at,
    )
    record_school_login_attempt(
        db,
        tenant_id=tenant.id,
        email=str(payload.email),
        user=user,
        outcome=SchoolLoginOutcome.SUCCESS,
        reason=None,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    response.set_cookie(
        "sms_school_token",
        token,
        httponly=True,
        secure=settings.app_env == "production",
        samesite="strict",
        max_age=expires_in_minutes * 60,
        path="/",
    )
    return SchoolTokenResponse(
        access_token=token,
        expires_in_minutes=expires_in_minutes,
        tenant_id=user.tenant_id,
        role_id=role.id,
    )


@router.post("/password-reset/request", status_code=status.HTTP_202_ACCEPTED)
def password_reset_request(
    payload: SchoolPasswordResetRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    school_reset_limiter.check(client_key(request))
    if settings.smtp_host is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Password reset delivery is unavailable",
        )
    try:
        raw_token = request_school_password_reset(
            db,
            tenant_slug=payload.tenant_slug,
            email=str(payload.email),
        )
    except SchoolIdentityError:
        raw_token = None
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
    payload: SchoolPasswordResetConfirm,
    request: Request,
    db: Session = Depends(get_db),
):
    school_reset_limiter.check(client_key(request))
    try:
        confirmed = confirm_school_password_reset(
            db,
            tenant_slug=payload.tenant_slug,
            token=payload.token,
            new_password=payload.new_password,
        )
    except SchoolIdentityError:
        confirmed = False
    if not confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reset token is invalid or expired",
        )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    response: Response,
    context=Depends(get_current_school_user),
    db: Session = Depends(get_db),
):
    response.delete_cookie("sms_school_token", path="/")
    user, tenant_id, _ = context
    if not revoke_school_session(
        db,
        session_id=request.state.school_session_id,
        tenant_id=tenant_id,
        user_id=user.id,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="School session not found",
        )


@router.post("/switch-role", response_model=SchoolTokenResponse)
def switch_role(
    payload: SchoolRoleSwitchRequest,
    request: Request,
    context=Depends(get_current_school_user),
    db: Session = Depends(get_db),
):
    user, tenant_id, _ = context
    role = db.scalar(
        select(SchoolRole)
        .join(SchoolUserRole, SchoolUserRole.role_id == SchoolRole.id)
        .where(
            SchoolRole.tenant_id == tenant_id,
            SchoolRole.code == payload.role_code,
            SchoolUserRole.user_id == user.id,
        )
    )
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Role is not assigned",
        )

    revoke_school_session(
        db,
        session_id=request.state.school_session_id,
        tenant_id=tenant_id,
        user_id=user.id,
    )
    session_id = uuid4()
    jti = str(uuid4())
    token, expires_in_minutes, expires_at = create_school_access_token(
        tenant_id=tenant_id,
        user_id=user.id,
        role_id=role.id,
        session_id=session_id,
        jti=jti,
    )
    create_school_session(
        db,
        tenant_id=tenant_id,
        user_id=user.id,
        role_id=role.id,
        session_id=session_id,
        jti=jti,
        expires_at=expires_at,
    )
    return SchoolTokenResponse(
        access_token=token,
        expires_in_minutes=expires_in_minutes,
        tenant_id=tenant_id,
        role_id=role.id,
    )


@router.get("/sessions", response_model=list[SchoolSessionRead])
def list_sessions(
    context=Depends(get_current_school_user),
    db: Session = Depends(get_db),
):
    user, tenant_id, _ = context
    return db.scalars(
        select(SchoolSession)
        .where(
            SchoolSession.tenant_id == tenant_id,
            SchoolSession.user_id == user.id,
            SchoolSession.revoked_at.is_(None),
        )
        .order_by(SchoolSession.created_at.desc())
    ).all()
