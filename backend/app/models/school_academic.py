import enum
import uuid
from datetime import date, datetime, time

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    String,
    Text,
    Time,
    UniqueConstraint,
    Uuid,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class RecordStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ARCHIVED = "archived"


class SchoolClass(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "school_classes"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    grade_level: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[RecordStatus] = mapped_column(
        Enum(RecordStatus, native_enum=False, length=32),
        default=RecordStatus.ACTIVE, nullable=False
    )
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_school_classes_tenant_id"),
        UniqueConstraint("tenant_id", "academic_year_id", "code", name="uq_school_classes_year_code"),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"],
            ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_school_classes_year_tenant",
        ),
    )


class SchoolSection(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "school_sections"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[RecordStatus] = mapped_column(
        Enum(RecordStatus, native_enum=False, length=32),
        default=RecordStatus.ACTIVE, nullable=False
    )
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_school_sections_tenant_id"),
        UniqueConstraint("tenant_id", "class_id", "code", name="uq_school_sections_class_code"),
        ForeignKeyConstraint(
            ["tenant_id", "class_id"], ["school_classes.tenant_id", "school_classes.id"],
            ondelete="CASCADE", name="fk_school_sections_class_tenant",
        ),
    )


class SchoolSubject(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "school_subjects"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[RecordStatus] = mapped_column(
        Enum(RecordStatus, native_enum=False, length=32),
        default=RecordStatus.ACTIVE, nullable=False
    )
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_school_subjects_tenant_id"),
        UniqueConstraint("tenant_id", "academic_year_id", "code", name="uq_school_subjects_year_code"),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"], ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_school_subjects_year_tenant",
        ),
    )


class Classroom(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "classrooms"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[RecordStatus] = mapped_column(
        Enum(RecordStatus, native_enum=False, length=32),
        default=RecordStatus.ACTIVE, nullable=False
    )
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_classrooms_tenant_code"),
        UniqueConstraint("tenant_id", "id", name="uq_classrooms_tenant_id"),
    )


class Student(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "students"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    admission_number: Mapped[str] = mapped_column(String(100), nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)
    gender: Mapped[str | None] = mapped_column(String(50), nullable=True)
    school_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    status: Mapped[RecordStatus] = mapped_column(
        Enum(RecordStatus, native_enum=False, length=32),
        default=RecordStatus.ACTIVE, nullable=False
    )
    __table_args__ = (
        UniqueConstraint("tenant_id", "admission_number", name="uq_students_tenant_admission"),
        UniqueConstraint("tenant_id", "id", name="uq_students_tenant_id"),
        UniqueConstraint("tenant_id", "school_user_id", name="uq_students_tenant_user"),
        ForeignKeyConstraint(
            ["tenant_id", "school_user_id"],
            ["school_users.tenant_id", "school_users.id"],
            ondelete="SET NULL",
            name="fk_students_user_tenant",
        ),
    )


class Guardian(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "guardians"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    phone: Mapped[str] = mapped_column(String(50), nullable=False)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    school_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    __table_args__ = (
        UniqueConstraint("tenant_id", "phone", name="uq_guardians_tenant_phone"),
        UniqueConstraint("tenant_id", "id", name="uq_guardians_tenant_id"),
        UniqueConstraint("tenant_id", "school_user_id", name="uq_guardians_tenant_user"),
        ForeignKeyConstraint(
            ["tenant_id", "school_user_id"],
            ["school_users.tenant_id", "school_users.id"],
            ondelete="SET NULL",
            name="fk_guardians_user_tenant",
        ),
    )


class GuardianStudentLink(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "guardian_student_links"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    guardian_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    relationship: Mapped[str] = mapped_column(String(50), nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    __table_args__ = (
        UniqueConstraint("tenant_id", "guardian_id", "student_id", name="uq_guardian_student"),
        ForeignKeyConstraint(
            ["tenant_id", "guardian_id"], ["guardians.tenant_id", "guardians.id"],
            ondelete="CASCADE", name="fk_guardian_link_guardian_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "student_id"], ["students.tenant_id", "students.id"],
            ondelete="CASCADE", name="fk_guardian_link_student_tenant",
        ),
    )


class StudentEnrollment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "student_enrollments"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    section_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    status: Mapped[RecordStatus] = mapped_column(
        Enum(RecordStatus, native_enum=False, length=32),
        default=RecordStatus.ACTIVE, nullable=False
    )
    __table_args__ = (
        Index(
            "uq_active_student_enrollment",
            "tenant_id",
            "student_id",
            "academic_year_id",
            unique=True,
            postgresql_where=(status == RecordStatus.ACTIVE),
            sqlite_where=(status == RecordStatus.ACTIVE),
        ),
        UniqueConstraint(
            "tenant_id", "id", name="uq_student_enrollments_tenant_id"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "student_id"], ["students.tenant_id", "students.id"],
            ondelete="CASCADE", name="fk_enrollment_student_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"], ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_enrollment_year_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "class_id"], ["school_classes.tenant_id", "school_classes.id"],
            ondelete="CASCADE", name="fk_enrollment_class_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "section_id"], ["school_sections.tenant_id", "school_sections.id"],
            ondelete="CASCADE", name="fk_enrollment_section_tenant",
        ),
    )


class Staff(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "staff"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    employee_number: Mapped[str] = mapped_column(String(100), nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    department: Mapped[str | None] = mapped_column(String(100), nullable=True)
    designation: Mapped[str | None] = mapped_column(String(100), nullable=True)
    school_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    status: Mapped[RecordStatus] = mapped_column(
        Enum(RecordStatus, native_enum=False, length=32),
        default=RecordStatus.ACTIVE, nullable=False
    )
    __table_args__ = (
        UniqueConstraint("tenant_id", "employee_number", name="uq_staff_tenant_employee"),
        UniqueConstraint("tenant_id", "id", name="uq_staff_tenant_id"),
        UniqueConstraint("tenant_id", "school_user_id", name="uq_staff_tenant_user"),
        ForeignKeyConstraint(
            ["tenant_id", "school_user_id"],
            ["school_users.tenant_id", "school_users.id"],
            ondelete="SET NULL",
            name="fk_staff_user_tenant",
        ),
    )


class Notice(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "notices"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    audience: Mapped[str] = mapped_column(String(100), nullable=False)
    publish_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[RecordStatus] = mapped_column(
        Enum(RecordStatus, native_enum=False, length=32),
        default=RecordStatus.ACTIVE, nullable=False
    )


class CalendarEvent(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "calendar_events"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class TeacherAssignment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "teacher_assignments"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    section_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    staff_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "academic_year_id", "class_id", "section_id", "subject_id", "staff_id", name="uq_teacher_assignment"),
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"], ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_teacher_assignment_year_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "class_id"], ["school_classes.tenant_id", "school_classes.id"],
            ondelete="CASCADE", name="fk_teacher_assignment_class_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "section_id"], ["school_sections.tenant_id", "school_sections.id"],
            ondelete="CASCADE", name="fk_teacher_assignment_section_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "subject_id"], ["school_subjects.tenant_id", "school_subjects.id"],
            ondelete="CASCADE", name="fk_teacher_assignment_subject_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "staff_id"], ["staff.tenant_id", "staff.id"],
            ondelete="CASCADE", name="fk_teacher_assignment_staff_tenant",
        ),
    )


class TimetableEntry(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "timetable_entries"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    academic_year_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    term_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    section_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    staff_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    classroom_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    weekday: Mapped[int] = mapped_column(Integer, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    status: Mapped[RecordStatus] = mapped_column(
        Enum(RecordStatus, native_enum=False, length=32),
        default=RecordStatus.ACTIVE, nullable=False
    )
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"], ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE", name="fk_timetable_year_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "term_id"], ["academic_terms.tenant_id", "academic_terms.id"],
            ondelete="CASCADE", name="fk_timetable_term_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "class_id"], ["school_classes.tenant_id", "school_classes.id"],
            ondelete="CASCADE", name="fk_timetable_class_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "section_id"], ["school_sections.tenant_id", "school_sections.id"],
            ondelete="CASCADE", name="fk_timetable_section_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "subject_id"], ["school_subjects.tenant_id", "school_subjects.id"],
            ondelete="CASCADE", name="fk_timetable_subject_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "staff_id"], ["staff.tenant_id", "staff.id"],
            ondelete="CASCADE", name="fk_timetable_staff_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "classroom_id"], ["classrooms.tenant_id", "classrooms.id"],
            ondelete="CASCADE", name="fk_timetable_classroom_tenant",
        ),
    )
