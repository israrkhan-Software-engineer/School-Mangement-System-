import enum
import uuid
from decimal import Decimal
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class ExamStatus(str, enum.Enum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class MarksStatus(str, enum.Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    RETURNED = "returned"
    APPROVED = "approved"


class ResultStatus(str, enum.Enum):
    DRAFT = "draft"
    CALCULATED = "calculated"
    APPROVED = "approved"
    PUBLISHED = "published"
    RECHECK = "recheck"


class RecheckStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    COMPLETED = "completed"


class ExamSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "exam_sessions"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    term_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    exam_type: Mapped[str] = mapped_column(String(100), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[ExamStatus] = mapped_column(
        Enum(ExamStatus, native_enum=False, length=32),
        default=ExamStatus.DRAFT, nullable=False
    )
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_exam_sessions_tenant_id"),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"], ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_exam_session_year_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "term_id"], ["academic_terms.tenant_id", "academic_terms.id"],
            ondelete="SET NULL", name="fk_exam_session_term_tenant",
        ),
    )


class ExamSubject(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "exam_subjects"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    exam_session_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    section_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    maximum_marks: Mapped[Decimal] = mapped_column(Numeric(10, 2, asdecimal=True), nullable=False)
    passing_marks: Mapped[Decimal] = mapped_column(Numeric(10, 2, asdecimal=True), nullable=False)
    weightage: Mapped[Decimal] = mapped_column(Numeric(5, 2, asdecimal=True), default=100, nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_exam_subjects_tenant_id"),
        UniqueConstraint(
            "tenant_id", "exam_session_id", "class_id", "section_id", "subject_id",
            name="uq_exam_subject",
        ),
        CheckConstraint("maximum_marks > 0", name="ck_exam_subject_max_positive"),
        CheckConstraint("passing_marks >= 0", name="ck_exam_subject_passing_nonnegative"),
        CheckConstraint("weightage >= 0", name="ck_exam_subject_weightage_nonnegative"),
        ForeignKeyConstraint(
            ["tenant_id", "exam_session_id"], ["exam_sessions.tenant_id", "exam_sessions.id"],
            ondelete="CASCADE", name="fk_exam_subject_session_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "class_id"], ["school_classes.tenant_id", "school_classes.id"],
            ondelete="CASCADE", name="fk_exam_subject_class_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "section_id"], ["school_sections.tenant_id", "school_sections.id"],
            ondelete="CASCADE", name="fk_exam_subject_section_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "subject_id"], ["school_subjects.tenant_id", "school_subjects.id"],
            ondelete="CASCADE", name="fk_exam_subject_subject_tenant",
        ),
    )


class ExamSchedule(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "exam_schedules"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    exam_subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    exam_date: Mapped[date] = mapped_column(Date, nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    classroom_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    published: Mapped[bool] = mapped_column(default=False, nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_exam_schedules_tenant_id"),
        ForeignKeyConstraint(
            ["tenant_id", "exam_subject_id"], ["exam_subjects.tenant_id", "exam_subjects.id"],
            ondelete="CASCADE", name="fk_exam_schedule_subject_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "classroom_id"], ["classrooms.tenant_id", "classrooms.id"],
            ondelete="SET NULL", name="fk_exam_schedule_classroom_tenant",
        ),
    )


class GradingRule(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "grading_rules"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    exam_session_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    minimum_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2, asdecimal=True), nullable=False)
    maximum_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2, asdecimal=True), nullable=False)
    grade: Mapped[str] = mapped_column(String(20), nullable=False)
    grade_point: Mapped[Decimal | None] = mapped_column(Numeric(5, 2, asdecimal=True), nullable=True)
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_grading_rules_tenant_id"),
        UniqueConstraint(
            "tenant_id", "exam_session_id", "name", name="uq_grading_rule_name"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "exam_session_id"], ["exam_sessions.tenant_id", "exam_sessions.id"],
            ondelete="CASCADE", name="fk_grading_rule_session_tenant",
        ),
    )


class ExamMarks(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "exam_marks"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    exam_subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    marks_obtained: Mapped[Decimal | None] = mapped_column(Numeric(10, 2, asdecimal=True), nullable=True)
    status: Mapped[MarksStatus] = mapped_column(
        Enum(MarksStatus, native_enum=False, length=32),
        default=MarksStatus.DRAFT, nullable=False
    )
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    review_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_exam_marks_tenant_id"),
        UniqueConstraint(
            "tenant_id", "exam_subject_id", "student_id", name="uq_exam_marks_subject_student"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "exam_subject_id"], ["exam_subjects.tenant_id", "exam_subjects.id"],
            ondelete="CASCADE", name="fk_exam_marks_subject_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "student_id"], ["students.tenant_id", "students.id"],
            ondelete="CASCADE", name="fk_exam_marks_student_tenant",
        ),
    )


class ExamResult(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "exam_results"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    exam_session_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    total_marks: Mapped[Decimal] = mapped_column(Numeric(12, 2, asdecimal=True), nullable=False)
    obtained_marks: Mapped[Decimal] = mapped_column(Numeric(12, 2, asdecimal=True), nullable=False)
    percentage: Mapped[Decimal] = mapped_column(Numeric(7, 2, asdecimal=True), nullable=False)
    grade: Mapped[str | None] = mapped_column(String(20), nullable=True)
    grade_point: Mapped[Decimal | None] = mapped_column(Numeric(5, 2, asdecimal=True), nullable=True)
    result_status: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[ResultStatus] = mapped_column(
        Enum(ResultStatus, native_enum=False, length=32),
        default=ResultStatus.DRAFT, nullable=False
    )
    result_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    calculated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_exam_results_tenant_id"),
        UniqueConstraint(
            "tenant_id", "exam_session_id", "student_id", name="uq_exam_result"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "exam_session_id"], ["exam_sessions.tenant_id", "exam_sessions.id"],
            ondelete="CASCADE", name="fk_exam_result_session_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "student_id"], ["students.tenant_id", "students.id"],
            ondelete="CASCADE", name="fk_exam_result_student_tenant",
        ),
    )


class ReportCard(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "report_cards"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    exam_result_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    card_number: Mapped[str] = mapped_column(String(100), nullable=False)
    report_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "card_number", name="uq_report_card_number"),
        UniqueConstraint("tenant_id", "exam_result_id", name="uq_report_card_result"),
        ForeignKeyConstraint(
            ["tenant_id", "exam_result_id"], ["exam_results.tenant_id", "exam_results.id"],
            ondelete="CASCADE", name="fk_report_card_result_tenant",
        ),
    )


class ExamRecheckRequest(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "exam_recheck_requests"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    exam_result_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    requested_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[RecheckStatus] = mapped_column(
        Enum(RecheckStatus, native_enum=False, length=32),
        default=RecheckStatus.PENDING, nullable=False
    )
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "exam_result_id"], ["exam_results.tenant_id", "exam_results.id"],
            ondelete="CASCADE", name="fk_recheck_result_tenant",
        ),
    )
