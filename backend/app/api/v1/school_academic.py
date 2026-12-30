from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_permission
from app.schemas.school_academic import (
    CalendarEventCreate,
    ClassroomCreate,
    EnrollmentCreate,
    GuardianCreate,
    GuardianLinkCreate,
    NoticeCreate,
    SchoolClassCreate,
    SchoolSectionCreate,
    SchoolSubjectCreate,
    StaffCreate,
    StudentCreate,
    TeacherAssignmentCreate,
    TimetableEntryCreate,
)
from app.services.school_academic import (
    SchoolAcademicError,
    create_calendar_event,
    create_class,
    create_classroom,
    create_enrollment,
    create_guardian,
    create_guardian_link,
    create_notice,
    create_section,
    create_staff,
    create_student,
    create_subject,
    create_teacher_assignment,
    create_timetable_entry,
    list_calendar_events,
    list_classes,
    list_classrooms,
    list_guardians,
    list_notices,
    list_sections,
    list_staff,
    list_students,
    list_subjects,
    list_timetable,
)


router = APIRouter(prefix="/school", tags=["school-academic"])


def _error(exc: SchoolAcademicError) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


def _create(payload, context, db, service, permission):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            service(db, tenant_id=tenant_id, actor=actor, data=payload.model_dump())
        )
    except SchoolAcademicError as exc:
        raise _error(exc) from exc


@router.post("/classes", status_code=status.HTTP_201_CREATED)
def add_class(payload: SchoolClassCreate, context=Depends(require_permission("school.academic.manage")), db: Session = Depends(get_db)):
    return _create(payload, context, db, create_class, "school.academic.manage")


@router.get("/classes")
def get_classes(context=Depends(require_permission("school.academic.manage")), db: Session = Depends(get_db)):
    _, tenant_id, _ = context
    return jsonable_encoder(list_classes(db, tenant_id=tenant_id))


@router.post("/sections", status_code=status.HTTP_201_CREATED)
def add_section(payload: SchoolSectionCreate, context=Depends(require_permission("school.academic.manage")), db: Session = Depends(get_db)):
    return _create(payload, context, db, create_section, "school.academic.manage")


@router.get("/sections")
def get_sections(context=Depends(require_permission("school.academic.manage")), db: Session = Depends(get_db)):
    _, tenant_id, _ = context
    return jsonable_encoder(list_sections(db, tenant_id=tenant_id))


@router.post("/subjects", status_code=status.HTTP_201_CREATED)
def add_subject(payload: SchoolSubjectCreate, context=Depends(require_permission("school.academic.manage")), db: Session = Depends(get_db)):
    return _create(payload, context, db, create_subject, "school.academic.manage")


@router.get("/subjects")
def get_subjects(context=Depends(require_permission("school.academic.manage")), db: Session = Depends(get_db)):
    _, tenant_id, _ = context
    return jsonable_encoder(list_subjects(db, tenant_id=tenant_id))


@router.post("/classrooms", status_code=status.HTTP_201_CREATED)
def add_classroom(payload: ClassroomCreate, context=Depends(require_permission("school.academic.manage")), db: Session = Depends(get_db)):
    return _create(payload, context, db, create_classroom, "school.academic.manage")


@router.get("/classrooms")
def get_classrooms(context=Depends(require_permission("school.academic.manage")), db: Session = Depends(get_db)):
    _, tenant_id, _ = context
    return jsonable_encoder(list_classrooms(db, tenant_id=tenant_id))


@router.post("/students", status_code=status.HTTP_201_CREATED)
def add_student(payload: StudentCreate, context=Depends(require_permission("school.students.manage")), db: Session = Depends(get_db)):
    return _create(payload, context, db, create_student, "school.students.manage")


@router.get("/students")
def get_students(context=Depends(require_permission("school.students.manage")), db: Session = Depends(get_db)):
    _, tenant_id, _ = context
    return jsonable_encoder(list_students(db, tenant_id=tenant_id))


@router.post("/guardians", status_code=status.HTTP_201_CREATED)
def add_guardian(payload: GuardianCreate, context=Depends(require_permission("school.students.manage")), db: Session = Depends(get_db)):
    return _create(payload, context, db, create_guardian, "school.students.manage")


@router.get("/guardians")
def get_guardians(context=Depends(require_permission("school.students.manage")), db: Session = Depends(get_db)):
    _, tenant_id, _ = context
    return jsonable_encoder(list_guardians(db, tenant_id=tenant_id))


@router.post("/guardian-links", status_code=status.HTTP_201_CREATED)
def add_guardian_link(payload: GuardianLinkCreate, context=Depends(require_permission("school.students.manage")), db: Session = Depends(get_db)):
    return _create(payload, context, db, create_guardian_link, "school.students.manage")


@router.post("/enrollments", status_code=status.HTTP_201_CREATED)
def add_enrollment(payload: EnrollmentCreate, context=Depends(require_permission("school.students.manage")), db: Session = Depends(get_db)):
    return _create(payload, context, db, create_enrollment, "school.students.manage")


@router.post("/staff", status_code=status.HTTP_201_CREATED)
def add_staff(payload: StaffCreate, context=Depends(require_permission("school.staff.manage")), db: Session = Depends(get_db)):
    return _create(payload, context, db, create_staff, "school.staff.manage")


@router.get("/staff")
def get_staff(context=Depends(require_permission("school.staff.manage")), db: Session = Depends(get_db)):
    _, tenant_id, _ = context
    return jsonable_encoder(list_staff(db, tenant_id=tenant_id))


@router.post("/notices", status_code=status.HTTP_201_CREATED)
def add_notice(payload: NoticeCreate, context=Depends(require_permission("school.notices.manage")), db: Session = Depends(get_db)):
    return _create(payload, context, db, create_notice, "school.notices.manage")


@router.get("/notices")
def get_notices(context=Depends(require_permission("school.notices.manage")), db: Session = Depends(get_db)):
    _, tenant_id, _ = context
    return jsonable_encoder(list_notices(db, tenant_id=tenant_id))


@router.post("/calendar-events", status_code=status.HTTP_201_CREATED)
def add_calendar_event(payload: CalendarEventCreate, context=Depends(require_permission("school.notices.manage")), db: Session = Depends(get_db)):
    return _create(payload, context, db, create_calendar_event, "school.notices.manage")


@router.get("/calendar-events")
def get_calendar_events(context=Depends(require_permission("school.notices.manage")), db: Session = Depends(get_db)):
    _, tenant_id, _ = context
    return jsonable_encoder(list_calendar_events(db, tenant_id=tenant_id))


@router.post("/teacher-assignments", status_code=status.HTTP_201_CREATED)
def add_teacher_assignment(payload: TeacherAssignmentCreate, context=Depends(require_permission("school.academic.manage")), db: Session = Depends(get_db)):
    return _create(payload, context, db, create_teacher_assignment, "school.academic.manage")


@router.post("/timetable", status_code=status.HTTP_201_CREATED)
def add_timetable_entry(payload: TimetableEntryCreate, context=Depends(require_permission("school.academic.manage")), db: Session = Depends(get_db)):
    return _create(payload, context, db, create_timetable_entry, "school.academic.manage")


@router.get("/timetable")
def get_timetable(context=Depends(require_permission("school.academic.manage")), db: Session = Depends(get_db)):
    _, tenant_id, _ = context
    return jsonable_encoder(list_timetable(db, tenant_id=tenant_id))
