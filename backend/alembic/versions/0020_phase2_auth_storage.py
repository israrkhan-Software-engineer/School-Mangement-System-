"""add Phase 2 MFA replay and tenant-safe storage integrity fields

Revision ID: 0020
Revises: 0019
Create Date: 2027-01-01
"""

import sqlalchemy as sa
from alembic import op


revision = "0020"
down_revision = "0019"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if bind.dialect.name == "postgresql":
        op.execute(
            "ALTER TABLE platform_users "
            "ALTER COLUMN mfa_secret TYPE VARCHAR(255)"
        )
    columns = {column["name"] for column in inspector.get_columns("platform_users")}
    if "mfa_used_code_hash" not in columns:
        op.add_column(
            "platform_users",
            sa.Column("mfa_used_code_hash", sa.String(length=64), nullable=True),
        )
    if "mfa_used_at" not in columns:
        op.add_column(
            "platform_users",
            sa.Column("mfa_used_at", sa.DateTime(timezone=True), nullable=True),
        )

    if bind.dialect.name == "postgresql":
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_school_sessions_user_revoked "
            "ON school_sessions (tenant_id, user_id, revoked_at)"
        )
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_platform_sessions_user_revoked "
            "ON platform_sessions (user_id, revoked_at)"
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP INDEX IF EXISTS ix_school_sessions_user_revoked")
        op.execute("DROP INDEX IF EXISTS ix_platform_sessions_user_revoked")
    with op.batch_alter_table("platform_users") as batch:
        batch.drop_column("mfa_used_at")
        batch.drop_column("mfa_used_code_hash")
