from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_permission
from app.schemas.school_auth import (
    PermissionCreate,
    RoleCreate,
    RolePermissionCreate,
    SchoolUserCreate,
    SchoolUserRead,
    SchoolUserRoleAssign,
)
from app.services.school_identity import (
    SchoolIdentityError,
    assign_permission,
    assign_user_role,
    create_permission,
    create_role,
    create_school_user,
)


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
    _, tenant_id, _ = context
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
    _, tenant_id, _ = context
    try:
        return create_role(
            db,
            tenant_id=tenant_id,
            code=payload.code,
            name=payload.name,
        )
    except SchoolIdentityError as exc:
        raise _bad_request(exc) from exc


@router.post("/permissions", status_code=status.HTTP_201_CREATED)
def add_permission(
    payload: PermissionCreate,
    context=Depends(require_permission("school.permissions.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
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
    _, tenant_id, _ = context
    try:
        return assign_permission(
            db,
            tenant_id=tenant_id,
            role_id=payload.role_id,
            permission_id=payload.permission_id,
        )
    except SchoolIdentityError as exc:
        raise _bad_request(exc) from exc


@router.post("/users/{user_id}/roles", status_code=status.HTTP_201_CREATED)
def add_user_role(
    user_id: UUID,
    payload: SchoolUserRoleAssign,
    context=Depends(require_permission("school.users.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    try:
        return assign_user_role(
            db,
            tenant_id=tenant_id,
            user_id=user_id,
            role_id=payload.role_id,
        )
    except SchoolIdentityError as exc:
        raise _bad_request(exc) from exc
