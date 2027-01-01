from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.human_resources import (
    LeaveApplicationStatus,
    PayrollStatus,
    StaffAttendanceStatus,
)


class DepartmentCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)


class DesignationCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)


class EmploymentContractCreate(BaseModel):
    staff_id: UUID
    department_id: UUID | None = None
    designation_id: UUID | None = None
    contract_type: str = Field(min_length=1, max_length=100)
    start_date: date
    end_date: date | None = None
    base_salary: Decimal = Field(ge=0)


class EmploymentDocumentCreate(BaseModel):
    staff_id: UUID
    document_type: str = Field(min_length=1, max_length=100)
    document_name: str = Field(min_length=1, max_length=200)
    storage_key: str = Field(min_length=1, max_length=1000)
    is_restricted: bool = True


class LeaveTypeCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    is_paid: bool = False
    annual_limit: int = Field(default=0, ge=0)


class LeaveBalanceCreate(BaseModel):
    staff_id: UUID
    leave_type_id: UUID
    academic_year_id: UUID
    opening_balance: Decimal = Field(ge=0)


class LeaveApplicationCreate(BaseModel):
    staff_id: UUID
    leave_type_id: UUID
    start_date: date
    end_date: date
    reason: str = Field(min_length=3, max_length=4000)


class LeaveReview(BaseModel):
    status: LeaveApplicationStatus
    reason: str | None = Field(default=None, max_length=2000)


class StaffAttendanceCreate(BaseModel):
    staff_id: UUID
    attendance_date: date
    status: StaffAttendanceStatus
    adjustment_reason: str | None = Field(default=None, max_length=2000)


class SalaryComponentCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    component_type: str = Field(pattern=r"^(earning|deduction)$")
    is_taxable: bool = True


class PayrollCreate(BaseModel):
    academic_year_id: UUID
    payroll_month: str = Field(pattern=r"^\d{4}-\d{2}$")


class PayrollReview(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)
