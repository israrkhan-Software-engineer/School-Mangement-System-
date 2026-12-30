from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.database import get_db
from app.dependencies import require_permission
from app.schemas.phase6_examination import (
    ExamMarksCreate,
    ExamMarksUpdate,
    ExamScheduleCreate,
    ExamSessionCreate,
    ExamSubjectCreate,
    GradingRuleCreate,
    MarksReview,
    RecheckCreate,
    RecheckReview,
)
from app.services.phase6_examination import (
    ExaminationError,
    approve_result,
    calculate_result,
    create_exam_session,
    create_exam_subject,
    create_grading_rule,
    create_recheck,
    enter_marks,
    generate_report_card,
    publish_result,
    review_recheck,
    review_marks,
    schedule_exam,
    submit_marks,
    update_marks,
)
from app.models.phase6_examination import (
    ExamMarks,
    ExamResult,
    ExamSession,
    ExamSubject,
    ExamSchedule,
    ReportCard,
)


router = APIRouter(prefix="/examination", tags=["examination"])


def _error(exc: ExaminationError) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


def _call(service, *, context, db, **kwargs):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            service(db, tenant_id=tenant_id, actor=actor, **kwargs)
        )
    except ExaminationError as exc:
        raise _error(exc) from exc


@router.post("/sessions", status_code=status.HTTP_201_CREATED)
def exam_session(
    payload: ExamSessionCreate,
    context=Depends(require_permission("examination.sessions.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_exam_session, context=context, db=db, data=payload.model_dump())


@router.post("/subjects", status_code=status.HTTP_201_CREATED)
def exam_subject(
    payload: ExamSubjectCreate,
    context=Depends(require_permission("examination.subjects.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_exam_subject, context=context, db=db, data=payload.model_dump())


@router.post("/schedules", status_code=status.HTTP_201_CREATED)
def exam_schedule(
    payload: ExamScheduleCreate,
    context=Depends(require_permission("examination.schedules.manage")),
    db: Session = Depends(get_db),
):
    return _call(schedule_exam, context=context, db=db, data=payload.model_dump())


@router.post("/grading-rules", status_code=status.HTTP_201_CREATED)
def grading_rule(
    payload: GradingRuleCreate,
    context=Depends(require_permission("examination.rules.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_grading_rule, context=context, db=db, data=payload.model_dump())


@router.post("/marks", status_code=status.HTTP_201_CREATED)
def exam_marks(
    payload: ExamMarksCreate,
    context=Depends(require_permission("examination.marks.manage")),
    db: Session = Depends(get_db),
):
    return _call(enter_marks, context=context, db=db, data=payload.model_dump())


@router.patch("/marks/{marks_id}")
def edit_exam_marks(
    marks_id: UUID,
    payload: ExamMarksUpdate,
    context=Depends(require_permission("examination.marks.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        update_marks,
        context=context,
        db=db,
        marks_id=marks_id,
        changes=payload.model_dump(exclude_unset=True),
    )


@router.post("/marks/{marks_id}/submit")
def submit_exam_marks(
    marks_id: UUID,
    context=Depends(require_permission("examination.marks.manage")),
    db: Session = Depends(get_db),
):
    return _call(submit_marks, context=context, db=db, marks_id=marks_id)


@router.post("/marks/{marks_id}/approve")
def approve_exam_marks(
    marks_id: UUID,
    payload: MarksReview,
    context=Depends(require_permission("examination.marks.approve")),
    db: Session = Depends(get_db),
):
    return _call(
        review_marks,
        context=context,
        db=db,
        marks_id=marks_id,
        approve=True,
        reason=payload.reason,
    )


@router.post("/marks/{marks_id}/return")
def return_exam_marks(
    marks_id: UUID,
    payload: MarksReview,
    context=Depends(require_permission("examination.marks.approve")),
    db: Session = Depends(get_db),
):
    return _call(
        review_marks,
        context=context,
        db=db,
        marks_id=marks_id,
        approve=False,
        reason=payload.reason,
    )


@router.post("/sessions/{session_id}/students/{student_id}/calculate")
def calculate_exam_result(
    session_id: UUID,
    student_id: UUID,
    context=Depends(require_permission("examination.results.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        calculate_result,
        context=context,
        db=db,
        exam_session_id=session_id,
        student_id=student_id,
    )


@router.post("/results/{result_id}/approve")
def approve_exam_result(
    result_id: UUID,
    context=Depends(require_permission("examination.results.approve")),
    db: Session = Depends(get_db),
):
    return _call(
        approve_result,
        context=context,
        db=db,
        result_id=result_id,
        approve=True,
    )


@router.post("/results/{result_id}/return")
def return_exam_result(
    result_id: UUID,
    context=Depends(require_permission("examination.results.approve")),
    db: Session = Depends(get_db),
):
    return _call(
        approve_result,
        context=context,
        db=db,
        result_id=result_id,
        approve=False,
    )


@router.post("/results/{result_id}/report-card")
def exam_report_card(
    result_id: UUID,
    context=Depends(require_permission("examination.report_cards.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        generate_report_card,
        context=context,
        db=db,
        result_id=result_id,
    )


@router.post("/results/{result_id}/publish")
def exam_result_publish(
    result_id: UUID,
    context=Depends(require_permission("examination.results.publish")),
    db: Session = Depends(get_db),
):
    return _call(
        publish_result,
        context=context,
        db=db,
        result_id=result_id,
    )


@router.post("/results/{result_id}/recheck")
def exam_recheck(
    result_id: UUID,
    payload: RecheckCreate,
    context=Depends(require_permission("examination.recheck.request")),
    db: Session = Depends(get_db),
):
    return _call(
        create_recheck,
        context=context,
        db=db,
        result_id=result_id,
        reason=payload.reason,
    )


@router.post("/recheck/{request_id}/review")
def exam_recheck_review(
    request_id: UUID,
    payload: RecheckReview,
    context=Depends(require_permission("examination.recheck.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        review_recheck,
        context=context,
        db=db,
        request_id=request_id,
        status=payload.status,
        decision_reason=payload.decision_reason,
    )


@router.get("/sessions")
def list_exam_sessions(
    context=Depends(require_permission("examination.sessions.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(db.scalars(
        select(ExamSession).where(ExamSession.tenant_id == tenant_id)
        .order_by(ExamSession.start_date.desc())
    ).all())


@router.get("/subjects")
def list_exam_subjects(
    context=Depends(require_permission("examination.subjects.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(db.scalars(
        select(ExamSubject).where(ExamSubject.tenant_id == tenant_id)
        .order_by(ExamSubject.created_at.desc())
    ).all())


@router.get("/schedules")
def list_exam_schedules(
    context=Depends(require_permission("examination.schedules.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(db.scalars(
        select(ExamSchedule).where(ExamSchedule.tenant_id == tenant_id)
        .order_by(ExamSchedule.exam_date, ExamSchedule.start_time)
    ).all())


@router.get("/marks")
def list_exam_marks(
    context=Depends(require_permission("examination.marks.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(db.scalars(
        select(ExamMarks).where(ExamMarks.tenant_id == tenant_id)
        .order_by(ExamMarks.created_at.desc())
    ).all())


@router.get("/results")
def list_exam_results(
    context=Depends(require_permission("examination.results.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(db.scalars(
        select(ExamResult).where(ExamResult.tenant_id == tenant_id)
        .order_by(ExamResult.created_at.desc())
    ).all())


@router.get("/report-cards")
def list_report_cards(
    context=Depends(require_permission("examination.report_cards.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(db.scalars(
        select(ReportCard).where(ReportCard.tenant_id == tenant_id)
        .order_by(ReportCard.generated_at.desc())
    ).all())
