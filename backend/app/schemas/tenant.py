from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.models.tenant import TenantApplicationStatus, TenantStatus


class TenantApplicationCreate(BaseModel):
    school_name: str = Field(min_length=2, max_length=200)
    slug: str = Field(min_length=3, max_length=100, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    contact_name: str = Field(min_length=2, max_length=200)
    contact_email: EmailStr
    phone: str | None = Field(default=None, max_length=50)
    address: str | None = Field(default=None, max_length=2000)


class TenantApplicationRead(BaseModel):
    id: UUID
    school_name: str
    slug: str
    contact_name: str
    contact_email: EmailStr
    phone: str | None
    address: str | None
    status: TenantApplicationStatus
    review_reason: str | None
    reviewed_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class TenantApplicationDecision(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)


class TenantApplicationRejection(BaseModel):
    reason: str = Field(min_length=3, max_length=2000)


class TenantRead(BaseModel):
    id: UUID
    application_id: UUID
    name: str
    slug: str
    status: TenantStatus
    suspension_reason: str | None
    archived_reason: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class TenantLifecycleAction(BaseModel):
    reason: str = Field(min_length=3, max_length=2000)

