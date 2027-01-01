from datetime import date
import re
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.school_configuration import (
    AcademicTerm,
    AcademicTermStatus,
    AcademicYear,
    AcademicYearStatus,
    SchoolProfile,
    SchoolSetting,
)
from app.models.school_identity import SchoolUser
from app.services.audit import record_audit_event


class SchoolConfigurationError(Exception):
    pass


class SchoolConfigurationNotFoundError(SchoolConfigurationError):
    pass


SETTING_KEY_PATTERN = re.compile(r"^[a-z][a-z0-9_.-]*$")


def _validate_dates(start_date: date, end_date: date) -> None:
    if start_date > end_date:
        raise SchoolConfigurationError(
            "Start date must be on or before end date"
        )


def _validate_timezone(timezone_name: str) -> None:
    try:
        ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError as exc:
        raise SchoolConfigurationError("Unknown timezone") from exc


def _audit(
    db: Session,
    *,
    actor: SchoolUser,
    tenant_id: UUID,
    action: str,
    target_type: str,
    target_id: UUID,
    metadata: dict | None = None,
) -> None:
    record_audit_event(
        db,
        actor_id=actor.id,
        actor_type="school_user",
        tenant_id=tenant_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        metadata=metadata,
    )


def get_school_profile(db: Session, *, tenant_id: UUID) -> SchoolProfile:
    profile = db.scalar(
        select(SchoolProfile).where(SchoolProfile.tenant_id == tenant_id)
    )
    if profile is None:
        raise SchoolConfigurationNotFoundError("School profile not found")
    return profile


def upsert_school_profile(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    name: str,
    official_identifier: str | None,
    logo_url: str | None,
    contact_email: str | None,
    phone: str | None,
    address: str | None,
    timezone: str,
    currency: str,
) -> SchoolProfile:
    _validate_timezone(timezone)
    if logo_url:
        logo_url = logo_url.strip()
        if not logo_url.lower().startswith(("http://", "https://")):
            raise SchoolConfigurationError("logo_url must use HTTP or HTTPS")
    profile = db.scalar(
        select(SchoolProfile).where(SchoolProfile.tenant_id == tenant_id)
    )
    if profile is None:
        profile = SchoolProfile(tenant_id=tenant_id)
        db.add(profile)

    profile.name = name
    profile.official_identifier = official_identifier
    profile.logo_url = logo_url
    profile.contact_email = contact_email
    profile.phone = phone
    profile.address = address
    profile.timezone = timezone
    profile.currency = currency.upper()
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="school_profile.updated",
        target_type="school_profile",
        target_id=profile.id,
    )
    db.commit()
    db.refresh(profile)
    return profile


def list_school_settings(db: Session, *, tenant_id: UUID) -> list[SchoolSetting]:
    return db.scalars(
        select(SchoolSetting)
        .where(SchoolSetting.tenant_id == tenant_id)
        .order_by(SchoolSetting.key)
    ).all()


def upsert_school_setting(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    key: str,
    value,
) -> SchoolSetting:
    if len(key) > 100 or not SETTING_KEY_PATTERN.fullmatch(key):
        raise SchoolConfigurationError("Invalid school setting key")
    setting = db.scalar(
        select(SchoolSetting).where(
            SchoolSetting.tenant_id == tenant_id,
            SchoolSetting.key == key,
        )
    )
    if setting is None:
        setting = SchoolSetting(tenant_id=tenant_id, key=key)
        db.add(setting)
    setting.value = value
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="school_setting.updated",
        target_type="school_setting",
        target_id=setting.id,
        metadata={"key": key},
    )
    db.commit()
    db.refresh(setting)
    return setting


def list_academic_years(db: Session, *, tenant_id: UUID) -> list[AcademicYear]:
    return db.scalars(
        select(AcademicYear)
        .where(AcademicYear.tenant_id == tenant_id)
        .order_by(AcademicYear.start_date.desc())
    ).all()


def create_academic_year(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    code: str,
    name: str,
    start_date: date,
    end_date: date,
    status: AcademicYearStatus,
) -> AcademicYear:
    _validate_dates(start_date, end_date)
    existing = db.scalar(
        select(AcademicYear).where(
            AcademicYear.tenant_id == tenant_id,
            AcademicYear.code == code,
        )
    )
    if existing:
        raise SchoolConfigurationError("Academic year code already exists")

    year = AcademicYear(
        tenant_id=tenant_id,
        code=code,
        name=name,
        start_date=start_date,
        end_date=end_date,
        status=status,
    )
    if status == AcademicYearStatus.ACTIVE:
        _deactivate_active_year(db, tenant_id=tenant_id)
    db.add(year)
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="academic_year.created",
        target_type="academic_year",
        target_id=year.id,
        metadata={"code": code, "status": status.value},
    )
    db.commit()
    db.refresh(year)
    return year


def update_academic_year(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    year_id: UUID,
    changes: dict,
) -> AcademicYear:
    year = db.get(AcademicYear, year_id)
    if year is None or year.tenant_id != tenant_id:
        raise SchoolConfigurationNotFoundError("Academic year not found")
    if year.status == AcademicYearStatus.ARCHIVED:
        raise SchoolConfigurationError("Archived academic years cannot be edited")

    code = changes.get("code", year.code)
    start_date = changes.get("start_date", year.start_date)
    end_date = changes.get("end_date", year.end_date)
    status = changes.get("status", year.status)
    _validate_dates(start_date, end_date)

    if code != year.code:
        existing = db.scalar(
            select(AcademicYear).where(
                AcademicYear.tenant_id == tenant_id,
                AcademicYear.code == code,
            )
        )
        if existing:
            raise SchoolConfigurationError("Academic year code already exists")

    if status == AcademicYearStatus.ACTIVE:
        _deactivate_active_year(
            db, tenant_id=tenant_id, exclude_year_id=year.id
        )

    for key, value in changes.items():
        setattr(year, key, value)
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="academic_year.updated",
        target_type="academic_year",
        target_id=year.id,
        metadata={"changes": changes},
    )
    db.commit()
    db.refresh(year)
    return year


def _deactivate_active_year(
    db: Session,
    *,
    tenant_id: UUID,
    exclude_year_id: UUID | None = None,
) -> None:
    query = select(AcademicYear).where(
        AcademicYear.tenant_id == tenant_id,
        AcademicYear.status == AcademicYearStatus.ACTIVE,
    )
    if exclude_year_id is not None:
        query = query.where(AcademicYear.id != exclude_year_id)
    for year in db.scalars(query).all():
        year.status = AcademicYearStatus.INACTIVE


def list_academic_terms(
    db: Session, *, tenant_id: UUID, year_id: UUID
) -> list[AcademicTerm]:
    year = db.get(AcademicYear, year_id)
    if year is None or year.tenant_id != tenant_id:
        raise SchoolConfigurationNotFoundError("Academic year not found")
    return db.scalars(
        select(AcademicTerm)
        .where(
            AcademicTerm.tenant_id == tenant_id,
            AcademicTerm.academic_year_id == year_id,
        )
        .order_by(AcademicTerm.start_date)
    ).all()


def create_academic_term(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    year_id: UUID,
    code: str,
    name: str,
    start_date: date,
    end_date: date,
    status: AcademicTermStatus,
) -> AcademicTerm:
    year = db.get(AcademicYear, year_id)
    if year is None or year.tenant_id != tenant_id:
        raise SchoolConfigurationNotFoundError("Academic year not found")
    if year.status == AcademicYearStatus.ARCHIVED:
        raise SchoolConfigurationError("Archived academic years cannot be edited")
    _validate_dates(start_date, end_date)
    _validate_term_bounds(year, start_date, end_date)

    existing = db.scalar(
        select(AcademicTerm).where(
            AcademicTerm.tenant_id == tenant_id,
            AcademicTerm.academic_year_id == year_id,
            AcademicTerm.code == code,
        )
    )
    if existing:
        raise SchoolConfigurationError("Academic term code already exists")

    term = AcademicTerm(
        tenant_id=tenant_id,
        academic_year_id=year_id,
        code=code,
        name=name,
        start_date=start_date,
        end_date=end_date,
        status=status,
    )
    if status == AcademicTermStatus.ACTIVE:
        _deactivate_active_term(db, tenant_id=tenant_id, year_id=year_id)
    db.add(term)
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="academic_term.created",
        target_type="academic_term",
        target_id=term.id,
        metadata={"academic_year_id": str(year_id), "code": code},
    )
    db.commit()
    db.refresh(term)
    return term


def update_academic_term(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    year_id: UUID,
    term_id: UUID,
    changes: dict,
) -> AcademicTerm:
    term = db.get(AcademicTerm, term_id)
    if (
        term is None
        or term.tenant_id != tenant_id
        or term.academic_year_id != year_id
    ):
        raise SchoolConfigurationNotFoundError("Academic term not found")
    if term.status == AcademicTermStatus.ARCHIVED:
        raise SchoolConfigurationError("Archived academic terms cannot be edited")

    year = db.get(AcademicYear, year_id)
    if year is None or year.tenant_id != tenant_id:
        raise SchoolConfigurationNotFoundError("Academic year not found")
    if year.status == AcademicYearStatus.ARCHIVED:
        raise SchoolConfigurationError("Archived academic years cannot be edited")

    code = changes.get("code", term.code)
    start_date = changes.get("start_date", term.start_date)
    end_date = changes.get("end_date", term.end_date)
    status = changes.get("status", term.status)
    _validate_dates(start_date, end_date)
    _validate_term_bounds(year, start_date, end_date)

    if code != term.code:
        existing = db.scalar(
            select(AcademicTerm).where(
                AcademicTerm.tenant_id == tenant_id,
                AcademicTerm.academic_year_id == year_id,
                AcademicTerm.code == code,
            )
        )
        if existing:
            raise SchoolConfigurationError("Academic term code already exists")

    if status == AcademicTermStatus.ACTIVE:
        _deactivate_active_term(
            db,
            tenant_id=tenant_id,
            year_id=year_id,
            exclude_term_id=term.id,
        )

    for key, value in changes.items():
        setattr(term, key, value)
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="academic_term.updated",
        target_type="academic_term",
        target_id=term.id,
        metadata={"changes": changes},
    )
    db.commit()
    db.refresh(term)
    return term


def _validate_term_bounds(
    year: AcademicYear, start_date: date, end_date: date
) -> None:
    if start_date < year.start_date or end_date > year.end_date:
        raise SchoolConfigurationError(
            "Academic term dates must fall within the academic year"
        )


def _deactivate_active_term(
    db: Session,
    *,
    tenant_id: UUID,
    year_id: UUID,
    exclude_term_id: UUID | None = None,
) -> None:
    query = select(AcademicTerm).where(
        AcademicTerm.tenant_id == tenant_id,
        AcademicTerm.academic_year_id == year_id,
        AcademicTerm.status == AcademicTermStatus.ACTIVE,
    )
    if exclude_term_id is not None:
        query = query.where(AcademicTerm.id != exclude_term_id)
    for term in db.scalars(query).all():
        term.status = AcademicTermStatus.INACTIVE
