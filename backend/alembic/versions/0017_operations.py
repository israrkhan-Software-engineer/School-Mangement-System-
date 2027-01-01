"""add notifications, push devices, and async jobs

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-23
"""

from alembic import op


revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


TABLES = [
    "notification_outbox",
    "push_devices",
    "async_jobs",
]


def upgrade() -> None:
    bind = op.get_bind()
    import sqlalchemy as sa

    for table_name in TABLES:
        if table_name == "notification_outbox":
            op.create_table(
                table_name,
                sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
                sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=True),
                sa.Column("recipient_user_id", sa.Uuid(as_uuid=True), nullable=True),
                sa.Column("channel", sa.String(20), nullable=False),
                sa.Column("template_code", sa.String(100), nullable=False),
                sa.Column("payload", sa.JSON(), nullable=False),
                sa.Column("status", sa.String(32), nullable=False),
                sa.Column("provider_message_id", sa.String(200), nullable=True),
                sa.Column("error_message", sa.Text(), nullable=True),
                sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
                sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
                sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            )
        elif table_name == "push_devices":
            op.create_table(
                table_name,
                sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
                sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
                sa.Column("school_user_id", sa.Uuid(as_uuid=True), nullable=False),
                sa.Column("platform", sa.String(20), nullable=False),
                sa.Column("device_token", sa.String(500), nullable=False),
                sa.Column("is_active", sa.Boolean(), nullable=False),
                sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
                sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            )
        else:
            op.create_table(
                table_name,
                sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
                sa.Column("tenant_id", sa.Uuid(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=True),
                sa.Column("job_type", sa.String(100), nullable=False),
                sa.Column("status", sa.String(32), nullable=False),
                sa.Column("parameters", sa.JSON(), nullable=False),
                sa.Column("result", sa.JSON(), nullable=True),
                sa.Column("error_message", sa.Text(), nullable=True),
                sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
                sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
                sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
                sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            )
        op.create_index(f"ix_{table_name}_tenant_id", table_name, ["tenant_id"])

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
        op.drop_index(f"ix_{table_name}_tenant_id", table_name=table_name)
        op.drop_table(table_name)
