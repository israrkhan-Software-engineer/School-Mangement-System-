import enum
import uuid
from decimal import Decimal
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class LeaveApplicationStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class StaffAttendanceStatus(str, enum.Enum):
    PRESENT = "present"
    ABSENT = "absent"
    LATE = "late"
    LEAVE = "leave"
    HALF_DAY = "half_day"


class PayrollStatus(str, enum.Enum):
    DRAFT = "draft"
    CALCULATED = "calculated"
    APPROVED = "approved"
    PAID = "paid"
    CANCELLED = "cancelled"


class HRDepartment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "hr_departments"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_hr_department_code"),
        UniqueConstraint("tenant_id", "id", name="uq_hr_department_tenant_id"),
    )


class HRDesignation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "hr_designations"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_hr_designation_code"),
        UniqueConstraint("tenant_id", "id", name="uq_hr_designation_tenant_id"),
    )


class EmploymentContract(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "employment_contracts"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    staff_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    department_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    designation_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    contract_type: Mapped[str] = mapped_column(String(100), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    base_salary: Mapped[Decimal] = mapped_column(Numeric(14, 2, asdecimal=True), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    __table_args__ = (
        CheckConstraint("base_salary >= 0", name="ck_contract_salary_nonnegative"),
        ForeignKeyConstraint(
            ["tenant_id", "staff_id"], ["staff.tenant_id", "staff.id"],
            ondelete="CASCADE", name="fk_contract_staff_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "department_id"], ["hr_departments.tenant_id", "hr_departments.id"],
            ondelete="SET NULL", name="fk_contract_department_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "designation_id"], ["hr_designations.tenant_id", "hr_designations.id"],
            ondelete="SET NULL", name="fk_contract_designation_tenant",
        ),
    )


class EmploymentDocument(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "employment_documents"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    staff_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    document_type: Mapped[str] = mapped_column(String(100), nullable=False)
    document_name: Mapped[str] = mapped_column(String(200), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(1000), nullable=False)
    is_restricted: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "staff_id"], ["staff.tenant_id", "staff.id"],
            ondelete="CASCADE", name="fk_employment_document_staff_tenant",
        ),
    )


class LeaveType(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "leave_types"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    is_paid: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    annual_limit: Mapped[int] = mapped_column(default=0, nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_leave_type_code"),
        UniqueConstraint("tenant_id", "id", name="uq_leave_type_tenant_id"),
    )


class LeaveBalance(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "leave_balances"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    staff_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    leave_type_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    opening_balance: Mapped[Decimal] = mapped_column(Numeric(7, 2, asdecimal=True), nullable=False)
    used_balance: Mapped[Decimal] = mapped_column(Numeric(7, 2, asdecimal=True), default=0, nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_leave_balance_tenant_id"),
        UniqueConstraint(
            "tenant_id", "staff_id", "leave_type_id", "academic_year_id",
            name="uq_leave_balance",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "staff_id"], ["staff.tenant_id", "staff.id"],
            ondelete="CASCADE", name="fk_leave_balance_staff_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "leave_type_id"], ["leave_types.tenant_id", "leave_types.id"],
            ondelete="CASCADE", name="fk_leave_balance_type_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"], ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_leave_balance_year_tenant",
        ),
    )


class LeaveApplication(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "leave_applications"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    staff_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    leave_type_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[LeaveApplicationStatus] = mapped_column(
        Enum(LeaveApplicationStatus, native_enum=False, length=32),
        default=LeaveApplicationStatus.PENDING, nullable=False
    )
    approved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "staff_id"], ["staff.tenant_id", "staff.id"],
            ondelete="CASCADE", name="fk_leave_application_staff_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "leave_type_id"], ["leave_types.tenant_id", "leave_types.id"],
            ondelete="CASCADE", name="fk_leave_application_type_tenant",
        ),
    )


class StaffAttendanceRecord(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "staff_attendance_records"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    staff_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    attendance_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[StaffAttendanceStatus] = mapped_column(
        Enum(StaffAttendanceStatus, native_enum=False, length=32), nullable=False
    )
    adjustment_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    adjusted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "staff_id", "attendance_date",
            name="uq_staff_attendance_day",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "staff_id"], ["staff.tenant_id", "staff.id"],
            ondelete="CASCADE", name="fk_staff_attendance_staff_tenant",
        ),
    )


class SalaryComponent(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "salary_components"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    component_type: Mapped[str] = mapped_column(String(20), nullable=False)
    is_taxable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_salary_component_code"),
        UniqueConstraint("tenant_id", "id", name="uq_salary_component_tenant_id"),
    )


class Payroll(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "payrolls"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    payroll_month: Mapped[str] = mapped_column(String(7), nullable=False)
    status: Mapped[PayrollStatus] = mapped_column(
        Enum(PayrollStatus, native_enum=False, length=32),
        default=PayrollStatus.DRAFT, nullable=False
    )
    prepared_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    approved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_payroll_tenant_id"),
        UniqueConstraint(
            "tenant_id", "academic_year_id", "payroll_month",
            name="uq_payroll_month",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"], ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_payroll_year_tenant",
        ),
    )


class Payslip(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "payslips"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    payroll_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    staff_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    gross_pay: Mapped[Decimal] = mapped_column(Numeric(14, 2, asdecimal=True), nullable=False)
    deductions: Mapped[Decimal] = mapped_column(Numeric(14, 2, asdecimal=True), nullable=False)
    net_pay: Mapped[Decimal] = mapped_column(Numeric(14, 2, asdecimal=True), nullable=False)
    component_breakdown: Mapped[dict] = mapped_column(JSON, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "payroll_id", "staff_id", name="uq_payslip"),
        ForeignKeyConstraint(
            ["tenant_id", "payroll_id"], ["payrolls.tenant_id", "payrolls.id"],
            ondelete="CASCADE", name="fk_payslip_payroll_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "staff_id"], ["staff.tenant_id", "staff.id"],
            ondelete="CASCADE", name="fk_payslip_staff_tenant",
        ),
    )
