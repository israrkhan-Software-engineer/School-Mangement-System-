from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.school_academic import (
    CalendarEvent,
    Classroom,
    Guardian,
    GuardianStudentLink,
    Notice,
    SchoolClass,
    SchoolSection,
    SchoolSubject,
    Staff,
    Student,
    StudentEnrollment,
    TeacherAssignment,
    TimetableEntry,
)
from app.models.school_identity import SchoolUser
from app.services.audit import record_audit_event


class SchoolAcademicError(Exception):
    pass


def _create(db: Session, *, model, tenant_id: UUID, actor: SchoolUser, action: str, data: dict):
    item = model(tenant_id=tenant_id, **data)
    db.add(item)
    db.flush()
    record_audit_event(
        db,
        actor_id=actor.id,
        actor_type="school_user",
        tenant_id=tenant_id,
        action=action,
        target_type=model.__tablename__,
        target_id=item.id,
    )
    db.commit()
    db.refresh(item)
    return item


def _list(db: Session, *, model, tenant_id: UUID):
    return db.scalars(
        select(model)
        .where(model.tenant_id == tenant_id)
        .order_by(model.created_at.desc())
    ).all()


def create_class(db, *, tenant_id, actor, data):
    return _create(db, model=SchoolClass, tenant_id=tenant_id, actor=actor,
                   action="school_class.created", data=data)


def list_classes(db, *, tenant_id):
    return _list(db, model=SchoolClass, tenant_id=tenant_id)


def create_section(db, *, tenant_id, actor, data):
    return _create(db, model=SchoolSection, tenant_id=tenant_id, actor=actor,
                   action="school_section.created", data=data)


def list_sections(db, *, tenant_id):
    return _list(db, model=SchoolSection, tenant_id=tenant_id)


def create_subject(db, *, tenant_id, actor, data):
    return _create(db, model=SchoolSubject, tenant_id=tenant_id, actor=actor,
                   action="school_subject.created", data=data)


def list_subjects(db, *, tenant_id):
    return _list(db, model=SchoolSubject, tenant_id=tenant_id)


def create_classroom(db, *, tenant_id, actor, data):
    return _create(db, model=Classroom, tenant_id=tenant_id, actor=actor,
                   action="classroom.created", data=data)


def list_classrooms(db, *, tenant_id):
    return _list(db, model=Classroom, tenant_id=tenant_id)


def create_student(db, *, tenant_id, actor, data):
    return _create(db, model=Student, tenant_id=tenant_id, actor=actor,
                   action="student.created", data=data)


def list_students(db, *, tenant_id):
    return _list(db, model=Student, tenant_id=tenant_id)


def create_guardian(db, *, tenant_id, actor, data):
    return _create(db, model=Guardian, tenant_id=tenant_id, actor=actor,
                   action="guardian.created", data=data)


def list_guardians(db, *, tenant_id):
    return _list(db, model=Guardian, tenant_id=tenant_id)


def create_guardian_link(db, *, tenant_id, actor, data):
    return _create(db, model=GuardianStudentLink, tenant_id=tenant_id, actor=actor,
                   action="guardian_student_link.created", data=data)


def create_enrollment(db, *, tenant_id, actor, data):
    existing = db.scalar(
        select(StudentEnrollment).where(
            StudentEnrollment.tenant_id == tenant_id,
            StudentEnrollment.student_id == data["student_id"],
            StudentEnrollment.academic_year_id == data["academic_year_id"],
            StudentEnrollment.status == "active",
        )
    )
    if existing:
        raise SchoolAcademicError("Student already has an active enrollment for this year")
    return _create(db, model=StudentEnrollment, tenant_id=tenant_id, actor=actor,
                   action="student_enrollment.created", data=data)


def create_staff(db, *, tenant_id, actor, data):
    return _create(db, model=Staff, tenant_id=tenant_id, actor=actor,
                   action="staff.created", data=data)


def list_staff(db, *, tenant_id):
    return _list(db, model=Staff, tenant_id=tenant_id)


def create_notice(db, *, tenant_id, actor, data):
    if data["expires_at"] and data["expires_at"] <= data["publish_at"]:
        raise SchoolAcademicError("Notice expiry must be after publish time")
    return _create(db, model=Notice, tenant_id=tenant_id, actor=actor,
                   action="notice.created", data=data)


def list_notices(db, *, tenant_id):
    return _list(db, model=Notice, tenant_id=tenant_id)


def create_calendar_event(db, *, tenant_id, actor, data):
    if data["end_date"] < data["start_date"]:
        raise SchoolAcademicError("Calendar end date cannot precede start date")
    return _create(db, model=CalendarEvent, tenant_id=tenant_id, actor=actor,
                   action="calendar_event.created", data=data)


def list_calendar_events(db, *, tenant_id):
    return _list(db, model=CalendarEvent, tenant_id=tenant_id)


def create_teacher_assignment(db, *, tenant_id, actor, data):
    return _create(db, model=TeacherAssignment, tenant_id=tenant_id, actor=actor,
                   action="teacher_assignment.created", data=data)


def create_timetable_entry(db, *, tenant_id, actor, data):
    if data["end_time"] <= data["start_time"]:
        raise SchoolAcademicError("Timetable end time must be after start time")
    return _create(db, model=TimetableEntry, tenant_id=tenant_id, actor=actor,
                   action="timetable_entry.created", data=data)


def list_timetable(db, *, tenant_id):
    return _list(db, model=TimetableEntry, tenant_id=tenant_id)
