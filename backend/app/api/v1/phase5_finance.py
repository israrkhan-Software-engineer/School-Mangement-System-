from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_permission
from app.schemas.phase5_finance import (
    ApprovalRequest,
    ConcessionCreate,
    ExpenseCreate,
    FeeHeadCreate,
    FeePlanCreate,
    FeePlanApproval,
    FeePlanItemCreate,
    FinancialPeriodClose,
    FinancialPeriodCreate,
    InvoiceCreate,
    PaymentCreate,
    ReconciliationCreate,
    RefundCreate,
    StudentFeeAssignmentCreate,
)
from app.services.phase5_finance import (
    FinanceError,
    add_fee_plan_item,
    apply_late_fee,
    approve_concession,
    approve_expense,
    approve_fee_plan,
    approve_refund,
    assign_fee_plan,
    close_period,
    create_concession,
    create_expense,
    create_fee_head,
    create_fee_plan,
    create_refund,
    financial_report,
    generate_invoice,
    reconcile_payment,
    record_payment,
    list_concessions,
    list_expenses,
    list_fee_heads,
    list_fee_plan_items,
    list_fee_plans,
    list_financial_periods,
    list_invoices,
    list_payments,
    list_receipts,
    list_reconciliations,
    list_refunds,
    list_student_fee_assignments,
)


router = APIRouter(prefix="/finance", tags=["finance"])


def _error(exc: FinanceError) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


def _call(service, *, context, db, **kwargs):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            service(db, tenant_id=tenant_id, actor=actor, **kwargs)
        )
    except FinanceError as exc:
        raise _error(exc) from exc


@router.post("/fee-heads", status_code=status.HTTP_201_CREATED)
def fee_head(
    payload: FeeHeadCreate,
    context=Depends(require_permission("finance.fees.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_fee_head, context=context, db=db, data=payload.model_dump())


@router.post("/fee-plans", status_code=status.HTTP_201_CREATED)
def fee_plan(
    payload: FeePlanCreate,
    context=Depends(require_permission("finance.fees.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_fee_plan, context=context, db=db, data=payload.model_dump())


@router.post("/fee-plans/{plan_id}/approve")
def fee_plan_approve(
    plan_id: UUID,
    payload: FeePlanApproval,
    context=Depends(require_permission("finance.approvals.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        approve_fee_plan,
        context=context,
        db=db,
        plan_id=plan_id,
        approve=True,
    )


@router.post("/fee-plans/{plan_id}/reject")
def fee_plan_reject(
    plan_id: UUID,
    payload: FeePlanApproval,
    context=Depends(require_permission("finance.approvals.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        approve_fee_plan,
        context=context,
        db=db,
        plan_id=plan_id,
        approve=False,
    )


@router.post("/fee-plans/{plan_id}/items", status_code=status.HTTP_201_CREATED)
def fee_plan_item(
    plan_id: UUID,
    payload: FeePlanItemCreate,
    context=Depends(require_permission("finance.fees.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        add_fee_plan_item,
        context=context,
        db=db,
        plan_id=plan_id,
        data=payload.model_dump(),
    )


@router.post("/student-assignment", status_code=status.HTTP_201_CREATED)
def student_fee_assignment(
    payload: StudentFeeAssignmentCreate,
    context=Depends(require_permission("finance.fees.manage")),
    db: Session = Depends(get_db),
):
    return _call(assign_fee_plan, context=context, db=db, data=payload.model_dump())


@router.post("/invoices", status_code=status.HTTP_201_CREATED)
def invoice(
    payload: InvoiceCreate,
    context=Depends(require_permission("finance.invoices.manage")),
    db: Session = Depends(get_db),
):
    return _call(generate_invoice, context=context, db=db, data=payload.model_dump())


@router.post("/invoices/{invoice_id}/apply-late-fee")
def invoice_late_fee(
    invoice_id: UUID,
    context=Depends(require_permission("finance.invoices.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        apply_late_fee,
        context=context,
        db=db,
        invoice_id=invoice_id,
    )


@router.post("/payments", status_code=status.HTTP_201_CREATED)
def payment(
    payload: PaymentCreate,
    context=Depends(require_permission("finance.payments.manage")),
    db: Session = Depends(get_db),
):
    return _call(record_payment, context=context, db=db, data=payload.model_dump())


@router.post("/concessions", status_code=status.HTTP_201_CREATED)
def concession(
    payload: ConcessionCreate,
    context=Depends(require_permission("finance.concessions.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_concession, context=context, db=db, data=payload.model_dump())


@router.post("/concessions/{concession_id}/approve")
def concession_approve(
    concession_id: UUID,
    payload: ApprovalRequest,
    context=Depends(require_permission("finance.approvals.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        approve_concession,
        context=context,
        db=db,
        concession_id=concession_id,
        approve=True,
    )


@router.post("/concessions/{concession_id}/reject")
def concession_reject(
    concession_id: UUID,
    payload: ApprovalRequest,
    context=Depends(require_permission("finance.approvals.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        approve_concession,
        context=context,
        db=db,
        concession_id=concession_id,
        approve=False,
    )


@router.post("/refunds", status_code=status.HTTP_201_CREATED)
def refund(
    payload: RefundCreate,
    context=Depends(require_permission("finance.refunds.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_refund, context=context, db=db, data=payload.model_dump())


@router.post("/refunds/{refund_id}/approve")
def refund_approve(
    refund_id: UUID,
    payload: ApprovalRequest,
    context=Depends(require_permission("finance.approvals.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        approve_refund,
        context=context,
        db=db,
        refund_id=refund_id,
        approve=True,
    )


@router.post("/refunds/{refund_id}/reject")
def refund_reject(
    refund_id: UUID,
    payload: ApprovalRequest,
    context=Depends(require_permission("finance.approvals.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        approve_refund,
        context=context,
        db=db,
        refund_id=refund_id,
        approve=False,
    )


@router.post("/expenses", status_code=status.HTTP_201_CREATED)
def expense(
    payload: ExpenseCreate,
    context=Depends(require_permission("finance.expenses.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_expense, context=context, db=db, data=payload.model_dump())


@router.post("/expenses/{expense_id}/approve")
def expense_approve(
    expense_id: UUID,
    payload: ApprovalRequest,
    context=Depends(require_permission("finance.approvals.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        approve_expense,
        context=context,
        db=db,
        expense_id=expense_id,
        approve=True,
    )


@router.post("/expenses/{expense_id}/reject")
def expense_reject(
    expense_id: UUID,
    payload: ApprovalRequest,
    context=Depends(require_permission("finance.approvals.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        approve_expense,
        context=context,
        db=db,
        expense_id=expense_id,
        approve=False,
    )


@router.post("/reconciliation", status_code=status.HTTP_201_CREATED)
def reconciliation(
    payload: ReconciliationCreate,
    context=Depends(require_permission("finance.reconciliation.manage")),
    db: Session = Depends(get_db),
):
    return _call(reconcile_payment, context=context, db=db, data=payload.model_dump())


@router.post("/periods/close")
def period_close(
    payload: FinancialPeriodClose,
    context=Depends(require_permission("finance.periods.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        close_period,
        context=context,
        db=db,
        data={
            "academic_year_id": payload.academic_year_id,
            "period_start": payload.period_start,
            "period_end": payload.period_end,
            "close_reason": payload.reason,
        },
    )


@router.get("/reports/summary")
def report(
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    context=Depends(require_permission("finance.reports.view")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(
        financial_report(
            db,
            tenant_id=tenant_id,
            from_date=from_date,
            to_date=to_date,
        )
    )


@router.get("/fee-heads")
def fee_heads(
    context=Depends(require_permission("finance.fees.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_fee_heads(db, tenant_id=tenant_id))


@router.get("/fee-plans")
def fee_plans(
    context=Depends(require_permission("finance.fees.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_fee_plans(db, tenant_id=tenant_id))


@router.get("/fee-plans/{plan_id}/items")
def fee_plan_items(
    plan_id: UUID,
    context=Depends(require_permission("finance.fees.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    try:
        return jsonable_encoder(
            list_fee_plan_items(
                db,
                tenant_id=tenant_id,
                plan_id=plan_id,
            )
        )
    except FinanceError as exc:
        raise _error(exc) from exc


@router.get("/student-assignment")
def student_assignments(
    context=Depends(require_permission("finance.fees.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(
        list_student_fee_assignments(db, tenant_id=tenant_id)
    )


@router.get("/invoices")
def invoices(
    context=Depends(require_permission("finance.invoices.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_invoices(db, tenant_id=tenant_id))


@router.get("/payments")
def payments(
    context=Depends(require_permission("finance.payments.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_payments(db, tenant_id=tenant_id))


@router.get("/receipts")
def receipts(
    context=Depends(require_permission("finance.payments.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_receipts(db, tenant_id=tenant_id))


@router.get("/concessions")
def concessions(
    context=Depends(require_permission("finance.concessions.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_concessions(db, tenant_id=tenant_id))


@router.get("/refunds")
def refunds(
    context=Depends(require_permission("finance.refunds.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_refunds(db, tenant_id=tenant_id))


@router.get("/expenses")
def expenses(
    context=Depends(require_permission("finance.expenses.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_expenses(db, tenant_id=tenant_id))


@router.get("/reconciliation")
def reconciliations(
    context=Depends(require_permission("finance.reconciliation.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_reconciliations(db, tenant_id=tenant_id))


@router.get("/periods")
def periods(
    context=Depends(require_permission("finance.periods.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_financial_periods(db, tenant_id=tenant_id))
from uuid import UUID

