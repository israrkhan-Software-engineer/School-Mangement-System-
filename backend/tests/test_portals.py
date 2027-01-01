from datetime import datetime, timezone
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models.portals import (
    PublishedResult,
    PublishedResultStatus,
    StudentFeeStatus,
    StudentProgressSummary,
)
from app.models.supporting_services import LibraryLoan, StudentTransportAssignment
from app.models.school_academic import (
    Guardian,
    SchoolClass,
    SchoolSection,
    SchoolSubject,
    Staff,
    Student,
)
from app.models.school_configuration import AcademicTerm
from app.models.school_identity import (
    SchoolPermission,
    SchoolRole,
    SchoolRolePermission,
)
from app.models.tenant import (
    Tenant,
    TenantApplication,
    TenantApplicationStatus,
)


def _headers(token):
    return {"Authorization": f"Bearer {token}"}


def _setup_school(client: TestClient, db, super_admin, admin_token):
    application = TenantApplication(
        school_name="Portal School",
        slug="portal-school",
        contact_name="Owner",
        contact_email="owner@portal.example",
        status=TenantApplicationStatus.APPROVED,
        reviewed_by_id=super_admin.id,
    )
    db.add(application)
    db.flush()
    tenant = Tenant(
        application_id=application.id,
        name="Portal School",
        slug="portal-school",
    )
    db.add(tenant)
    db.commit()
    db.refresh(tenant)

    bootstrap = client.post(
        f"/api/v1/platform/tenants/{tenant.id}/bootstrap-admin",
        headers=_headers(admin_token),
        json={
            "email": "admin@portal.example",
            "full_name": "School Admin",
            "password": "SchoolAdminPassword1",
        },
    )
    assert bootstrap.status_code == 200
    admin_user = bootstrap.json()

    login = client.post(
        "/api/v1/school/auth/login",
        json={
            "tenant_slug": tenant.slug,
            "email": "admin@portal.example",
            "password": "SchoolAdminPassword1",
            "role_code": "school_admin",
        },
    )
    assert login.status_code == 200
    return tenant, admin_user, login.json()["access_token"]


def _create_role(client, token, code):
    response = client.post(
        "/api/v1/school/roles",
        headers=_headers(token),
        json={"code": code, "name": code.title()},
    )
    assert response.status_code == 201
    return response.json()


def _grant_permissions(db, tenant_id, role_code, permission_codes):
    role = db.scalar(
        select(SchoolRole).where(
            SchoolRole.tenant_id == tenant_id,
            SchoolRole.code == role_code,
        )
    )
    assert role is not None
    for code in permission_codes:
        permission = db.scalar(
            select(SchoolPermission).where(
                SchoolPermission.tenant_id == tenant_id,
                SchoolPermission.code == code,
            )
        )
        assert permission is not None
        db.add(
            SchoolRolePermission(
                tenant_id=tenant_id,
                role_id=role.id,
                permission_id=permission.id,
            )
        )
    db.commit()


def _create_school_user(client, token, email, role_code):
    response = client.post(
        "/api/v1/school/users",
        headers=_headers(token),
        json={
            "email": email,
            "full_name": email.split("@")[0].title(),
            "password": "PortalPassword1",
            "role_code": role_code,
        },
    )
    assert response.status_code == 201
    return response.json()


def _school_login(client, tenant, email, role_code):
    response = client.post(
        "/api/v1/school/auth/login",
        json={
            "tenant_slug": tenant.slug,
            "email": email,
            "password": "PortalPassword1",
            "role_code": role_code,
        },
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def _create_academic_structure(client, token):
    year = client.post(
        "/api/v1/school/academic-years",
        headers=_headers(token),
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

    term = client.post(
        f"/api/v1/school/academic-years/{year_id}/terms",
        headers=_headers(token),
        json={
            "code": "term-1",
            "name": "Term 1",
            "start_date": "2026-01-01",
            "end_date": "2026-06-30",
            "status": "active",
        },
    )
    assert term.status_code == 201

    school_class = client.post(
        "/api/v1/school/classes",
        headers=_headers(token),
        json={
            "academic_year_id": year_id,
            "code": "grade-10",
            "name": "Grade 10",
            "grade_level": 10,
        },
    )
    assert school_class.status_code == 201
    class_id = school_class.json()["id"]

    section = client.post(
        "/api/v1/school/sections",
        headers=_headers(token),
        json={
            "class_id": class_id,
            "code": "a",
            "name": "A",
            "capacity": 30,
        },
    )
    assert section.status_code == 201
    section_id = section.json()["id"]

    subject = client.post(
        "/api/v1/school/subjects",
        headers=_headers(token),
        json={
            "academic_year_id": year_id,
            "code": "math",
            "name": "Mathematics",
        },
    )
    assert subject.status_code == 201
    subject_id = subject.json()["id"]

    return year_id, class_id, section_id, subject_id


def _create_records(client, token, year_id, class_id, section_id, subject_id):
    staff = client.post(
        "/api/v1/school/staff",
        headers=_headers(token),
        json={
            "employee_number": "EMP-1",
            "full_name": "Test Teacher",
            "email": "teacher@portal.example",
            "department": "Academics",
            "designation": "Teacher",
        },
    )
    assert staff.status_code == 201

    student = client.post(
        "/api/v1/school/students",
        headers=_headers(token),
        json={
            "admission_number": "ST-1",
            "first_name": "Student",
            "last_name": "One",
        },
    )
    assert student.status_code == 201

    guardian = client.post(
        "/api/v1/school/guardians",
        headers=_headers(token),
        json={
            "full_name": "Guardian One",
            "email": "guardian@portal.example",
            "phone": "+923001111111",
        },
    )
    assert guardian.status_code == 201

    link = client.post(
        "/api/v1/school/guardian-links",
        headers=_headers(token),
        json={
            "guardian_id": guardian.json()["id"],
            "student_id": student.json()["id"],
            "relationship": "father",
            "is_primary": True,
        },
    )
    assert link.status_code == 201

    enrollment = client.post(
        "/api/v1/school/enrollments",
        headers=_headers(token),
        json={
            "student_id": student.json()["id"],
            "academic_year_id": year_id,
            "class_id": class_id,
            "section_id": section_id,
        },
    )
    assert enrollment.status_code == 201

    assignment = client.post(
        "/api/v1/school/teacher-assignments",
        headers=_headers(token),
        json={
            "academic_year_id": year_id,
            "class_id": class_id,
            "section_id": section_id,
            "subject_id": subject_id,
            "staff_id": staff.json()["id"],
        },
    )
    assert assignment.status_code == 201

    return staff.json(), student.json(), guardian.json(), link.json()


def test_complete_teacher_student_parent_workflows(
    client: TestClient,
    db,
    super_admin,
    admin_token,
):
    tenant, _, admin_token_value = _setup_school(
        client, db, super_admin, admin_token
    )
    year_id, class_id, section_id, subject_id = _create_academic_structure(
        client, admin_token_value
    )
    staff, student, guardian, guardian_link = _create_records(
        client,
        admin_token_value,
        year_id,
        class_id,
        section_id,
        subject_id,
    )

    teacher_role = _create_role(client, admin_token_value, "teacher")
    student_role = _create_role(client, admin_token_value, "student")
    parent_role = _create_role(client, admin_token_value, "parent")
    _grant_permissions(
        db,
        tenant.id,
        "teacher",
        [
            "teacher.dashboard.view",
            "teacher.roster.view",
            "teacher.attendance.manage",
            "teacher.assignments.manage",
            "teacher.resources.manage",
            "teacher.marks.manage",
        ],
    )
    _grant_permissions(
        db,
        tenant.id,
        "student",
        ["student.dashboard.view"],
    )
    _grant_permissions(
        db,
        tenant.id,
        "parent",
        ["parent.dashboard.view"],
    )

    teacher_user = _create_school_user(
        client, admin_token_value, "teacher@portal.example", "teacher"
    )
    student_user = _create_school_user(
        client, admin_token_value, "student@portal.example", "student"
    )
    parent_user = _create_school_user(
        client, admin_token_value, "parent@portal.example", "parent"
    )

    link_staff = client.post(
        f"/api/v1/school/staff/{staff['id']}/link-user",
        headers=_headers(admin_token_value),
        json={"school_user_id": teacher_user["id"]},
    )
    assert link_staff.status_code == 200
    link_student = client.post(
        f"/api/v1/school/students/{student['id']}/link-user",
        headers=_headers(admin_token_value),
        json={"school_user_id": student_user["id"]},
    )
    assert link_student.status_code == 200
    link_guardian = client.post(
        f"/api/v1/school/guardians/{guardian['id']}/link-user",
        headers=_headers(admin_token_value),
        json={"school_user_id": parent_user["id"]},
    )
    assert link_guardian.status_code == 200
    verify_guardian = client.post(
        f"/api/v1/school/guardians/{guardian['id']}/verify",
        headers=_headers(admin_token_value),
    )
    assert verify_guardian.status_code == 200
    verify_link = client.post(
        f"/api/v1/school/guardian-links/{guardian_link['id']}/verify",
        headers=_headers(admin_token_value),
    )
    assert verify_link.status_code == 200

    teacher_token = _school_login(
        client, tenant, "teacher@portal.example", "teacher"
    )
    student_token = _school_login(
        client, tenant, "student@portal.example", "student"
    )
    parent_token = _school_login(
        client, tenant, "parent@portal.example", "parent"
    )

    dashboard = client.get(
        "/api/v1/teacher/dashboard",
        headers=_headers(teacher_token),
    )
    assert dashboard.status_code == 200
    assert len(dashboard.json()["assignments"]) == 1

    roster = client.get(
        "/api/v1/teacher/roster",
        headers=_headers(teacher_token),
        params={
            "academic_year_id": year_id,
            "class_id": class_id,
            "section_id": section_id,
            "subject_id": subject_id,
        },
    )
    assert roster.status_code == 200
    assert len(roster.json()) == 1

    session = client.post(
        "/api/v1/teacher/attendance/sessions",
        headers=_headers(teacher_token),
        json={
            "academic_year_id": year_id,
            "class_id": class_id,
            "section_id": section_id,
            "subject_id": subject_id,
            "session_date": "2026-01-01",
            "cutoff_at": "2025-12-31T00:00:00Z",
        },
    )
    assert session.status_code == 201
    session_id = session.json()["id"]

    records = client.post(
        f"/api/v1/teacher/attendance/sessions/{session_id}/records",
        headers=_headers(teacher_token),
        json={
            "records": [
                {"student_id": student["id"], "status": "present"}
            ]
        },
    )
    assert records.status_code == 201
    record_id = records.json()[0]["id"]

    correction = client.post(
        "/api/v1/teacher/attendance/corrections",
        headers=_headers(teacher_token),
        json={
            "attendance_record_id": record_id,
            "corrected_status": "absent",
            "reason": "Student was absent",
        },
    )
    assert correction.status_code == 201
    assert correction.json()["status"] == "pending"

    approved = client.post(
        f"/api/v1/school/attendance/corrections/{correction.json()['id']}/approve",
        headers=_headers(admin_token_value),
        json={"reason": "Verified"},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    assignment = client.post(
        "/api/v1/teacher/assignments",
        headers=_headers(teacher_token),
        json={
            "academic_year_id": year_id,
            "class_id": class_id,
            "section_id": section_id,
            "subject_id": subject_id,
            "title": "Homework",
            "description": "Complete exercises",
            "publish_at": "2026-12-01T00:00:00Z",
            "due_at": "2030-12-31T00:00:00Z",
            "status": "published",
        },
    )
    assert assignment.status_code == 201
    assignment_id = assignment.json()["id"]

    resource = client.post(
        "/api/v1/teacher/resources",
        headers=_headers(teacher_token),
        json={
            "academic_year_id": year_id,
            "class_id": class_id,
            "section_id": section_id,
            "subject_id": subject_id,
            "title": "Lesson",
            "resource_type": "link",
            "resource_url": "https://example.com/lesson",
        },
    )
    assert resource.status_code == 201

    marks = client.post(
        "/api/v1/teacher/marks",
        headers=_headers(teacher_token),
        json={
            "academic_year_id": year_id,
            "class_id": class_id,
            "section_id": section_id,
            "subject_id": subject_id,
            "student_id": student["id"],
            "assessment_name": "Quiz",
            "max_marks": 100,
            "marks": 85,
        },
    )
    assert marks.status_code == 201
    marks_id = marks.json()["id"]

    submitted_marks = client.post(
        f"/api/v1/teacher/marks/{marks_id}/submit",
        headers=_headers(teacher_token),
    )
    assert submitted_marks.status_code == 200

    approved_marks = client.post(
        f"/api/v1/school/marks/{marks_id}/approve",
        headers=_headers(admin_token_value),
        json={"reason": "Reviewed"},
    )
    assert approved_marks.status_code == 200
    assert approved_marks.json()["status"] == "approved"

    submission = client.post(
        f"/api/v1/student/assignments/{assignment_id}/submit",
        headers=_headers(student_token),
        json={"submission_text": "Completed"},
    )
    assert submission.status_code == 200, submission.text

    submissions = client.get(
        f"/api/v1/teacher/assignments/{assignment_id}/submissions",
        headers=_headers(teacher_token),
    )
    assert submissions.status_code == 200
    assert len(submissions.json()) == 1

    returned = client.post(
        f"/api/v1/teacher/assignments/{assignment_id}/submissions/"
        f"{submission.json()['id']}/return",
        headers=_headers(teacher_token),
        json={"reason": "Please add supporting details"},
    )
    assert returned.status_code == 200
    assert returned.json()["status"] == "returned"

    profile_change = client.post(
        "/api/v1/student/profile-change-requests",
        headers=_headers(student_token),
        json={
            "requested_changes": {"first_name": "Updated"},
            "reason": "Legal name correction",
        },
    )
    assert profile_change.status_code == 201

    profile_approved = client.post(
        f"/api/v1/school/profile-change-requests/"
        f"{profile_change.json()['id']}/approve",
        headers=_headers(admin_token_value),
        json={"reason": "Verified"},
    )
    assert profile_approved.status_code == 200
    assert profile_approved.json()["status"] == "approved"

    student_dashboard = client.get(
        "/api/v1/student/dashboard",
        headers=_headers(student_token),
    )
    assert student_dashboard.status_code == 200
    assert len(student_dashboard.json()["assignments"]) == 1

    published_result = PublishedResult(
        tenant_id=tenant.id,
        student_id=UUID(student["id"]),
        academic_year_id=UUID(year_id),
        term_id=db.scalar(
            select(AcademicTerm).where(AcademicTerm.tenant_id == tenant.id)
        ).id,
        assessment_name="Final",
        result_data={"grade": "A"},
        status=PublishedResultStatus.PUBLISHED,
        published_at=datetime.now(timezone.utc),
    )
    db.add(published_result)
    db.add(
        StudentFeeStatus(
            tenant_id=tenant.id,
            student_id=UUID(student["id"]),
            academic_year_id=UUID(year_id),
            invoice_number="INV-1",
            status="unpaid",
            outstanding_amount=100,
            currency="PKR",
        )
    )
    db.add(
        StudentTransportAssignment(
            tenant_id=tenant.id,
            student_id=UUID(student["id"]),
            route_id=UUID("00000000-0000-0000-0000-000000000001"),
            stop_id=UUID("00000000-0000-0000-0000-000000000002"),
        )
    )
    db.add(
        LibraryLoan(
            tenant_id=tenant.id,
            copy_id=UUID("00000000-0000-0000-0000-000000000003"),
            borrower_type="student",
            borrower_id=UUID(student["id"]),
            issued_at=datetime.now(timezone.utc),
            due_at=datetime.now(timezone.utc),
            fine_amount=0,
            status="issued",
        )
    )
    db.add(
        StudentProgressSummary(
            tenant_id=tenant.id,
            student_id=UUID(student["id"]),
            academic_year_id=UUID(year_id),
            attendance_percent=95,
            assignment_completion_percent=80,
            assessment_summary={"average": "A"},
        )
    )
    db.commit()

    parent_children = client.get(
        "/api/v1/parent/children",
        headers=_headers(parent_token),
    )
    assert parent_children.status_code == 200
    assert len(parent_children.json()) == 1

    parent_dashboard = client.get(
        f"/api/v1/parent/children/{student['id']}/dashboard",
        headers=_headers(parent_token),
    )
    assert parent_dashboard.status_code == 200
    assert len(parent_dashboard.json()["results"]) == 1
    assert len(parent_dashboard.json()["fee_status"]) == 1
    assert len(parent_dashboard.json()["transport"]) == 1
    assert len(parent_dashboard.json()["library"]) == 1
    assert len(parent_dashboard.json()["progress"]) == 1


def test_mobile_home_returns_active_role_permissions(
    client: TestClient,
    db,
    super_admin,
    admin_token,
):
    _, _, school_token = _setup_school(client, db, super_admin, admin_token)

    response = client.get(
        "/api/v1/mobile/home",
        headers=_headers(school_token),
    )

    assert response.status_code == 200
    permissions = response.json()["permissions"]
    assert "finance.fees.manage" in permissions
    assert "admission.applications.manage" in permissions

    for path in (
        "/api/v1/hr/departments",
        "/api/v1/hr/designations",
        "/api/v1/support/transport/drivers",
        "/api/v1/support/library/books",
        "/api/v1/support/library/categories",
        "/api/v1/support/library/loans",
        "/api/v1/support/inventory/items",
    ):
        records = client.get(path, headers=_headers(school_token))
        assert records.status_code == 200, path
        assert records.json() == []
