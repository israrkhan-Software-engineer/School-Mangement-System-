import json
import secrets
import urllib.error
import urllib.request
from datetime import date, datetime, time, timedelta, timezone
from uuid import uuid4

from sqlalchemy import func, select

import app.models
from app.config import settings
from app.database import Base, SessionLocal
from app.models.tenant import Tenant, TenantApplication, TenantApplicationStatus
from app.services.school_identity import bootstrap_school_admin


API_URL = "http://127.0.0.1:8000"
DEMO_SLUG = "demo-school"
IDENTITY_TABLES = {
    "school_login_history",
    "school_permissions",
    "school_role_permissions",
    "school_roles",
    "school_sessions",
    "school_user_roles",
    "school_users",
}


def _request(method: str, path: str, payload: dict | None = None, token: str | None = None) -> dict:
    headers = {"Accept": "application/json"}
    body = None
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(
        f"{API_URL}{path}",
        data=body,
        headers=headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            content = response.read()
    except urllib.error.HTTPError as exc:
        content = exc.read()
        try:
            message = json.loads(content).get("detail", content.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            message = f"HTTP {exc.code}"
        raise RuntimeError(f"{method} {path}: {message}") from exc
    if not content:
        return {}
    return json.loads(content)


def _create_or_find_demo_tenant(db) -> Tenant:
    tenant = db.scalar(select(Tenant).where(Tenant.slug == DEMO_SLUG))
    if tenant is not None:
        return tenant

    application = TenantApplication(
        school_name="Demo School",
        slug=DEMO_SLUG,
        contact_name="Demo School Owner",
        contact_email="owner@demo-school.example",
        status=TenantApplicationStatus.APPROVED,
        reviewed_at=datetime.now(timezone.utc),
    )
    db.add(application)
    db.flush()
    tenant = Tenant(
        application_id=application.id,
        name="Demo School",
        slug=DEMO_SLUG,
    )
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    return tenant


def _ensure_demo_tenant_is_empty(db, tenant_id) -> None:
    existing = []
    for table in Base.metadata.tables.values():
        if "tenant_id" not in table.c or table.name in IDENTITY_TABLES:
            continue
        count = db.scalar(
            select(func.count()).select_from(table).where(table.c.tenant_id == tenant_id)
        )
        if count:
            existing.append(f"{table.name}: {count}")
    if existing:
        raise SystemExit(
            "Demo tenant already has business records; leaving them untouched. "
            "Found: " + ", ".join(existing)
        )


def _api_record(token: str, path: str, payload: dict) -> dict:
    return _request("POST", path, payload, token)


def main() -> None:
    if settings.app_env.lower() != "development" or not settings.database_url.startswith("sqlite"):
        raise SystemExit("Demo seeding is restricted to the development SQLite database.")

    db = SessionLocal()
    try:
        tenant = _create_or_find_demo_tenant(db)
        _ensure_demo_tenant_is_empty(db, tenant.id)

        suffix = uuid4().hex[:8]
        email = f"demo.admin.{suffix}@demo-school.example"
        password = f"Demo-{secrets.token_urlsafe(16)}9A"
        school_admin = bootstrap_school_admin(
            db,
            tenant_id=tenant.id,
            email=email,
            full_name="Demo Testing Administrator",
            password=password,
        )
        login = _request(
            "POST",
            "/api/v1/school/auth/login",
            {
                "tenant_slug": DEMO_SLUG,
                "email": email,
                "password": password,
                "role_code": "school_admin",
            },
        )
        token = login["access_token"]

        today = date.today()
        year_start = date(today.year, 1, 1)
        year_end = date(today.year, 12, 31)
        term_start = date(today.year, 8, 1)
        term_end = year_end
        year = _api_record(token, "/api/v1/school/academic-years", {
            "code": f"DEMO-{today.year}",
            "name": f"Demo Academic Year {today.year}",
            "start_date": year_start.isoformat(),
            "end_date": year_end.isoformat(),
            "status": "active",
        })
        term = _api_record(token, f"/api/v1/school/academic-years/{year['id']}/terms", {
            "code": "DEMO-T1",
            "name": "Demo Term 1",
            "start_date": term_start.isoformat(),
            "end_date": term_end.isoformat(),
            "status": "active",
        })
        school_class = _api_record(token, "/api/v1/school/classes", {
            "academic_year_id": year["id"],
            "code": "DEMO-G7",
            "name": "Demo Grade 7",
            "grade_level": 7,
        })
        section = _api_record(token, "/api/v1/school/sections", {
            "class_id": school_class["id"],
            "code": "DEMO-A",
            "name": "Demo Section A",
            "capacity": 30,
        })
        subject = _api_record(token, "/api/v1/school/subjects", {
            "academic_year_id": year["id"],
            "code": "DEMO-MATH",
            "name": "Demo Mathematics",
        })
        classroom = _api_record(token, "/api/v1/school/classrooms", {
            "code": "DEMO-ROOM-1",
            "name": "Demo Classroom 1",
            "capacity": 30,
        })
        staff = _api_record(token, "/api/v1/school/staff", {
            "employee_number": "DEMO-EMP-001",
            "full_name": "Alex Teacher",
            "email": "teacher@demo-school.example",
            "department": "Academics",
            "designation": "Teacher",
        })
        student = _api_record(token, "/api/v1/school/students", {
            "admission_number": "DEMO-STU-001",
            "first_name": "Jamie",
            "last_name": "Student",
            "date_of_birth": date(today.year - 12, 5, 15).isoformat(),
            "gender": "unspecified",
        })
        guardian = _api_record(token, "/api/v1/school/guardians", {
            "full_name": "Taylor Guardian",
            "email": "guardian@demo-school.example",
            "phone": "+15550101001",
        })
        _api_record(token, "/api/v1/school/guardian-links", {
            "guardian_id": guardian["id"],
            "student_id": student["id"],
            "relationship": "parent",
            "is_primary": True,
        })
        _api_record(token, "/api/v1/school/enrollments", {
            "student_id": student["id"],
            "academic_year_id": year["id"],
            "class_id": school_class["id"],
            "section_id": section["id"],
        })
        _api_record(token, "/api/v1/school/teacher-assignments", {
            "academic_year_id": year["id"],
            "class_id": school_class["id"],
            "section_id": section["id"],
            "subject_id": subject["id"],
            "staff_id": staff["id"],
        })
        _api_record(token, "/api/v1/school/timetable", {
            "academic_year_id": year["id"],
            "term_id": term["id"],
            "class_id": school_class["id"],
            "section_id": section["id"],
            "subject_id": subject["id"],
            "staff_id": staff["id"],
            "classroom_id": classroom["id"],
            "weekday": 1,
            "start_time": "09:00:00",
            "end_time": "10:00:00",
        })
        _api_record(token, "/api/v1/school/notices", {
            "title": "Welcome to Demo School",
            "body": "This sample notice is available for testing the school notice workflow.",
            "audience": "all",
            "publish_at": datetime.now(timezone.utc).isoformat(),
        })
        _api_record(token, "/api/v1/school/calendar-events", {
            "title": "Demo Parent Orientation",
            "event_type": "meeting",
            "start_date": (today + timedelta(days=7)).isoformat(),
            "end_date": (today + timedelta(days=7)).isoformat(),
            "description": "Sample calendar event for the demo school.",
        })

        enquiry = _api_record(token, "/api/v1/admission/enquiries", {
            "applicant_name": "Morgan Applicant",
            "guardian_name": "Morgan Guardian",
            "guardian_email": "admissions@demo-school.example",
            "guardian_phone": "+15550101002",
            "desired_academic_year_id": year["id"],
            "desired_class_id": school_class["id"],
            "notes": "Synthetic demo enquiry.",
        })
        application = _api_record(token, "/api/v1/admission/applications", {
            "enquiry_id": enquiry["id"],
            "applicant_name": "Morgan Applicant",
            "date_of_birth": date(today.year - 11, 3, 10).isoformat(),
            "guardian_name": "Morgan Guardian",
            "guardian_email": "admissions@demo-school.example",
            "guardian_phone": "+15550101002",
            "academic_year_id": year["id"],
            "desired_class_id": school_class["id"],
            "form_data": {"source": "demo seed"},
        })
        _api_record(token, f"/api/v1/admission/applications/{application['id']}/assessments", {
            "assessment_type": "Demo entry assessment",
            "scheduled_at": datetime.combine(today + timedelta(days=3), time(9), timezone.utc).isoformat(),
            "location": "Demo Classroom 1",
        })

        fee_head = _api_record(token, "/api/v1/finance/fee-heads", {
            "code": "DEMO-TUITION",
            "name": "Demo Tuition",
            "category": "tuition",
        })
        fee_plan = _api_record(token, "/api/v1/finance/fee-plans", {
            "academic_year_id": year["id"],
            "class_id": school_class["id"],
            "name": "Demo Term Fee Plan",
            "billing_frequency": "term",
            "effective_from": today.isoformat(),
            "grace_period_days": 7,
            "late_fee_amount": "0.00",
        })
        _api_record(token, f"/api/v1/finance/fee-plans/{fee_plan['id']}/items", {
            "fee_head_id": fee_head["id"],
            "amount": "25000.00",
            "due_offset_days": 30,
        })
        _request("POST", f"/api/v1/finance/fee-plans/{fee_plan['id']}/approve", {"reason": "Demo seed approval"}, token)
        assignment = _api_record(token, "/api/v1/finance/student-assignment", {
            "student_id": student["id"],
            "fee_plan_id": fee_plan["id"],
            "academic_year_id": year["id"],
            "effective_from": today.isoformat(),
        })
        invoice = _api_record(token, "/api/v1/finance/invoices", {
            "student_id": student["id"],
            "academic_year_id": year["id"],
            "fee_assignment_id": assignment["id"],
            "invoice_date": today.isoformat(),
            "due_date": (today + timedelta(days=30)).isoformat(),
            "currency": "XXX",
        })
        _api_record(token, "/api/v1/finance/payments", {
            "invoice_id": invoice["id"],
            "amount": "5000.00",
            "method": "cash",
            "reference": "DEMO-CASH-001",
            "paid_at": datetime.now(timezone.utc).isoformat(),
        })

        exam_date = date(today.year, 10, 15)
        exam = _api_record(token, "/api/v1/examination/sessions", {
            "academic_year_id": year["id"],
            "term_id": term["id"],
            "name": "Demo Midterm Examination",
            "exam_type": "midterm",
            "start_date": exam_date.isoformat(),
            "end_date": (exam_date + timedelta(days=3)).isoformat(),
        })
        exam_subject = _api_record(token, "/api/v1/examination/subjects", {
            "exam_session_id": exam["id"],
            "class_id": school_class["id"],
            "section_id": section["id"],
            "subject_id": subject["id"],
            "maximum_marks": "100",
            "passing_marks": "40",
            "weightage": "100",
        })
        _api_record(token, "/api/v1/examination/schedules", {
            "exam_subject_id": exam_subject["id"],
            "exam_date": exam_date.isoformat(),
            "start_time": datetime.combine(exam_date, time(9), timezone.utc).isoformat(),
            "end_time": datetime.combine(exam_date, time(10), timezone.utc).isoformat(),
            "classroom_id": classroom["id"],
        })
        marks = _api_record(token, "/api/v1/examination/marks", {
            "exam_subject_id": exam_subject["id"],
            "student_id": student["id"],
            "marks_obtained": "86",
        })
        _request("POST", f"/api/v1/examination/marks/{marks['id']}/submit", {}, token)
        _request("POST", f"/api/v1/examination/marks/{marks['id']}/approve", {"reason": "Demo seed approval"}, token)
        exam_result = _request(
            "POST",
            f"/api/v1/examination/sessions/{exam['id']}/students/{student['id']}/calculate",
            {},
            token,
        )
        _request("POST", f"/api/v1/examination/results/{exam_result['id']}/approve", {"reason": "Demo seed approval"}, token)
        _request("POST", f"/api/v1/examination/results/{exam_result['id']}/report-card", {}, token)
        _request("POST", f"/api/v1/examination/results/{exam_result['id']}/publish", {}, token)

        department = _api_record(token, "/api/v1/hr/departments", {
            "code": "DEMO-ACADEMIC",
            "name": "Demo Academics",
        })
        designation = _api_record(token, "/api/v1/hr/designations", {
            "code": "DEMO-TEACHER",
            "name": "Demo Teacher",
        })
        _api_record(token, "/api/v1/hr/contracts", {
            "staff_id": staff["id"],
            "department_id": department["id"],
            "designation_id": designation["id"],
            "contract_type": "full_time",
            "start_date": today.isoformat(),
            "base_salary": "60000.00",
        })
        leave_type = _api_record(token, "/api/v1/hr/leave-types", {
            "code": "DEMO-ANNUAL",
            "name": "Demo Annual Leave",
            "is_paid": True,
            "annual_limit": 20,
        })
        _api_record(token, "/api/v1/hr/leave-applications", {
            "staff_id": staff["id"],
            "leave_type_id": leave_type["id"],
            "start_date": (today + timedelta(days=10)).isoformat(),
            "end_date": (today + timedelta(days=11)).isoformat(),
            "reason": "Synthetic leave application for testing.",
        })
        _api_record(token, "/api/v1/hr/staff-attendance", {
            "staff_id": staff["id"],
            "attendance_date": today.isoformat(),
            "status": "present",
        })
        _api_record(token, "/api/v1/hr/salary-components", {
            "code": "DEMO-BASE",
            "name": "Demo Base Salary",
            "component_type": "earning",
            "is_taxable": False,
        })
        payroll = _api_record(token, "/api/v1/hr/payroll", {
            "academic_year_id": year["id"],
            "payroll_month": today.strftime("%Y-%m"),
        })
        _request("POST", f"/api/v1/hr/payroll/{payroll['id']}/approve", {}, token)

        vehicle = _api_record(token, "/api/v1/support/transport/vehicles", {
            "registration_number": "DEMO-BUS-01",
            "name": "Demo School Bus",
            "capacity": 30,
        })
        driver = _api_record(token, "/api/v1/support/transport/drivers", {
            "full_name": "Casey Driver",
            "phone": "+15550101003",
            "license_number": "DEMO-LIC-001",
        })
        route = _api_record(token, "/api/v1/support/transport/routes", {
            "code": "DEMO-ROUTE-01",
            "name": "Demo North Route",
            "vehicle_id": vehicle["id"],
            "driver_id": driver["id"],
            "capacity": 30,
        })
        stop = _api_record(token, f"/api/v1/support/transport/routes/{route['id']}/stops", {
            "name": "Demo Main Street",
            "sequence": 1,
            "pickup_time": "08:00:00",
            "dropoff_time": "16:00:00",
        })
        _api_record(token, "/api/v1/support/transport/assignments", {
            "student_id": student["id"],
            "route_id": route["id"],
            "stop_id": stop["id"],
        })

        category = _api_record(token, "/api/v1/support/library/categories", {
            "code": "DEMO-STEM",
            "name": "Demo STEM",
        })
        book = _api_record(token, "/api/v1/support/library/books", {
            "category_id": category["id"],
            "title": "Demo Science Handbook",
            "identifier": "DEMO-ISBN-001",
            "author_name": "A. Example",
        })
        copy = _api_record(token, f"/api/v1/support/library/books/{book['id']}/copies", {
            "copy_identifier": "DEMO-COPY-001",
        })
        _api_record(token, "/api/v1/support/library/loans", {
            "copy_id": copy["id"],
            "borrower_type": "student",
            "borrower_id": student["id"],
            "due_days": 14,
        })
        _api_record(token, "/api/v1/support/library/reservations", {
            "book_id": book["id"],
            "borrower_type": "student",
            "borrower_id": student["id"],
        })

        location = _api_record(token, "/api/v1/support/inventory/locations", {
            "code": "DEMO-STORE",
            "name": "Demo Main Store",
        })
        item = _api_record(token, "/api/v1/support/inventory/items", {
            "code": "DEMO-PAPER",
            "name": "Demo Exercise Books",
            "category": "stationery",
            "unit": "piece",
            "minimum_stock": "10",
        })
        _api_record(token, "/api/v1/support/inventory/movements", {
            "item_id": item["id"],
            "location_id": location["id"],
            "movement_type": "receipt",
            "quantity": "4",
            "reference": "DEMO-RECEIPT-001",
            "reason": "Opening demo stock.",
        })
        _api_record(token, "/api/v1/support/inventory/assets", {
            "item_id": item["id"],
            "asset_tag": "DEMO-ASSET-001",
            "location_id": location["id"],
            "condition": "good",
            "assigned_to": "Demo Classroom 1",
        })
        _api_record(token, "/api/v1/support/inventory/purchase-requests", {
            "item_id": item["id"],
            "quantity": "20",
            "reason": "Demo replenishment request for testing.",
        })

        _api_record(token, "/api/v1/notifications", {
            "recipient_user_id": str(school_admin.id),
            "channel": "in_app",
            "template_code": "demo.welcome",
            "payload": {
                "title": "Demo school is ready",
                "body": "Sample notification for manual testing.",
            },
        })

        print("Demo records created for academics, students/guardians, admissions, finance, examinations, HR, transport, library, inventory, and notifications.")
        print(f"Tenant slug: {DEMO_SLUG}")
        print(f"Admin email: {email}")
        print(f"Admin password (generated for this seed run): {password}")
        print("Finance sample invoices use XXX as a non-currency placeholder.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
