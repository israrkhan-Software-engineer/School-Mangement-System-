from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.encoders import jsonable_encoder
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_permission
from app.models.human_resources import (
    EmploymentContract,
    EmploymentDocument,
    HRDepartment,
    HRDesignation,
    LeaveApplication,
    LeaveBalance,
    LeaveType,
    Payroll,
    Payslip,
    SalaryComponent,
    StaffAttendanceRecord,
)
from app.schemas.human_resources import (
    DepartmentCreate,
    DesignationCreate,
    EmploymentContractCreate,
    EmploymentDocumentCreate,
    LeaveApplicationCreate,
    LeaveBalanceCreate,
    LeaveReview,
    LeaveTypeCreate,
    PayrollCreate,
    PayrollReview,
    SalaryComponentCreate,
    StaffAttendanceCreate,
)
from app.services.human_resources import (
    HRError,
    apply_leave,
    create_department,
    create_designation,
    create_contract,
    create_employment_document,
    create_leave_balance,
    create_leave_type,
    create_salary_component,
    change_staff_lifecycle,
    hr_report as build_hr_report,
    prepare_payroll,
    record_staff_attendance,
    review_leave,
    review_payroll,
)


router = APIRouter(prefix="/hr", tags=["hr"])


def _error(exc: HRError) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


def _call(service, *, context, db, **kwargs):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            service(db, tenant_id=tenant_id, actor=actor, **kwargs)
        )
    except HRError as exc:
        raise _error(exc) from exc


@router.post("/departments", status_code=status.HTTP_201_CREATED)
def department(
    payload: DepartmentCreate,
    context=Depends(require_permission("hr.departments.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_department, context=context, db=db, data=payload.model_dump())


@router.get("/departments")
def departments(
    context=Depends(require_permission("hr.departments.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(
        db.scalars(
            select(HRDepartment)
            .where(HRDepartment.tenant_id == tenant_id)
            .order_by(HRDepartment.name)
        ).all()
    )


@router.post("/designations", status_code=status.HTTP_201_CREATED)
def designation(
    payload: DesignationCreate,
    context=Depends(require_permission("hr.designations.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_designation, context=context, db=db, data=payload.model_dump())


@router.get("/designations")
def designations(
    context=Depends(require_permission("hr.designations.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(
        db.scalars(
            select(HRDesignation)
            .where(HRDesignation.tenant_id == tenant_id)
            .order_by(HRDesignation.name)
        ).all()
    )


@router.post("/contracts", status_code=status.HTTP_201_CREATED)
def contract(
    payload: EmploymentContractCreate,
    context=Depends(require_permission("hr.contracts.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_contract, context=context, db=db, data=payload.model_dump())


@router.post("/documents", status_code=status.HTTP_201_CREATED)
def employment_document(
    payload: EmploymentDocumentCreate,
    context=Depends(require_permission("hr.documents.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        create_employment_document,
        context=context,
        db=db,
        data=payload.model_dump(),
    )


@router.post("/staff/{staff_id}/lifecycle")
def staff_lifecycle(
    staff_id: UUID,
    status: str,
    reason: str | None = None,
    context=Depends(require_permission("hr.employees.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        change_staff_lifecycle,
        context=context,
        db=db,
        staff_id=staff_id,
        status=status,
        reason=reason,
    )


@router.post("/leave-types", status_code=status.HTTP_201_CREATED)
def leave_type(
    payload: LeaveTypeCreate,
    context=Depends(require_permission("hr.leave.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_leave_type, context=context, db=db, data=payload.model_dump())


@router.post("/leave-balances", status_code=status.HTTP_201_CREATED)
def leave_balance(
    payload: LeaveBalanceCreate,
    context=Depends(require_permission("hr.leave.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_leave_balance, context=context, db=db, data=payload.model_dump())


@router.post("/leave-applications", status_code=status.HTTP_201_CREATED)
def leave_application(
    payload: LeaveApplicationCreate,
    context=Depends(require_permission("hr.leave.manage")),
    db: Session = Depends(get_db),
):
    return _call(apply_leave, context=context, db=db, data=payload.model_dump())


@router.post("/leave-applications/{application_id}/approve")
def leave_approve(
    application_id: UUID,
    payload: LeaveReview,
    context=Depends(require_permission("hr.leave.approve")),
    db: Session = Depends(get_db),
):
    return _call(
        review_leave,
        context=context,
        db=db,
        application_id=application_id,
        status=payload.status,
        reason=payload.reason,
    )


@router.post("/staff-attendance", status_code=status.HTTP_201_CREATED)
def staff_attendance(
    payload: StaffAttendanceCreate,
    context=Depends(require_permission("hr.attendance.manage")),
    db: Session = Depends(get_db),
):
    return _call(record_staff_attendance, context=context, db=db, data=payload.model_dump())


@router.post("/salary-components", status_code=status.HTTP_201_CREATED)
def salary_component(
    payload: SalaryComponentCreate,
    context=Depends(require_permission("hr.payroll.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_salary_component, context=context, db=db, data=payload.model_dump())


@router.post("/payroll", status_code=status.HTTP_201_CREATED)
def payroll(
    payload: PayrollCreate,
    context=Depends(require_permission("hr.payroll.manage")),
    db: Session = Depends(get_db),
):
    return _call(prepare_payroll, context=context, db=db, data=payload.model_dump())


@router.post("/payroll/{payroll_id}/approve")
def payroll_approve(
    payroll_id: UUID,
    payload: PayrollReview,
    context=Depends(require_permission("hr.payroll.approve")),
    db: Session = Depends(get_db),
):
    return _call(
        review_payroll,
        context=context,
        db=db,
        payroll_id=payroll_id,
        approve=True,
    )


@router.post("/payroll/{payroll_id}/cancel")
def payroll_cancel(
    payroll_id: UUID,
    payload: PayrollReview,
    context=Depends(require_permission("hr.payroll.approve")),
    db: Session = Depends(get_db),
):
    return _call(
        review_payroll,
        context=context,
        db=db,
        payroll_id=payroll_id,
        approve=False,
    )


@router.get("/report")
def hr_report(
    context=Depends(require_permission("hr.reports.view")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return build_hr_report(db, tenant_id=tenant_id)


@router.get("/contracts")
def contracts(
    context=Depends(require_permission("hr.contracts.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(db.scalars(
        select(EmploymentContract).where(EmploymentContract.tenant_id == tenant_id)
    ).all())


@router.get("/leave-applications")
def leave_applications(
    context=Depends(require_permission("hr.leave.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(db.scalars(
        select(LeaveApplication).where(LeaveApplication.tenant_id == tenant_id)
    ).all())


@router.get("/staff-attendance")
def staff_attendance_list(
    context=Depends(require_permission("hr.attendance.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(db.scalars(
        select(StaffAttendanceRecord).where(StaffAttendanceRecord.tenant_id == tenant_id)
    ).all())


@router.get("/payslips")
def payslips(
    context=Depends(require_permission("hr.payroll.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(db.scalars(
        select(Payslip).where(Payslip.tenant_id == tenant_id)
    ).all())
