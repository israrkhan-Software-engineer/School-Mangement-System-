from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.school_academic import (
    Guardian,
    GuardianStudentLink,
    Staff,
    Student,
)
from app.models.school_identity import SchoolUser
from app.services.phase3_common import Phase3Error, audit


def _school_user(db: Session, *, tenant_id: UUID, school_user_id: UUID) -> SchoolUser:
    user = db.get(SchoolUser, school_user_id)
    if user is None or user.tenant_id != tenant_id:
        raise Phase3Error("School user not found")
    return user


def link_staff_user(
    db: Session,
    *,
    tenant_id: UUID,
    actor_id: UUID,
    staff_id: UUID,
    school_user_id: UUID,
) -> Staff:
    staff = db.get(Staff, staff_id)
    _school_user(db, tenant_id=tenant_id, school_user_id=school_user_id)
    if staff is None or staff.tenant_id != tenant_id:
        raise Phase3Error("Staff record not found")
    existing = db.scalar(
        select(Staff).where(
            Staff.tenant_id == tenant_id,
            Staff.school_user_id == school_user_id,
        )
    )
    if existing and existing.id != staff.id:
        raise Phase3Error("School user is already linked")
    staff.school_user_id = school_user_id
    audit(
        db,
        actor_id=actor_id,
        tenant_id=tenant_id,
        action="staff_account_linked",
        target_type="staff",
        target_id=staff.id,
    )
    db.commit()
    db.refresh(staff)
    return staff


def link_student_user(
    db: Session,
    *,
    tenant_id: UUID,
    actor_id: UUID,
    student_id: UUID,
    school_user_id: UUID,
) -> Student:
    student = db.get(Student, student_id)
    _school_user(db, tenant_id=tenant_id, school_user_id=school_user_id)
    if student is None or student.tenant_id != tenant_id:
        raise Phase3Error("Student record not found")
    existing = db.scalar(
        select(Student).where(
            Student.tenant_id == tenant_id,
            Student.school_user_id == school_user_id,
        )
    )
    if existing and existing.id != student.id:
        raise Phase3Error("School user is already linked")
    student.school_user_id = school_user_id
    audit(
        db,
        actor_id=actor_id,
        tenant_id=tenant_id,
        action="student_account_linked",
        target_type="student",
        target_id=student.id,
    )
    db.commit()
    db.refresh(student)
    return student


def link_guardian_user(
    db: Session,
    *,
    tenant_id: UUID,
    actor_id: UUID,
    guardian_id: UUID,
    school_user_id: UUID,
) -> Guardian:
    guardian = db.get(Guardian, guardian_id)
    _school_user(db, tenant_id=tenant_id, school_user_id=school_user_id)
    if guardian is None or guardian.tenant_id != tenant_id:
        raise Phase3Error("Guardian record not found")
    existing = db.scalar(
        select(Guardian).where(
            Guardian.tenant_id == tenant_id,
            Guardian.school_user_id == school_user_id,
        )
    )
    if existing and existing.id != guardian.id:
        raise Phase3Error("School user is already linked")
    guardian.school_user_id = school_user_id
    audit(
        db,
        actor_id=actor_id,
        tenant_id=tenant_id,
        action="guardian_account_linked",
        target_type="guardian",
        target_id=guardian.id,
    )
    db.commit()
    db.refresh(guardian)
    return guardian


def verify_guardian(
    db: Session,
    *,
    tenant_id: UUID,
    actor_id: UUID,
    guardian_id: UUID,
) -> Guardian:
    guardian = db.get(Guardian, guardian_id)
    if guardian is None or guardian.tenant_id != tenant_id:
        raise Phase3Error("Guardian record not found")
    guardian.verified_at = datetime.now(timezone.utc)
    audit(
        db,
        actor_id=actor_id,
        tenant_id=tenant_id,
        action="guardian_verified",
        target_type="guardian",
        target_id=guardian.id,
    )
    db.commit()
    db.refresh(guardian)
    return guardian


def verify_guardian_link(
    db: Session,
    *,
    tenant_id: UUID,
    actor_id: UUID,
    link_id: UUID,
) -> GuardianStudentLink:
    link = db.get(GuardianStudentLink, link_id)
    if link is None or link.tenant_id != tenant_id:
        raise Phase3Error("Guardian-student link not found")
    link.verified_at = datetime.now(timezone.utc)
    audit(
        db,
        actor_id=actor_id,
        tenant_id=tenant_id,
        action="guardian_student_link_verified",
        target_type="guardian_student_link",
        target_id=link.id,
    )
    db.commit()
    db.refresh(link)
    return link
