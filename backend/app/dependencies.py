from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session
from uuid import UUID

from app.database import get_db, set_platform_context, set_tenant_context
from app.models.auth import PlatformSession
from app.models.platform import PlatformUser, PlatformUserRole, PlatformUserStatus
from app.models.school_identity import SchoolSession, SchoolUser, SchoolUserStatus
from app.models.tenant import Tenant, TenantStatus
from app.models.support_access import SupportAccessGrant
from app.services.school_identity import has_permission
from app.security.tokens import decode_school_access_token
from app.security.tokens import decode_platform_access_token


bearer_scheme = HTTPBearer(auto_error=False)


def get_current_platform_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> PlatformUser:
    if credentials is None:
        cookie_token = request.cookies.get("sms_platform_token")
        if cookie_token:
            credentials = HTTPAuthorizationCredentials(
                scheme="Bearer",
                credentials=cookie_token,
            )
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = decode_platform_access_token(credentials.credentials)
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    try:
        user_id = UUID(payload["sub"])
    except (KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject",
        ) from exc

    session_id = payload.get("sid")
    if session_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token session",
        )
    try:
        session_uuid = UUID(session_id)
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token session",
        ) from exc

    session = db.get(PlatformSession, session_uuid)
    expires_at = session.expires_at if session else None
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if (
        session is None
        or session.jti != payload["jti"]
        or session.revoked_at is not None
        or expires_at <= datetime.now(timezone.utc)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session is unavailable",
        )

    request.state.platform_session_id = session_uuid
    user = db.get(PlatformUser, user_id)
    if user is None or user.status != PlatformUserStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is unavailable",
        )
    return user


def require_super_admin(
    request: Request,
    user: PlatformUser = Depends(get_current_platform_user),
    db: Session = Depends(get_db),
) -> PlatformUser:
    if user.role != PlatformUserRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super Admin role required",
        )
    set_platform_context(db)
    request.state.platform_context = True
    return user


def get_current_school_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> tuple[SchoolUser, UUID, UUID]:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = decode_school_access_token(credentials.credentials)
        tenant_id = UUID(payload["tid"])
        user_id = UUID(payload["sub"])
        role_id = UUID(payload["rid"])
        session_id = UUID(payload["sid"])
    except (jwt.InvalidTokenError, KeyError, ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired school token",
        ) from exc

    set_tenant_context(db, tenant_id)
    tenant = db.get(Tenant, tenant_id)
    if tenant is None or tenant.status != TenantStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tenant is unavailable",
        )
    session = db.get(SchoolSession, session_id)
    expires_at = session.expires_at if session else None
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if (
        session is None
        or session.tenant_id != tenant_id
        or session.user_id != user_id
        or session.role_id != role_id
        or session.jti != payload["jti"]
        or session.revoked_at is not None
        or expires_at <= datetime.now(timezone.utc)
    ):
        if credentials is None:
            cookie_token = request.cookies.get("sms_school_token")
            if cookie_token:
                credentials = HTTPAuthorizationCredentials(
                    scheme="Bearer",
                    credentials=cookie_token,
                )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="School session is unavailable",
        )

    user = db.get(SchoolUser, user_id)
    if user is None or user.status != SchoolUserStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="School account is unavailable",
        )
    request.state.tenant_id = tenant_id
    request.state.school_session_id = session_id
    request.state.school_role_id = role_id
    return user, tenant_id, role_id


def require_permission(permission_code: str):
    def dependency(
        context: tuple[SchoolUser, UUID, UUID] = Depends(get_current_school_user),
        db: Session = Depends(get_db),
    ) -> tuple[SchoolUser, UUID, UUID]:
        user, tenant_id, role_id = context
        if not has_permission(
            db,
            tenant_id=tenant_id,
            role_id=role_id,
            user_id=user.id,
            permission_code=permission_code,
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permission denied",
            )
        return context

    return dependency


def require_support_access(
    tenant_id: UUID,
    user: PlatformUser = Depends(get_current_platform_user),
    db: Session = Depends(get_db),
) -> PlatformUser:
    set_platform_context(db)
    grant = db.scalar(
        select(SupportAccessGrant).where(
            SupportAccessGrant.tenant_id == tenant_id,
            SupportAccessGrant.platform_user_id == user.id,
            SupportAccessGrant.revoked_at.is_(None),
            SupportAccessGrant.expires_at > datetime.now(timezone.utc),
        )
    )
    if grant is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Active support access is required",
        )
    return user

