import enum
import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    JSON,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class AdmissionApplicationStatus(str, enum.Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    ASSESSMENT = "assessment"
    OFFERED = "offered"
    REJECTED = "rejected"
    WAITLIST = "waitlist"
    WITHDRAWN = "withdrawn"
    ENROLLED = "enrolled"


class AdmissionDocumentStatus(str, enum.Enum):
    REQUIRED = "required"
    RECEIVED = "received"
    VERIFIED = "verified"
    REJECTED = "rejected"


class AdmissionAssessmentStatus(str, enum.Enum):
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class AdmissionDecisionType(str, enum.Enum):
    OFFER = "offer"
    REJECT = "reject"
    WAITLIST = "waitlist"


class AdmissionOfferStatus(str, enum.Enum):
    ISSUED = "issued"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    EXPIRED = "expired"


class AdmissionEnquiry(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "admission_enquiries"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    applicant_name: Mapped[str] = mapped_column(String(200), nullable=False)
    guardian_name: Mapped[str] = mapped_column(String(200), nullable=False)
    guardian_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    guardian_phone: Mapped[str] = mapped_column(String(50), nullable=False)
    desired_academic_year_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    desired_class_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="open", nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "id", name="uq_admission_enquiries_tenant_id"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "desired_academic_year_id"],
            ["academic_years.tenant_id", "academic_years.id"],
            ondelete="SET NULL",
            name="fk_admission_enquiry_year_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "desired_class_id"],
            ["school_classes.tenant_id", "school_classes.id"],
            ondelete="SET NULL",
            name="fk_admission_enquiry_class_tenant",
        ),
    )


class AdmissionApplication(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "admission_applications"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    application_number: Mapped[str] = mapped_column(String(100), nullable=False)
    enquiry_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    applicant_name: Mapped[str] = mapped_column(String(200), nullable=False)
    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)
    guardian_name: Mapped[str] = mapped_column(String(200), nullable=False)
    guardian_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    guardian_phone: Mapped[str] = mapped_column(String(50), nullable=False)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )
    desired_class_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    form_data: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    status: Mapped[AdmissionApplicationStatus] = mapped_column(
        Enum(AdmissionApplicationStatus, native_enum=False, length=32),
        default=AdmissionApplicationStatus.DRAFT,
        nullable=False,
    )
    review_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    duplicate_warning: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "application_number",
            name="uq_admission_application_number",
        ),
        UniqueConstraint(
            "tenant_id", "id", name="uq_admission_applications_tenant_id"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "enquiry_id"],
            ["admission_enquiries.tenant_id", "admission_enquiries.id"],
            ondelete="SET NULL",
            name="fk_admission_application_enquiry_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"],
            ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE",
            name="fk_admission_application_year_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "desired_class_id"],
            ["school_classes.tenant_id", "school_classes.id"],
            ondelete="SET NULL",
            name="fk_admission_application_class_tenant",
        ),
    )


class AdmissionDocument(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "admission_documents"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )
    document_type: Mapped[str] = mapped_column(String(100), nullable=False)
    document_name: Mapped[str] = mapped_column(String(200), nullable=False)
    storage_key: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    status: Mapped[AdmissionDocumentStatus] = mapped_column(
        Enum(AdmissionDocumentStatus, native_enum=False, length=32),
        default=AdmissionDocumentStatus.REQUIRED,
        nullable=False,
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "application_id",
            "document_type",
            name="uq_admission_document_type",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "application_id"],
            ["admission_applications.tenant_id", "admission_applications.id"],
            ondelete="CASCADE",
            name="fk_admission_document_application_tenant",
        ),
    )


class AdmissionAssessment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "admission_assessments"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )
    assessment_type: Mapped[str] = mapped_column(String(100), nullable=False)
    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    location: Mapped[str | None] = mapped_column(String(300), nullable=True)
    status: Mapped[AdmissionAssessmentStatus] = mapped_column(
        Enum(AdmissionAssessmentStatus, native_enum=False, length=32),
        default=AdmissionAssessmentStatus.SCHEDULED,
        nullable=False,
    )
    result_data: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "application_id"],
            ["admission_applications.tenant_id", "admission_applications.id"],
            ondelete="CASCADE",
            name="fk_admission_assessment_application_tenant",
        ),
    )


class AdmissionDecision(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "admission_decisions"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )
    decision: Mapped[AdmissionDecisionType] = mapped_column(
        Enum(AdmissionDecisionType, native_enum=False, length=32),
        nullable=False,
    )
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    decided_by_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )
    decided_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "application_id",
            name="uq_admission_decision_application",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "application_id"],
            ["admission_applications.tenant_id", "admission_applications.id"],
            ondelete="CASCADE",
            name="fk_admission_decision_application_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "decided_by_user_id"],
            ["school_users.tenant_id", "school_users.id"],
            ondelete="CASCADE",
            name="fk_admission_decision_actor_tenant",
        ),
    )


class AdmissionOffer(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "admission_offers"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )
    offer_number: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[AdmissionOfferStatus] = mapped_column(
        Enum(AdmissionOfferStatus, native_enum=False, length=32),
        default=AdmissionOfferStatus.ISSUED,
        nullable=False,
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    declined_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    terms: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "offer_number", name="uq_admission_offer_number"
        ),
        UniqueConstraint(
            "tenant_id", "application_id", name="uq_admission_offer_application"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "application_id"],
            ["admission_applications.tenant_id", "admission_applications.id"],
            ondelete="CASCADE",
            name="fk_admission_offer_application_tenant",
        ),
    )


class AdmissionEnrollmentConversion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "admission_enrollment_conversions"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )
    enrollment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )
    converted_by_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )
    converted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "application_id",
            name="uq_admission_conversion_application",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "application_id"],
            ["admission_applications.tenant_id", "admission_applications.id"],
            ondelete="CASCADE",
            name="fk_admission_conversion_application_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "student_id"],
            ["students.tenant_id", "students.id"],
            ondelete="CASCADE",
            name="fk_admission_conversion_student_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "enrollment_id"],
            ["student_enrollments.tenant_id", "student_enrollments.id"],
            ondelete="CASCADE",
            name="fk_admission_conversion_enrollment_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "converted_by_user_id"],
            ["school_users.tenant_id", "school_users.id"],
            ondelete="CASCADE",
            name="fk_admission_conversion_actor_tenant",
        ),
    )
