import os

os.environ.setdefault("SMS_DATABASE_URL", "sqlite+pysqlite://")
os.environ.setdefault(
    "SMS_JWT_SECRET", "test-secret-that-is-long-enough-32-chars"
)

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import (
    AuditEvent,
    PlatformLoginHistory,
    PlatformPasswordResetToken,
    PlatformSession,
    PlatformUser,
    Assignment,
    AssignmentSubmission,
    AttendanceCorrection,
    AttendanceRecord,
    AttendanceSession,
    AcademicTerm,
    AcademicYear,
    CalendarEvent,
    Classroom,
    SchoolLoginHistory,
    SchoolPasswordResetToken,
    SchoolPermission,
    LearningResource,
    LibraryLoan,
    Guardian,
    GuardianStudentLink,
    SchoolProfile,
    SchoolRole,
    MarksEntry,
    SchoolClass,
    SchoolSection,
    SchoolSubject,
    SchoolSetting,
    SchoolRolePermission,
    SchoolSession,
    SchoolUser,
    SchoolUserRole,
    SupportAccessGrant,
    PublishedResult,
    StudentProfileChangeRequest,
    StudentProgressSummary,
    Notice,
    Staff,
    Student,
    StudentEnrollment,
    TeacherAssignment,
    TimetableEntry,
    StudentFeeStatus,
    StudentTransportAssignment,
    Tenant,
    TenantApplication,
)
from app.security.rate_limit import (
    login_limiter,
    reset_limiter,
    school_login_limiter,
    school_reset_limiter,
)
from app.security.passwords import hash_password
from datetime import datetime, timezone


engine = create_engine(
    "sqlite+pysqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


@pytest.fixture(autouse=True)
def database():
    login_limiter.clear()
    reset_limiter.clear()
    school_login_limiter.clear()
    school_reset_limiter.clear()
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def super_admin(db):
    user = PlatformUser(
        email="admin@example.com",
        full_name="Platform Admin",
        password_hash=hash_password("StrongPassword1"),
        mfa_enabled=False,
        email_verified_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def admin_token(client, super_admin):
    response = client.post(
        "/api/v1/platform/auth/login",
        json={
            "email": super_admin.email,
            "password": "StrongPassword1",
        },
    )
    assert response.status_code == 200
    return response.json()["access_token"]

