"""add Phase 4 attendance uniqueness cleanup

Revision ID: 0022
Revises: 0021
Create Date: 2027-01-01
"""

from alembic import op


revision = "0022"
down_revision = "0021"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(
            "ALTER TABLE attendance_sessions "
            "DROP CONSTRAINT IF EXISTS uq_attendance_session"
        )
        op.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS uq_attendance_session_without_subject "
            "ON attendance_sessions "
            "(tenant_id, academic_year_id, class_id, section_id, staff_id, session_date) "
            "WHERE subject_id IS NULL"
        )
        op.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS uq_attendance_session_with_subject "
            "ON attendance_sessions "
            "(tenant_id, academic_year_id, class_id, section_id, subject_id, staff_id, session_date) "
            "WHERE subject_id IS NOT NULL"
        )
    else:
        op.create_index(
            "uq_attendance_session_without_subject",
            "attendance_sessions",
            ["tenant_id", "academic_year_id", "class_id", "section_id", "staff_id", "session_date"],
            unique=True,
            sqlite_where="subject_id IS NULL",
        )
        op.create_index(
            "uq_attendance_session_with_subject",
            "attendance_sessions",
            ["tenant_id", "academic_year_id", "class_id", "section_id", "subject_id", "staff_id", "session_date"],
            unique=True,
            sqlite_where="subject_id IS NOT NULL",
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP INDEX IF EXISTS uq_attendance_session_without_subject")
        op.execute("DROP INDEX IF EXISTS uq_attendance_session_with_subject")
    else:
        op.drop_index("uq_attendance_session_with_subject", table_name="attendance_sessions")
        op.drop_index("uq_attendance_session_without_subject", table_name="attendance_sessions")
