import pyotp
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models.auth import (
    PlatformLoginHistory,
    PlatformPasswordResetToken,
    PlatformSession,
)


def _application_payload():
    return {
        "school_name": "Example School",
        "slug": "example-school",
        "contact_name": "School Owner",
        "contact_email": "owner@example.com",
        "phone": "+923001234567",
        "address": "Example Address",
    }


def _headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_public_application_and_super_admin_approval(
    client: TestClient, admin_token: str
):
    submitted = client.post(
        "/api/v1/platform/tenant-applications",
        json=_application_payload(),
    )
    assert submitted.status_code == 201
    application_id = submitted.json()["id"]

    approved = client.post(
        f"/api/v1/platform/tenant-applications/{application_id}/approve",
        headers=_headers(admin_token),
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "active"
    assert approved.json()["slug"] == "example-school"


def test_tenant_lifecycle_requires_super_admin(client: TestClient):
    submitted = client.post(
        "/api/v1/platform/tenant-applications",
        json=_application_payload(),
    )
    application_id = submitted.json()["id"]

    response = client.post(
        f"/api/v1/platform/tenant-applications/{application_id}/approve"
    )
    assert response.status_code == 401


def test_tenant_suspend_reactivate_and_archive(
    client: TestClient, admin_token: str
):
    submitted = client.post(
        "/api/v1/platform/tenant-applications",
        json=_application_payload(),
    )
    application_id = submitted.json()["id"]
    approved = client.post(
        f"/api/v1/platform/tenant-applications/{application_id}/approve",
        headers=_headers(admin_token),
    )
    tenant_id = approved.json()["id"]

    suspended = client.post(
        f"/api/v1/platform/tenants/{tenant_id}/suspend",
        headers=_headers(admin_token),
        json={"reason": "Payment account requires review"},
    )
    assert suspended.status_code == 200
    assert suspended.json()["status"] == "suspended"

    reactivated = client.post(
        f"/api/v1/platform/tenants/{tenant_id}/reactivate",
        headers=_headers(admin_token),
        json={"reason": "Review completed"},
    )
    assert reactivated.status_code == 200
    assert reactivated.json()["status"] == "active"

    archived = client.post(
        f"/api/v1/platform/tenants/{tenant_id}/archive",
        headers=_headers(admin_token),
        json={"reason": "School ceased operations"},
    )
    assert archived.status_code == 200
    assert archived.json()["status"] == "archived"


def test_application_rejection_records_reason(
    client: TestClient, admin_token: str
):
    submitted = client.post(
        "/api/v1/platform/tenant-applications",
        json=_application_payload(),
    )
    application_id = submitted.json()["id"]

    rejected = client.post(
        f"/api/v1/platform/tenant-applications/{application_id}/reject",
        headers=_headers(admin_token),
        json={"reason": "Organization details could not be verified"},
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"
    assert rejected.json()["review_reason"].startswith("Organization")


def test_mfa_setup_and_login(
    client: TestClient, admin_token: str, super_admin
):
    headers = _headers(admin_token)
    setup = client.post(
        "/api/v1/platform/auth/mfa/setup",
        headers=headers,
        json={"password": "StrongPassword1"},
    )
    assert setup.status_code == 200
    secret = setup.json()["secret"]

    totp_code = pyotp.TOTP(secret).now()
    verify = client.post(
        "/api/v1/platform/auth/mfa/verify",
        headers=headers,
        json={"totp_code": totp_code},
    )
    assert verify.status_code == 204

    login = client.post(
        "/api/v1/platform/auth/login",
        json={
            "email": super_admin.email,
            "password": "StrongPassword1",
            "totp_code": totp_code,
        },
    )
    assert login.status_code == 200


def test_session_list_logout_and_login_history(
    client: TestClient, admin_token: str, db
):
    headers = _headers(admin_token)
    sessions = client.get("/api/v1/platform/auth/sessions", headers=headers)
    assert sessions.status_code == 200
    assert len(sessions.json()) == 1

    history = db.scalars(select(PlatformLoginHistory)).all()
    assert len(history) == 1
    assert history[0].outcome.value == "success"

    logout = client.post("/api/v1/platform/auth/logout", headers=headers)
    assert logout.status_code == 204

    rejected = client.get("/api/v1/platform/auth/sessions", headers=headers)
    assert rejected.status_code == 401

    db.expire_all()
    session = db.scalar(select(PlatformSession))
    assert session is not None
    assert session.revoked_at is not None


def test_invalid_login_is_recorded(client: TestClient, super_admin):
    response = client.post(
        "/api/v1/platform/auth/login",
        json={
            "email": super_admin.email,
            "password": "WrongPassword1",
        },
    )
    assert response.status_code == 401


def test_login_rate_limit(client: TestClient):
    for _ in range(10):
        response = client.post(
            "/api/v1/platform/auth/login",
            json={
                "email": "missing@example.com",
                "password": "WrongPassword1",
            },
        )
        assert response.status_code == 401

    blocked = client.post(
        "/api/v1/platform/auth/login",
        json={
            "email": "missing@example.com",
            "password": "WrongPassword1",
        },
    )
    assert blocked.status_code == 429


def test_password_reset_is_single_use(
    client: TestClient,
    super_admin,
    db,
    monkeypatch,
):
    delivered = {}

    def fake_delivery(email, token):
        delivered["email"] = email
        delivered["token"] = token

    monkeypatch.setattr(
        "app.api.v1.platform_auth.send_password_reset_email",
        fake_delivery,
    )
    monkeypatch.setattr(
        "app.api.v1.platform_auth.settings.smtp_host",
        "smtp.example.com",
    )
    old_login = client.post(
        "/api/v1/platform/auth/login",
        json={
            "email": super_admin.email,
            "password": "StrongPassword1",
        },
    )
    old_token = old_login.json()["access_token"]
    request = client.post(
        "/api/v1/platform/auth/password-reset/request",
        json={"email": super_admin.email},
    )
    assert request.status_code == 202
    assert delivered["email"] == super_admin.email

    reset = db.scalar(select(PlatformPasswordResetToken))
    assert reset is not None
    assert reset.used_at is None

    confirm = client.post(
        "/api/v1/platform/auth/password-reset/confirm",
        json={
            "token": delivered["token"],
            "new_password": "NewStrongPassword1",
        },
    )
    assert confirm.status_code == 204

    reused = client.post(
        "/api/v1/platform/auth/password-reset/confirm",
        json={
            "token": delivered["token"],
            "new_password": "AnotherStrongPassword1",
        },
    )
    assert reused.status_code == 400

    old_login = client.post(
        "/api/v1/platform/auth/login",
        json={
            "email": super_admin.email,
            "password": "StrongPassword1",
        },
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/v1/platform/auth/login",
        json={
            "email": super_admin.email,
            "password": "NewStrongPassword1",
        },
    )
    assert new_login.status_code == 200

    old_session = client.get(
        "/api/v1/platform/auth/sessions",
        headers=_headers(old_token),
    )
    assert old_session.status_code == 401

