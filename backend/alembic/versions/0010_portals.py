"""add Phase 3 teacher, student, and parent portal workflows

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-22
"""

from alembic import op
import sqlalchemy as sa

from app.database import Base


revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


NEW_TABLES = [
    "attendance_sessions",
    "attendance_records",
    "attendance_corrections",
    "assignments",
    "learning_resources",
    "assignment_submissions",
    "marks_entries",
    "published_results",
    "student_fee_status",
    "student_transport_assignments",
    "library_loans",
    "student_profile_change_requests",
    "student_progress_summary",
]


def _add_portal_account_links() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    for table_name in ["staff", "students", "guardians"]:
        columns = {column["name"] for column in inspector.get_columns(table_name)}
        if "school_user_id" not in columns:
            op.add_column(
                table_name,
                sa.Column("school_user_id", sa.Uuid(as_uuid=True), nullable=True),
            )
        indexes = {index["name"] for index in inspector.get_indexes(table_name)}
        if f"ix_{table_name}_school_user_id" not in indexes:
            op.create_index(
                f"ix_{table_name}_school_user_id",
                table_name,
                ["school_user_id"],
            )

    if bind.dialect.name == "postgresql":
        for table_name in ["staff", "students", "guardians"]:
            unique_names = {
                constraint["name"]
                for constraint in inspector.get_unique_constraints(table_name)
            }
            foreign_names = {
                constraint["name"]
                for constraint in inspector.get_foreign_keys(table_name)
            }
            if f"uq_{table_name}_tenant_user" not in unique_names:
                op.create_unique_constraint(
                    f"uq_{table_name}_tenant_user",
                    table_name,
                    ["tenant_id", "school_user_id"],
                )
            if f"fk_{table_name}_user_tenant" not in foreign_names:
                op.create_foreign_key(
                    f"fk_{table_name}_user_tenant",
                    table_name,
                    "school_users",
                    ["tenant_id", "school_user_id"],
                    ["tenant_id", "id"],
                    ondelete="SET NULL",
                )
    else:
        for table_name in ["staff", "students", "guardians"]:
            unique_names = {
                constraint["name"]
                for constraint in inspector.get_unique_constraints(table_name)
            }
            index_names = {
                index["name"] for index in inspector.get_indexes(table_name)
            }
            if (
                f"uq_{table_name}_tenant_user" not in unique_names
                and f"uq_{table_name}_tenant_user" not in index_names
            ):
                op.create_index(
                    f"uq_{table_name}_tenant_user",
                    table_name,
                    ["tenant_id", "school_user_id"],
                    unique=True,
                )


def _drop_portal_account_links() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if bind.dialect.name == "postgresql":
        for table_name in ["staff", "students", "guardians"]:
            op.drop_constraint(
                f"fk_{table_name}_user_tenant",
                table_name,
                type_="foreignkey",
            )
            op.drop_constraint(
                f"uq_{table_name}_tenant_user",
                table_name,
                type_="unique",
            )
            op.drop_index(f"ix_{table_name}_school_user_id", table_name)
            op.drop_column(table_name, "school_user_id")
    else:
        for table_name in ["staff", "students", "guardians"]:
            index_names = {
                index["name"] for index in inspector.get_indexes(table_name)
            }
            unique_names = {
                constraint["name"]
                for constraint in inspector.get_unique_constraints(table_name)
            }
            if f"ix_{table_name}_school_user_id" in index_names:
                op.drop_index(f"ix_{table_name}_school_user_id", table_name)
            if f"uq_{table_name}_tenant_user" in index_names:
                op.drop_index(f"uq_{table_name}_tenant_user", table_name)
            with op.batch_alter_table(table_name) as batch:
                if f"uq_{table_name}_tenant_user" in unique_names:
                    batch.drop_constraint(
                        f"uq_{table_name}_tenant_user",
                        type_="unique",
                    )
                batch.drop_column("school_user_id")


def upgrade() -> None:
    _add_portal_account_links()
    bind = op.get_bind()
    for table_name in NEW_TABLES:
        Base.metadata.tables[table_name].create(bind=bind)

    if bind.dialect.name == "postgresql":
        for table_name in NEW_TABLES:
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
        for table_name in NEW_TABLES:
            op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{table_name} ON {table_name}")
            op.execute(f"ALTER TABLE {table_name} DISABLE ROW LEVEL SECURITY")

    for table_name in reversed(NEW_TABLES):
        op.drop_table(table_name)
    _drop_portal_account_links()
