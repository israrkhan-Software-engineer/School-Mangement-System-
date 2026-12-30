from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models.audit import AuditEvent
from app.models.tenant import (
    Tenant,
    TenantApplication,
    TenantApplicationStatus,
)


def _headers(token):
    return {"Authorization": f"Bearer {token}"}


def _tenant(db, super_admin, slug):
    application = TenantApplication(
        school_name=slug.replace("-", " ").title(),
        slug=slug,
        contact_name="School Owner",
        contact_email=f"owner@{slug}.example",
        status=TenantApplicationStatus.APPROVED,
        reviewed_by_id=super_admin.id,
    )
    db.add(application)
    db.flush()
    tenant = Tenant(
        application_id=application.id,
        name=application.school_name,
        slug=slug,
    )
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    return tenant


def _bootstrap(client: TestClient, tenant, admin_token, email):
    response = client.post(
        f"/api/v1/platform/tenants/{tenant.id}/bootstrap-admin",
        headers=_headers(admin_token),
        json={
            "email": email,
            "full_name": "School Admin",
            "password": "SchoolAdminPassword1",
        },
    )
    assert response.status_code == 200


def _school_login(client: TestClient, tenant, email):
    response = client.post(
        "/api/v1/school/auth/login",
        json={
            "tenant_slug": tenant.slug,
            "email": email,
            "password": "SchoolAdminPassword1",
            "role_code": "school_admin",
        },
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_school_profile_settings_and_audit(
    client: TestClient,
    admin_token,
    super_admin,
    db,
):
    tenant = _tenant(db, super_admin, "config-school")
    email = "admin@config-school.example"
    _bootstrap(client, tenant, admin_token, email)
    token = _school_login(client, tenant, email)

    profile = client.put(
        "/api/v1/school/profile",
        headers=_headers(token),
        json={
            "name": "Configuration School",
            "official_identifier": "S-100",
            "contact_email": "office@config-school.example",
            "timezone": "Asia/Karachi",
            "currency": "pkr",
        },
    )
    assert profile.status_code == 200
    assert profile.json()["currency"] == "PKR"

    setting = client.put(
        "/api/v1/school/settings/attendance.late_policy",
        headers=_headers(token),
        json={"value": {"grace_minutes": 10, "status": "late"}},
    )
    assert setting.status_code == 200
    assert setting.json()["value"]["grace_minutes"] == 10

    invalid_setting = client.put(
        "/api/v1/school/settings/Invalid Key",
        headers=_headers(token),
        json={"value": True},
    )
    assert invalid_setting.status_code == 400

    settings = client.get(
        "/api/v1/school/settings",
        headers=_headers(token),
    )
    assert settings.status_code == 200
    assert settings.json()[0]["key"] == "attendance.late_policy"

    audit_events = db.scalars(select(AuditEvent)).all()
    actions = {event.action for event in audit_events}
    assert "school_profile.updated" in actions
    assert "school_setting.updated" in actions


def test_academic_year_active_transition(
    client: TestClient,
    admin_token,
    super_admin,
    db,
):
    tenant = _tenant(db, super_admin, "year-school")
    email = "admin@year-school.example"
    _bootstrap(client, tenant, admin_token, email)
    token = _school_login(client, tenant, email)

    first = client.post(
        "/api/v1/school/academic-years",
        headers=_headers(token),
        json={
            "code": "2026",
            "name": "Academic Year 2026",
            "start_date": "2026-01-01",
            "end_date": "2026-12-31",
            "status": "active",
        },
    )
    assert first.status_code == 201

    second = client.post(
        "/api/v1/school/academic-years",
        headers=_headers(token),
        json={
            "code": "2027",
            "name": "Academic Year 2027",
            "start_date": "2027-01-01",
            "end_date": "2027-12-31",
            "status": "active",
        },
    )
    assert second.status_code == 201

    years = client.get(
        "/api/v1/school/academic-years",
        headers=_headers(token),
    )
    assert years.status_code == 200
    by_code = {item["code"]: item for item in years.json()}
    assert by_code["2026"]["status"] == "inactive"
    assert by_code["2027"]["status"] == "active"


def test_academic_term_bounds_and_active_transition(
    client: TestClient,
    admin_token,
    super_admin,
    db,
):
    tenant = _tenant(db, super_admin, "term-school")
    email = "admin@term-school.example"
    _bootstrap(client, tenant, admin_token, email)
    token = _school_login(client, tenant, email)

    year = client.post(
        "/api/v1/school/academic-years",
        headers=_headers(token),
        json={
            "code": "2026",
            "name": "Academic Year 2026",
            "start_date": "2026-01-01",
            "end_date": "2026-12-31",
            "status": "active",
        },
    )
    year_id = year.json()["id"]

    first = client.post(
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
    assert first.status_code == 201

    second = client.post(
        f"/api/v1/school/academic-years/{year_id}/terms",
        headers=_headers(token),
        json={
            "code": "term-2",
            "name": "Term 2",
            "start_date": "2026-07-01",
            "end_date": "2026-12-31",
            "status": "active",
        },
    )
    assert second.status_code == 201

    outside = client.post(
        f"/api/v1/school/academic-years/{year_id}/terms",
        headers=_headers(token),
        json={
            "code": "outside",
            "name": "Outside",
            "start_date": "2026-12-01",
            "end_date": "2027-01-15",
            "status": "draft",
        },
    )
    assert outside.status_code == 400

    terms = client.get(
        f"/api/v1/school/academic-years/{year_id}/terms",
        headers=_headers(token),
    )
    by_code = {item["code"]: item for item in terms.json()}
    assert by_code["term-1"]["status"] == "inactive"
    assert by_code["term-2"]["status"] == "active"


def test_profile_isolated_by_tenant(
    client: TestClient,
    admin_token,
    super_admin,
    db,
):
    tenant_one = _tenant(db, super_admin, "tenant-one")
    tenant_two = _tenant(db, super_admin, "tenant-two")
    email_one = "admin@tenant-one.example"
    email_two = "admin@tenant-two.example"
    _bootstrap(client, tenant_one, admin_token, email_one)
    _bootstrap(client, tenant_two, admin_token, email_two)
    token_one = _school_login(client, tenant_one, email_one)
    token_two = _school_login(client, tenant_two, email_two)

    update_one = client.put(
        "/api/v1/school/profile",
        headers=_headers(token_one),
        json={"name": "Tenant One School", "currency": "PKR"},
    )
    assert update_one.status_code == 200

    update_two = client.put(
        "/api/v1/school/profile",
        headers=_headers(token_two),
        json={"name": "Tenant Two School", "currency": "PKR"},
    )
    assert update_two.status_code == 200

    read_one = client.get(
        "/api/v1/school/profile",
        headers=_headers(token_one),
    )
    read_two = client.get(
        "/api/v1/school/profile",
        headers=_headers(token_two),
    )
    assert read_one.json()["name"] == "Tenant One School"
    assert read_two.json()["name"] == "Tenant Two School"
