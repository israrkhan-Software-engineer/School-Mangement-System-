from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl

from app.models.phase3_portals import (
    AssignmentStatus,
    AttendanceStatus,
    MarksStatus,
)


class AccountLinkCreate(BaseModel):
    school_user_id: UUID


class AttendanceSessionCreate(BaseModel):
    academic_year_id: UUID
    class_id: UUID
    section_id: UUID
    subject_id: UUID | None = None
    session_date: date
    cutoff_at: datetime | None = None


class AttendanceRecordCreate(BaseModel):
    student_id: UUID
    status: AttendanceStatus


class AttendanceRecordsCreate(BaseModel):
    records: list[AttendanceRecordCreate] = Field(min_length=1)


class AttendanceCorrectionCreate(BaseModel):
    attendance_record_id: UUID
    corrected_status: AttendanceStatus
    reason: str = Field(min_length=3, max_length=2000)


class AssignmentCreate(BaseModel):
    academic_year_id: UUID
    class_id: UUID
    section_id: UUID
    subject_id: UUID
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    publish_at: datetime
    due_at: datetime
    status: AssignmentStatus = AssignmentStatus.DRAFT


class AssignmentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, min_length=1)
    publish_at: datetime | None = None
    due_at: datetime | None = None
    status: AssignmentStatus | None = None


class LearningResourceCreate(BaseModel):
    academic_year_id: UUID
    class_id: UUID
    section_id: UUID
    subject_id: UUID
    title: str = Field(min_length=1, max_length=200)
    resource_type: Literal["link", "document", "video", "audio"] = "link"
    resource_url: HttpUrl


class AssignmentSubmissionCreate(BaseModel):
    submission_text: str | None = Field(default=None, max_length=10000)
    resource_url: HttpUrl | None = None


class MarksEntryCreate(BaseModel):
    academic_year_id: UUID
    class_id: UUID
    section_id: UUID
    subject_id: UUID
    student_id: UUID
    assessment_name: str = Field(min_length=1, max_length=200)
    max_marks: float = Field(gt=0)
    marks: float | None = Field(default=None, ge=0)


class MarksReview(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)


class AttendanceCorrectionReview(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)


class AssignmentSubmissionReview(BaseModel):
    reason: str = Field(min_length=3, max_length=2000)


class ProfileChangeRequestCreate(BaseModel):
    requested_changes: dict[str, object]
    reason: str | None = Field(default=None, max_length=2000)


class ProfileChangeReview(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)
