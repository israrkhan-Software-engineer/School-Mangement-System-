import enum
import uuid
from decimal import Decimal
from datetime import date, datetime

from sqlalchemy import (
    Date,
    DateTime,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class FeePlanFrequency(str, enum.Enum):
    ONE_TIME = "one_time"
    MONTHLY = "monthly"
    TERM = "term"
    ANNUAL = "annual"


class FinancialStatus(str, enum.Enum):
    DRAFT = "draft"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    ISSUED = "issued"
    PARTIAL = "partial"
    PAID = "paid"
    CANCELLED = "cancelled"
    CONFIRMED = "confirmed"
    REVERSED = "reversed"
    COMPLETED = "completed"
    CLOSED = "closed"
    OPEN = "open"
    MATCHED = "matched"


class PaymentMethod(str, enum.Enum):
    CASH = "cash"
    BANK_TRANSFER = "bank_transfer"
    ONLINE = "online"


class FeeHead(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "fee_heads"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_fee_heads_tenant_code"),
        UniqueConstraint("tenant_id", "id", name="uq_fee_heads_tenant_id"),
    )


class FeePlan(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "fee_plans"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    class_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    billing_frequency: Mapped[FeePlanFrequency] = mapped_column(
        Enum(FeePlanFrequency, native_enum=False, length=32), nullable=False
    )
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    grace_period_days: Mapped[int] = mapped_column(default=0, nullable=False)
    late_fee_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2, asdecimal=True), default=0, nullable=False
    )
    status: Mapped[FinancialStatus] = mapped_column(
        Enum(FinancialStatus, native_enum=False, length=32),
        default=FinancialStatus.DRAFT, nullable=False
    )
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_fee_plans_tenant_id"),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"],
            ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_fee_plan_year_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "class_id"],
            ["school_classes.tenant_id", "school_classes.id"],
            ondelete="SET NULL", name="fk_fee_plan_class_tenant",
        ),
    )


class FeePlanItem(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "fee_plan_items"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    fee_plan_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    fee_head_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2, asdecimal=True), nullable=False)
    due_offset_days: Mapped[int] = mapped_column(default=0, nullable=False)
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "fee_plan_id", "fee_head_id",
            name="uq_fee_plan_item",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "fee_plan_id"],
            ["fee_plans.tenant_id", "fee_plans.id"],
            ondelete="CASCADE", name="fk_fee_plan_item_plan_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "fee_head_id"],
            ["fee_heads.tenant_id", "fee_heads.id"],
            ondelete="CASCADE", name="fk_fee_plan_item_head_tenant",
        ),
    )


class StudentFeeAssignment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "student_fee_assignments"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    fee_plan_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[FinancialStatus] = mapped_column(
        Enum(FinancialStatus, native_enum=False, length=32),
        default=FinancialStatus.APPROVED, nullable=False
    )
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "id", name="uq_student_fee_assignments_tenant_id"
        ),
        UniqueConstraint(
            "tenant_id", "student_id", "fee_plan_id", "academic_year_id",
            name="uq_student_fee_assignment",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "student_id"],
            ["students.tenant_id", "students.id"],
            ondelete="CASCADE", name="fk_student_fee_student_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "fee_plan_id"],
            ["fee_plans.tenant_id", "fee_plans.id"],
            ondelete="CASCADE", name="fk_student_fee_plan_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"],
            ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_student_fee_year_tenant",
        ),
    )


class Invoice(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "invoices"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    invoice_number: Mapped[str] = mapped_column(String(100), nullable=False)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    fee_assignment_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    invoice_date: Mapped[date] = mapped_column(Date, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2, asdecimal=True), nullable=False)
    paid_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2, asdecimal=True), default=0, nullable=False)
    outstanding_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2, asdecimal=True), nullable=False)
    grace_period_days: Mapped[int] = mapped_column(default=0, nullable=False)
    late_fee_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2, asdecimal=True), default=0, nullable=False
    )
    late_fee_applied_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    status: Mapped[FinancialStatus] = mapped_column(
        Enum(FinancialStatus, native_enum=False, length=32),
        default=FinancialStatus.ISSUED, nullable=False
    )
    __table_args__ = (
        UniqueConstraint("tenant_id", "invoice_number", name="uq_invoice_number"),
        UniqueConstraint("tenant_id", "id", name="uq_invoices_tenant_id"),
        ForeignKeyConstraint(
            ["tenant_id", "student_id"],
            ["students.tenant_id", "students.id"],
            ondelete="CASCADE", name="fk_invoice_student_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"],
            ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_invoice_year_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "fee_assignment_id"],
            ["student_fee_assignments.tenant_id", "student_fee_assignments.id"],
            ondelete="CASCADE", name="fk_invoice_assignment_tenant",
        ),
    )


class InvoiceLine(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "invoice_lines"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    invoice_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    fee_head_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    description: Mapped[str] = mapped_column(String(300), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2, asdecimal=True), nullable=False)
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "invoice_id"],
            ["invoices.tenant_id", "invoices.id"],
            ondelete="CASCADE", name="fk_invoice_line_invoice_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "fee_head_id"],
            ["fee_heads.tenant_id", "fee_heads.id"],
            ondelete="CASCADE", name="fk_invoice_line_head_tenant",
        ),
    )


class Payment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "payments"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    invoice_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2, asdecimal=True), nullable=False)
    method: Mapped[PaymentMethod] = mapped_column(
        Enum(PaymentMethod, native_enum=False, length=32), nullable=False
    )
    reference: Mapped[str | None] = mapped_column(String(200), nullable=True)
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[FinancialStatus] = mapped_column(
        Enum(FinancialStatus, native_enum=False, length=32),
        default=FinancialStatus.CONFIRMED, nullable=False
    )
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_payments_tenant_id"),
        ForeignKeyConstraint(
            ["tenant_id", "invoice_id"],
            ["invoices.tenant_id", "invoices.id"],
            ondelete="CASCADE", name="fk_payment_invoice_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "recorded_by_user_id"],
            ["school_users.tenant_id", "school_users.id"],
            ondelete="CASCADE", name="fk_payment_actor_tenant",
        ),
    )


class Receipt(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "receipts"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    payment_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    receipt_number: Mapped[str] = mapped_column(String(100), nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "receipt_number", name="uq_receipt_number"),
        UniqueConstraint("tenant_id", "payment_id", name="uq_receipt_payment"),
        ForeignKeyConstraint(
            ["tenant_id", "payment_id"],
            ["payments.tenant_id", "payments.id"],
            ondelete="CASCADE", name="fk_receipt_payment_tenant",
        ),
    )


class Concession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "concessions"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    invoice_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2, asdecimal=True), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[FinancialStatus] = mapped_column(
        Enum(FinancialStatus, native_enum=False, length=32),
        default=FinancialStatus.PENDING, nullable=False
    )
    approved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "student_id"],
            ["students.tenant_id", "students.id"],
            ondelete="CASCADE", name="fk_concession_student_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "invoice_id"],
            ["invoices.tenant_id", "invoices.id"],
            ondelete="CASCADE", name="fk_concession_invoice_tenant",
        ),
    )


class Refund(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "refunds"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    payment_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2, asdecimal=True), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[FinancialStatus] = mapped_column(
        Enum(FinancialStatus, native_enum=False, length=32),
        default=FinancialStatus.PENDING, nullable=False
    )
    approved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "payment_id"],
            ["payments.tenant_id", "payments.id"],
            ondelete="CASCADE", name="fk_refund_payment_tenant",
        ),
    )


class Expense(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "expenses"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2, asdecimal=True), nullable=False)
    expense_date: Mapped[date] = mapped_column(Date, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    document_key: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    status: Mapped[FinancialStatus] = mapped_column(
        Enum(FinancialStatus, native_enum=False, length=32),
        default=FinancialStatus.PENDING, nullable=False
    )
    approved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)


class Reconciliation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "reconciliations"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    payment_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    external_reference: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[FinancialStatus] = mapped_column(
        Enum(FinancialStatus, native_enum=False, length=32),
        default=FinancialStatus.MATCHED, nullable=False
    )
    matched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "payment_id", "external_reference",
            name="uq_reconciliation",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "payment_id"],
            ["payments.tenant_id", "payments.id"],
            ondelete="CASCADE", name="fk_reconciliation_payment_tenant",
        ),
    )


class FinancialPeriod(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "financial_periods"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[FinancialStatus] = mapped_column(
        Enum(FinancialStatus, native_enum=False, length=32),
        default=FinancialStatus.OPEN, nullable=False
    )
    closed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    close_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "academic_year_id", "period_start", "period_end",
            name="uq_financial_period",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"],
            ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_financial_period_year_tenant",
        ),
    )
