from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.models.phase4_admission import (
    AdmissionApplicationStatus,
    AdmissionAssessmentStatus,
    AdmissionDecisionType,
    AdmissionDocumentStatus,
    AdmissionOfferStatus,
)


class AdmissionEnquiryCreate(BaseModel):
    applicant_name: str = Field(min_length=2, max_length=200)
    guardian_name: str = Field(min_length=2, max_length=200)
    guardian_email: EmailStr | None = None
    guardian_phone: str = Field(min_length=5, max_length=50)
    desired_academic_year_id: UUID | None = None
    desired_class_id: UUID | None = None
    notes: str | None = Field(default=None, max_length=4000)


class AdmissionApplicationCreate(BaseModel):
    enquiry_id: UUID | None = None
    applicant_name: str = Field(min_length=2, max_length=200)
    date_of_birth: date | None = None
    guardian_name: str = Field(min_length=2, max_length=200)
    guardian_email: EmailStr | None = None
    guardian_phone: str = Field(min_length=5, max_length=50)
    academic_year_id: UUID
    desired_class_id: UUID | None = None
    form_data: dict[str, Any] = Field(default_factory=dict)


class AdmissionApplicationUpdate(BaseModel):
    applicant_name: str | None = Field(default=None, min_length=2, max_length=200)
    date_of_birth: date | None = None
    guardian_name: str | None = Field(default=None, min_length=2, max_length=200)
    guardian_email: EmailStr | None = None
    guardian_phone: str | None = Field(default=None, min_length=5, max_length=50)
    desired_class_id: UUID | None = None
    form_data: dict[str, Any] | None = None


class AdmissionApplicationStatusUpdate(BaseModel):
    status: AdmissionApplicationStatus
    reason: str | None = Field(default=None, max_length=2000)


class AdmissionDocumentCreate(BaseModel):
    document_type: str = Field(min_length=2, max_length=100)
    document_name: str = Field(min_length=2, max_length=200)


class AdmissionDocumentUpdate(BaseModel):
    storage_key: str | None = Field(default=None, max_length=1000)
    status: AdmissionDocumentStatus
    rejection_reason: str | None = Field(default=None, max_length=2000)


class AdmissionAssessmentCreate(BaseModel):
    assessment_type: str = Field(min_length=2, max_length=100)
    scheduled_at: datetime
    location: str | None = Field(default=None, max_length=300)


class AdmissionAssessmentUpdate(BaseModel):
    status: AdmissionAssessmentStatus
    result_data: dict[str, Any] = Field(default_factory=dict)
    notes: str | None = Field(default=None, max_length=4000)


class AdmissionDecisionCreate(BaseModel):
    decision: AdmissionDecisionType
    reason: str | None = Field(default=None, max_length=2000)


class AdmissionOfferCreate(BaseModel):
    expires_at: datetime | None = None
    terms: dict[str, Any] = Field(default_factory=dict)


class AdmissionOfferResponse(BaseModel):
    status: AdmissionOfferStatus


class AdmissionEnrollmentCreate(BaseModel):
    class_id: UUID
    section_id: UUID
    admission_number: str = Field(min_length=1, max_length=100)
