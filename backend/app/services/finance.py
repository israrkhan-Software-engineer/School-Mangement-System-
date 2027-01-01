from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.finance import (
    Concession,
    Expense,
    FeeHead,
    FeePlan,
    FeePlanItem,
    FinancialPeriod,
    FinancialStatus,
    Invoice,
    InvoiceLine,
    Payment,
    Receipt,
    Reconciliation,
    Refund,
    StudentFeeAssignment,
)
from app.models.school_academic import Student
from app.models.school_configuration import AcademicYear
from app.models.school_identity import SchoolUser
from app.models.portals import FeeStatus, StudentFeeStatus
from app.models.audit import AuditEvent
from app.services.audit import record_audit_event
from app.config import settings


class FinanceError(Exception):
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


def _list(db: Session, *, model, tenant_id: UUID):
    return db.scalars(
        select(model)
        .where(model.tenant_id == tenant_id)
        .order_by(model.created_at.desc())
    ).all()


def _require_maker_checker(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    action: str,
    target_type: str,
    target_id: UUID,
) -> None:
    created = db.scalar(
        select(AuditEvent).where(
            AuditEvent.tenant_id == tenant_id,
            AuditEvent.action == action,
            AuditEvent.target_type == target_type,
            AuditEvent.target_id == str(target_id),
        )
    )
    if settings.app_env == "production" and created and created.actor_id == actor.id:
        raise FinanceError("Maker-checker separation requires a different reviewer")


def _assert_posting_period_open(db: Session, *, tenant_id: UUID, posting_date: date) -> None:
    closed = db.scalar(
        select(FinancialPeriod)
        .where(
            FinancialPeriod.tenant_id == tenant_id,
            FinancialPeriod.status == FinancialStatus.CLOSED,
            FinancialPeriod.period_start <= posting_date,
            FinancialPeriod.period_end >= posting_date,
        )
        .with_for_update()
    )
    if closed:
        raise FinanceError("Financial posting period is closed")


def create_fee_head(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    existing = db.scalar(select(FeeHead).where(
        FeeHead.tenant_id == tenant_id,
        FeeHead.code == data["code"],
    ))
    if existing:
        raise FinanceError("Fee head code already exists")
    item = FeeHead(tenant_id=tenant_id, **data)
    db.add(item)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="fee_head.created",
           target_type="fee_head", target_id=item.id)
    db.commit()
    db.refresh(item)
    return item


def create_fee_plan(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    if data["effective_to"] and data["effective_to"] < data["effective_from"]:
        raise FinanceError("Fee plan end date cannot precede start date")
    plan = FeePlan(tenant_id=tenant_id, **data)
    db.add(plan)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="fee_plan.created",
           target_type="fee_plan", target_id=plan.id)
    db.commit()
    db.refresh(plan)
    return plan


def approve_fee_plan(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    plan_id: UUID,
    approve: bool,
):
    plan = db.get(FeePlan, plan_id)
    if plan is None or plan.tenant_id != tenant_id:
        raise FinanceError("Fee plan not found")
    _require_maker_checker(db, tenant_id=tenant_id, actor=actor, action="fee_plan.created", target_type="fee_plan", target_id=plan.id)
    if plan.status != FinancialStatus.DRAFT:
        raise FinanceError("Fee plan has already been reviewed")
    plan.status = (
        FinancialStatus.APPROVED
        if approve
        else FinancialStatus.REJECTED
    )
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="fee_plan.reviewed",
        target_type="fee_plan",
        target_id=plan.id,
        metadata={"approved": approve},
    )
    db.commit()
    db.refresh(plan)
    return plan


def add_fee_plan_item(db: Session, *, tenant_id: UUID, actor: SchoolUser,
                      plan_id: UUID, data: dict):
    plan = db.get(FeePlan, plan_id)
    if plan is None or plan.tenant_id != tenant_id:
        raise FinanceError("Fee plan not found")
    item = FeePlanItem(tenant_id=tenant_id, fee_plan_id=plan.id, **data)
    db.add(item)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="fee_plan_item.created",
           target_type="fee_plan_item", target_id=item.id)
    db.commit()
    db.refresh(item)
    return item


def assign_fee_plan(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    student = db.get(Student, data["student_id"])
    plan = db.get(FeePlan, data["fee_plan_id"])
    if (
        student is None or plan is None
        or student.tenant_id != tenant_id
        or plan.tenant_id != tenant_id
    ):
        raise FinanceError("Student or fee plan not found")
    if plan.status != FinancialStatus.APPROVED:
        raise FinanceError("Fee plan is not approved")
    if plan.academic_year_id != data["academic_year_id"]:
        raise FinanceError("Fee plan academic year does not match")
    if data["effective_to"] and data["effective_to"] < data["effective_from"]:
        raise FinanceError("Assignment end date cannot precede start date")
    assignment = StudentFeeAssignment(tenant_id=tenant_id, **data)
    db.add(assignment)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id,
           action="student_fee_assignment.created",
           target_type="student_fee_assignment", target_id=assignment.id)
    db.commit()
    db.refresh(assignment)
    return assignment


def generate_invoice(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    _assert_posting_period_open(
        db,
        tenant_id=tenant_id,
        posting_date=data["invoice_date"],
    )
    assignment = db.get(StudentFeeAssignment, data["fee_assignment_id"])
    if (
        assignment is None
        or assignment.tenant_id != tenant_id
        or assignment.student_id != data["student_id"]
        or assignment.academic_year_id != data["academic_year_id"]
    ):
        raise FinanceError("Student fee assignment not found")
    plan = db.get(FeePlan, assignment.fee_plan_id)
    if plan is None or plan.tenant_id != tenant_id:
        raise FinanceError("Fee plan not found")
    if plan.status != FinancialStatus.APPROVED:
        raise FinanceError("Fee plan is not approved")
    items = db.scalars(select(FeePlanItem).where(
        FeePlanItem.tenant_id == tenant_id,
        FeePlanItem.fee_plan_id == assignment.fee_plan_id,
    )).all()
    if not items:
        raise FinanceError("Fee plan has no items")
    invoice_data = dict(data)
    supplied_due_date = invoice_data.pop("due_date")
    due_date = supplied_due_date
    if due_date is None:
        due_date = invoice_data["invoice_date"] + timedelta(
            days=max(item.due_offset_days for item in items)
        )
    if due_date < invoice_data["invoice_date"]:
        raise FinanceError("Invoice due date cannot precede invoice date")
    total = sum((_money(item.amount) for item in items), Decimal("0"))
    invoice = Invoice(
        tenant_id=tenant_id,
        invoice_number=f"INV-{uuid4().hex[:12].upper()}",
        total_amount=total,
        paid_amount=Decimal("0"),
        outstanding_amount=total,
        grace_period_days=plan.grace_period_days,
        late_fee_amount=plan.late_fee_amount,
        due_date=due_date,
        **invoice_data,
    )
    db.add(invoice)
    db.flush()
    for item in items:
        db.add(InvoiceLine(
            tenant_id=tenant_id,
            invoice_id=invoice.id,
            fee_head_id=item.fee_head_id,
            description=f"Fee {item.fee_head_id}",
            amount=item.amount,
        ))
    fee_status = db.scalar(
        select(StudentFeeStatus).where(
            StudentFeeStatus.tenant_id == tenant_id,
            StudentFeeStatus.student_id == invoice.student_id,
            StudentFeeStatus.academic_year_id == invoice.academic_year_id,
            StudentFeeStatus.invoice_number == invoice.invoice_number,
        )
    )
    if fee_status is None:
        db.add(StudentFeeStatus(
            tenant_id=tenant_id,
            student_id=invoice.student_id,
            academic_year_id=invoice.academic_year_id,
            invoice_number=invoice.invoice_number,
            status=FeeStatus.UNPAID,
            outstanding_amount=total,
            currency=invoice.currency,
            due_at=datetime.combine(due_date, time.max),
        ))
    _audit(db, actor=actor, tenant_id=tenant_id, action="invoice.generated",
           target_type="invoice", target_id=invoice.id,
           metadata={"invoice_number": invoice.invoice_number})
    db.commit()
    db.refresh(invoice)
    return invoice


def apply_late_fee(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    invoice_id: UUID,
) -> Invoice:
    invoice = db.get(Invoice, invoice_id)
    if invoice is None or invoice.tenant_id != tenant_id:
        raise FinanceError("Invoice not found")
    if invoice.late_fee_applied_at is not None:
        raise FinanceError("Late fee has already been applied")
    if invoice.status == FinancialStatus.PAID:
        raise FinanceError("Late fee cannot be applied to a paid invoice")
    late_fee = _money(invoice.late_fee_amount)
    if late_fee <= 0:
        raise FinanceError("Invoice has no configured late fee")
    grace_end = invoice.due_date + timedelta(days=invoice.grace_period_days)
    now = datetime.now(timezone.utc)
    if now.date() <= grace_end:
        raise FinanceError("Late fee grace period has not ended")

    invoice.late_fee_applied_at = now
    invoice.total_amount = _money(invoice.total_amount) + late_fee
    invoice.outstanding_amount = _money(invoice.outstanding_amount) + late_fee
    invoice.status = FinancialStatus.PARTIAL
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="invoice.late_fee_applied",
        target_type="invoice",
        target_id=invoice.id,
        metadata={"late_fee_amount": str(late_fee)},
    )
    db.commit()
    db.refresh(invoice)
    return invoice


def record_payment(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    posting_date = data["paid_at"].date() if isinstance(data["paid_at"], datetime) else data["paid_at"]
    _assert_posting_period_open(
        db,
        tenant_id=tenant_id,
        posting_date=posting_date,
    )
    invoice = db.scalar(
        select(Invoice)
        .where(Invoice.tenant_id == tenant_id, Invoice.id == data["invoice_id"])
        .with_for_update()
    )
    if invoice is None or invoice.tenant_id != tenant_id:
        raise FinanceError("Invoice not found")
    amount = _money(data["amount"])
    outstanding = _money(invoice.outstanding_amount)
    if amount > outstanding:
        raise FinanceError("Payment exceeds outstanding balance")
    payment_data = dict(data)
    payment_data.pop("amount")
    payment = Payment(
        tenant_id=tenant_id,
        recorded_by_user_id=actor.id,
        amount=amount,
        **payment_data,
    )
    db.add(payment)
    db.flush()
    invoice.paid_amount = _money(invoice.paid_amount) + amount
    invoice.outstanding_amount = outstanding - amount
    invoice.status = (
        FinancialStatus.PAID
        if invoice.outstanding_amount == 0
        else FinancialStatus.PARTIAL
    )
    fee_status = db.scalar(
        select(StudentFeeStatus).where(
            StudentFeeStatus.tenant_id == tenant_id,
            StudentFeeStatus.student_id == invoice.student_id,
            StudentFeeStatus.academic_year_id == invoice.academic_year_id,
            StudentFeeStatus.invoice_number == invoice.invoice_number,
        )
    )
    if fee_status is not None:
        fee_status.outstanding_amount = invoice.outstanding_amount
        fee_status.status = (
            FeeStatus.PAID
            if invoice.outstanding_amount == 0
            else FeeStatus.PARTIAL
        )
    receipt = Receipt(
        tenant_id=tenant_id,
        payment_id=payment.id,
        receipt_number=f"RCT-{uuid4().hex[:12].upper()}",
        issued_at=datetime.now(timezone.utc),
    )
    db.add(receipt)
    _audit(db, actor=actor, tenant_id=tenant_id, action="payment.recorded",
           target_type="payment", target_id=payment.id)
    db.commit()
    db.refresh(payment)
    return payment


def approve_concession(db: Session, *, tenant_id: UUID, actor: SchoolUser,
                       concession_id: UUID, approve: bool):
    concession = db.get(Concession, concession_id)
    if concession is None or concession.tenant_id != tenant_id:
        raise FinanceError("Concession not found")
    _require_maker_checker(db, tenant_id=tenant_id, actor=actor, action="concession.created", target_type="concession", target_id=concession.id)
    if concession.status != FinancialStatus.PENDING:
        raise FinanceError("Concession has already been reviewed")
    concession.status = FinancialStatus.APPROVED if approve else FinancialStatus.REJECTED
    concession.approved_by_user_id = actor.id
    if approve and concession.invoice_id:
        invoice = db.get(Invoice, concession.invoice_id)
        if (
            invoice is None
            or invoice.tenant_id != tenant_id
            or invoice.student_id != concession.student_id
        ):
            raise FinanceError("Concession invoice is invalid")
        amount = _money(concession.amount)
        outstanding = _money(invoice.outstanding_amount)
        if amount > outstanding:
            raise FinanceError("Concession exceeds invoice outstanding balance")
        invoice.outstanding_amount = outstanding - amount
        invoice.status = (
            FinancialStatus.PAID
            if invoice.outstanding_amount == 0
            else FinancialStatus.PARTIAL
        )
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id,
           action="concession.reviewed", target_type="concession",
           target_id=concession.id, metadata={"approved": approve})
    db.commit()
    db.refresh(concession)
    return concession


def create_concession(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    student = db.get(Student, data["student_id"])
    if student is None or student.tenant_id != tenant_id:
        raise FinanceError("Student not found")
    if data["invoice_id"]:
        invoice = db.get(Invoice, data["invoice_id"])
        if (
            invoice is None
            or invoice.tenant_id != tenant_id
            or invoice.student_id != data["student_id"]
        ):
            raise FinanceError("Invoice not found")
        if _money(data["amount"]) > _money(invoice.outstanding_amount):
            raise FinanceError("Concession exceeds invoice outstanding balance")
    concession = Concession(tenant_id=tenant_id, **data)
    db.add(concession)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id,
           action="concession.created", target_type="concession",
           target_id=concession.id)
    db.commit()
    db.refresh(concession)
    return concession


def create_refund(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    payment = db.scalar(
        select(Payment)
        .where(Payment.tenant_id == tenant_id, Payment.id == data["payment_id"])
        .with_for_update()
    )
    if payment is None or payment.tenant_id != tenant_id:
        raise FinanceError("Payment not found")
    _assert_posting_period_open(
        db,
        tenant_id=tenant_id,
        posting_date=payment.paid_at.date(),
    )
    if _money(data["amount"]) > _money(payment.amount):
        raise FinanceError("Refund exceeds payment")
    if payment.status == FinancialStatus.REVERSED:
        raise FinanceError("Payment has already been reversed")
    prior_refunds = db.scalars(
        select(Refund).where(
            Refund.tenant_id == tenant_id,
            Refund.payment_id == payment.id,
            Refund.status.in_(
                [FinancialStatus.PENDING, FinancialStatus.COMPLETED]
            ),
        )
    ).all()
    refunded = sum((_money(item.amount) for item in prior_refunds), Decimal("0"))
    if refunded + _money(data["amount"]) > _money(payment.amount):
        raise FinanceError("Refunds exceed payment")
    refund = Refund(tenant_id=tenant_id, **data)
    db.add(refund)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="refund.created",
           target_type="refund", target_id=refund.id)
    db.commit()
    db.refresh(refund)
    return refund


def approve_refund(db: Session, *, tenant_id: UUID, actor: SchoolUser,
                   refund_id: UUID, approve: bool):
    refund = db.get(Refund, refund_id)
    if refund is None or refund.tenant_id != tenant_id:
        raise FinanceError("Refund not found")
    _require_maker_checker(db, tenant_id=tenant_id, actor=actor, action="refund.created", target_type="refund", target_id=refund.id)
    if refund.status != FinancialStatus.PENDING:
        raise FinanceError("Refund has already been reviewed")
    refund.status = FinancialStatus.COMPLETED if approve else FinancialStatus.REJECTED
    refund.approved_by_user_id = actor.id
    if approve:
        refund.completed_at = datetime.now(timezone.utc)
        payment = db.get(Payment, refund.payment_id)
        invoice = db.get(Invoice, payment.invoice_id)
        refund_amount = _money(refund.amount)
        invoice.paid_amount = max(
            Decimal("0"),
            _money(invoice.paid_amount) - refund_amount,
        )
        invoice.outstanding_amount = _money(invoice.outstanding_amount) + refund_amount
        invoice.status = (
            FinancialStatus.PAID
            if invoice.outstanding_amount == 0
            else FinancialStatus.PARTIAL
        )
        fee_status = db.scalar(
            select(StudentFeeStatus).where(
                StudentFeeStatus.tenant_id == tenant_id,
                StudentFeeStatus.student_id == invoice.student_id,
                StudentFeeStatus.academic_year_id == invoice.academic_year_id,
                StudentFeeStatus.invoice_number == invoice.invoice_number,
            )
        )
        if fee_status is not None:
            fee_status.outstanding_amount = invoice.outstanding_amount
            fee_status.status = (
                FeeStatus.PAID
                if invoice.outstanding_amount == 0
                else FeeStatus.PARTIAL
            )
        approved_refunds = db.scalars(
            select(Refund).where(
                Refund.tenant_id == tenant_id,
                Refund.payment_id == payment.id,
                Refund.status == FinancialStatus.COMPLETED,
                Refund.id != refund.id,
            )
        ).all()
        refunded_total = sum(
            (_money(item.amount) for item in approved_refunds),
            Decimal("0"),
        )
        payment.status = (
            FinancialStatus.REVERSED
            if refunded_total + refund_amount >= _money(payment.amount)
            else FinancialStatus.CONFIRMED
        )
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="refund.reviewed",
           target_type="refund", target_id=refund.id,
           metadata={"approved": approve})
    db.commit()
    db.refresh(refund)
    return refund


def create_expense(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    _assert_posting_period_open(
        db,
        tenant_id=tenant_id,
        posting_date=data["expense_date"],
    )
    expense = Expense(tenant_id=tenant_id, **data)
    db.add(expense)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="expense.created",
           target_type="expense", target_id=expense.id)
    db.commit()
    db.refresh(expense)
    return expense


def approve_expense(
    db: Session,
    *,
    tenant_id: UUID,
    actor: SchoolUser,
    expense_id: UUID,
    approve: bool,
):
    expense = db.get(Expense, expense_id)
    if expense is None or expense.tenant_id != tenant_id:
        raise FinanceError("Expense not found")
    _require_maker_checker(db, tenant_id=tenant_id, actor=actor, action="expense.created", target_type="expense", target_id=expense.id)
    if expense.status != FinancialStatus.PENDING:
        raise FinanceError("Expense has already been reviewed")
    expense.status = (
        FinancialStatus.APPROVED
        if approve
        else FinancialStatus.REJECTED
    )
    expense.approved_by_user_id = actor.id
    db.flush()
    _audit(
        db,
        actor=actor,
        tenant_id=tenant_id,
        action="expense.reviewed",
        target_type="expense",
        target_id=expense.id,
        metadata={"approved": approve},
    )
    db.commit()
    db.refresh(expense)
    return expense


def reconcile_payment(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    payment = db.get(Payment, data["payment_id"])
    if payment is None or payment.tenant_id != tenant_id:
        raise FinanceError("Payment not found")
    existing = db.scalar(
        select(Reconciliation).where(
            Reconciliation.tenant_id == tenant_id,
            Reconciliation.payment_id == payment.id,
            Reconciliation.external_reference == data["external_reference"],
        )
    )
    if existing:
        raise FinanceError("Reconciliation already exists")
    reconciliation = Reconciliation(
        tenant_id=tenant_id,
        matched_at=datetime.now(timezone.utc),
        **data,
    )
    db.add(reconciliation)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id,
           action="payment.reconciled", target_type="reconciliation",
           target_id=reconciliation.id)
    db.commit()
    db.refresh(reconciliation)
    return reconciliation


def close_period(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    if data["period_end"] < data["period_start"]:
        raise FinanceError("Financial period end cannot precede start")
    year = db.get(AcademicYear, data["academic_year_id"])
    if year is None or year.tenant_id != tenant_id:
        raise FinanceError("Academic year not found")
    if (
        data["period_start"] < year.start_date
        or data["period_end"] > year.end_date
    ):
        raise FinanceError("Financial period must fall within academic year")
    overlapping = db.scalar(
        select(FinancialPeriod).where(
            FinancialPeriod.tenant_id == tenant_id,
            FinancialPeriod.status == FinancialStatus.CLOSED,
            FinancialPeriod.period_start <= data["period_end"],
            FinancialPeriod.period_end >= data["period_start"],
        )
    )
    if overlapping:
        raise FinanceError("Financial period overlaps a closed period")
    period = FinancialPeriod(tenant_id=tenant_id, **data)
    db.add(period)
    db.flush()
    period.status = FinancialStatus.CLOSED
    period.closed_by_user_id = actor.id
    period.closed_at = datetime.now(timezone.utc)
    _audit(db, actor=actor, tenant_id=tenant_id,
           action="financial_period.closed", target_type="financial_period",
           target_id=period.id)
    db.commit()
    db.refresh(period)
    return period


def financial_report(
    db: Session,
    *,
    tenant_id: UUID,
    from_date: date | None = None,
    to_date: date | None = None,
) -> dict:
    invoice_query = select(func.coalesce(func.sum(Invoice.total_amount), 0),
                            func.coalesce(func.sum(Invoice.outstanding_amount), 0),
                            func.count(Invoice.id)).where(Invoice.tenant_id == tenant_id)
    payment_query = select(func.coalesce(func.sum(Payment.amount), 0),
                           func.count(Payment.id)).where(Payment.tenant_id == tenant_id)
    expense_query = select(func.coalesce(func.sum(Expense.amount), 0)).where(
        Expense.tenant_id == tenant_id,
        Expense.status == FinancialStatus.APPROVED,
    )
    concession_query = select(func.coalesce(func.sum(Concession.amount), 0)).where(
        Concession.tenant_id == tenant_id,
        Concession.status == FinancialStatus.APPROVED,
    )
    refund_query = select(func.coalesce(func.sum(Refund.amount), 0)).where(
        Refund.tenant_id == tenant_id,
        Refund.status == FinancialStatus.COMPLETED,
    )
    if from_date:
        invoice_query = invoice_query.where(Invoice.invoice_date >= from_date)
        payment_query = payment_query.where(
            Payment.paid_at >= datetime.combine(from_date, time.min)
        )
        expense_query = expense_query.where(Expense.expense_date >= from_date)
    if to_date:
        invoice_query = invoice_query.where(Invoice.invoice_date <= to_date)
        payment_query = payment_query.where(
            Payment.paid_at <= datetime.combine(to_date, time.max)
        )
        expense_query = expense_query.where(Expense.expense_date <= to_date)

    invoice_row = db.execute(invoice_query).one()
    payment_row = db.execute(payment_query).one()
    expense_row = db.execute(expense_query).one()
    concession_row = db.execute(concession_query).one()
    refund_row = db.execute(refund_query).one()
    paid_total = _money(payment_row[0])
    refund_total = _money(refund_row[0])
    return {
        "invoice_total": _money(invoice_row[0]),
        "paid_total": paid_total,
        "outstanding_total": _money(invoice_row[1]),
        "payment_count": int(payment_row[1]),
        "expense_total": _money(expense_row[0]),
        "concession_total": _money(concession_row[0]),
        "refund_total": refund_total,
        "net_collection": paid_total - refund_total,
    }


def list_fee_heads(db: Session, *, tenant_id: UUID):
    return _list(db, model=FeeHead, tenant_id=tenant_id)


def list_fee_plans(db: Session, *, tenant_id: UUID):
    return _list(db, model=FeePlan, tenant_id=tenant_id)


def list_fee_plan_items(db: Session, *, tenant_id: UUID, plan_id: UUID):
    plan = db.get(FeePlan, plan_id)
    if plan is None or plan.tenant_id != tenant_id:
        raise FinanceError("Fee plan not found")
    return db.scalars(
        select(FeePlanItem)
        .where(
            FeePlanItem.tenant_id == tenant_id,
            FeePlanItem.fee_plan_id == plan_id,
        )
        .order_by(FeePlanItem.created_at.desc())
    ).all()


def list_student_fee_assignments(db: Session, *, tenant_id: UUID):
    return _list(db, model=StudentFeeAssignment, tenant_id=tenant_id)


def list_invoices(db: Session, *, tenant_id: UUID):
    return _list(db, model=Invoice, tenant_id=tenant_id)


def list_payments(db: Session, *, tenant_id: UUID):
    return _list(db, model=Payment, tenant_id=tenant_id)


def list_receipts(db: Session, *, tenant_id: UUID):
    return _list(db, model=Receipt, tenant_id=tenant_id)


def list_concessions(db: Session, *, tenant_id: UUID):
    return _list(db, model=Concession, tenant_id=tenant_id)


def list_refunds(db: Session, *, tenant_id: UUID):
    return _list(db, model=Refund, tenant_id=tenant_id)


def list_expenses(db: Session, *, tenant_id: UUID):
    return _list(db, model=Expense, tenant_id=tenant_id)


def list_reconciliations(db: Session, *, tenant_id: UUID):
    return _list(db, model=Reconciliation, tenant_id=tenant_id)


def list_financial_periods(db: Session, *, tenant_id: UUID):
    return _list(db, model=FinancialPeriod, tenant_id=tenant_id)
