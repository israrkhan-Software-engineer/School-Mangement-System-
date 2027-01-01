from fastapi.testclient import TestClient

from app.models.tenant import (
    Tenant,
    TenantApplication,
    TenantApplicationStatus,
)


def _headers(token):
    return {"Authorization": f"Bearer {token}"}


def _setup(client: TestClient, db, super_admin, admin_token):
    application = TenantApplication(
        school_name="Finance School",
        slug="finance-school",
        contact_name="Owner",
        contact_email="owner@finance.example",
        status=TenantApplicationStatus.APPROVED,
        reviewed_by_id=super_admin.id,
    )
    db.add(application)
    db.flush()
    tenant = Tenant(
        application_id=application.id,
        name="Finance School",
        slug="finance-school",
    )
    db.add(tenant)
    db.commit()
    db.refresh(tenant)

    bootstrap = client.post(
        f"/api/v1/platform/tenants/{tenant.id}/bootstrap-admin",
        headers=_headers(admin_token),
        json={
            "email": "admin@finance.example",
            "full_name": "Finance Admin",
            "password": "FinanceAdminPassword1",
        },
    )
    assert bootstrap.status_code == 200
    login = client.post(
        "/api/v1/school/auth/login",
        json={
            "tenant_slug": tenant.slug,
            "email": "admin@finance.example",
            "password": "FinanceAdminPassword1",
            "role_code": "school_admin",
        },
    )
    assert login.status_code == 200
    return tenant, login.json()["access_token"]


def test_fee_invoice_payment_and_report(
    client: TestClient, db, super_admin, admin_token
):
    tenant, token = _setup(client, db, super_admin, admin_token)
    headers = _headers(token)

    year = client.post(
        "/api/v1/school/academic-years",
        headers=headers,
        json={
            "code": "2026",
            "name": "2026",
            "start_date": "2026-01-01",
            "end_date": "2026-12-31",
            "status": "active",
        },
    )
    assert year.status_code == 201
    year_id = year.json()["id"]

    school_class = client.post(
        "/api/v1/school/classes",
        headers=headers,
        json={
            "academic_year_id": year_id,
            "code": "grade-1",
            "name": "Grade 1",
        },
    )
    assert school_class.status_code == 201
    class_id = school_class.json()["id"]

    student = client.post(
        "/api/v1/school/students",
        headers=headers,
        json={
            "admission_number": "ST-1",
            "first_name": "Student",
            "last_name": "One",
        },
    )
    assert student.status_code == 201
    student_id = student.json()["id"]

    head = client.post(
        "/api/v1/finance/fee-heads",
        headers=headers,
        json={"code": "tuition", "name": "Tuition", "category": "tuition"},
    )
    assert head.status_code == 201

    plan = client.post(
        "/api/v1/finance/fee-plans",
        headers=headers,
        json={
            "academic_year_id": year_id,
            "class_id": class_id,
            "name": "Grade 1 Tuition",
            "billing_frequency": "annual",
            "effective_from": "2026-01-01",
            "grace_period_days": 0,
            "late_fee_amount": "50.00",
        },
    )
    assert plan.status_code == 201
    plan_id = plan.json()["id"]

    plan_approve = client.post(
        f"/api/v1/finance/fee-plans/{plan_id}/approve",
        headers=headers,
        json={"reason": "Approved"},
    )
    assert plan_approve.status_code == 200

    item = client.post(
        f"/api/v1/finance/fee-plans/{plan_id}/items",
        headers=headers,
        json={
            "fee_head_id": head.json()["id"],
            "amount": "1000.00",
            "due_offset_days": 10,
        },
    )
    assert item.status_code == 201

    assignment = client.post(
        "/api/v1/finance/student-assignment",
        headers=headers,
        json={
            "student_id": student_id,
            "fee_plan_id": plan_id,
            "academic_year_id": year_id,
            "effective_from": "2026-01-01",
        },
    )
    assert assignment.status_code == 201

    invoice = client.post(
        "/api/v1/finance/invoices",
        headers=headers,
        json={
            "student_id": student_id,
            "academic_year_id": year_id,
            "fee_assignment_id": assignment.json()["id"],
            "invoice_date": "2026-01-01",
            "due_date": "2026-01-15",
            "currency": "PKR",
        },
    )
    assert invoice.status_code == 201
    assert invoice.json()["total_amount"] == 1000.0

    payment = client.post(
        "/api/v1/finance/payments",
        headers=headers,
        json={
            "invoice_id": invoice.json()["id"],
            "amount": "400.00",
            "method": "cash",
            "reference": "CASH-1",
            "paid_at": "2026-01-05T10:00:00Z",
        },
    )
    assert payment.status_code == 201

    late_fee = client.post(
        f"/api/v1/finance/invoices/{invoice.json()['id']}/apply-late-fee",
        headers=headers,
    )
    assert late_fee.status_code == 200
    assert late_fee.json()["late_fee_amount"] == 50.0

    report = client.get(
        "/api/v1/finance/reports/summary",
        headers=headers,
    )
    assert report.status_code == 200
    assert report.json()["invoice_total"] == 1050.0
    assert report.json()["paid_total"] == 400.0
    assert report.json()["outstanding_total"] == 650.0

    invoices = client.get(
        "/api/v1/finance/invoices",
        headers=headers,
    )
    assert invoices.status_code == 200
    assert len(invoices.json()) == 1

    payments = client.get(
        "/api/v1/finance/payments",
        headers=headers,
    )
    assert payments.status_code == 200
    assert len(payments.json()) == 1

    receipts = client.get(
        "/api/v1/finance/receipts",
        headers=headers,
    )
    assert receipts.status_code == 200
    assert len(receipts.json()) == 1

    concession = client.post(
        "/api/v1/finance/concessions",
        headers=headers,
        json={
            "student_id": student_id,
            "invoice_id": invoice.json()["id"],
            "amount": "100.00",
            "reason": "Scholarship",
        },
    )
    assert concession.status_code == 201
    concession_approve = client.post(
        f"/api/v1/finance/concessions/{concession.json()['id']}/approve",
        headers=headers,
        json={"reason": "Approved"},
    )
    assert concession_approve.status_code == 200

    refund = client.post(
        "/api/v1/finance/refunds",
        headers=headers,
        json={
            "payment_id": payment.json()["id"],
            "amount": "400.00",
            "reason": "Duplicate payment",
        },
    )
    assert refund.status_code == 201
    refund_approve = client.post(
        f"/api/v1/finance/refunds/{refund.json()['id']}/approve",
        headers=headers,
        json={"reason": "Approved"},
    )
    assert refund_approve.status_code == 200

    expense = client.post(
        "/api/v1/finance/expenses",
        headers=headers,
        json={
            "category": "utilities",
            "amount": "300.00",
            "expense_date": "2026-01-10",
            "description": "Electricity",
        },
    )
    assert expense.status_code == 201
    expense_approve = client.post(
        f"/api/v1/finance/expenses/{expense.json()['id']}/approve",
        headers=headers,
        json={"reason": "Approved"},
    )
    assert expense_approve.status_code == 200

    reconciliation = client.post(
        "/api/v1/finance/reconciliation",
        headers=headers,
        json={
            "payment_id": payment.json()["id"],
            "external_reference": "BANK-REF-1",
        },
    )
    assert reconciliation.status_code == 201

    period = client.post(
        "/api/v1/finance/periods/close",
        headers=headers,
        json={
            "academic_year_id": year_id,
            "period_start": "2026-01-01",
            "period_end": "2026-01-31",
            "reason": "January close",
        },
    )
    assert period.status_code == 200

    final_report = client.get(
        "/api/v1/finance/reports/summary",
        headers=headers,
    )
    assert final_report.status_code == 200
    assert final_report.json()["outstanding_total"] == 950.0
    assert final_report.json()["concession_total"] == 100.0
    assert final_report.json()["refund_total"] == 400.0
    assert final_report.json()["expense_total"] == 300.0
    assert final_report.json()["net_collection"] == 0.0

    periods = client.get(
        "/api/v1/finance/periods",
        headers=headers,
    )
    assert periods.status_code == 200
    assert len(periods.json()) == 1
