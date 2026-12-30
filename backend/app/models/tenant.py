import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class TenantStatus(str, enum.Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    ARCHIVED = "archived"


class TenantApplicationStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CORRECTIONS_REQUESTED = "corrections_requested"


class Tenant(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "tenants"

    application_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenant_applications.id"), unique=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    status: Mapped[TenantStatus] = mapped_column(
        Enum(TenantStatus, native_enum=False, length=32),
        default=TenantStatus.ACTIVE,
        nullable=False,
    )
    suspension_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    archived_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    application: Mapped["TenantApplication"] = relationship(back_populates="tenant")


class TenantApplication(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "tenant_applications"

    school_name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    contact_name: Mapped[str] = mapped_column(String(200), nullable=False)
    contact_email: Mapped[str] = mapped_column(String(320), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[TenantApplicationStatus] = mapped_column(
        Enum(TenantApplicationStatus, native_enum=False, length=32),
        default=TenantApplicationStatus.PENDING,
        nullable=False,
    )
    review_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("platform_users.id"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    tenant: Mapped[Tenant | None] = relationship(back_populates="application")

