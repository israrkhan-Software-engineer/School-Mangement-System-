from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_permission
from app.schemas.school_configuration import (
    AcademicTermCreate,
    AcademicTermRead,
    AcademicTermUpdate,
    AcademicYearCreate,
    AcademicYearRead,
    AcademicYearUpdate,
    SchoolProfileRead,
    SchoolProfileUpdate,
    SchoolSettingRead,
    SchoolSettingUpdate,
)
from app.services.school_configuration import (
    SchoolConfigurationError,
    SchoolConfigurationNotFoundError,
    create_academic_term,
    create_academic_year,
    get_school_profile,
    list_academic_terms,
    list_academic_years,
    list_school_settings,
    update_academic_term,
    update_academic_year,
    upsert_school_profile,
    upsert_school_setting,
)


router = APIRouter(prefix="/school", tags=["school-configuration"])


def _bad_request(exc: SchoolConfigurationError) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


def _not_found(exc: SchoolConfigurationNotFoundError) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.get(
    "/profile",
    response_model=SchoolProfileRead,
)
def read_profile(
    context=Depends(require_permission("school.profile.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    try:
        return get_school_profile(db, tenant_id=tenant_id)
    except SchoolConfigurationNotFoundError as exc:
        raise _not_found(exc) from exc


@router.put(
    "/profile",
    response_model=SchoolProfileRead,
)
def write_profile(
    payload: SchoolProfileUpdate,
    context=Depends(require_permission("school.profile.manage")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return upsert_school_profile(
            db,
            tenant_id=tenant_id,
            actor=actor,
            name=payload.name,
            official_identifier=payload.official_identifier,
            logo_url=payload.logo_url,
            contact_email=str(payload.contact_email)
            if payload.contact_email
            else None,
            phone=payload.phone,
            address=payload.address,
            timezone=payload.timezone,
            currency=payload.currency,
        )
    except SchoolConfigurationError as exc:
        raise _bad_request(exc) from exc


@router.get("/settings", response_model=list[SchoolSettingRead])
def read_settings(
    context=Depends(require_permission("school.settings.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return list_school_settings(db, tenant_id=tenant_id)


@router.put(
    "/settings/{key}",
    response_model=SchoolSettingRead,
)
def write_setting(
    key: str,
    payload: SchoolSettingUpdate,
    context=Depends(require_permission("school.settings.manage")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return upsert_school_setting(
            db,
            tenant_id=tenant_id,
            actor=actor,
            key=key,
            value=payload.value,
        )
    except SchoolConfigurationError as exc:
        raise _bad_request(exc) from exc


@router.get("/academic-years", response_model=list[AcademicYearRead])
def read_academic_years(
    context=Depends(require_permission("school.academic.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return list_academic_years(db, tenant_id=tenant_id)


@router.post(
    "/academic-years",
    response_model=AcademicYearRead,
    status_code=status.HTTP_201_CREATED,
)
def add_academic_year(
    payload: AcademicYearCreate,
    context=Depends(require_permission("school.academic.manage")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return create_academic_year(
            db,
            tenant_id=tenant_id,
            actor=actor,
            code=payload.code,
            name=payload.name,
            start_date=payload.start_date,
            end_date=payload.end_date,
            status=payload.status,
        )
    except SchoolConfigurationError as exc:
        raise _bad_request(exc) from exc


@router.patch(
    "/academic-years/{year_id}",
    response_model=AcademicYearRead,
)
def edit_academic_year(
    year_id: UUID,
    payload: AcademicYearUpdate,
    context=Depends(require_permission("school.academic.manage")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return update_academic_year(
            db,
            tenant_id=tenant_id,
            actor=actor,
            year_id=year_id,
            changes=payload.model_dump(exclude_unset=True),
        )
    except SchoolConfigurationNotFoundError as exc:
        raise _not_found(exc) from exc
    except SchoolConfigurationError as exc:
        raise _bad_request(exc) from exc


@router.get(
    "/academic-years/{year_id}/terms",
    response_model=list[AcademicTermRead],
)
def read_academic_terms(
    year_id: UUID,
    context=Depends(require_permission("school.academic.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    try:
        return list_academic_terms(
            db,
            tenant_id=tenant_id,
            year_id=year_id,
        )
    except SchoolConfigurationNotFoundError as exc:
        raise _not_found(exc) from exc


@router.post(
    "/academic-years/{year_id}/terms",
    response_model=AcademicTermRead,
    status_code=status.HTTP_201_CREATED,
)
def add_academic_term(
    year_id: UUID,
    payload: AcademicTermCreate,
    context=Depends(require_permission("school.academic.manage")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return create_academic_term(
            db,
            tenant_id=tenant_id,
            actor=actor,
            year_id=year_id,
            code=payload.code,
            name=payload.name,
            start_date=payload.start_date,
            end_date=payload.end_date,
            status=payload.status,
        )
    except SchoolConfigurationNotFoundError as exc:
        raise _not_found(exc) from exc
    except SchoolConfigurationError as exc:
        raise _bad_request(exc) from exc


@router.patch(
    "/academic-years/{year_id}/terms/{term_id}",
    response_model=AcademicTermRead,
)
def edit_academic_term(
    year_id: UUID,
    term_id: UUID,
    payload: AcademicTermUpdate,
    context=Depends(require_permission("school.academic.manage")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return update_academic_term(
            db,
            tenant_id=tenant_id,
            actor=actor,
            year_id=year_id,
            term_id=term_id,
            changes=payload.model_dump(exclude_unset=True),
        )
    except SchoolConfigurationNotFoundError as exc:
        raise _not_found(exc) from exc
    except SchoolConfigurationError as exc:
        raise _bad_request(exc) from exc
