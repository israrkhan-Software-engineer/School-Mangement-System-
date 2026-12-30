from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_permission
from app.schemas.phase3_portals import (
    AccountLinkCreate,
    AssignmentCreate,
    AssignmentSubmissionReview,
    AssignmentSubmissionCreate,
    AssignmentUpdate,
    AttendanceCorrectionCreate,
    AttendanceCorrectionReview,
    AttendanceRecordsCreate,
    AttendanceSessionCreate,
    LearningResourceCreate,
    MarksEntryCreate,
    MarksReview,
    ProfileChangeRequestCreate,
    ProfileChangeReview,
)
from app.services.phase3_accounts import (
    link_guardian_user,
    link_staff_user,
    link_student_user,
    verify_guardian,
    verify_guardian_link,
)
from app.services.phase3_common import Phase3Error
from app.services.phase3_parent import (
    get_parent_child_assignments,
    get_parent_child_attendance,
    get_parent_child_dashboard,
    get_parent_child_fee_status,
    get_parent_child_library,
    get_parent_child_notices,
    get_parent_child_results,
    get_parent_child_timetable,
    get_parent_child_transport,
    get_parent_children,
)
from app.services.phase3_student import (
    get_student_assignments,
    get_student_attendance,
    get_student_dashboard,
    get_student_fee_status,
    get_student_library,
    get_student_profile,
    list_profile_change_requests,
    get_student_resources,
    get_student_results,
    get_student_timetable,
    get_student_transport,
    submit_assignment,
    submit_profile_change_request,
    review_profile_change_request,
)
from app.services.phase3_teacher import (
    create_assignment,
    create_attendance_correction,
    create_attendance_records,
    create_attendance_session,
    create_learning_resource,
    create_marks_entry,
    get_teacher_dashboard,
    list_assignment_submissions,
    get_teacher_roster,
    get_teacher_timetable,
    list_teacher_assignments,
    list_teacher_marks,
    list_teacher_resources,
    review_attendance_correction,
    review_marks,
    return_assignment_submission,
    submit_marks,
    update_assignment,
)


router = APIRouter(tags=["phase3-portals"])


def _error(exc: Phase3Error) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


def _call(service, *, context, db, **kwargs):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            service(
                db,
                tenant_id=tenant_id,
                school_user_id=actor.id,
                **kwargs,
            )
        )
    except Phase3Error as exc:
        raise _error(exc) from exc


@router.get("/teacher/dashboard")
def teacher_dashboard(
    context=Depends(require_permission("teacher.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _call(get_teacher_dashboard, context=context, db=db)


@router.get("/teacher/roster")
def teacher_roster(
    academic_year_id: UUID = Query(...),
    class_id: UUID = Query(...),
    section_id: UUID = Query(...),
    subject_id: UUID = Query(...),
    context=Depends(require_permission("teacher.roster.view")),
    db: Session = Depends(get_db),
):
    return _call(
        get_teacher_roster,
        context=context,
        db=db,
        academic_year_id=academic_year_id,
        class_id=class_id,
        section_id=section_id,
        subject_id=subject_id,
    )


@router.get("/teacher/timetable")
def teacher_timetable(
    context=Depends(require_permission("teacher.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _call(get_teacher_timetable, context=context, db=db)


@router.post("/teacher/attendance/sessions", status_code=status.HTTP_201_CREATED)
def attendance_session(
    payload: AttendanceSessionCreate,
    context=Depends(require_permission("teacher.attendance.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        create_attendance_session,
        context=context,
        db=db,
        data=payload.model_dump(),
    )


@router.post("/teacher/attendance/sessions/{session_id}/records", status_code=status.HTTP_201_CREATED)
def attendance_records(
    session_id: UUID,
    payload: AttendanceRecordsCreate,
    context=Depends(require_permission("teacher.attendance.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        create_attendance_records,
        context=context,
        db=db,
        session_id=session_id,
        records=[item.model_dump() for item in payload.records],
    )


@router.post("/teacher/attendance/corrections", status_code=status.HTTP_201_CREATED)
def attendance_correction(
    payload: AttendanceCorrectionCreate,
    context=Depends(require_permission("teacher.attendance.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        create_attendance_correction,
        context=context,
        db=db,
        attendance_record_id=payload.attendance_record_id,
        corrected_status=payload.corrected_status,
        reason=payload.reason,
    )


@router.post("/teacher/assignments", status_code=status.HTTP_201_CREATED)
def teacher_assignment(
    payload: AssignmentCreate,
    context=Depends(require_permission("teacher.assignments.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        create_assignment,
        context=context,
        db=db,
        data=payload.model_dump(),
    )


@router.patch("/teacher/assignments/{assignment_id}")
def edit_teacher_assignment(
    assignment_id: UUID,
    payload: AssignmentUpdate,
    context=Depends(require_permission("teacher.assignments.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        update_assignment,
        context=context,
        db=db,
        assignment_id=assignment_id,
        changes=payload.model_dump(exclude_unset=True),
    )


@router.get("/teacher/assignments")
def teacher_assignments(
    context=Depends(require_permission("teacher.assignments.manage")),
    db: Session = Depends(get_db),
):
    return _call(list_teacher_assignments, context=context, db=db)


@router.get("/teacher/assignments/{assignment_id}/submissions")
def teacher_assignment_submissions(
    assignment_id: UUID,
    context=Depends(require_permission("teacher.assignments.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        list_assignment_submissions,
        context=context,
        db=db,
        assignment_id=assignment_id,
    )


@router.post(
    "/teacher/assignments/{assignment_id}/submissions/{submission_id}/return"
)
def teacher_assignment_submission_return(
    assignment_id: UUID,
    submission_id: UUID,
    payload: AssignmentSubmissionReview,
    context=Depends(require_permission("teacher.assignments.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        return_assignment_submission,
        context=context,
        db=db,
        assignment_id=assignment_id,
        submission_id=submission_id,
        reason=payload.reason,
    )


@router.post("/teacher/resources", status_code=status.HTTP_201_CREATED)
def teacher_resource(
    payload: LearningResourceCreate,
    context=Depends(require_permission("teacher.resources.manage")),
    db: Session = Depends(get_db),
):
    data = payload.model_dump()
    data["resource_url"] = str(data["resource_url"])
    return _call(
        create_learning_resource,
        context=context,
        db=db,
        data=data,
    )


@router.get("/teacher/resources")
def teacher_resources(
    context=Depends(require_permission("teacher.resources.manage")),
    db: Session = Depends(get_db),
):
    return _call(list_teacher_resources, context=context, db=db)


@router.post("/teacher/marks", status_code=status.HTTP_201_CREATED)
def teacher_marks(
    payload: MarksEntryCreate,
    context=Depends(require_permission("teacher.marks.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        create_marks_entry,
        context=context,
        db=db,
        data=payload.model_dump(),
    )


@router.post("/teacher/marks/{marks_id}/submit")
def submit_teacher_marks(
    marks_id: UUID,
    context=Depends(require_permission("teacher.marks.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        submit_marks,
        context=context,
        db=db,
        marks_id=marks_id,
    )


@router.get("/teacher/marks")
def teacher_marks_list(
    context=Depends(require_permission("teacher.marks.manage")),
    db: Session = Depends(get_db),
):
    return _call(list_teacher_marks, context=context, db=db)


@router.post("/school/attendance/corrections/{correction_id}/approve")
def approve_correction(
    correction_id: UUID,
    payload: AttendanceCorrectionReview,
    context=Depends(require_permission("school.attendance.approve")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            review_attendance_correction(
                db,
                tenant_id=tenant_id,
                actor_id=actor.id,
                correction_id=correction_id,
                approve=True,
                reason=payload.reason,
            )
        )
    except Phase3Error as exc:
        raise _error(exc) from exc


@router.post("/school/attendance/corrections/{correction_id}/reject")
def reject_correction(
    correction_id: UUID,
    payload: AttendanceCorrectionReview,
    context=Depends(require_permission("school.attendance.approve")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            review_attendance_correction(
                db,
                tenant_id=tenant_id,
                actor_id=actor.id,
                correction_id=correction_id,
                approve=False,
                reason=payload.reason,
            )
        )
    except Phase3Error as exc:
        raise _error(exc) from exc


@router.post("/school/marks/{marks_id}/approve")
def approve_marks(
    marks_id: UUID,
    payload: MarksReview,
    context=Depends(require_permission("school.marks.approve")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            review_marks(
                db,
                tenant_id=tenant_id,
                actor_id=actor.id,
                marks_id=marks_id,
                approve=True,
                reason=payload.reason,
            )
        )
    except Phase3Error as exc:
        raise _error(exc) from exc


@router.post("/school/marks/{marks_id}/return")
def return_marks(
    marks_id: UUID,
    payload: MarksReview,
    context=Depends(require_permission("school.marks.approve")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            review_marks(
                db,
                tenant_id=tenant_id,
                actor_id=actor.id,
                marks_id=marks_id,
                approve=False,
                reason=payload.reason,
            )
        )
    except Phase3Error as exc:
        raise _error(exc) from exc


@router.get("/student/dashboard")
def student_dashboard(
    context=Depends(require_permission("student.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _call(get_student_dashboard, context=context, db=db)


@router.get("/student/profile")
def student_profile(
    context=Depends(require_permission("student.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _call(get_student_profile, context=context, db=db)


@router.post("/student/profile-change-requests", status_code=status.HTTP_201_CREATED)
def student_profile_change_request(
    payload: ProfileChangeRequestCreate,
    context=Depends(require_permission("student.dashboard.view")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            submit_profile_change_request(
                db,
                tenant_id=tenant_id,
                school_user_id=actor.id,
                requested_changes=payload.requested_changes,
                reason=payload.reason,
            )
        )
    except Phase3Error as exc:
        raise _error(exc) from exc


@router.get("/student/profile-change-requests")
def student_profile_change_requests(
    context=Depends(require_permission("student.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _call(list_profile_change_requests, context=context, db=db)


@router.post("/school/profile-change-requests/{request_id}/approve")
def approve_profile_change_request(
    request_id: UUID,
    payload: ProfileChangeReview,
    context=Depends(require_permission("school.students.manage")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            review_profile_change_request(
                db,
                tenant_id=tenant_id,
                actor_id=actor.id,
                request_id=request_id,
                approve=True,
                reason=payload.reason,
            )
        )
    except Phase3Error as exc:
        raise _error(exc) from exc


@router.post("/school/profile-change-requests/{request_id}/reject")
def reject_profile_change_request(
    request_id: UUID,
    payload: ProfileChangeReview,
    context=Depends(require_permission("school.students.manage")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            review_profile_change_request(
                db,
                tenant_id=tenant_id,
                actor_id=actor.id,
                request_id=request_id,
                approve=False,
                reason=payload.reason,
            )
        )
    except Phase3Error as exc:
        raise _error(exc) from exc


@router.get("/student/timetable")
def student_timetable(
    context=Depends(require_permission("student.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _call(get_student_timetable, context=context, db=db)


@router.get("/student/attendance")
def student_attendance(
    context=Depends(require_permission("student.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _call(get_student_attendance, context=context, db=db)


@router.get("/student/assignments")
def student_assignments(
    context=Depends(require_permission("student.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _call(get_student_assignments, context=context, db=db)


@router.post("/student/assignments/{assignment_id}/submit")
def student_assignment_submit(
    assignment_id: UUID,
    payload: AssignmentSubmissionCreate,
    context=Depends(require_permission("student.dashboard.view")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            submit_assignment(
                db,
                tenant_id=tenant_id,
                school_user_id=actor.id,
                assignment_id=assignment_id,
                submission_text=payload.submission_text,
                resource_url=str(payload.resource_url)
                if payload.resource_url
                else None,
            )
        )
    except Phase3Error as exc:
        raise _error(exc) from exc


@router.get("/student/resources")
def student_resources(
    context=Depends(require_permission("student.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _call(get_student_resources, context=context, db=db)


@router.get("/student/results")
def student_results(
    context=Depends(require_permission("student.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _call(get_student_results, context=context, db=db)


@router.get("/student/fee-status")
def student_fee_status(
    context=Depends(require_permission("student.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _call(get_student_fee_status, context=context, db=db)


@router.get("/student/transport")
def student_transport(
    context=Depends(require_permission("student.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _call(get_student_transport, context=context, db=db)


@router.get("/student/library")
def student_library(
    context=Depends(require_permission("student.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _call(get_student_library, context=context, db=db)


@router.get("/parent/children")
def parent_children(
    context=Depends(require_permission("parent.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _call(get_parent_children, context=context, db=db)


def _parent_call(service, *, student_id: UUID, context, db):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            service(
                db,
                tenant_id=tenant_id,
                school_user_id=actor.id,
                student_id=student_id,
            )
        )
    except Phase3Error as exc:
        raise _error(exc) from exc


@router.get("/parent/children/{student_id}/dashboard")
def parent_dashboard(
    student_id: UUID,
    context=Depends(require_permission("parent.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _parent_call(
        get_parent_child_dashboard,
        student_id=student_id,
        context=context,
        db=db,
    )


@router.get("/parent/children/{student_id}/attendance")
def parent_attendance(
    student_id: UUID,
    context=Depends(require_permission("parent.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _parent_call(
        get_parent_child_attendance,
        student_id=student_id,
        context=context,
        db=db,
    )


@router.get("/parent/children/{student_id}/results")
def parent_results(
    student_id: UUID,
    context=Depends(require_permission("parent.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _parent_call(
        get_parent_child_results,
        student_id=student_id,
        context=context,
        db=db,
    )


@router.get("/parent/children/{student_id}/assignments")
def parent_assignments(
    student_id: UUID,
    context=Depends(require_permission("parent.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _parent_call(
        get_parent_child_assignments,
        student_id=student_id,
        context=context,
        db=db,
    )


@router.get("/parent/children/{student_id}/timetable")
def parent_timetable(
    student_id: UUID,
    context=Depends(require_permission("parent.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _parent_call(
        get_parent_child_timetable,
        student_id=student_id,
        context=context,
        db=db,
    )


@router.get("/parent/children/{student_id}/fee-status")
def parent_fee_status(
    student_id: UUID,
    context=Depends(require_permission("parent.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _parent_call(
        get_parent_child_fee_status,
        student_id=student_id,
        context=context,
        db=db,
    )


@router.get("/parent/children/{student_id}/transport")
def parent_transport(
    student_id: UUID,
    context=Depends(require_permission("parent.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _parent_call(
        get_parent_child_transport,
        student_id=student_id,
        context=context,
        db=db,
    )


@router.get("/parent/children/{student_id}/library")
def parent_library(
    student_id: UUID,
    context=Depends(require_permission("parent.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _parent_call(
        get_parent_child_library,
        student_id=student_id,
        context=context,
        db=db,
    )


@router.get("/parent/children/{student_id}/notices")
def parent_notices(
    student_id: UUID,
    context=Depends(require_permission("parent.dashboard.view")),
    db: Session = Depends(get_db),
):
    return _parent_call(
        get_parent_child_notices,
        student_id=student_id,
        context=context,
        db=db,
    )


@router.post("/school/staff/{staff_id}/link-user")
def link_staff(
    staff_id: UUID,
    payload: AccountLinkCreate,
    context=Depends(require_permission("school.portal.accounts.manage")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            link_staff_user(
                db,
                tenant_id=tenant_id,
                actor_id=actor.id,
                staff_id=staff_id,
                school_user_id=payload.school_user_id,
            )
        )
    except Phase3Error as exc:
        raise _error(exc) from exc


@router.post("/school/students/{student_id}/link-user")
def link_student(
    student_id: UUID,
    payload: AccountLinkCreate,
    context=Depends(require_permission("school.portal.accounts.manage")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            link_student_user(
                db,
                tenant_id=tenant_id,
                actor_id=actor.id,
                student_id=student_id,
                school_user_id=payload.school_user_id,
            )
        )
    except Phase3Error as exc:
        raise _error(exc) from exc


@router.post("/school/guardians/{guardian_id}/link-user")
def link_guardian(
    guardian_id: UUID,
    payload: AccountLinkCreate,
    context=Depends(require_permission("school.portal.accounts.manage")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            link_guardian_user(
                db,
                tenant_id=tenant_id,
                actor_id=actor.id,
                guardian_id=guardian_id,
                school_user_id=payload.school_user_id,
            )
        )
    except Phase3Error as exc:
        raise _error(exc) from exc


@router.post("/school/guardians/{guardian_id}/verify")
def guardian_verify(
    guardian_id: UUID,
    context=Depends(require_permission("school.students.manage")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            verify_guardian(
                db,
                tenant_id=tenant_id,
                actor_id=actor.id,
                guardian_id=guardian_id,
            )
        )
    except Phase3Error as exc:
        raise _error(exc) from exc


@router.post("/school/guardian-links/{link_id}/verify")
def guardian_link_verify(
    link_id: UUID,
    context=Depends(require_permission("school.students.manage")),
    db: Session = Depends(get_db),
):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            verify_guardian_link(
                db,
                tenant_id=tenant_id,
                actor_id=actor.id,
                link_id=link_id,
            )
        )
    except Phase3Error as exc:
        raise _error(exc) from exc
