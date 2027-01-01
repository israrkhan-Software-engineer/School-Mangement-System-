from datetime import date, datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.portals import (
    Assignment,
    AssignmentStatus,
    AssignmentSubmission,
    AttendanceRecord,
    AttendanceSession,
    LearningResource,
    PublishedResult,
    PublishedResultStatus,
    ProfileChangeStatus,
    StudentFeeStatus,
    StudentProfileChangeRequest,
    StudentProgressSummary,
    SubmissionStatus,
)
from app.models.supporting_services import LibraryLoan, StudentTransportAssignment
from app.models.school_academic import (
    RecordStatus,
    Student,
    TimetableEntry,
)
from app.services.portal_common import (
    PortalError,
    active_enrollment,
    active_term,
    active_year,
    audit,
    normalize_datetime,
    resolve_student,
)


def get_student_profile(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID | None = None,
    student_id: UUID | None = None,
) -> Student:
    return _resolve_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )


def _resolve_student(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID | None,
    student_id: UUID | None,
) -> Student:
    if student_id is not None:
        student = db.get(Student, student_id)
        if student is None or student.tenant_id != tenant_id:
            raise PortalError("Student not found")
        return student
    if school_user_id is None:
        raise PortalError("Student context is required")
    return resolve_student(
        db, tenant_id=tenant_id, school_user_id=school_user_id
    )


def get_student_timetable(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID | None = None,
    student_id: UUID | None = None,
) -> list[TimetableEntry]:
    student = _resolve_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    year = active_year(db, tenant_id=tenant_id)
    term = active_term(db, tenant_id=tenant_id, year_id=year.id)
    enrollment = active_enrollment(
        db,
        tenant_id=tenant_id,
        student_id=student.id,
        year_id=year.id,
    )
    return db.scalars(
        select(TimetableEntry)
        .where(
            TimetableEntry.tenant_id == tenant_id,
            TimetableEntry.academic_year_id == year.id,
            TimetableEntry.term_id == term.id,
            TimetableEntry.class_id == enrollment.class_id,
            TimetableEntry.section_id == enrollment.section_id,
            TimetableEntry.status == RecordStatus.ACTIVE,
        )
        .order_by(TimetableEntry.weekday, TimetableEntry.start_time)
    ).all()


def get_student_attendance(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID | None = None,
    student_id: UUID | None = None,
) -> list[AttendanceRecord]:
    student = _resolve_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    return db.scalars(
        select(AttendanceRecord)
        .join(AttendanceSession, AttendanceSession.id == AttendanceRecord.session_id)
        .where(
            AttendanceRecord.tenant_id == tenant_id,
            AttendanceRecord.student_id == student.id,
        )
        .order_by(AttendanceSession.session_date.desc())
    ).all()


def get_student_assignments(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID | None = None,
    student_id: UUID | None = None,
) -> list[Assignment]:
    student = _resolve_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    year = active_year(db, tenant_id=tenant_id)
    enrollment = active_enrollment(
        db,
        tenant_id=tenant_id,
        student_id=student.id,
        year_id=year.id,
    )
    return db.scalars(
        select(Assignment)
        .where(
            Assignment.tenant_id == tenant_id,
            Assignment.academic_year_id == year.id,
            Assignment.class_id == enrollment.class_id,
            Assignment.section_id == enrollment.section_id,
            Assignment.status == AssignmentStatus.PUBLISHED,
        )
        .order_by(Assignment.publish_at.desc())
    ).all()


def get_student_resources(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID | None = None,
    student_id: UUID | None = None,
) -> list[LearningResource]:
    student = _resolve_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    year = active_year(db, tenant_id=tenant_id)
    enrollment = active_enrollment(
        db,
        tenant_id=tenant_id,
        student_id=student.id,
        year_id=year.id,
    )
    return db.scalars(
        select(LearningResource)
        .where(
            LearningResource.tenant_id == tenant_id,
            LearningResource.academic_year_id == year.id,
            LearningResource.class_id == enrollment.class_id,
            LearningResource.section_id == enrollment.section_id,
            LearningResource.status == RecordStatus.ACTIVE,
        )
        .order_by(LearningResource.created_at.desc())
    ).all()


def submit_assignment(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    assignment_id: UUID,
    submission_text: str | None,
    resource_url: str | None,
) -> AssignmentSubmission:
    student = resolve_student(db, tenant_id=tenant_id, school_user_id=school_user_id)
    assignment = db.get(Assignment, assignment_id)
    if assignment is None or assignment.tenant_id != tenant_id:
        raise PortalError("Assignment not found")
    if assignment.status != AssignmentStatus.PUBLISHED:
        raise PortalError("Assignment is not published")
    now = datetime.now(timezone.utc)
    due_at = normalize_datetime(assignment.due_at)
    if now > due_at:
        raise PortalError("Assignment submission deadline has passed")
    year = active_year(db, tenant_id=tenant_id)
    enrollment = active_enrollment(
        db,
        tenant_id=tenant_id,
        student_id=student.id,
        year_id=year.id,
    )
    if (
        assignment.academic_year_id != year.id
        or assignment.class_id != enrollment.class_id
        or assignment.section_id != enrollment.section_id
    ):
        raise PortalError("Assignment is not for this student")
    submission = db.scalar(
        select(AssignmentSubmission).where(
            AssignmentSubmission.tenant_id == tenant_id,
            AssignmentSubmission.assignment_id == assignment.id,
            AssignmentSubmission.student_id == student.id,
        )
    )
    if submission is None:
        submission = AssignmentSubmission(
            tenant_id=tenant_id,
            assignment_id=assignment.id,
            student_id=student.id,
        )
        db.add(submission)
    submission.submission_text = submission_text
    submission.resource_url = resource_url
    submission.status = SubmissionStatus.SUBMITTED
    submission.submitted_at = now
    submission.returned_reason = None
    db.flush()
    audit(
        db,
        actor_id=school_user_id,
        tenant_id=tenant_id,
        action="assignment_submitted",
        target_type="assignment_submission",
        target_id=submission.id,
    )
    db.commit()
    db.refresh(submission)
    return submission


def get_student_results(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID | None = None,
    student_id: UUID | None = None,
) -> list[PublishedResult]:
    student = _resolve_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    return db.scalars(
        select(PublishedResult)
        .where(
            PublishedResult.tenant_id == tenant_id,
            PublishedResult.student_id == student.id,
            PublishedResult.status == PublishedResultStatus.PUBLISHED,
        )
        .order_by(PublishedResult.published_at.desc())
    ).all()


def get_student_fee_status(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID | None = None,
    student_id: UUID | None = None,
) -> list[StudentFeeStatus]:
    student = _resolve_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    return db.scalars(
        select(StudentFeeStatus)
        .where(
            StudentFeeStatus.tenant_id == tenant_id,
            StudentFeeStatus.student_id == student.id,
        )
        .order_by(StudentFeeStatus.due_at.desc())
    ).all()


def get_student_transport(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID | None = None,
    student_id: UUID | None = None,
) -> list[StudentTransportAssignment]:
    student = _resolve_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    return db.scalars(
        select(StudentTransportAssignment)
        .where(
            StudentTransportAssignment.tenant_id == tenant_id,
            StudentTransportAssignment.student_id == student.id,
        )
    ).all()


def get_student_library(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID | None = None,
    student_id: UUID | None = None,
) -> list[LibraryLoan]:
    student = _resolve_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    return db.scalars(
        select(LibraryLoan)
        .where(
            LibraryLoan.tenant_id == tenant_id,
            LibraryLoan.borrower_type == "student",
            LibraryLoan.borrower_id == student.id,
        )
        .order_by(LibraryLoan.due_at.desc())
    ).all()


def get_student_dashboard(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID | None = None,
    student_id: UUID | None = None,
) -> dict:
    student = _resolve_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    year = active_year(db, tenant_id=tenant_id)
    enrollment = active_enrollment(
        db,
        tenant_id=tenant_id,
        student_id=student.id,
        year_id=year.id,
    )
    return {
        "profile": student,
        "enrollment": enrollment,
        "timetable": get_student_timetable(
            db, tenant_id=tenant_id, student_id=student.id
        ),
        "attendance": get_student_attendance(
            db, tenant_id=tenant_id, student_id=student.id
        ),
        "assignments": get_student_assignments(
            db, tenant_id=tenant_id, student_id=student.id
        ),
        "resources": get_student_resources(
            db, tenant_id=tenant_id, student_id=student.id
        ),
        "results": get_student_results(
            db, tenant_id=tenant_id, student_id=student.id
        ),
        "fee_status": get_student_fee_status(
            db, tenant_id=tenant_id, student_id=student.id
        ),
        "transport": get_student_transport(
            db, tenant_id=tenant_id, student_id=student.id
        ),
        "library": get_student_library(
            db, tenant_id=tenant_id, student_id=student.id
        ),
        "progress": get_student_progress(
            db, tenant_id=tenant_id, student_id=student.id
        ),
    }


def refresh_student_progress(
    db: Session,
    *,
    tenant_id: UUID,
    student_id: UUID,
) -> StudentProgressSummary:
    year = active_year(db, tenant_id=tenant_id)
    db.flush()
    records = db.scalars(
        select(AttendanceRecord).where(
            AttendanceRecord.tenant_id == tenant_id,
            AttendanceRecord.student_id == student_id,
        )
    ).all()
    attendance_percent = (
        round(
            100 * sum(1 for record in records if record.status.value in {"present", "late"})
            / len(records),
            2,
        )
        if records
        else 100.0
    )
    submissions = db.scalars(
        select(AssignmentSubmission).where(
            AssignmentSubmission.tenant_id == tenant_id,
            AssignmentSubmission.student_id == student_id,
        )
    ).all()
    assignments = db.scalars(
        select(Assignment).where(
            Assignment.tenant_id == tenant_id,
            Assignment.academic_year_id == year.id,
        )
    ).all()
    assignment_percent = (
        round(100 * len(submissions) / len(assignments), 2)
        if assignments
        else 100.0
    )
    with db.no_autoflush:
        summary = db.scalar(
            select(StudentProgressSummary).where(
                StudentProgressSummary.tenant_id == tenant_id,
                StudentProgressSummary.student_id == student_id,
                StudentProgressSummary.academic_year_id == year.id,
            )
        )
    if summary is None:
        summary = StudentProgressSummary(
            tenant_id=tenant_id,
            student_id=student_id,
            academic_year_id=year.id,
            attendance_percent=attendance_percent,
            assignment_completion_percent=assignment_percent,
            assessment_summary={},
        )
        db.add(summary)
    else:
        summary.attendance_percent = attendance_percent
        summary.assignment_completion_percent = assignment_percent
    db.flush()
    return summary


def get_student_progress(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID | None = None,
    student_id: UUID | None = None,
) -> list[StudentProgressSummary]:
    student = _resolve_student(
        db,
        tenant_id=tenant_id,
        school_user_id=school_user_id,
        student_id=student_id,
    )
    return db.scalars(
        select(StudentProgressSummary)
        .where(
            StudentProgressSummary.tenant_id == tenant_id,
            StudentProgressSummary.student_id == student.id,
        )
        .order_by(StudentProgressSummary.updated_at.desc())
    ).all()


def submit_profile_change_request(
    db: Session,
    *,
    tenant_id: UUID,
    school_user_id: UUID,
    requested_changes: dict,
    reason: str | None,
) -> StudentProfileChangeRequest:
    student = resolve_student(
        db, tenant_id=tenant_id, school_user_id=school_user_id
    )
    allowed = {"first_name", "last_name", "date_of_birth", "gender"}
    unknown = set(requested_changes) - allowed
    if unknown:
        raise PortalError("Unsupported profile change fields")
    if not requested_changes:
        raise PortalError("No profile changes supplied")
    request = StudentProfileChangeRequest(
        tenant_id=tenant_id,
        student_id=student.id,
        requested_by_user_id=school_user_id,
        requested_changes=requested_changes,
        reason=reason,
        status=ProfileChangeStatus.PENDING,
    )
    db.add(request)
    db.flush()
    audit(
        db,
        actor_id=school_user_id,
        tenant_id=tenant_id,
        action="student_profile_change_requested",
        target_type="student_profile_change_request",
        target_id=request.id,
    )
    db.commit()
    db.refresh(request)
    return request


def list_profile_change_requests(
    db: Session, *, tenant_id: UUID, school_user_id: UUID
) -> list[StudentProfileChangeRequest]:
    student = resolve_student(
        db, tenant_id=tenant_id, school_user_id=school_user_id
    )
    return db.scalars(
        select(StudentProfileChangeRequest)
        .where(
            StudentProfileChangeRequest.tenant_id == tenant_id,
            StudentProfileChangeRequest.student_id == student.id,
        )
        .order_by(StudentProfileChangeRequest.created_at.desc())
    ).all()


def review_profile_change_request(
    db: Session,
    *,
    tenant_id: UUID,
    actor_id: UUID,
    request_id: UUID,
    approve: bool,
    reason: str | None,
) -> StudentProfileChangeRequest:
    request = db.get(StudentProfileChangeRequest, request_id)
    if request is None or request.tenant_id != tenant_id:
        raise PortalError("Profile change request not found")
    if request.status != ProfileChangeStatus.PENDING:
        raise PortalError("Profile change request already reviewed")
    student = db.get(Student, request.student_id)
    if student is None or student.tenant_id != tenant_id:
        raise PortalError("Student not found")
    request.reviewed_by_user_id = actor_id
    request.reviewed_at = datetime.now(timezone.utc)
    if approve:
        for key, value in request.requested_changes.items():
            if key == "date_of_birth" and value is not None:
                value = date.fromisoformat(value)
            setattr(student, key, value)
        request.status = ProfileChangeStatus.APPROVED
    else:
        request.status = ProfileChangeStatus.REJECTED
    request.review_reason = reason
    audit(
        db,
        actor_id=actor_id,
        tenant_id=tenant_id,
        action="student_profile_change_reviewed",
        target_type="student_profile_change_request",
        target_id=request.id,
        metadata={"approved": approve, "reason": reason},
    )
    db.commit()
    db.refresh(request)
    return request
