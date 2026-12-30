from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.config import settings
from app.database import Base
from app.models import (
    AuditEvent,
    PlatformLoginHistory,
    PlatformPasswordResetToken,
    PlatformSession,
    PlatformUser,
    Payment,
    Assignment,
    AssignmentSubmission,
    AttendanceCorrection,
    AttendanceRecord,
    AttendanceSession,
    Concession,
    AcademicTerm,
    AcademicYear,
    Expense,
    FeeHead,
    FeePlan,
    FeePlanItem,
    FinancialPeriod,
    ExamMarks,
    ExamRecheckRequest,
    ExamResult,
    ExamSchedule,
    ExamSession,
    ExamSubject,
    EmploymentContract,
    EmploymentDocument,
    HRDepartment,
    HRDesignation,
    LeaveApplication,
    LeaveBalance,
    LeaveType,
    Payroll,
    InventoryAsset,
    InventoryItem,
    InventoryLocation,
    InventoryMovement,
    LibraryBook,
    LibraryCopy,
    LibraryLoan,
    LibraryReservation,
    PurchaseRequest,
    StudentTransportAssignment,
    TransportDriver,
    TransportRoute,
    TransportStop,
    TransportVehicle,
    AsyncJob,
    NotificationOutbox,
    PushDevice,
    PlatformSetting,
    SubscriptionPlan,
    TenantSubscription,
    PlatformSetting,
    SubscriptionPlan,
    TenantSubscription,
    Payslip,
    SalaryComponent,
    StaffAttendanceRecord,
    GradingRule,
    ReportCard,
    AdmissionApplication,
    AdmissionAssessment,
    AdmissionDecision,
    AdmissionDocument,
    AdmissionEnrollmentConversion,
    AdmissionEnquiry,
    AdmissionOffer,
    Invoice,
    InvoiceLine,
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
    Receipt,
    Reconciliation,
    Refund,
    StudentProfileChangeRequest,
    StudentProgressSummary,
    Notice,
    Staff,
    Student,
    StudentEnrollment,
    TeacherAssignment,
    TimetableEntry,
    StudentFeeStatus,
    StudentFeeAssignment,
    StudentTransportAssignment,
    Tenant,
    TenantApplication,
)


config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

config.set_main_option("sqlalchemy.url", settings.database_url)
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

