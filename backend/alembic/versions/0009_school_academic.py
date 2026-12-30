"""add school academic and operational records

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-22
"""

from alembic import op

from app.database import Base


revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


TABLES = [
    "school_classes",
    "school_sections",
    "school_subjects",
    "classrooms",
    "students",
    "guardians",
    "guardian_student_links",
    "student_enrollments",
    "staff",
    "notices",
    "calendar_events",
    "teacher_assignments",
    "timetable_entries",
]


def upgrade() -> None:
    bind = op.get_bind()
    for table_name in TABLES:
        Base.metadata.tables[table_name].create(bind=bind)

    if bind.dialect.name == "postgresql":
        for table_name in TABLES:
            op.execute(f"ALTER TABLE {table_name} ENABLE ROW LEVEL SECURITY")
            op.execute(
                f"""
                CREATE POLICY tenant_isolation_{table_name} ON {table_name}
                USING (
                    current_setting('app.bypass_rls', true) = 'on'
                    OR tenant_id::text = current_setting('app.tenant_id', true)
                )
                WITH CHECK (
                    current_setting('app.bypass_rls', true) = 'on'
                    OR tenant_id::text = current_setting('app.tenant_id', true)
                )
                """
            )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table_name in TABLES:
            op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{table_name} ON {table_name}")
            op.execute(f"ALTER TABLE {table_name} DISABLE ROW LEVEL SECURITY")

    for table_name in reversed(TABLES):
        op.drop_table(table_name)
