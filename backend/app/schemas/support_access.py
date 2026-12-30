from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class SupportAccessCreate(BaseModel):
    reason: str = Field(min_length=3, max_length=2000)
    expires_in_minutes: int = Field(default=60, ge=5, le=480)


class SupportAccessRevoke(BaseModel):
    reason: str = Field(min_length=3, max_length=2000)


class SupportAccessRead(BaseModel):
    id: UUID
    tenant_id: UUID
    platform_user_id: UUID
    reason: str
    expires_at: datetime
    revoked_at: datetime | None
    revoked_reason: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
