from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.examinations import (
    ExamMarks,
    ExamRecheckRequest,
    ExamResult,
    ExamSchedule,
    ExamSession,
    ExamStatus,
    ExamSubject,
    GradingRule,
    MarksStatus,
    ReportCard,
    RecheckStatus,
    ResultStatus,
)
from app.models.portals import PublishedResult, PublishedResultStatus
from app.models.school_academic import Student, StudentEnrollment, RecordStatus
from app.models.school_identity import SchoolUser
from app.services.audit import record_audit_event


class ExaminationError(Exception):
    pass


def _audit(db: Session, *, actor: SchoolUser, tenant_id: UUID, action: str,
           target_type: str, target_id: UUID, metadata: dict | None = None):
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


def _money(value) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))


def create_exam_session(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    if data["end_date"] < data["start_date"]:
        raise ExaminationError("Exam end date cannot precede start date")
    session = ExamSession(tenant_id=tenant_id, **data)
    db.add(session)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="exam_session.created",
           target_type="exam_session", target_id=session.id)
    db.commit()
    db.refresh(session)
    return session


def schedule_exam(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    exam_subject = db.get(ExamSubject, data["exam_subject_id"])
    if exam_subject is None or exam_subject.tenant_id != tenant_id:
        raise ExaminationError("Exam subject not found")
    session = db.get(ExamSession, exam_subject.exam_session_id)
    if (
        session is None
        or session.tenant_id != tenant_id
        or data["exam_date"] < session.start_date
        or data["exam_date"] > session.end_date
    ):
        raise ExaminationError("Exam schedule is outside the exam session")
    if data["end_time"] <= data["start_time"]:
        raise ExaminationError("Exam end time must be after start time")
    schedule = ExamSchedule(tenant_id=tenant_id, **data)
    db.add(schedule)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="exam_schedule.created",
           target_type="exam_schedule", target_id=schedule.id)
    db.commit()
    db.refresh(schedule)
    return schedule


def create_exam_subject(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    session = db.get(ExamSession, data["exam_session_id"])
    if session is None or session.tenant_id != tenant_id:
        raise ExaminationError("Exam session not found")
    if _money(data["passing_marks"]) > _money(data["maximum_marks"]):
        raise ExaminationError("Passing marks cannot exceed maximum marks")
    existing_weightage = sum(
        (_money(subject.weightage) for subject in db.scalars(
            select(ExamSubject).where(
                ExamSubject.tenant_id == tenant_id,
                ExamSubject.exam_session_id == data["exam_session_id"],
                ExamSubject.class_id == data["class_id"],
                ExamSubject.section_id == data["section_id"],
            )
        ).all()),
        Decimal("0"),
    )
    if existing_weightage + _money(data["weightage"]) > Decimal("100"):
        raise ExaminationError("Subject weightage exceeds 100 percent")
    subject = ExamSubject(tenant_id=tenant_id, **data)
    db.add(subject)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="exam_subject.created",
           target_type="exam_subject", target_id=subject.id)
    db.commit()
    db.refresh(subject)
    return subject


def create_grading_rule(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    if data["maximum_percentage"] < data["minimum_percentage"]:
        raise ExaminationError("Maximum percentage cannot be below minimum percentage")
    rule = GradingRule(tenant_id=tenant_id, **data)
    db.add(rule)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="grading_rule.created",
           target_type="grading_rule", target_id=rule.id)
    db.commit()
    db.refresh(rule)
    return rule


def enter_marks(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    exam_subject = db.get(ExamSubject, data["exam_subject_id"])
    if exam_subject is None or exam_subject.tenant_id != tenant_id:
        raise ExaminationError("Exam subject not found")
    student = db.get(Student, data["student_id"])
    if student is None or student.tenant_id != tenant_id:
        raise ExaminationError("Student not found")
    schedule = db.scalar(
        select(ExamSchedule).where(
            ExamSchedule.tenant_id == tenant_id,
            ExamSchedule.exam_subject_id == exam_subject.id,
            ExamSchedule.published == True,
        )
    )
    if schedule is not None:
        now = datetime.now(timezone.utc)
        start = schedule.start_time
        end = schedule.end_time
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        if now < start or now > end:
            raise ExaminationError("Marks entry is outside the configured exam window")
    marks = data["marks_obtained"]
    if marks is not None and _money(marks) > _money(exam_subject.maximum_marks):
        raise ExaminationError("Marks cannot exceed maximum marks")
    entry = ExamMarks(
        tenant_id=tenant_id,
        status=MarksStatus.DRAFT,
        **data,
    )
    db.add(entry)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="exam_marks.created",
           target_type="exam_marks", target_id=entry.id)
    db.commit()
    db.refresh(entry)
    return entry


def update_marks(db: Session, *, tenant_id: UUID, actor: SchoolUser,
                 marks_id: UUID, changes: dict):
    entry = db.get(ExamMarks, marks_id)
    if entry is None or entry.tenant_id != tenant_id:
        raise ExaminationError("Exam marks not found")
    if entry.status not in {MarksStatus.DRAFT, MarksStatus.RETURNED}:
        raise ExaminationError("Submitted or approved marks cannot be edited")
    exam_subject = db.get(ExamSubject, entry.exam_subject_id)
    schedule = db.scalar(
        select(ExamSchedule).where(
            ExamSchedule.tenant_id == tenant_id,
            ExamSchedule.exam_subject_id == exam_subject.id,
            ExamSchedule.published == True,
        )
    )
    if schedule is not None:
        now = datetime.now(timezone.utc)
        if now < schedule.start_time or now > schedule.end_time:
            raise ExaminationError("Marks entry is outside the configured exam window")
    marks = changes.get("marks_obtained", entry.marks_obtained)
    if marks is not None and _money(marks) > _money(exam_subject.maximum_marks):
        raise ExaminationError("Marks cannot exceed maximum marks")
    for key, value in changes.items():
        setattr(entry, key, value)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="exam_marks.updated",
           target_type="exam_marks", target_id=entry.id)
    db.commit()
    db.refresh(entry)
    return entry


def submit_marks(db: Session, *, tenant_id: UUID, actor: SchoolUser, marks_id: UUID):
    entry = db.get(ExamMarks, marks_id)
    if entry is None or entry.tenant_id != tenant_id:
        raise ExaminationError("Exam marks not found")
    if entry.status not in {MarksStatus.DRAFT, MarksStatus.RETURNED}:
        raise ExaminationError("Marks cannot be submitted")
    if entry.marks_obtained is None:
        raise ExaminationError("Marks are required before submission")
    entry.status = MarksStatus.SUBMITTED
    entry.submitted_at = datetime.now(timezone.utc)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="exam_marks.submitted",
           target_type="exam_marks", target_id=entry.id)
    db.commit()
    db.refresh(entry)
    return entry


def review_marks(db: Session, *, tenant_id: UUID, actor: SchoolUser,
                 marks_id: UUID, approve: bool, reason: str | None):
    entry = db.get(ExamMarks, marks_id)
    if entry is None or entry.tenant_id != tenant_id:
        raise ExaminationError("Exam marks not found")
    if entry.status != MarksStatus.SUBMITTED:
        raise ExaminationError("Only submitted marks can be reviewed")
    entry.status = MarksStatus.APPROVED if approve else MarksStatus.RETURNED
    entry.reviewed_at = datetime.now(timezone.utc)
    entry.review_reason = reason
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="exam_marks.reviewed",
           target_type="exam_marks", target_id=entry.id,
           metadata={"approved": approve, "reason": reason})
    db.commit()
    db.refresh(entry)
    return entry


def calculate_result(db: Session, *, tenant_id: UUID, actor: SchoolUser,
                    exam_session_id: UUID, student_id: UUID):
    session = db.get(ExamSession, exam_session_id)
    student = db.get(Student, student_id)
    if session is None or session.tenant_id != tenant_id:
        raise ExaminationError("Exam session not found")
    if student is None or student.tenant_id != tenant_id:
        raise ExaminationError("Student not found")

    marks_entries = db.scalars(
        select(ExamMarks).where(
            ExamMarks.tenant_id == tenant_id,
            ExamMarks.student_id == student_id,
        )
    ).all()
    entries = []
    total_marks = Decimal("0")
    obtained_marks = Decimal("0")
    any_failed = False
    for entry in marks_entries:
        exam_subject = db.get(ExamSubject, entry.exam_subject_id)
        if (
            exam_subject is None
            or exam_subject.tenant_id != tenant_id
            or exam_subject.exam_session_id != exam_session_id
        ):
            continue
        if entry.status != MarksStatus.APPROVED or entry.marks_obtained is None:
            raise ExaminationError("All subject marks must be approved")
        max_marks = _money(exam_subject.maximum_marks)
        marks = _money(entry.marks_obtained)
        percentage = (marks / max_marks * Decimal("100")) if max_marks else Decimal("0")
        total_marks += max_marks
        obtained_marks += marks
        if marks < _money(exam_subject.passing_marks):
            any_failed = True
        entries.append({
            "subject_id": str(exam_subject.subject_id),
            "maximum_marks": str(max_marks),
            "marks_obtained": str(marks),
            "percentage": str(percentage.quantize(Decimal("0.01"))),
            "weightage": str(exam_subject.weightage),
        })
    if not entries:
        raise ExaminationError("No approved marks found")

    overall = (obtained_marks / total_marks * Decimal("100")).quantize(Decimal("0.01")) if total_marks else Decimal("0")
    rules = db.scalars(
        select(GradingRule)
        .where(
            GradingRule.tenant_id == tenant_id,
            GradingRule.exam_session_id == exam_session_id,
        )
        .order_by(GradingRule.minimum_percentage.desc())
    ).all()
    grade = None
    grade_point = None
    for rule in rules:
        if _money(rule.minimum_percentage) <= overall <= _money(rule.maximum_percentage):
            grade = rule.grade
            grade_point = float(rule.grade_point) if rule.grade_point is not None else None
            break
    result_status = "fail" if any_failed else "pass"
    existing = db.scalar(
        select(ExamResult).where(
            ExamResult.tenant_id == tenant_id,
            ExamResult.exam_session_id == exam_session_id,
            ExamResult.student_id == student_id,
        )
    )
    if existing:
        if existing.status in {ResultStatus.APPROVED, ResultStatus.PUBLISHED}:
            raise ExaminationError("Approved or published result cannot be recalculated")
        result = existing
    else:
        result = ExamResult(
            tenant_id=tenant_id,
            exam_session_id=exam_session_id,
            student_id=student_id,
        )
        db.add(result)

    result.total_marks = total_marks
    result.obtained_marks = obtained_marks
    result.percentage = overall
    result.grade = grade
    result.grade_point = grade_point
    result.result_status = result_status
    result.status = ResultStatus.CALCULATED
    result.result_data = {"subjects": entries}
    result.calculated_at = datetime.now(timezone.utc)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="exam_result.calculated",
           target_type="exam_result", target_id=result.id)
    db.commit()
    db.refresh(result)
    return result


def approve_result(db: Session, *, tenant_id: UUID, actor: SchoolUser, result_id: UUID,
                   approve: bool):
    result = db.get(ExamResult, result_id)
    if result is None or result.tenant_id != tenant_id:
        raise ExaminationError("Exam result not found")
    if result.status not in {ResultStatus.CALCULATED, ResultStatus.RECHECK}:
        raise ExaminationError("Only calculated or recheck results can be approved")
    result.status = ResultStatus.APPROVED if approve else ResultStatus.DRAFT
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="exam_result.reviewed",
           target_type="exam_result", target_id=result.id,
           metadata={"approved": approve})
    db.commit()
    db.refresh(result)
    return result


def generate_report_card(db: Session, *, tenant_id: UUID, actor: SchoolUser, result_id: UUID):
    result = db.get(ExamResult, result_id)
    if result is None or result.tenant_id != tenant_id:
        raise ExaminationError("Exam result not found")
    if result.status != ResultStatus.APPROVED:
        raise ExaminationError("Report card requires an approved result")
    existing = db.scalar(
        select(ReportCard).where(
            ReportCard.tenant_id == tenant_id,
            ReportCard.exam_result_id == result.id,
        )
    )
    if existing:
        return existing
    card = ReportCard(
        tenant_id=tenant_id,
        exam_result_id=result.id,
        card_number=f"RC-{uuid4().hex[:12].upper()}",
        report_data=result.result_data,
        generated_at=datetime.now(timezone.utc),
    )
    db.add(card)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="report_card.generated",
           target_type="report_card", target_id=card.id)
    db.commit()
    db.refresh(card)
    return card


def publish_result(db: Session, *, tenant_id: UUID, actor: SchoolUser, result_id: UUID):
    result = db.get(ExamResult, result_id)
    if result is None or result.tenant_id != tenant_id:
        raise ExaminationError("Exam result not found")
    if result.status != ResultStatus.APPROVED:
        raise ExaminationError("Only approved results can be published")
    card = db.scalar(
        select(ReportCard).where(
            ReportCard.tenant_id == tenant_id,
            ReportCard.exam_result_id == result.id,
        )
    )
    if card is None:
        raise ExaminationError("Report card must be generated before publication")
    session = db.get(ExamSession, result.exam_session_id)
    if session is None or session.term_id is None:
        raise ExaminationError("Exam session must have an active term for publication")
    result.status = ResultStatus.PUBLISHED
    result.published_at = datetime.now(timezone.utc)
    published = db.scalar(
        select(PublishedResult).where(
            PublishedResult.tenant_id == tenant_id,
            PublishedResult.student_id == result.student_id,
            PublishedResult.academic_year_id == session.academic_year_id,
            PublishedResult.term_id == session.term_id,
        )
    )
    if published is None:
        published = PublishedResult(
            tenant_id=tenant_id,
            student_id=result.student_id,
            academic_year_id=session.academic_year_id,
            term_id=session.term_id,
            assessment_name=session.name,
            result_data=result.result_data,
            status=PublishedResultStatus.PUBLISHED,
            published_at=result.published_at,
        )
        db.add(published)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="exam_result.published",
           target_type="exam_result", target_id=result.id)
    db.commit()
    db.refresh(result)
    return result


def create_recheck(db: Session, *, tenant_id: UUID, actor: SchoolUser,
                   result_id: UUID, reason: str):
    result = db.get(ExamResult, result_id)
    if result is None or result.tenant_id != tenant_id:
        raise ExaminationError("Exam result not found")
    if result.status != ResultStatus.PUBLISHED:
        raise ExaminationError("Only published results can be rechecked")
    existing = db.scalar(
        select(ExamRecheckRequest).where(
            ExamRecheckRequest.tenant_id == tenant_id,
            ExamRecheckRequest.exam_result_id == result.id,
            ExamRecheckRequest.status == RecheckStatus.PENDING,
        )
    )
    if existing:
        raise ExaminationError("A recheck request is already pending")
    request = ExamRecheckRequest(
        tenant_id=tenant_id,
        exam_result_id=result.id,
        requested_by_user_id=actor.id,
        reason=reason,
        status=RecheckStatus.PENDING,
    )
    db.add(request)
    result.status = ResultStatus.RECHECK
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="exam_recheck.requested",
           target_type="exam_recheck_request", target_id=request.id)
    db.commit()
    db.refresh(request)
    return request


def review_recheck(db: Session, *, tenant_id: UUID, actor: SchoolUser,
                   request_id: UUID, status: RecheckStatus,
                   decision_reason: str | None):
    request = db.get(ExamRecheckRequest, request_id)
    if request is None or request.tenant_id != tenant_id:
        raise ExaminationError("Recheck request not found")
    if request.status != RecheckStatus.PENDING:
        raise ExaminationError("Recheck request already reviewed")
    if status not in {RecheckStatus.APPROVED, RecheckStatus.REJECTED, RecheckStatus.COMPLETED}:
        raise ExaminationError("Invalid recheck status")
    request.status = status
    request.decision_reason = decision_reason
    result = db.get(ExamResult, request.exam_result_id)
    if result is not None and result.tenant_id == tenant_id:
        result.status = (
            ResultStatus.RECHECK
            if status == RecheckStatus.APPROVED
            else result.status
        )
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="exam_recheck.reviewed",
           target_type="exam_recheck_request", target_id=request.id,
           metadata={"status": status.value, "reason": decision_reason})
    db.commit()
    db.refresh(request)
    return request
