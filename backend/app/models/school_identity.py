import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class SchoolUserStatus(str, enum.Enum):
    PENDING = "pending"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DEACTIVATED = "deactivated"


class SchoolLoginOutcome(str, enum.Enum):
    SUCCESS = "success"
    FAILURE = "failure"


class SchoolUser(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "school_users"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[SchoolUserStatus] = mapped_column(
        Enum(SchoolUserStatus, native_enum=False, length=32),
        default=SchoolUserStatus.PENDING,
        nullable=False,
    )
    email_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_school_users_tenant_id"),
    )


class SchoolRole(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "school_roles"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    code: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_school_roles_tenant_id"),
    )


class SchoolPermission(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "school_permissions"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    code: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "id", name="uq_school_permissions_tenant_id"
        ),
    )


class SchoolRolePermission(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "school_role_permissions"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    permission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "role_id"],
            ["school_roles.tenant_id", "school_roles.id"],
            ondelete="CASCADE",
            name="fk_school_role_permissions_role_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "permission_id"],
            ["school_permissions.tenant_id", "school_permissions.id"],
            ondelete="CASCADE",
            name="fk_school_role_permissions_permission_tenant",
        ),
    )


class SchoolUserRole(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "school_user_roles"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "user_id"],
            ["school_users.tenant_id", "school_users.id"],
            ondelete="CASCADE",
            name="fk_school_user_roles_user_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "role_id"],
            ["school_roles.tenant_id", "school_roles.id"],
            ondelete="CASCADE",
            name="fk_school_user_roles_role_tenant",
        ),
    )


class SchoolSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "school_sessions"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        index=True,
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )
    jti: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "user_id"],
            ["school_users.tenant_id", "school_users.id"],
            ondelete="CASCADE",
            name="fk_school_sessions_user_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "role_id"],
            ["school_roles.tenant_id", "school_roles.id"],
            ondelete="CASCADE",
            name="fk_school_sessions_role_tenant",
        ),
    )


class SchoolLoginHistory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "school_login_history"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
        index=True,
    )
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    outcome: Mapped[SchoolLoginOutcome] = mapped_column(
        Enum(SchoolLoginOutcome, native_enum=False, length=32), nullable=False
    )
    reason: Mapped[str | None] = mapped_column(String(100), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)

    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "user_id"],
            ["school_users.tenant_id", "school_users.id"],
            ondelete="SET NULL",
            name="fk_school_login_history_user_tenant",
        ),
    )


class SchoolPasswordResetToken(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "school_password_reset_tokens"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        index=True,
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "user_id"],
            ["school_users.tenant_id", "school_users.id"],
            ondelete="CASCADE",
            name="fk_school_password_reset_tokens_user_tenant",
        ),
    )

