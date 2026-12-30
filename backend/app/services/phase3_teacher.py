from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.phase3_portals import (
    Assignment,
    AssignmentStatus,
    AssignmentSubmission,
    AttendanceCorrection,
    AttendanceCorrectionStatus,
    AttendanceRecord,
    AttendanceSession,
    LearningResource,
    MarksEntry,
    MarksStatus,
    SubmissionStatus,
)
from app.models.school_academic import (
    Notice,
    RecordStatus,
    Student,
    StudentEnrollment,
    TeacherAssignment,
    TimetableEntry,
)
from app.services.phase3_common import (
    Phase3Error,
    active_year,
    audit,
    ensure_academic_target,
    ensure_teacher_assignment,
    normalize_datetime,
    resolve_staff,
)


def get_teacher_dashboard(
    db: Session, *, tenant_id: UUID, school_user_id: UUID
) -> dict:
    staff = resolve_staff(db, tenant_id=tenant_id, school_user_id=school_user_id)
    year = active_year(db, tenant_id=tenant_id)
    assignments = db.scalars(
        select(TeacherAssignment).where(
            TeacherAssignment.tenant_id == tenant_id,
            TeacherAssignment.academic_year_id == year.id,
            TeacherAssignment.staff_id == staff.id,
        )
    ).all()
    timetable = db.scalars(
        select(TimetableEntry).where(
            TimetableEntry.tenant_id == tenant_id,
            TimetableEntry.academic_year_id == year.id,
            TimetableEntry.staff_id == staff.id,
        )
    ).all()
    pending = db.scalars(
        select(Assignment).where(
            Assignment.tenant_id == tenant_id,
            Assignment.academic_year_id == year.id,
            Assignment.staff_id == staff.id,
            Assignment.status != AssignmentStatus.CLOSED,
        )
    ).all()
    notices = db.scalars(
        select(Notice).where(
            Notice.tenant_id == tenant_id,
            Notice.status == RecordStatus.ACTIVE,
            Notice.audience.in_(["all", "staff", "teachers"]),
        )
    ).all()
    return {
        "staff": staff,
        "assignments": assignments,
        "timetable": timetable,
        "pending_work": pending,
        "notices": notices,
    }


def get_teacher_roster(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    academic_year_id: UUID,
    class_id: UUID,
    section_id: UUID,
    subject_id: UUID,
) -> list[Student]:
    staff = resolve_staff(db, tenant_id=tenant_id, school_user_id=school_user_id)
    ensure_teacher_assignment(
        db,
        tenant_id=tenant_id,
        staff_id=staff.id,
        year_id=academic_year_id,
        class_id=class_id,
        section_id=section_id,
        subject_id=subject_id,
    )
    return db.scalars(
        select(Student)
        .join(StudentEnrollment, StudentEnrollment.student_id == Student.id)
        .where(
            Student.tenant_id == tenant_id,
            StudentEnrollment.tenant_id == tenant_id,
            StudentEnrollment.academic_year_id == academic_year_id,
            StudentEnrollment.class_id == class_id,
            StudentEnrollment.section_id == section_id,
            StudentEnrollment.status == RecordStatus.ACTIVE,
        )
        .order_by(Student.last_name, Student.first_name)
    ).all()


def get_teacher_timetable(
    db: Session, *, tenant_id: UUID, school_user_id: UUID
) -> list[TimetableEntry]:
    staff = resolve_staff(db, tenant_id=tenant_id, school_user_id=school_user_id)
    year = active_year(db, tenant_id=tenant_id)
    return db.scalars(
        select(TimetableEntry)
        .where(
            TimetableEntry.tenant_id == tenant_id,
            TimetableEntry.academic_year_id == year.id,
            TimetableEntry.staff_id == staff.id,
            TimetableEntry.status == RecordStatus.ACTIVE,
        )
        .order_by(TimetableEntry.weekday, TimetableEntry.start_time)
    ).all()


def create_attendance_session(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    data: dict,
) -> AttendanceSession:
    staff = resolve_staff(db, tenant_id=tenant_id, school_user_id=school_user_id)
    ensure_academic_target(
        db,
        tenant_id=tenant_id,
        year_id=data["academic_year_id"],
        class_id=data["class_id"],
        section_id=data["section_id"],
        subject_id=data["subject_id"],
    )
    ensure_teacher_assignment(
        db,
        tenant_id=tenant_id,
        staff_id=staff.id,
        year_id=data["academic_year_id"],
        class_id=data["class_id"],
        section_id=data["section_id"],
        subject_id=data["subject_id"],
    )
    existing = db.scalar(
        select(AttendanceSession).where(
            AttendanceSession.tenant_id == tenant_id,
            AttendanceSession.academic_year_id == data["academic_year_id"],
            AttendanceSession.class_id == data["class_id"],
            AttendanceSession.section_id == data["section_id"],
            AttendanceSession.subject_id == data["subject_id"],
            AttendanceSession.staff_id == staff.id,
            AttendanceSession.session_date == data["session_date"],
        )
    )
    if existing:
        raise Phase3Error("Attendance session already exists")
    session = AttendanceSession(
        tenant_id=tenant_id,
        staff_id=staff.id,
        **data,
    )
    db.add(session)
    db.flush()
    audit(
        db,
        actor_id=school_user_id,
        tenant_id=tenant_id,
        action="attendance_session.created",
        target_type="attendance_session",
        target_id=session.id,
    )
    db.commit()
    db.refresh(session)
    return session


def create_attendance_records(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    session_id: UUID,
    records: list[dict],
) -> list[AttendanceRecord]:
    staff = resolve_staff(db, tenant_id=tenant_id, school_user_id=school_user_id)
    session = db.get(AttendanceSession, session_id)
    if (
        session is None
        or session.tenant_id != tenant_id
        or session.staff_id != staff.id
    ):
        raise Phase3Error("Attendance session not found")

    created = []
    for record_data in records:
        student_id = record_data["student_id"]
        enrollment = db.scalar(
            select(StudentEnrollment).where(
                StudentEnrollment.tenant_id == tenant_id,
                StudentEnrollment.student_id == student_id,
                StudentEnrollment.academic_year_id == session.academic_year_id,
                StudentEnrollment.class_id == session.class_id,
                StudentEnrollment.section_id == session.section_id,
                StudentEnrollment.status == RecordStatus.ACTIVE,
            )
        )
        if enrollment is None:
            raise Phase3Error("Student is not enrolled in this class/section")
        existing = db.scalar(
            select(AttendanceRecord).where(
                AttendanceRecord.tenant_id == tenant_id,
                AttendanceRecord.session_id == session.id,
                AttendanceRecord.student_id == student_id,
            )
        )
        if existing:
            raise Phase3Error("Attendance record already exists")
        record = AttendanceRecord(
            tenant_id=tenant_id,
            session_id=session.id,
            student_id=student_id,
            status=record_data["status"],
            recorded_by_staff_id=staff.id,
        )
        db.add(record)
        created.append(record)
    db.flush()
    for record in created:
        audit(
            db,
            actor_id=school_user_id,
            tenant_id=tenant_id,
            action="attendance_record.created",
            target_type="attendance_record",
            target_id=record.id,
        )
    db.commit()
    for record in created:
        db.refresh(record)
    return created


def create_attendance_correction(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    attendance_record_id: UUID,
    corrected_status,
    reason: str,
) -> AttendanceCorrection:
    staff = resolve_staff(db, tenant_id=tenant_id, school_user_id=school_user_id)
    record = db.get(AttendanceRecord, attendance_record_id)
    if record is None or record.tenant_id != tenant_id:
        raise Phase3Error("Attendance record not found")
    session = db.get(AttendanceSession, record.session_id)
    if (
        session is None
        or session.tenant_id != tenant_id
        or session.staff_id != staff.id
    ):
        raise Phase3Error("Attendance session not found")

    now = datetime.now(timezone.utc)
    cutoff = session.cutoff_at
    if cutoff is not None and cutoff.tzinfo is None:
        cutoff = cutoff.replace(tzinfo=timezone.utc)
    if cutoff is not None and now < cutoff:
        record.status = corrected_status
        audit(
            db,
            actor_id=school_user_id,
            tenant_id=tenant_id,
            action="attendance_record.corrected",
            target_type="attendance_record",
            target_id=record.id,
            metadata={"reason": reason},
        )
        db.commit()
        db.refresh(record)
        return record

    correction = AttendanceCorrection(
        tenant_id=tenant_id,
        attendance_record_id=record.id,
        requested_by_staff_id=staff.id,
        old_status=record.status,
        corrected_status=corrected_status,
        reason=reason,
        status=AttendanceCorrectionStatus.PENDING,
    )
    db.add(correction)
    db.flush()
    audit(
        db,
        actor_id=school_user_id,
        tenant_id=tenant_id,
        action="attendance_correction.requested",
        target_type="attendance_correction",
        target_id=correction.id,
        metadata={"reason": reason},
    )
    db.commit()
    db.refresh(correction)
    return correction


def review_attendance_correction(
    db: Session,
    *,
    tenant_id: UUID,
    actor_id: UUID,
    correction_id: UUID,
    approve: bool,
    reason: str | None,
) -> AttendanceCorrection:
    correction = db.get(AttendanceCorrection, correction_id)
    if correction is None or correction.tenant_id != tenant_id:
        raise Phase3Error("Attendance correction not found")
    if correction.status != AttendanceCorrectionStatus.PENDING:
        raise Phase3Error("Attendance correction already reviewed")
    record = db.get(AttendanceRecord, correction.attendance_record_id)
    if record is None or record.tenant_id != tenant_id:
        raise Phase3Error("Attendance record not found")
    correction.reviewed_by_user_id = actor_id
    correction.reviewed_at = datetime.now(timezone.utc)
    if approve:
        correction.status = AttendanceCorrectionStatus.APPROVED
        record.status = correction.corrected_status
    else:
        correction.status = AttendanceCorrectionStatus.REJECTED
    audit(
        db,
        actor_id=actor_id,
        tenant_id=tenant_id,
        action="attendance_correction.reviewed",
        target_type="attendance_correction",
        target_id=correction.id,
        metadata={"approved": approve, "reason": reason},
    )
    db.commit()
    db.refresh(correction)
    return correction


def create_assignment(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    data: dict,
) -> Assignment:
    staff = resolve_staff(db, tenant_id=tenant_id, school_user_id=school_user_id)
    ensure_academic_target(
        db,
        tenant_id=tenant_id,
        year_id=data["academic_year_id"],
        class_id=data["class_id"],
        section_id=data["section_id"],
        subject_id=data["subject_id"],
    )
    ensure_teacher_assignment(
        db,
        tenant_id=tenant_id,
        staff_id=staff.id,
        year_id=data["academic_year_id"],
        class_id=data["class_id"],
        section_id=data["section_id"],
        subject_id=data["subject_id"],
    )
    publish_at = normalize_datetime(data["publish_at"])
    due_at = normalize_datetime(data["due_at"])
    if due_at <= publish_at:
        raise Phase3Error("Assignment due time must be after publish time")
    assignment = Assignment(
        tenant_id=tenant_id,
        staff_id=staff.id,
        **data,
    )
    db.add(assignment)
    db.flush()
    audit(
        db,
        actor_id=school_user_id,
        tenant_id=tenant_id,
        action="assignment.created",
        target_type="assignment",
        target_id=assignment.id,
    )
    db.commit()
    db.refresh(assignment)
    return assignment


def update_assignment(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    assignment_id: UUID,
    changes: dict,
) -> Assignment:
    staff = resolve_staff(db, tenant_id=tenant_id, school_user_id=school_user_id)
    assignment = db.get(Assignment, assignment_id)
    if (
        assignment is None
        or assignment.tenant_id != tenant_id
        or assignment.staff_id != staff.id
    ):
        raise Phase3Error("Assignment not found")
    publish_at = normalize_datetime(changes.get("publish_at", assignment.publish_at))
    due_at = normalize_datetime(changes.get("due_at", assignment.due_at))
    if due_at <= publish_at:
        raise Phase3Error("Assignment due time must be after publish time")
    for key, value in changes.items():
        setattr(assignment, key, value)
    audit(
        db,
        actor_id=school_user_id,
        tenant_id=tenant_id,
        action="assignment.updated",
        target_type="assignment",
        target_id=assignment.id,
        metadata={"changes": changes},
    )
    db.commit()
    db.refresh(assignment)
    return assignment


def list_teacher_assignments(
    db: Session, *, tenant_id: UUID, school_user_id: UUID
) -> list[Assignment]:
    staff = resolve_staff(db, tenant_id=tenant_id, school_user_id=school_user_id)
    return db.scalars(
        select(Assignment)
        .where(Assignment.tenant_id == tenant_id, Assignment.staff_id == staff.id)
        .order_by(Assignment.publish_at.desc())
    ).all()


def create_learning_resource(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    data: dict,
) -> LearningResource:
    staff = resolve_staff(db, tenant_id=tenant_id, school_user_id=school_user_id)
    ensure_academic_target(
        db,
        tenant_id=tenant_id,
        year_id=data["academic_year_id"],
        class_id=data["class_id"],
        section_id=data["section_id"],
        subject_id=data["subject_id"],
    )
    ensure_teacher_assignment(
        db,
        tenant_id=tenant_id,
        staff_id=staff.id,
        year_id=data["academic_year_id"],
        class_id=data["class_id"],
        section_id=data["section_id"],
        subject_id=data["subject_id"],
    )
    resource = LearningResource(
        tenant_id=tenant_id,
        staff_id=staff.id,
        **data,
    )
    db.add(resource)
    db.flush()
    audit(
        db,
        actor_id=school_user_id,
        tenant_id=tenant_id,
        action="learning_resource.created",
        target_type="learning_resource",
        target_id=resource.id,
    )
    db.commit()
    db.refresh(resource)
    return resource


def list_teacher_resources(
    db: Session, *, tenant_id: UUID, school_user_id: UUID
) -> list[LearningResource]:
    staff = resolve_staff(db, tenant_id=tenant_id, school_user_id=school_user_id)
    return db.scalars(
        select(LearningResource)
        .where(
            LearningResource.tenant_id == tenant_id,
            LearningResource.staff_id == staff.id,
        )
        .order_by(LearningResource.created_at.desc())
    ).all()


def create_marks_entry(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    data: dict,
) -> MarksEntry:
    staff = resolve_staff(db, tenant_id=tenant_id, school_user_id=school_user_id)
    ensure_academic_target(
        db,
        tenant_id=tenant_id,
        year_id=data["academic_year_id"],
        class_id=data["class_id"],
        section_id=data["section_id"],
        subject_id=data["subject_id"],
    )
    ensure_teacher_assignment(
        db,
        tenant_id=tenant_id,
        staff_id=staff.id,
        year_id=data["academic_year_id"],
        class_id=data["class_id"],
        section_id=data["section_id"],
        subject_id=data["subject_id"],
    )
    if data["marks"] is not None and data["marks"] > data["max_marks"]:
        raise Phase3Error("Marks cannot exceed maximum marks")
    entry = MarksEntry(
        tenant_id=tenant_id,
        staff_id=staff.id,
        status=MarksStatus.DRAFT,
        **data,
    )
    db.add(entry)
    db.flush()
    audit(
        db,
        actor_id=school_user_id,
        tenant_id=tenant_id,
        action="marks_entry.created",
        target_type="marks_entry",
        target_id=entry.id,
    )
    db.commit()
    db.refresh(entry)
    return entry


def submit_marks(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    marks_id: UUID,
) -> MarksEntry:
    staff = resolve_staff(db, tenant_id=tenant_id, school_user_id=school_user_id)
    entry = db.get(MarksEntry, marks_id)
    if (
        entry is None
        or entry.tenant_id != tenant_id
        or entry.staff_id != staff.id
    ):
        raise Phase3Error("Marks entry not found")
    if entry.status not in {MarksStatus.DRAFT, MarksStatus.RETURNED}:
        raise Phase3Error("Marks entry cannot be submitted")
    if entry.marks is None:
        raise Phase3Error("Marks are required before submission")
    entry.status = MarksStatus.SUBMITTED
    entry.submitted_at = datetime.now(timezone.utc)
    audit(
        db,
        actor_id=school_user_id,
        tenant_id=tenant_id,
        action="marks_entry.submitted",
        target_type="marks_entry",
        target_id=entry.id,
    )
    db.commit()
    db.refresh(entry)
    return entry


def review_marks(
    db: Session,
    *,
    tenant_id: UUID,
    actor_id: UUID,
    marks_id: UUID,
    approve: bool,
    reason: str | None,
) -> MarksEntry:
    entry = db.get(MarksEntry, marks_id)
    if entry is None or entry.tenant_id != tenant_id:
        raise Phase3Error("Marks entry not found")
    if entry.status != MarksStatus.SUBMITTED:
        raise Phase3Error("Only submitted marks can be reviewed")
    entry.status = MarksStatus.APPROVED if approve else MarksStatus.RETURNED
    entry.reviewed_at = datetime.now(timezone.utc)
    entry.review_reason = reason
    audit(
        db,
        actor_id=actor_id,
        tenant_id=tenant_id,
        action="marks_entry.reviewed",
        target_type="marks_entry",
        target_id=entry.id,
        metadata={"approved": approve, "reason": reason},
    )
    db.commit()
    db.refresh(entry)
    return entry


def list_teacher_marks(
    db: Session, *, tenant_id: UUID, school_user_id: UUID
) -> list[MarksEntry]:
    staff = resolve_staff(db, tenant_id=tenant_id, school_user_id=school_user_id)
    return db.scalars(
        select(MarksEntry)
        .where(MarksEntry.tenant_id == tenant_id, MarksEntry.staff_id == staff.id)
        .order_by(MarksEntry.created_at.desc())
    ).all()


def list_assignment_submissions(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    assignment_id: UUID,
) -> list[AssignmentSubmission]:
    staff = resolve_staff(db, tenant_id=tenant_id, school_user_id=school_user_id)
    assignment = db.get(Assignment, assignment_id)
    if (
        assignment is None
        or assignment.tenant_id != tenant_id
        or assignment.staff_id != staff.id
    ):
        raise Phase3Error("Assignment not found")
    return db.scalars(
        select(AssignmentSubmission)
        .where(
            AssignmentSubmission.tenant_id == tenant_id,
            AssignmentSubmission.assignment_id == assignment.id,
        )
        .order_by(AssignmentSubmission.submitted_at.desc())
    ).all()


def return_assignment_submission(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    assignment_id: UUID,
    submission_id: UUID,
    reason: str,
) -> AssignmentSubmission:
    staff = resolve_staff(db, tenant_id=tenant_id, school_user_id=school_user_id)
    assignment = db.get(Assignment, assignment_id)
    submission = db.get(AssignmentSubmission, submission_id)
    if (
        assignment is None
        or submission is None
        or assignment.tenant_id != tenant_id
        or submission.tenant_id != tenant_id
        or assignment.staff_id != staff.id
        or submission.assignment_id != assignment.id
    ):
        raise Phase3Error("Assignment submission not found")
    submission.status = SubmissionStatus.RETURNED
    submission.returned_reason = reason
    audit(
        db,
        actor_id=school_user_id,
        tenant_id=tenant_id,
        action="assignment_submission.returned",
        target_type="assignment_submission",
        target_id=submission.id,
        metadata={"reason": reason},
    )
    db.commit()
    db.refresh(submission)
    return submission
