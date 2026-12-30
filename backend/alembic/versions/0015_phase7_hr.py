"""add HR lifecycle, leave, attendance, and payroll

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-23
"""

from alembic import op
from app.database import Base


revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


TABLES = [
    "hr_departments",
    "hr_designations",
    "employment_contracts",
    "employment_documents",
    "leave_types",
    "leave_balances",
    "leave_applications",
    "staff_attendance_records",
    "salary_components",
    "payrolls",
    "payslips",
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
            op.execute(
                f"DROP POLICY IF EXISTS tenant_isolation_{table_name} ON {table_name}"
            )
            op.execute(f"ALTER TABLE {table_name} DISABLE ROW LEVEL SECURITY")
    for table_name in reversed(TABLES):
        op.drop_table(table_name)
