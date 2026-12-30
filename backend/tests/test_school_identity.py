from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models.school_identity import (
    SchoolLoginHistory,
    SchoolPasswordResetToken,
)
from app.models.tenant import (
    Tenant,
    TenantApplication,
    TenantApplicationStatus,
)


def _headers(token):
    return {"Authorization": f"Bearer {token}"}


def _tenant(db, super_admin):
    application = TenantApplication(
        school_name="Test School",
        slug="test-school",
        contact_name="School Owner",
        contact_email="owner@test-school.example",
        status=TenantApplicationStatus.APPROVED,
        reviewed_by_id=super_admin.id,
    )
    db.add(application)
    db.flush()
    tenant = Tenant(
        application_id=application.id,
        name="Test School",
        slug="test-school",
    )
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    return tenant


def _bootstrap(client: TestClient, tenant, admin_token):
    response = client.post(
        f"/api/v1/platform/tenants/{tenant.id}/bootstrap-admin",
        headers=_headers(admin_token),
        json={
            "email": "admin@test-school.example",
            "full_name": "School Admin",
            "password": "SchoolAdminPassword1",
        },
    )
    assert response.status_code == 200
    return response.json()


def _school_login(client: TestClient, tenant, role_code="school_admin"):
    response = client.post(
        "/api/v1/school/auth/login",
        json={
            "tenant_slug": tenant.slug,
            "email": "admin@test-school.example",
            "password": "SchoolAdminPassword1",
            "role_code": role_code,
        },
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_school_bootstrap_login_and_permission(
    client: TestClient, admin_token, super_admin, db
):
    tenant = _tenant(db, super_admin)
    _bootstrap(client, tenant, admin_token)
    school_token = _school_login(client, tenant)

    response = client.post(
        "/api/v1/school/users",
        headers=_headers(school_token),
        json={
            "email": "teacher@test-school.example",
            "full_name": "Test Teacher",
            "password": "TeacherPassword1",
            "role_code": "school_admin",
        },
    )
    assert response.status_code == 201
    assert response.json()["tenant_id"] == str(tenant.id)


def test_school_permission_denied_for_unassigned_role(
    client: TestClient, admin_token, super_admin, db
):
    tenant = _tenant(db, super_admin)
    _bootstrap(client, tenant, admin_token)
    school_token = _school_login(client, tenant)

    role = client.post(
        "/api/v1/school/roles",
        headers=_headers(school_token),
        json={"code": "teacher", "name": "Teacher"},
    )
    assert role.status_code == 201

    created = client.post(
        "/api/v1/school/users",
        headers=_headers(school_token),
        json={
            "email": "teacher@test-school.example",
            "full_name": "Test Teacher",
            "password": "TeacherPassword1",
            "role_code": "teacher",
        },
    )
    assert created.status_code == 201

    teacher_login = client.post(
        "/api/v1/school/auth/login",
        json={
            "tenant_slug": tenant.slug,
            "email": "teacher@test-school.example",
            "password": "TeacherPassword1",
            "role_code": "teacher",
        },
    )
    assert teacher_login.status_code == 200

    denied = client.post(
        "/api/v1/school/users",
        headers=_headers(teacher_login.json()["access_token"]),
        json={
            "email": "another@test-school.example",
            "full_name": "Another User",
            "password": "AnotherPassword1",
            "role_code": "teacher",
        },
    )
    assert denied.status_code == 403


def test_school_role_switch(
    client: TestClient, admin_token, super_admin, db
):
    tenant = _tenant(db, super_admin)
    bootstrap = _bootstrap(client, tenant, admin_token)
    school_token = _school_login(client, tenant)

    role = client.post(
        "/api/v1/school/roles",
        headers=_headers(school_token),
        json={"code": "teacher", "name": "Teacher"},
    )
    assert role.status_code == 201

    assignment = client.post(
        f"/api/v1/school/users/{bootstrap['id']}/roles",
        headers=_headers(school_token),
        json={"role_id": role.json()["id"]},
    )
    assert assignment.status_code == 201

    switched = client.post(
        "/api/v1/school/auth/switch-role",
        headers=_headers(school_token),
        json={"role_code": "teacher"},
    )
    assert switched.status_code == 200
    assert switched.json()["role_id"] == role.json()["id"]


def test_support_access_grant_and_check(
    client: TestClient, admin_token, super_admin, db
):
    tenant = _tenant(db, super_admin)
    grant = client.post(
        f"/api/v1/platform/support-access/{tenant.id}",
        headers=_headers(admin_token),
        json={"reason": "Investigate tenant issue", "expires_in_minutes": 30},
    )
    assert grant.status_code == 200

    check = client.get(
        f"/api/v1/platform/support-access/{tenant.id}/check",
        headers=_headers(admin_token),
    )
    assert check.status_code == 200
    assert check.json()["support_access"] == "active"


def test_cross_tenant_school_login_is_denied(
    client: TestClient, admin_token, super_admin, db
):
    tenant = _tenant(db, super_admin)
    _bootstrap(client, tenant, admin_token)

    wrong = client.post(
        "/api/v1/school/auth/login",
        json={
            "tenant_slug": "another-school",
            "email": "admin@test-school.example",
            "password": "SchoolAdminPassword1",
        },
    )
    assert wrong.status_code == 401


def test_school_login_history_and_password_reset(
    client: TestClient,
    admin_token,
    super_admin,
    db,
    monkeypatch,
):
    tenant = _tenant(db, super_admin)
    _bootstrap(client, tenant, admin_token)
    old_token = _school_login(client, tenant)

    history = db.scalars(select(SchoolLoginHistory)).all()
    assert len(history) == 1
    assert history[0].outcome.value == "success"

    delivered = {}

    def fake_delivery(email, token):
        delivered["email"] = email
        delivered["token"] = token

    monkeypatch.setattr(
        "app.api.v1.school_auth.send_password_reset_email",
        fake_delivery,
    )
    monkeypatch.setattr(
        "app.api.v1.school_auth.settings.smtp_host",
        "smtp.example.com",
    )
    request = client.post(
        "/api/v1/school/auth/password-reset/request",
        json={
            "tenant_slug": tenant.slug,
            "email": "admin@test-school.example",
        },
    )
    assert request.status_code == 202
    assert delivered["email"] == "admin@test-school.example"

    reset = db.scalar(select(SchoolPasswordResetToken))
    assert reset is not None
    assert reset.used_at is None

    confirm = client.post(
        "/api/v1/school/auth/password-reset/confirm",
        json={
            "tenant_slug": tenant.slug,
            "token": delivered["token"],
            "new_password": "NewSchoolAdminPassword1",
        },
    )
    assert confirm.status_code == 204

    reused = client.post(
        "/api/v1/school/auth/password-reset/confirm",
        json={
            "tenant_slug": tenant.slug,
            "token": delivered["token"],
            "new_password": "AnotherSchoolAdminPassword1",
        },
    )
    assert reused.status_code == 400

    old_login = client.post(
        "/api/v1/school/auth/login",
        json={
            "tenant_slug": tenant.slug,
            "email": "admin@test-school.example",
            "password": "SchoolAdminPassword1",
            "role_code": "school_admin",
        },
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/v1/school/auth/login",
        json={
            "tenant_slug": tenant.slug,
            "email": "admin@test-school.example",
            "password": "NewSchoolAdminPassword1",
            "role_code": "school_admin",
        },
    )
    assert new_login.status_code == 200

    old_session = client.get(
        "/api/v1/school/auth/sessions",
        headers=_headers(old_token),
    )
    assert old_session.status_code == 401


def test_school_login_rate_limit(client: TestClient, super_admin, db):
    tenant = _tenant(db, super_admin)
    for _ in range(10):
        response = client.post(
            "/api/v1/school/auth/login",
            json={
                "tenant_slug": tenant.slug,
                "email": "missing@test-school.example",
                "password": "WrongPassword1",
            },
        )
        assert response.status_code == 401

    blocked = client.post(
        "/api/v1/school/auth/login",
        json={
            "tenant_slug": tenant.slug,
            "email": "missing@test-school.example",
            "password": "WrongPassword1",
        },
    )
    assert blocked.status_code == 429
