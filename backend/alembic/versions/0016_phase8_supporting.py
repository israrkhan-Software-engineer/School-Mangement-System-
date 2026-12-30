"""add transport, library, and inventory supporting modules

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-23
"""

from alembic import op
from app.database import Base


revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


TABLES = [
    "transport_vehicles",
    "transport_drivers",
    "transport_routes",
    "transport_stops",
    "support_student_transport_assignments",
    "library_authors",
    "library_categories",
    "library_books",
    "library_copies",
    "library_support_loans",
    "library_reservations",
    "inventory_locations",
    "inventory_items",
    "inventory_movements",
    "inventory_assets",
    "inventory_purchase_requests",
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
