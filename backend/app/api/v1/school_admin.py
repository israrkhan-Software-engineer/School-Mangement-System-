from uuid import UUID
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.database import get_db
from app.dependencies import require_permission
from app.models.school_identity import SchoolSession, SchoolUser, SchoolUserStatus
from app.schemas.school_auth import (
    PermissionCreate,
    RoleCreate,
    RolePermissionCreate,
    SchoolUserCreate,
    SchoolUserRead,
    SchoolUserRoleAssign,
    SchoolUserStatusWrite,
)
from app.services.school_identity import (
    SchoolIdentityError,
    assign_permission,
    assign_user_role,
    create_permission,
    create_role,
    create_school_user,
)
from app.services.audit import record_audit_event


router = APIRouter(prefix="/school", tags=["school-admin"])


def _bad_request(exc: SchoolIdentityError) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post(
    "/users",
    response_model=SchoolUserRead,
    status_code=status.HTTP_201_CREATED,
)
def add_user(
    payload: SchoolUserCreate,
    context=Depends(require_permission("school.users.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, actor_role_id = context
    try:
        return create_school_user(
            db,
            tenant_id=tenant_id,
            email=str(payload.email),
            full_name=payload.full_name,
            password=payload.password,
            role_code=payload.role_code,
        )
    except SchoolIdentityError as exc:
        raise _bad_request(exc) from exc


@router.post("/roles", status_code=status.HTTP_201_CREATED)
def add_role(
    payload: RoleCreate,
    context=Depends(require_permission("school.roles.manage")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, actor_role_id = context
    try:
        role = create_role(
            db,
            tenant_id=tenant_id,
            code=payload.code,
            name=payload.name,
        )
        record_audit_event(db, actor_id=actor.id, actor_type="school_user", tenant_id=tenant_id, action="rbac.role.created", target_type="school_role", target_id=role.id)
        db.commit()
        db.refresh(role)
        return role
    except SchoolIdentityError as exc:
        raise _bad_request(exc) from exc


@router.post("/permissions", status_code=status.HTTP_201_CREATED)
def add_permission(
    payload: PermissionCreate,
    context=Depends(require_permission("school.permissions.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, actor_role_id = context
    try:
        return create_permission(
            db,
            tenant_id=tenant_id,
            code=payload.code,
            name=payload.name,
            description=payload.description,
        )
    except SchoolIdentityError as exc:
        raise _bad_request(exc) from exc


@router.post("/role-permissions", status_code=status.HTTP_201_CREATED)
def add_role_permission(
    payload: RolePermissionCreate,
    context=Depends(require_permission("school.permissions.manage")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        assignment = assign_permission(
            db,
            tenant_id=tenant_id,
            role_id=payload.role_id,
            permission_id=payload.permission_id,
            actor_role_id=actor_role_id,
        )
        record_audit_event(db, actor_id=actor.id, actor_type="school_user", tenant_id=tenant_id, action="rbac.permission.assigned", target_type="school_role_permission", target_id=assignment.id)
        db.commit()
        return assignment
    except SchoolIdentityError as exc:
        raise _bad_request(exc) from exc


@router.post("/users/{user_id}/roles", status_code=status.HTTP_201_CREATED)
def add_user_role(
    user_id: UUID,
    payload: SchoolUserRoleAssign,
    context=Depends(require_permission("school.users.manage")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, actor_role_id = context
    try:
        assignment = assign_user_role(
            db,
            tenant_id=tenant_id,
            user_id=user_id,
            role_id=payload.role_id,
            actor_role_id=actor_role_id,
        )
        record_audit_event(db, actor_id=actor.id, actor_type="school_user", tenant_id=tenant_id, action="rbac.user_role.assigned", target_type="school_user_role", target_id=assignment.id)
        db.commit()
        return assignment
    except SchoolIdentityError as exc:
        raise _bad_request(exc) from exc


@router.patch("/users/{user_id}/status")
def update_user_status(
    user_id: UUID,
    payload: SchoolUserStatusWrite,
    context=Depends(require_permission("school.users.manage")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    user = db.get(SchoolUser, user_id)
    if user is None or user.tenant_id != tenant_id:
        raise HTTPException(status_code=404, detail="School user not found")
    user.status = SchoolUserStatus(payload.status)
    if user.status != SchoolUserStatus.ACTIVE:
        now = datetime.now(timezone.utc)
        for session in db.scalars(
            select(SchoolSession).where(
                SchoolSession.tenant_id == tenant_id,
                SchoolSession.user_id == user.id,
                SchoolSession.revoked_at.is_(None),
            )
        ).all():
            session.revoked_at = now
    db.commit()
    record_audit_event(db, actor_id=actor.id, actor_type="school_user", tenant_id=tenant_id, action="rbac.user.status_changed", target_type="school_user", target_id=user.id, metadata={"status": payload.status})
    db.commit()
    db.refresh(user)
    return user
