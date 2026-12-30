from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.phase5_finance import (
    FeePlanFrequency,
    FinancialStatus,
    PaymentMethod,
)


class FeeHeadCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    category: str = Field(min_length=1, max_length=100)


class FeePlanCreate(BaseModel):
    academic_year_id: UUID
    class_id: UUID | None = None
    name: str = Field(min_length=1, max_length=200)
    billing_frequency: FeePlanFrequency
    effective_from: date
    effective_to: date | None = None
    grace_period_days: int = Field(default=0, ge=0, le=365)
    late_fee_amount: Decimal = Field(default=0, ge=0, decimal_places=2)


class FeePlanItemCreate(BaseModel):
    fee_head_id: UUID
    amount: Decimal = Field(gt=0, decimal_places=2)
    due_offset_days: int = Field(default=0, ge=0)


class StudentFeeAssignmentCreate(BaseModel):
    student_id: UUID
    fee_plan_id: UUID
    academic_year_id: UUID
    effective_from: date
    effective_to: date | None = None


class InvoiceCreate(BaseModel):
    student_id: UUID
    academic_year_id: UUID
    fee_assignment_id: UUID
    invoice_date: date
    due_date: date | None = None
    currency: str = Field(min_length=3, max_length=3)


class PaymentCreate(BaseModel):
    invoice_id: UUID
    amount: Decimal = Field(gt=0, decimal_places=2)
    method: PaymentMethod
    reference: str | None = Field(default=None, max_length=200)
    paid_at: datetime


class ConcessionCreate(BaseModel):
    student_id: UUID
    invoice_id: UUID | None = None
    amount: Decimal = Field(gt=0, decimal_places=2)
    reason: str = Field(min_length=3, max_length=4000)


class ApprovalRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)


class RefundCreate(BaseModel):
    payment_id: UUID
    amount: Decimal = Field(gt=0, decimal_places=2)
    reason: str = Field(min_length=3, max_length=4000)


class ExpenseCreate(BaseModel):
    category: str = Field(min_length=1, max_length=100)
    amount: Decimal = Field(gt=0, decimal_places=2)
    expense_date: date
    description: str = Field(min_length=1, max_length=4000)
    document_key: str | None = Field(default=None, max_length=1000)


class ReconciliationCreate(BaseModel):
    payment_id: UUID
    external_reference: str = Field(min_length=1, max_length=200)


class FinancialPeriodCreate(BaseModel):
    academic_year_id: UUID
    period_start: date
    period_end: date


class FeePlanApproval(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)


class FinancialPeriodClose(BaseModel):
    academic_year_id: UUID
    period_start: date
    period_end: date
    reason: str = Field(min_length=3, max_length=2000)
