from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_super_admin
from app.models.platform import PlatformUser
from app.models.tenant import Tenant, TenantApplication, TenantStatus
from app.schemas.tenant import (
    TenantApplicationCreate,
    TenantApplicationDecision,
    TenantApplicationRead,
    TenantApplicationRejection,
    TenantLifecycleAction,
    TenantRead,
)
from app.schemas.school_auth import SchoolAdminBootstrap, SchoolUserRead
from app.services.tenant import (
    TenantServiceError,
    approve_application,
    create_application,
    reject_application,
    request_corrections,
    transition_tenant,
)
from app.services.school_identity import (
    SchoolIdentityError,
    bootstrap_school_admin,
)
from app.security.rate_limit import client_key, registration_limiter


router = APIRouter(prefix="/platform", tags=["platform-tenants"])


def _bad_request(exc: TenantServiceError) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post(
    "/tenant-applications",
    response_model=TenantApplicationRead,
    status_code=status.HTTP_201_CREATED,
)
def submit_application(
    payload: TenantApplicationCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    registration_limiter.check(client_key(request))
    try:
        return create_application(
            db,
            school_name=payload.school_name,
            slug=payload.slug,
            contact_name=payload.contact_name,
            contact_email=str(payload.contact_email),
            phone=payload.phone,
            address=payload.address,
        )
    except TenantServiceError as exc:
        raise _bad_request(exc) from exc


@router.get(
    "/tenant-applications",
    response_model=list[TenantApplicationRead],
)
def list_applications(
    db: Session = Depends(get_db),
    _: PlatformUser = Depends(require_super_admin),
):
    return db.scalars(
        select(TenantApplication).order_by(TenantApplication.created_at.desc())
    ).all()


@router.post(
    "/tenant-applications/{application_id}/approve",
    response_model=TenantRead,
)
def approve(
    application_id: UUID,
    db: Session = Depends(get_db),
    actor: PlatformUser = Depends(require_super_admin),
):
    try:
        return approve_application(db, application_id, actor)
    except TenantServiceError as exc:
        raise _bad_request(exc) from exc


@router.post(
    "/tenant-applications/{application_id}/reject",
    response_model=TenantApplicationRead,
)
def reject(
    application_id: UUID,
    payload: TenantApplicationRejection,
    db: Session = Depends(get_db),
    actor: PlatformUser = Depends(require_super_admin),
):
    try:
        return reject_application(db, application_id, actor, payload.reason)
    except TenantServiceError as exc:
        raise _bad_request(exc) from exc


@router.post(
    "/tenant-applications/{application_id}/request-corrections",
    response_model=TenantApplicationRead,
)
def corrections(
    application_id: UUID,
    payload: TenantApplicationDecision,
    db: Session = Depends(get_db),
    actor: PlatformUser = Depends(require_super_admin),
):
    if payload.reason is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A correction reason is required",
        )
    try:
        return request_corrections(db, application_id, actor, payload.reason)
    except TenantServiceError as exc:
        raise _bad_request(exc) from exc


@router.get("/tenants", response_model=list[TenantRead])
def list_tenants(
    db: Session = Depends(get_db),
    _: PlatformUser = Depends(require_super_admin),
):
    return db.scalars(select(Tenant).order_by(Tenant.created_at.desc())).all()


@router.post(
    "/tenants/{tenant_id}/bootstrap-admin",
    response_model=SchoolUserRead,
)
def bootstrap_admin(
    tenant_id: UUID,
    payload: SchoolAdminBootstrap,
    db: Session = Depends(get_db),
    _: PlatformUser = Depends(require_super_admin),
):
    try:
        return bootstrap_school_admin(
            db,
            tenant_id=tenant_id,
            email=str(payload.email),
            full_name=payload.full_name,
            password=payload.password,
        )
    except SchoolIdentityError as exc:
        raise _bad_request(exc) from exc


@router.post("/tenants/{tenant_id}/suspend", response_model=TenantRead)
def suspend(
    tenant_id: UUID,
    payload: TenantLifecycleAction,
    db: Session = Depends(get_db),
    actor: PlatformUser = Depends(require_super_admin),
):
    try:
        return transition_tenant(
            db,
            tenant_id=tenant_id,
            actor=actor,
            target_status=TenantStatus.SUSPENDED,
            reason=payload.reason,
        )
    except TenantServiceError as exc:
        raise _bad_request(exc) from exc


@router.post("/tenants/{tenant_id}/reactivate", response_model=TenantRead)
def reactivate(
    tenant_id: UUID,
    payload: TenantLifecycleAction,
    db: Session = Depends(get_db),
    actor: PlatformUser = Depends(require_super_admin),
):
    try:
        return transition_tenant(
            db,
            tenant_id=tenant_id,
            actor=actor,
            target_status=TenantStatus.ACTIVE,
            reason=payload.reason,
        )
    except TenantServiceError as exc:
        raise _bad_request(exc) from exc


@router.post("/tenants/{tenant_id}/archive", response_model=TenantRead)
def archive(
    tenant_id: UUID,
    payload: TenantLifecycleAction,
    db: Session = Depends(get_db),
    actor: PlatformUser = Depends(require_super_admin),
):
    try:
        return transition_tenant(
            db,
            tenant_id=tenant_id,
            actor=actor,
            target_status=TenantStatus.ARCHIVED,
            reason=payload.reason,
        )
    except TenantServiceError as exc:
        raise _bad_request(exc) from exc

