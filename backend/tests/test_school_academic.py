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
        school_name="Academic School",
        slug="academic-school",
        contact_name="Owner",
        contact_email="owner@academic.example",
        status=TenantApplicationStatus.APPROVED,
        reviewed_by_id=super_admin.id,
    )
    db.add(application)
    db.flush()
    tenant = Tenant(
        application_id=application.id,
        name="Academic School",
        slug="academic-school",
    )
    db.add(tenant)
    db.commit()
    db.refresh(tenant)

    bootstrap = client.post(
        f"/api/v1/platform/tenants/{tenant.id}/bootstrap-admin",
        headers=_headers(admin_token),
        json={
            "email": "admin@academic.example",
            "full_name": "School Admin",
            "password": "SchoolAdminPassword1",
        },
    )
    assert bootstrap.status_code == 200

    login = client.post(
        "/api/v1/school/auth/login",
        json={
            "tenant_slug": tenant.slug,
            "email": "admin@academic.example",
            "password": "SchoolAdminPassword1",
            "role_code": "school_admin",
        },
    )
    assert login.status_code == 200
    return tenant, login.json()["access_token"]


def test_class_section_subject_and_timetable(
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

    term = client.post(
        f"/api/v1/school/academic-years/{year_id}/terms",
        headers=headers,
        json={
            "code": "term-1",
            "name": "Term 1",
            "start_date": "2026-01-01",
            "end_date": "2026-06-30",
            "status": "active",
        },
    )
    assert term.status_code == 201
    term_id = term.json()["id"]

    school_class = client.post(
        "/api/v1/school/classes",
        headers=headers,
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
        headers=headers,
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
        headers=headers,
        json={
            "academic_year_id": year_id,
            "code": "math",
            "name": "Mathematics",
        },
    )
    assert subject.status_code == 201
    subject_id = subject.json()["id"]

    classroom = client.post(
        "/api/v1/school/classrooms",
        headers=headers,
        json={"code": "room-1", "name": "Room 1", "capacity": 35},
    )
    assert classroom.status_code == 201
    classroom_id = classroom.json()["id"]

    staff = client.post(
        "/api/v1/school/staff",
        headers=headers,
        json={
            "employee_number": "EMP-1",
            "full_name": "Test Teacher",
            "email": "teacher@academic.example",
            "department": "Academics",
            "designation": "Teacher",
        },
    )
    assert staff.status_code == 201
    staff_id = staff.json()["id"]

    assignment = client.post(
        "/api/v1/school/teacher-assignments",
        headers=headers,
        json={
            "academic_year_id": year_id,
            "class_id": class_id,
            "section_id": section_id,
            "subject_id": subject_id,
            "staff_id": staff_id,
        },
    )
    assert assignment.status_code == 201

    timetable = client.post(
        "/api/v1/school/timetable",
        headers=headers,
        json={
            "academic_year_id": year_id,
            "term_id": term_id,
            "class_id": class_id,
            "section_id": section_id,
            "subject_id": subject_id,
            "staff_id": staff_id,
            "classroom_id": classroom_id,
            "weekday": 0,
            "start_time": "08:00:00",
            "end_time": "09:00:00",
        },
    )
    assert timetable.status_code == 201

    listed = client.get("/api/v1/school/timetable", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1


def test_student_guardian_enrollment_and_notices(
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
    class_id = school_class.json()["id"]
    section = client.post(
        "/api/v1/school/sections",
        headers=headers,
        json={"class_id": class_id, "code": "a", "name": "A", "capacity": 30},
    )
    section_id = section.json()["id"]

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

    guardian = client.post(
        "/api/v1/school/guardians",
        headers=headers,
        json={
            "full_name": "Guardian One",
            "email": "guardian@academic.example",
            "phone": "+923001111111",
        },
    )
    assert guardian.status_code == 201
    guardian_id = guardian.json()["id"]

    link = client.post(
        "/api/v1/school/guardian-links",
        headers=headers,
        json={
            "guardian_id": guardian_id,
            "student_id": student_id,
            "relationship": "father",
            "is_primary": True,
        },
    )
    assert link.status_code == 201

    enrollment = client.post(
        "/api/v1/school/enrollments",
        headers=headers,
        json={
            "student_id": student_id,
            "academic_year_id": year_id,
            "class_id": class_id,
            "section_id": section_id,
        },
    )
    assert enrollment.status_code == 201

    duplicate = client.post(
        "/api/v1/school/enrollments",
        headers=headers,
        json={
            "student_id": student_id,
            "academic_year_id": year_id,
            "class_id": class_id,
            "section_id": section_id,
        },
    )
    assert duplicate.status_code == 400

    notice = client.post(
        "/api/v1/school/notices",
        headers=headers,
        json={
            "title": "School Notice",
            "body": "Important information",
            "audience": "all",
            "publish_at": "2026-01-01T08:00:00Z",
        },
    )
    assert notice.status_code == 201

    calendar = client.post(
        "/api/v1/school/calendar-events",
        headers=headers,
        json={
            "title": "Holiday",
            "event_type": "holiday",
            "start_date": "2026-02-01",
            "end_date": "2026-02-01",
        },
    )
    assert calendar.status_code == 201
