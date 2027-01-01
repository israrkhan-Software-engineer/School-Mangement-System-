from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class NotificationCreate(BaseModel):
    recipient_user_id: UUID | None = None
    channel: Literal["in_app", "email", "sms", "push"]
    template_code: str = Field(min_length=1, max_length=100)
    payload: dict = Field(default_factory=dict)


class PushDeviceCreate(BaseModel):
    platform: Literal["android", "ios"]
    device_token: str = Field(min_length=10, max_length=500)


class AsyncJobCreate(BaseModel):
    job_type: Literal["import", "export"]
    parameters: dict = Field(default_factory=dict)
