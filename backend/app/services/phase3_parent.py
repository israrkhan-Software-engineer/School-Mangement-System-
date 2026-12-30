from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.school_academic import (
    GuardianStudentLink,
    Notice,
    RecordStatus,
    Student,
)
from app.models.phase3_portals import Assignment, AttendanceRecord
from app.services.phase3_common import (
    Phase3Error,
    active_enrollment,
    active_year,
    resolve_guardian,
)
from app.services.phase3_student import (
    get_student_assignments,
    get_student_attendance,
    get_student_dashboard,
    get_student_fee_status,
    get_student_library,
    get_student_results,
    get_student_timetable,
    get_student_transport,
)


def resolve_parent_student(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    student_id: UUID,
) -> Student:
    guardian = resolve_guardian(
        db, tenant_id=tenant_id, school_user_id=school_user_id
    )
    if guardian.verified_at is None:
        raise Phase3Error("Guardian account is not verified")
    link = db.scalar(
        select(GuardianStudentLink).where(
            GuardianStudentLink.tenant_id == tenant_id,
            GuardianStudentLink.guardian_id == guardian.id,
            GuardianStudentLink.student_id == student_id,
            GuardianStudentLink.verified_at.is_not(None),
        )
    )
    if link is None:
        raise Phase3Error("Student is not linked to this guardian")
    student = db.get(Student, student_id)
    if student is None or student.tenant_id != tenant_id:
        raise Phase3Error("Student not found")
    return student


def get_parent_children(
    db: Session, *, tenant_id: UUID, school_user_id: UUID
) -> list[Student]:
    guardian = resolve_guardian(
        db, tenant_id=tenant_id, school_user_id=school_user_id
    )
    if guardian.verified_at is None:
        raise Phase3Error("Guardian account is not verified")
    return db.scalars(
        select(Student)
        .join(
            GuardianStudentLink,
            GuardianStudentLink.student_id == Student.id,
        )
        .where(
            Student.tenant_id == tenant_id,
            GuardianStudentLink.tenant_id == tenant_id,
            GuardianStudentLink.guardian_id == guardian.id,
            GuardianStudentLink.verified_at.is_not(None),
        )
        .order_by(Student.last_name, Student.first_name)
    ).all()


def get_parent_child_dashboard(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    student_id: UUID,
) -> dict:
    resolve_parent_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    return get_student_dashboard(
        db,
        tenant_id=tenant_id,
        student_id=student_id,
    )


def get_parent_child_attendance(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    student_id: UUID,
) -> list[AttendanceRecord]:
    resolve_parent_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    return get_student_attendance(
        db,
        tenant_id=tenant_id,
        student_id=student_id,
    )


def get_parent_child_results(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    student_id: UUID,
) -> list:
    resolve_parent_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    return get_student_results(
        db,
        tenant_id=tenant_id,
        student_id=student_id,
    )


def get_parent_child_assignments(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    student_id: UUID,
) -> list[Assignment]:
    resolve_parent_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    return get_student_assignments(
        db,
        tenant_id=tenant_id,
        student_id=student_id,
    )


def get_parent_child_timetable(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    student_id: UUID,
) -> list:
    resolve_parent_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    return get_student_timetable(
        db,
        tenant_id=tenant_id,
        student_id=student_id,
    )


def get_parent_child_fee_status(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    student_id: UUID,
) -> list:
    resolve_parent_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    return get_student_fee_status(
        db,
        tenant_id=tenant_id,
        student_id=student_id,
    )


def get_parent_child_transport(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    student_id: UUID,
) -> list:
    resolve_parent_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    return get_student_transport(
        db,
        tenant_id=tenant_id,
        student_id=student_id,
    )


def get_parent_child_library(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    student_id: UUID,
) -> list:
    resolve_parent_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    return get_student_library(
        db,
        tenant_id=tenant_id,
        student_id=student_id,
    )


def get_parent_child_notices(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    student_id: UUID,
) -> list[Notice]:
    resolve_parent_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    year = active_year(db, tenant_id=tenant_id)
    enrollment = active_enrollment(
        db,
        tenant_id=tenant_id,
        student_id=student_id,
        year_id=year.id,
    )
    return db.scalars(
        select(Notice)
        .where(
            Notice.tenant_id == tenant_id,
            Notice.status == RecordStatus.ACTIVE,
            Notice.audience.in_(
                [
                    "all",
                    "parents",
                    f"class:{enrollment.class_id}",
                    f"section:{enrollment.section_id}",
                ]
            ),
        )
        .order_by(Notice.publish_at.desc())
    ).all()
