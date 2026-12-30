"""add school login history and password reset

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-22
"""

from alembic import op
import sqlalchemy as sa


revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    op.create_table(
        "school_login_history",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("outcome", sa.String(length=32), nullable=False),
        sa.Column("reason", sa.String(length=100), nullable=True),
        sa.Column("ip_address", sa.String(length=45), nullable=True),
        sa.Column("user_agent", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_school_login_history_tenant_id",
        "school_login_history",
        ["tenant_id"],
    )
    op.create_index(
        "ix_school_login_history_user_id",
        "school_login_history",
        ["user_id"],
    )
    if bind.dialect.name == "postgresql":
        op.create_foreign_key(
            "fk_school_login_history_user_tenant",
            "school_login_history",
            "school_users",
            ["tenant_id", "user_id"],
            ["tenant_id", "id"],
            ondelete="SET NULL",
        )

    op.create_table(
        "school_password_reset_tokens",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_school_password_reset_tokens_tenant_id",
        "school_password_reset_tokens",
        ["tenant_id"],
    )
    op.create_index(
        "ix_school_password_reset_tokens_user_id",
        "school_password_reset_tokens",
        ["user_id"],
    )
    if bind.dialect.name == "postgresql":
        op.create_foreign_key(
            "fk_school_password_reset_tokens_user_tenant",
            "school_password_reset_tokens",
            "school_users",
            ["tenant_id", "user_id"],
            ["tenant_id", "id"],
            ondelete="CASCADE",
        )

    if bind.dialect.name == "postgresql":
        for table in [
            "school_login_history",
            "school_password_reset_tokens",
        ]:
            op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
            op.execute(
                f"""
                CREATE POLICY tenant_isolation_{table} ON {table}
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
        for table in [
            "school_login_history",
            "school_password_reset_tokens",
        ]:
            op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{table} ON {table}")
            op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    if bind.dialect.name == "postgresql":
        op.drop_constraint(
            "fk_school_password_reset_tokens_user_tenant",
            "school_password_reset_tokens",
            type_="foreignkey",
        )
    op.drop_table("school_password_reset_tokens")
    if bind.dialect.name == "postgresql":
        op.drop_constraint(
            "fk_school_login_history_user_tenant",
            "school_login_history",
            type_="foreignkey",
        )
    op.drop_table("school_login_history")
