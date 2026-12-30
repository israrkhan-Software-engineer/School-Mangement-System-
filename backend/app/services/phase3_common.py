from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.school_academic import (
    Guardian,
    SchoolClass,
    SchoolSection,
    SchoolSubject,
    Staff,
    Student,
    StudentEnrollment,
    TeacherAssignment,
)
from app.models.school_configuration import (
    AcademicTerm,
    AcademicTermStatus,
    AcademicYear,
    AcademicYearStatus,
)
from app.models.school_academic import RecordStatus
from app.services.audit import record_audit_event


class Phase3Error(Exception):
    pass


def normalize_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def resolve_staff(db: Session, *, tenant_id: UUID, school_user_id: UUID) -> Staff:
    staff = db.scalar(
        select(Staff).where(
            Staff.tenant_id == tenant_id,
            Staff.school_user_id == school_user_id,
        )
    )
    if staff is None:
        raise Phase3Error("Teacher account is not linked to a staff record")
    return staff


def resolve_student(db: Session, *, tenant_id: UUID, school_user_id: UUID) -> Student:
    student = db.scalar(
        select(Student).where(
            Student.tenant_id == tenant_id,
            Student.school_user_id == school_user_id,
        )
    )
    if student is None:
        raise Phase3Error("Student account is not linked to a student record")
    return student


def resolve_guardian(db: Session, *, tenant_id: UUID, school_user_id: UUID) -> Guardian:
    guardian = db.scalar(
        select(Guardian).where(
            Guardian.tenant_id == tenant_id,
            Guardian.school_user_id == school_user_id,
        )
    )
    if guardian is None:
        raise Phase3Error("Parent account is not linked to a guardian record")
    return guardian


def active_year(db: Session, *, tenant_id: UUID) -> AcademicYear:
    year = db.scalar(
        select(AcademicYear).where(
            AcademicYear.tenant_id == tenant_id,
            AcademicYear.status == AcademicYearStatus.ACTIVE,
        )
    )
    if year is None:
        raise Phase3Error("No active academic year")
    return year


def active_term(db: Session, *, tenant_id: UUID, year_id: UUID) -> AcademicTerm:
    term = db.scalar(
        select(AcademicTerm).where(
            AcademicTerm.tenant_id == tenant_id,
            AcademicTerm.academic_year_id == year_id,
            AcademicTerm.status == AcademicTermStatus.ACTIVE,
        )
    )
    if term is None:
        raise Phase3Error("No active academic term")
    return term


def active_enrollment(
    db: Session, *, tenant_id: UUID, student_id: UUID, year_id: UUID
) -> StudentEnrollment:
    enrollment = db.scalar(
        select(StudentEnrollment).where(
            StudentEnrollment.tenant_id == tenant_id,
            StudentEnrollment.student_id == student_id,
            StudentEnrollment.academic_year_id == year_id,
            StudentEnrollment.status == RecordStatus.ACTIVE,
        )
    )
    if enrollment is None:
        raise Phase3Error("No active enrollment")
    return enrollment


def ensure_teacher_assignment(
    db: Session,
    *,
    tenant_id: UUID,
    staff_id: UUID,
    year_id: UUID,
    class_id: UUID,
    section_id: UUID,
    subject_id: UUID | None = None,
) -> TeacherAssignment:
    query = select(TeacherAssignment).where(
        TeacherAssignment.tenant_id == tenant_id,
        TeacherAssignment.academic_year_id == year_id,
        TeacherAssignment.class_id == class_id,
        TeacherAssignment.section_id == section_id,
        TeacherAssignment.staff_id == staff_id,
    )
    if subject_id is not None:
        query = query.where(TeacherAssignment.subject_id == subject_id)
    assignment = db.scalar(query)
    if assignment is None:
        raise Phase3Error("Teacher is not assigned to this class/section/subject")
    return assignment


def ensure_academic_target(
    db: Session,
    *,
    tenant_id: UUID,
    year_id: UUID,
    class_id: UUID,
    section_id: UUID,
    subject_id: UUID | None = None,
) -> None:
    school_class = db.get(SchoolClass, class_id)
    section = db.get(SchoolSection, section_id)
    if (
        school_class is None
        or section is None
        or school_class.tenant_id != tenant_id
        or section.tenant_id != tenant_id
        or school_class.academic_year_id != year_id
        or section.class_id != class_id
    ):
        raise Phase3Error("Invalid class or section")
    if subject_id is not None:
        subject = db.get(SchoolSubject, subject_id)
        if (
            subject is None
            or subject.tenant_id != tenant_id
            or subject.academic_year_id != year_id
        ):
            raise Phase3Error("Invalid subject")


def audit(
    db: Session,
    *,
    actor_id: UUID,
    tenant_id: UUID,
    action: str,
    target_type: str,
    target_id: UUID,
    metadata: dict | None = None,
) -> None:
    record_audit_event(
        db,
        actor_id=actor_id,
        actor_type="school_user",
        tenant_id=tenant_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        metadata=metadata,
    )
