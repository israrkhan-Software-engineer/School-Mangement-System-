from datetime import datetime
from pydantic import BaseModel, EmailStr, Field
from uuid import UUID


class PlatformLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    totp_code: str | None = Field(default=None, min_length=6, max_length=6)


class PlatformTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int


class MFASetupResponse(BaseModel):
    secret: str
    provisioning_uri: str


class MFAVerifyRequest(BaseModel):
    totp_code: str = Field(min_length=6, max_length=6)


class MFASetupRequest(BaseModel):
    password: str = Field(min_length=8)


class PlatformSessionRead(BaseModel):
    id: UUID
    expires_at: datetime
    revoked_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str = Field(min_length=32, max_length=256)
    new_password: str = Field(min_length=12, max_length=128)

