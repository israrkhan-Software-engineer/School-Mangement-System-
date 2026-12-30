from datetime import date
from typing import Any
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class SubscriptionPlanCreate(BaseModel):
    code: str = Field(min_length=2, max_length=50)
    name: str = Field(min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    billing_period: str = Field(min_length=2, max_length=20)
    price: float = Field(default=0, ge=0)
    currency: str = Field(default="PKR", min_length=3, max_length=3)
    user_limit: int = Field(default=0, ge=0)
    storage_limit_mb: int = Field(default=0, ge=0)
    enabled_modules: list[str] = Field(default_factory=list)


class TenantSubscriptionCreate(BaseModel):
    plan_id: UUID
    status: str = Field(pattern=r"^(active|trial|expired|cancelled)$")
    billing_period: str = Field(min_length=2, max_length=20)
    trial_ends_at: date | None = None
    current_period_start: date
    current_period_end: date
    grace_period_ends_at: date | None = None


class PlatformSettingWrite(BaseModel):
    value: Any
    description: str | None = Field(default=None, max_length=4000)


class PlatformUserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=12, max_length=128)
    role: str = Field(pattern=r"^(super_admin|support)$")


class PlatformUserStatusWrite(BaseModel):
    status: str = Field(pattern=r"^(active|suspended|deactivated)$")
