import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class PlatformUserRole(str, enum.Enum):
    SUPER_ADMIN = "super_admin"
    SUPPORT = "support"


class PlatformUserStatus(str, enum.Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DEACTIVATED = "deactivated"


class PlatformUser(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "platform_users"

    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[PlatformUserRole] = mapped_column(
        Enum(PlatformUserRole, native_enum=False, length=32),
        default=PlatformUserRole.SUPER_ADMIN,
        nullable=False,
    )
    status: Mapped[PlatformUserStatus] = mapped_column(
        Enum(PlatformUserStatus, native_enum=False, length=32),
        default=PlatformUserStatus.ACTIVE,
        nullable=False,
    )
    mfa_secret: Mapped[str | None] = mapped_column(String(255), nullable=True)
    mfa_enabled: Mapped[bool] = mapped_column(default=False, nullable=False)
    mfa_used_code_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    mfa_used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    email_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

