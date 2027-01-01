from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class SchoolLoginRequest(BaseModel):
    tenant_slug: str | None = Field(default=None, min_length=3, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)
    role_code: str | None = Field(default=None, min_length=2, max_length=100)


class SchoolTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    tenant_id: UUID
    role_id: UUID


class SchoolUserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=12, max_length=128)
    role_code: str = Field(min_length=2, max_length=100)


class SchoolUserRead(BaseModel):
    id: UUID
    tenant_id: UUID
    email: EmailStr
    full_name: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class RoleCreate(BaseModel):
    code: str = Field(min_length=2, max_length=100)
    name: str = Field(min_length=2, max_length=200)


class PermissionCreate(BaseModel):
    code: str = Field(min_length=2, max_length=100)
    name: str = Field(min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=2000)


class RolePermissionCreate(BaseModel):
    role_id: UUID
    permission_id: UUID


class SchoolUserRoleAssign(BaseModel):
    role_id: UUID


class SchoolUserStatusWrite(BaseModel):
    status: str = Field(pattern=r"^(pending|active|suspended|deactivated)$")


class SchoolRoleSwitchRequest(BaseModel):
    role_code: str = Field(min_length=2, max_length=100)


class SchoolAdminBootstrap(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=12, max_length=128)


class SchoolSessionRead(BaseModel):
    id: UUID
    tenant_id: UUID
    user_id: UUID
    role_id: UUID
    expires_at: datetime
    revoked_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class SchoolPasswordResetRequest(BaseModel):
    tenant_slug: str = Field(min_length=3, max_length=100)
    email: EmailStr


class SchoolPasswordResetConfirm(BaseModel):
    tenant_slug: str = Field(min_length=3, max_length=100)
    token: str = Field(min_length=32, max_length=256)
    new_password: str = Field(min_length=12, max_length=128)
