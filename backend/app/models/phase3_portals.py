import enum
import uuid
from datetime import date, datetime, time

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.school_academic import RecordStatus


class AttendanceStatus(str, enum.Enum):
    PRESENT = "present"
    ABSENT = "absent"
    LATE = "late"
    EXCUSED = "excused"


class AttendanceCorrectionStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class AssignmentStatus(str, enum.Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    CLOSED = "closed"


class SubmissionStatus(str, enum.Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    RETURNED = "returned"


class MarksStatus(str, enum.Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    RETURNED = "returned"
    APPROVED = "approved"


class PublishedResultStatus(str, enum.Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class FeeStatus(str, enum.Enum):
    UNPAID = "unpaid"
    PARTIAL = "partial"
    PAID = "paid"
    OVERDUE = "overdue"


class ProfileChangeStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class AttendanceSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "attendance_sessions"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    section_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    subject_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    staff_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    session_date: Mapped[date] = mapped_column(Date, nullable=False)
    cutoff_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[RecordStatus] = mapped_column(
        Enum(RecordStatus, native_enum=False, length=32),
        default=RecordStatus.ACTIVE, nullable=False
    )
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_attendance_sessions_tenant_id"),
        UniqueConstraint(
            "tenant_id", "academic_year_id", "class_id", "section_id",
            "subject_id", "staff_id", "session_date",
            name="uq_attendance_session",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"], ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_attendance_session_year_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "class_id"], ["school_classes.tenant_id", "school_classes.id"],
            ondelete="CASCADE", name="fk_attendance_session_class_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "section_id"], ["school_sections.tenant_id", "school_sections.id"],
            ondelete="CASCADE", name="fk_attendance_session_section_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "subject_id"], ["school_subjects.tenant_id", "school_subjects.id"],
            ondelete="CASCADE", name="fk_attendance_session_subject_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "staff_id"], ["staff.tenant_id", "staff.id"],
            ondelete="CASCADE", name="fk_attendance_session_staff_tenant",
        ),
    )


class AttendanceRecord(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "attendance_records"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    session_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    status: Mapped[AttendanceStatus] = mapped_column(
        Enum(AttendanceStatus, native_enum=False, length=32), nullable=False
    )
    recorded_by_staff_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_attendance_records_tenant_id"),
        UniqueConstraint("tenant_id", "session_id", "student_id", name="uq_attendance_record"),
        ForeignKeyConstraint(
            ["tenant_id", "session_id"], ["attendance_sessions.tenant_id", "attendance_sessions.id"],
            ondelete="CASCADE", name="fk_attendance_record_session_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "student_id"], ["students.tenant_id", "students.id"],
            ondelete="CASCADE", name="fk_attendance_record_student_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "recorded_by_staff_id"], ["staff.tenant_id", "staff.id"],
            ondelete="CASCADE", name="fk_attendance_record_staff_tenant",
        ),
    )


class AttendanceCorrection(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "attendance_corrections"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    attendance_record_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    requested_by_staff_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    reviewed_by_staff_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    reviewed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    old_status: Mapped[AttendanceStatus] = mapped_column(
        Enum(AttendanceStatus, native_enum=False, length=32), nullable=False
    )
    corrected_status: Mapped[AttendanceStatus] = mapped_column(
        Enum(AttendanceStatus, native_enum=False, length=32), nullable=False
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[AttendanceCorrectionStatus] = mapped_column(
        Enum(AttendanceCorrectionStatus, native_enum=False, length=32),
        default=AttendanceCorrectionStatus.PENDING, nullable=False
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_attendance_corrections_tenant_id"),
        ForeignKeyConstraint(
            ["tenant_id", "attendance_record_id"], ["attendance_records.tenant_id", "attendance_records.id"],
            ondelete="CASCADE", name="fk_attendance_correction_record_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "requested_by_staff_id"], ["staff.tenant_id", "staff.id"],
            ondelete="CASCADE", name="fk_attendance_correction_requester_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "reviewed_by_staff_id"], ["staff.tenant_id", "staff.id"],
            ondelete="SET NULL", name="fk_attendance_correction_reviewer_tenant",
        ),
    )


class Assignment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "assignments"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    section_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    staff_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    publish_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[AssignmentStatus] = mapped_column(
        Enum(AssignmentStatus, native_enum=False, length=32),
        default=AssignmentStatus.DRAFT, nullable=False
    )
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_assignments_tenant_id"),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"], ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_assignment_year_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "class_id"], ["school_classes.tenant_id", "school_classes.id"],
            ondelete="CASCADE", name="fk_assignment_class_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "section_id"], ["school_sections.tenant_id", "school_sections.id"],
            ondelete="CASCADE", name="fk_assignment_section_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "subject_id"], ["school_subjects.tenant_id", "school_subjects.id"],
            ondelete="CASCADE", name="fk_assignment_subject_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "staff_id"], ["staff.tenant_id", "staff.id"],
            ondelete="CASCADE", name="fk_assignment_staff_tenant",
        ),
    )


class LearningResource(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "learning_resources"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    section_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    staff_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False)
    resource_url: Mapped[str] = mapped_column(String(2000), nullable=False)
    status: Mapped[RecordStatus] = mapped_column(
        Enum(RecordStatus, native_enum=False, length=32),
        default=RecordStatus.ACTIVE, nullable=False
    )
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_learning_resources_tenant_id"),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"], ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_resource_year_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "class_id"], ["school_classes.tenant_id", "school_classes.id"],
            ondelete="CASCADE", name="fk_resource_class_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "section_id"], ["school_sections.tenant_id", "school_sections.id"],
            ondelete="CASCADE", name="fk_resource_section_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "subject_id"], ["school_subjects.tenant_id", "school_subjects.id"],
            ondelete="CASCADE", name="fk_resource_subject_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "staff_id"], ["staff.tenant_id", "staff.id"],
            ondelete="CASCADE", name="fk_resource_staff_tenant",
        ),
    )


class AssignmentSubmission(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "assignment_submissions"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    assignment_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    submission_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    resource_url: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    status: Mapped[SubmissionStatus] = mapped_column(
        Enum(SubmissionStatus, native_enum=False, length=32),
        default=SubmissionStatus.DRAFT, nullable=False
    )
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    returned_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_assignment_submissions_tenant_id"),
        UniqueConstraint("tenant_id", "assignment_id", "student_id", name="uq_assignment_submission"),
        ForeignKeyConstraint(
            ["tenant_id", "assignment_id"], ["assignments.tenant_id", "assignments.id"],
            ondelete="CASCADE", name="fk_submission_assignment_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "student_id"], ["students.tenant_id", "students.id"],
            ondelete="CASCADE", name="fk_submission_student_tenant",
        ),
    )


class MarksEntry(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "marks_entries"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    section_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    staff_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    assessment_name: Mapped[str] = mapped_column(String(200), nullable=False)
    max_marks: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    marks: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    status: Mapped[MarksStatus] = mapped_column(
        Enum(MarksStatus, native_enum=False, length=32),
        default=MarksStatus.DRAFT, nullable=False
    )
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    review_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_marks_entries_tenant_id"),
        UniqueConstraint(
            "tenant_id", "academic_year_id", "class_id", "section_id",
            "subject_id", "student_id", "assessment_name",
            name="uq_marks_entry",
        ),
        CheckConstraint("max_marks > 0", name="ck_marks_max_positive"),
        CheckConstraint("marks IS NULL OR marks >= 0", name="ck_marks_nonnegative"),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"], ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_marks_year_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "class_id"], ["school_classes.tenant_id", "school_classes.id"],
            ondelete="CASCADE", name="fk_marks_class_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "section_id"], ["school_sections.tenant_id", "school_sections.id"],
            ondelete="CASCADE", name="fk_marks_section_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "subject_id"], ["school_subjects.tenant_id", "school_subjects.id"],
            ondelete="CASCADE", name="fk_marks_subject_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "staff_id"], ["staff.tenant_id", "staff.id"],
            ondelete="CASCADE", name="fk_marks_staff_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "student_id"], ["students.tenant_id", "students.id"],
            ondelete="CASCADE", name="fk_marks_student_tenant",
        ),
    )


class PublishedResult(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "published_results"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    term_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    assessment_name: Mapped[str] = mapped_column(String(200), nullable=False)
    result_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    status: Mapped[PublishedResultStatus] = mapped_column(
        Enum(PublishedResultStatus, native_enum=False, length=32),
        default=PublishedResultStatus.PUBLISHED, nullable=False
    )
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_published_results_tenant_id"),
        UniqueConstraint(
            "tenant_id", "student_id", "academic_year_id", "term_id", "assessment_name",
            name="uq_published_result",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "student_id"], ["students.tenant_id", "students.id"],
            ondelete="CASCADE", name="fk_published_result_student_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"], ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_published_result_year_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "term_id"], ["academic_terms.tenant_id", "academic_terms.id"],
            ondelete="CASCADE", name="fk_published_result_term_tenant",
        ),
    )


class StudentFeeStatus(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "student_fee_status"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    invoice_number: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[FeeStatus] = mapped_column(
        Enum(FeeStatus, native_enum=False, length=32), nullable=False
    )
    outstanding_amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_student_fee_status_tenant_id"),
        UniqueConstraint(
            "tenant_id", "student_id", "academic_year_id", "invoice_number",
            name="uq_student_fee_status",
        ),
        CheckConstraint("outstanding_amount >= 0", name="ck_fee_outstanding_nonnegative"),
        ForeignKeyConstraint(
            ["tenant_id", "student_id"], ["students.tenant_id", "students.id"],
            ondelete="CASCADE", name="fk_fee_status_student_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"], ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_fee_status_year_tenant",
        ),
    )


class StudentTransportAssignment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "student_transport_assignments"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    route_name: Mapped[str] = mapped_column(String(200), nullable=False)
    stop_name: Mapped[str] = mapped_column(String(200), nullable=False)
    schedule: Mapped[dict] = mapped_column(JSON, nullable=False)
    status: Mapped[RecordStatus] = mapped_column(
        Enum(RecordStatus, native_enum=False, length=32),
        default=RecordStatus.ACTIVE, nullable=False
    )
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_transport_assignments_tenant_id"),
        UniqueConstraint("tenant_id", "student_id", name="uq_transport_assignment_student"),
        ForeignKeyConstraint(
            ["tenant_id", "student_id"], ["students.tenant_id", "students.id"],
            ondelete="CASCADE", name="fk_transport_student_tenant",
        ),
    )


class LibraryLoan(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "library_loans"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    book_title: Mapped[str] = mapped_column(String(300), nullable=False)
    copy_identifier: Mapped[str] = mapped_column(String(100), nullable=False)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    returned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fine_amount: Mapped[float] = mapped_column(Numeric(14, 2), default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_library_loans_tenant_id"),
        CheckConstraint("fine_amount >= 0", name="ck_library_fine_nonnegative"),
        ForeignKeyConstraint(
            ["tenant_id", "student_id"], ["students.tenant_id", "students.id"],
            ondelete="CASCADE", name="fk_library_loan_student_tenant",
        ),
    )


class StudentProfileChangeRequest(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "student_profile_change_requests"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    requested_by_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )
    requested_changes: Mapped[dict] = mapped_column(JSON, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[ProfileChangeStatus] = mapped_column(
        Enum(ProfileChangeStatus, native_enum=False, length=32),
        default=ProfileChangeStatus.PENDING, nullable=False
    )
    reviewed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    review_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "id", name="uq_profile_change_requests_tenant_id"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "student_id"], ["students.tenant_id", "students.id"],
            ondelete="CASCADE", name="fk_profile_change_student_tenant",
        ),
    )


class StudentProgressSummary(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "student_progress_summary"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )
    attendance_percent: Mapped[float] = mapped_column(
        Numeric(5, 2), nullable=False
    )
    assignment_completion_percent: Mapped[float] = mapped_column(
        Numeric(5, 2), nullable=False
    )
    assessment_summary: Mapped[dict] = mapped_column(JSON, nullable=False)
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "id", name="uq_progress_summary_tenant_id"
        ),
        UniqueConstraint(
            "tenant_id", "student_id", "academic_year_id",
            name="uq_progress_summary_student_year",
        ),
        CheckConstraint(
            "attendance_percent >= 0 AND attendance_percent <= 100",
            name="ck_progress_attendance_percent",
        ),
        CheckConstraint(
            "assignment_completion_percent >= 0 "
            "AND assignment_completion_percent <= 100",
            name="ck_progress_assignment_percent",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "student_id"], ["students.tenant_id", "students.id"],
            ondelete="CASCADE", name="fk_progress_student_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"],
            ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_progress_year_tenant",
        ),
    )
