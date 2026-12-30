from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.phase6_examination import MarksStatus, RecheckStatus, ExamStatus


class ExamSessionCreate(BaseModel):
    academic_year_id: UUID
    term_id: UUID | None = None
    name: str = Field(min_length=2, max_length=200)
    exam_type: str = Field(min_length=2, max_length=100)
    start_date: date
    end_date: date


class ExamSubjectCreate(BaseModel):
    exam_session_id: UUID
    class_id: UUID
    section_id: UUID
    subject_id: UUID
    maximum_marks: Decimal = Field(gt=0)
    passing_marks: Decimal = Field(ge=0)
    weightage: Decimal = Field(default=100, ge=0)


class ExamScheduleCreate(BaseModel):
    exam_subject_id: UUID
    exam_date: date
    start_time: datetime
    end_time: datetime
    classroom_id: UUID | None = None


class GradingRuleCreate(BaseModel):
    exam_session_id: UUID
    name: str = Field(min_length=1, max_length=100)
    minimum_percentage: Decimal = Field(ge=0, le=100)
    maximum_percentage: Decimal = Field(ge=0, le=100)
    grade: str = Field(min_length=1, max_length=20)
    grade_point: Decimal | None = Field(default=None, ge=0)


class ExamMarksCreate(BaseModel):
    exam_subject_id: UUID
    student_id: UUID
    marks_obtained: Decimal | None = Field(default=None, ge=0)


class ExamMarksUpdate(BaseModel):
    marks_obtained: Decimal | None = Field(default=None, ge=0)


class MarksReview(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)


class RecheckCreate(BaseModel):
    reason: str = Field(min_length=3, max_length=4000)


class RecheckReview(BaseModel):
    status: RecheckStatus
    decision_reason: str | None = Field(default=None, max_length=4000)
