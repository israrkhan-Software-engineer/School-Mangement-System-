from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.human_resources import (
    EmploymentContract,
    EmploymentDocument,
    HRDepartment,
    HRDesignation,
    LeaveApplication,
    LeaveApplicationStatus,
    LeaveBalance,
    LeaveType,
    Payroll,
    PayrollStatus,
    Payslip,
    SalaryComponent,
    StaffAttendanceRecord,
)
from app.models.school_academic import Staff, RecordStatus
from app.models.school_configuration import AcademicYear, AcademicYearStatus
from app.models.school_identity import SchoolUser
from app.services.audit import record_audit_event


class HRError(Exception):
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


def create_department(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    existing = db.scalar(select(HRDepartment).where(
        HRDepartment.tenant_id == tenant_id,
        HRDepartment.code == data["code"],
    ))
    if existing:
        raise HRError("Department code already exists")
    item = HRDepartment(tenant_id=tenant_id, **data)
    db.add(item)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="hr_department.created",
           target_type="hr_department", target_id=item.id)
    db.commit()
    db.refresh(item)
    return item


def create_designation(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    existing = db.scalar(select(HRDesignation).where(
        HRDesignation.tenant_id == tenant_id,
        HRDesignation.code == data["code"],
    ))
    if existing:
        raise HRError("Designation code already exists")
    item = HRDesignation(tenant_id=tenant_id, **data)
    db.add(item)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="hr_designation.created",
           target_type="hr_designation", target_id=item.id)
    db.commit()
    db.refresh(item)
    return item


def create_contract(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    staff = db.get(Staff, data["staff_id"])
    if staff is None or staff.tenant_id != tenant_id:
        raise HRError("Staff record not found")
    if data["end_date"] and data["end_date"] < data["start_date"]:
        raise HRError("Contract end date cannot precede start date")
    contract = EmploymentContract(tenant_id=tenant_id, **data)
    db.add(contract)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="employment_contract.created",
           target_type="employment_contract", target_id=contract.id)
    db.commit()
    db.refresh(contract)
    return contract


def create_employment_document(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    staff = db.get(Staff, data["staff_id"])
    if staff is None or staff.tenant_id != tenant_id:
        raise HRError("Staff record not found")
    document = EmploymentDocument(tenant_id=tenant_id, **data)
    db.add(document)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="employment_document.created",
           target_type="employment_document", target_id=document.id)
    db.commit()
    db.refresh(document)
    return document


def change_staff_lifecycle(db: Session, *, tenant_id: UUID, actor: SchoolUser,
                           staff_id: UUID, status: str, reason: str | None):
    staff = db.get(Staff, staff_id)
    if staff is None or staff.tenant_id != tenant_id:
        raise HRError("Staff record not found")
    allowed = {"active", "inactive", "archived"}
    if status not in allowed:
        raise HRError("Invalid staff lifecycle status")
    staff.status = {
        "active": RecordStatus.ACTIVE,
        "inactive": RecordStatus.INACTIVE,
        "archived": RecordStatus.ARCHIVED,
    }[status]
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="staff.lifecycle_changed",
           target_type="staff", target_id=staff.id,
           metadata={"status": status, "reason": reason})
    db.commit()
    db.refresh(staff)
    return staff


def create_leave_type(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    existing = db.scalar(select(LeaveType).where(
        LeaveType.tenant_id == tenant_id,
        LeaveType.code == data["code"],
    ))
    if existing:
        raise HRError("Leave type code already exists")
    item = LeaveType(tenant_id=tenant_id, **data)
    db.add(item)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="leave_type.created",
           target_type="leave_type", target_id=item.id)
    db.commit()
    db.refresh(item)
    return item


def create_leave_balance(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    staff = db.get(Staff, data["staff_id"])
    leave_type = db.get(LeaveType, data["leave_type_id"])
    if (
        staff is None or leave_type is None
        or staff.tenant_id != tenant_id
        or leave_type.tenant_id != tenant_id
    ):
        raise HRError("Staff or leave type not found")
    existing = db.scalar(select(LeaveBalance).where(
        LeaveBalance.tenant_id == tenant_id,
        LeaveBalance.staff_id == data["staff_id"],
        LeaveBalance.leave_type_id == data["leave_type_id"],
        LeaveBalance.academic_year_id == data["academic_year_id"],
    ))
    if existing:
        raise HRError("Leave balance already exists")
    balance = LeaveBalance(tenant_id=tenant_id, used_balance=0, **data)
    db.add(balance)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="leave_balance.created",
           target_type="leave_balance", target_id=balance.id)
    db.commit()
    db.refresh(balance)
    return balance


def apply_leave(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    staff = db.get(Staff, data["staff_id"])
    leave_type = db.get(LeaveType, data["leave_type_id"])
    if (
        staff is None or leave_type is None
        or staff.tenant_id != tenant_id
        or leave_type.tenant_id != tenant_id
    ):
        raise HRError("Staff or leave type not found")
    if data["end_date"] < data["start_date"]:
        raise HRError("Leave end date cannot precede start date")
    days = (data["end_date"] - data["start_date"]).days + 1
    active_year = db.scalar(
        select(AcademicYear).where(
            AcademicYear.tenant_id == tenant_id,
            AcademicYear.status == AcademicYearStatus.ACTIVE,
        )
    )
    if active_year is None:
        raise HRError("No academic year found")
    balance = db.scalar(select(LeaveBalance).where(
        LeaveBalance.tenant_id == tenant_id,
        LeaveBalance.staff_id == staff.id,
        LeaveBalance.leave_type_id == leave_type.id,
        LeaveBalance.academic_year_id == active_year.id,
    ))
    if balance is None:
        raise HRError("Leave balance not configured")
    remaining = _money(balance.opening_balance) - _money(balance.used_balance)
    if Decimal(days) > remaining:
        raise HRError("Insufficient leave balance")
    if leave_type.annual_limit and _money(balance.used_balance) + Decimal(days) > Decimal(leave_type.annual_limit):
        raise HRError("Leave exceeds annual limit")
    overlap = db.scalar(
        select(LeaveApplication).where(
            LeaveApplication.tenant_id == tenant_id,
            LeaveApplication.staff_id == staff.id,
            LeaveApplication.leave_type_id == leave_type.id,
            LeaveApplication.status.in_(
                [LeaveApplicationStatus.PENDING, LeaveApplicationStatus.APPROVED]
            ),
            LeaveApplication.start_date <= data["end_date"],
            LeaveApplication.end_date >= data["start_date"],
        ).with_for_update()
    )
    if overlap:
        raise HRError("Leave request overlaps an existing leave")
    application = LeaveApplication(
        tenant_id=tenant_id,
        status=LeaveApplicationStatus.PENDING,
        **data,
    )
    db.add(application)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="leave_application.created",
           target_type="leave_application", target_id=application.id)
    db.commit()
    db.refresh(application)
    return application


def review_leave(db: Session, *, tenant_id: UUID, actor: SchoolUser,
                 application_id: UUID, status: LeaveApplicationStatus,
                 reason: str | None):
    application = db.get(LeaveApplication, application_id)
    if application is None or application.tenant_id != tenant_id:
        raise HRError("Leave application not found")
    if application.status != LeaveApplicationStatus.PENDING:
        raise HRError("Leave application already reviewed")
    if status not in {LeaveApplicationStatus.APPROVED, LeaveApplicationStatus.REJECTED, LeaveApplicationStatus.CANCELLED}:
        raise HRError("Invalid leave status")
    application.status = status
    application.approved_by_user_id = actor.id
    application.approved_at = datetime.now(timezone.utc)
    if status == LeaveApplicationStatus.APPROVED:
        days = (application.end_date - application.start_date).days + 1
        active_year = db.scalar(
            select(AcademicYear).where(
                AcademicYear.tenant_id == tenant_id,
                AcademicYear.status == AcademicYearStatus.ACTIVE,
            )
        )
        balance = db.scalar(select(LeaveBalance).where(
            LeaveBalance.tenant_id == tenant_id,
            LeaveBalance.staff_id == application.staff_id,
            LeaveBalance.leave_type_id == application.leave_type_id,
            LeaveBalance.academic_year_id == active_year.id,
        ))
        if balance is None:
            raise HRError("Leave balance not found")
        balance.used_balance = _money(balance.used_balance) + Decimal(days)
        if _money(balance.used_balance) > _money(balance.opening_balance):
            raise HRError("Leave approval would create a negative leave balance")
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="leave_application.reviewed",
           target_type="leave_application", target_id=application.id,
           metadata={"status": status.value, "reason": reason})
    db.commit()
    db.refresh(application)
    return application


def record_staff_attendance(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    staff = db.get(Staff, data["staff_id"])
    if staff is None or staff.tenant_id != tenant_id:
        raise HRError("Staff record not found")
    existing = db.scalar(select(StaffAttendanceRecord).where(
        StaffAttendanceRecord.tenant_id == tenant_id,
        StaffAttendanceRecord.staff_id == data["staff_id"],
        StaffAttendanceRecord.attendance_date == data["attendance_date"],
    ))
    if existing:
        existing.status = data["status"]
        existing.adjustment_reason = data["adjustment_reason"]
        existing.adjusted_by_user_id = actor.id
        item = existing
    else:
        item = StaffAttendanceRecord(
            tenant_id=tenant_id,
            adjusted_by_user_id=actor.id,
            **data,
        )
        db.add(item)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="staff_attendance.recorded",
           target_type="staff_attendance", target_id=item.id)
    db.commit()
    db.refresh(item)
    return item


def create_salary_component(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    existing = db.scalar(select(SalaryComponent).where(
        SalaryComponent.tenant_id == tenant_id,
        SalaryComponent.code == data["code"],
    ))
    if existing:
        raise HRError("Salary component code already exists")
    item = SalaryComponent(tenant_id=tenant_id, **data)
    db.add(item)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="salary_component.created",
           target_type="salary_component", target_id=item.id)
    db.commit()
    db.refresh(item)
    return item


def prepare_payroll(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    existing = db.scalar(select(Payroll).where(
        Payroll.tenant_id == tenant_id,
        Payroll.academic_year_id == data["academic_year_id"],
        Payroll.payroll_month == data["payroll_month"],
    ))
    if existing:
        raise HRError("Payroll already exists for this month")
    payroll = Payroll(
        tenant_id=tenant_id,
        prepared_by_user_id=actor.id,
        status=PayrollStatus.DRAFT,
        **data,
    )
    db.add(payroll)
    db.flush()

    staff_members = db.scalars(select(Staff).where(
        Staff.tenant_id == tenant_id,
        Staff.status == RecordStatus.ACTIVE,
    )).all()
    for staff in staff_members:
        contract = db.scalar(select(EmploymentContract).where(
            EmploymentContract.tenant_id == tenant_id,
            EmploymentContract.staff_id == staff.id,
            EmploymentContract.status == "active",
        ))
        if contract is None:
            continue
        gross = _money(contract.base_salary)
        deductions = Decimal("0")
        unpaid_leave_days = 0
        for leave in db.scalars(
            select(LeaveApplication).where(
                LeaveApplication.tenant_id == tenant_id,
                LeaveApplication.staff_id == staff.id,
                LeaveApplication.status == LeaveApplicationStatus.APPROVED,
            )
        ).all():
            leave_type = db.get(LeaveType, leave.leave_type_id)
            if leave_type is not None and not leave_type.is_paid:
                if leave.start_date <= leave.end_date:
                    unpaid_leave_days += (leave.end_date - leave.start_date).days + 1
        if unpaid_leave_days:
            daily_rate = gross / Decimal("30")
            deductions = _money(daily_rate * Decimal(unpaid_leave_days))
        net_pay = max(Decimal("0"), gross - deductions)
        payslip = Payslip(
            tenant_id=tenant_id,
            payroll_id=payroll.id,
            staff_id=staff.id,
            gross_pay=gross,
            deductions=deductions,
            net_pay=net_pay,
            component_breakdown={
                "base_salary": str(gross),
                "unpaid_leave_days": str(unpaid_leave_days),
                "deductions": str(deductions),
            },
            generated_at=datetime.now(timezone.utc),
        )
        db.add(payslip)
    payroll.status = PayrollStatus.CALCULATED
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="payroll.prepared",
           target_type="payroll", target_id=payroll.id)
    db.commit()
    db.refresh(payroll)
    return payroll


def review_payroll(db: Session, *, tenant_id: UUID, actor: SchoolUser,
                   payroll_id: UUID, approve: bool):
    payroll = db.get(Payroll, payroll_id)
    if payroll is None or payroll.tenant_id != tenant_id:
        raise HRError("Payroll not found")
    if payroll.status not in {PayrollStatus.DRAFT, PayrollStatus.CALCULATED}:
        raise HRError("Payroll has already been reviewed")
    payroll.status = PayrollStatus.APPROVED if approve else PayrollStatus.CANCELLED
    payroll.approved_by_user_id = actor.id
    payroll.approved_at = datetime.now(timezone.utc)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="payroll.reviewed",
           target_type="payroll", target_id=payroll.id,
           metadata={"approved": approve})
    db.commit()
    db.refresh(payroll)
    return payroll


def hr_report(db: Session, *, tenant_id: UUID) -> dict:
    staff_members = db.scalars(select(Staff).where(Staff.tenant_id == tenant_id)).all()
    payrolls = db.scalars(select(Payroll).where(Payroll.tenant_id == tenant_id)).all()
    leaves = db.scalars(select(LeaveApplication).where(LeaveApplication.tenant_id == tenant_id)).all()
    return {
        "headcount": len(staff_members),
        "active_headcount": len([s for s in staff_members if s.status == RecordStatus.ACTIVE]),
        "pending_leave_count": len([l for l in leaves if l.status == LeaveApplicationStatus.PENDING]),
        "payroll_count": len(payrolls),
    }
