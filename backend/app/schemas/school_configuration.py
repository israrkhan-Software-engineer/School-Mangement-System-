from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.school_configuration import (
    AcademicTermStatus,
    AcademicYearStatus,
)


class SchoolProfileUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    official_identifier: str | None = Field(default=None, max_length=100)
    logo_url: str | None = Field(default=None, max_length=1000)
    contact_email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=50)
    address: str | None = Field(default=None, max_length=4000)
    timezone: str = Field(default="Asia/Karachi", min_length=1, max_length=100)
    currency: str = Field(
        default="PKR",
        min_length=3,
        max_length=3,
        pattern=r"^[A-Za-z]{3}$",
    )

    @field_validator("logo_url")
    @classmethod
    def validate_logo_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        if not value.lower().startswith(("http://", "https://")):
            raise ValueError("logo_url must use HTTP or HTTPS")
        return value


class SchoolProfileRead(BaseModel):
    id: UUID
    tenant_id: UUID
    name: str
    official_identifier: str | None
    logo_url: str | None
    contact_email: EmailStr | None
    phone: str | None
    address: str | None
    timezone: str
    currency: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SchoolSettingUpdate(BaseModel):
    value: Any


class SchoolSettingRead(BaseModel):
    id: UUID
    tenant_id: UUID
    key: str
    value: Any
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AcademicYearCreate(BaseModel):
    code: str = Field(min_length=2, max_length=50)
    name: str = Field(min_length=2, max_length=200)
    start_date: date
    end_date: date
    status: AcademicYearStatus = AcademicYearStatus.DRAFT


class AcademicYearUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=2, max_length=50)
    name: str | None = Field(default=None, min_length=2, max_length=200)
    start_date: date | None = None
    end_date: date | None = None
    status: AcademicYearStatus | None = None


class AcademicYearRead(BaseModel):
    id: UUID
    tenant_id: UUID
    code: str
    name: str
    start_date: date
    end_date: date
    status: AcademicYearStatus
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AcademicTermCreate(BaseModel):
    code: str = Field(min_length=2, max_length=50)
    name: str = Field(min_length=2, max_length=200)
    start_date: date
    end_date: date
    status: AcademicTermStatus = AcademicTermStatus.DRAFT


class AcademicTermUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=2, max_length=50)
    name: str | None = Field(default=None, min_length=2, max_length=200)
    start_date: date | None = None
    end_date: date | None = None
    status: AcademicTermStatus | None = None


class AcademicTermRead(BaseModel):
    id: UUID
    tenant_id: UUID
    academic_year_id: UUID
    code: str
    name: str
    start_date: date
    end_date: date
    status: AcademicTermStatus
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
