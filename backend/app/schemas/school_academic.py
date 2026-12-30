from datetime import date, datetime, time
from typing import Any
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class SchoolClassCreate(BaseModel):
    academic_year_id: UUID
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    grade_level: int | None = Field(default=None, ge=0)


class SchoolSectionCreate(BaseModel):
    class_id: UUID
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    capacity: int = Field(default=0, ge=0)


class SchoolSubjectCreate(BaseModel):
    academic_year_id: UUID
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)


class ClassroomCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    capacity: int = Field(default=0, ge=0)


class StudentCreate(BaseModel):
    admission_number: str = Field(min_length=1, max_length=100)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    date_of_birth: date | None = None
    gender: str | None = Field(default=None, max_length=50)


class GuardianCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    email: EmailStr | None = None
    phone: str = Field(min_length=5, max_length=50)


class GuardianLinkCreate(BaseModel):
    guardian_id: UUID
    student_id: UUID
    relationship: str = Field(min_length=1, max_length=50)
    is_primary: bool = False


class EnrollmentCreate(BaseModel):
    student_id: UUID
    academic_year_id: UUID
    class_id: UUID
    section_id: UUID


class StaffCreate(BaseModel):
    employee_number: str = Field(min_length=1, max_length=100)
    full_name: str = Field(min_length=1, max_length=200)
    email: EmailStr | None = None
    department: str | None = Field(default=None, max_length=100)
    designation: str | None = Field(default=None, max_length=100)


class NoticeCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1)
    audience: str = Field(min_length=1, max_length=100)
    publish_at: datetime
    expires_at: datetime | None = None


class CalendarEventCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    event_type: str = Field(min_length=1, max_length=100)
    start_date: date
    end_date: date
    description: str | None = None


class TeacherAssignmentCreate(BaseModel):
    academic_year_id: UUID
    class_id: UUID
    section_id: UUID
    subject_id: UUID
    staff_id: UUID


class TimetableEntryCreate(BaseModel):
    academic_year_id: UUID
    term_id: UUID
    class_id: UUID
    section_id: UUID
    subject_id: UUID
    staff_id: UUID
    classroom_id: UUID
    weekday: int = Field(ge=0, le=6)
    start_time: time
    end_time: time


class RecordRead(BaseModel):
    id: UUID
    tenant_id: UUID
    created_at: datetime
    updated_at: datetime
    data: Any

    model_config = {"from_attributes": True}
