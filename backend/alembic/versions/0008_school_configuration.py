"""add school profile, settings, and academic structure

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-22
"""

from alembic import op
import sqlalchemy as sa


revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


TENANT_TABLES = [
    "school_profiles",
    "school_settings",
    "academic_years",
    "academic_terms",
]


def upgrade() -> None:
    op.create_table(
        "school_profiles",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("official_identifier", sa.String(length=100), nullable=True),
        sa.Column("logo_url", sa.String(length=1000), nullable=True),
        sa.Column("contact_email", sa.String(length=320), nullable=True),
        sa.Column("phone", sa.String(length=50), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("timezone", sa.String(length=100), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_school_profiles_tenant_id",
        "school_profiles",
        ["tenant_id"],
    )

    op.create_table(
        "school_settings",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("key", sa.String(length=100), nullable=False),
        sa.Column("value", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "tenant_id", "key", name="uq_school_settings_tenant_key"
        ),
    )
    op.create_index(
        "ix_school_settings_tenant_id",
        "school_settings",
        ["tenant_id"],
    )

    op.create_table(
        "academic_years",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "tenant_id", "id", name="uq_academic_years_tenant_id"
        ),
        sa.UniqueConstraint(
            "tenant_id", "code", name="uq_academic_years_tenant_code"
        ),
    )
    op.create_index(
        "ix_academic_years_tenant_id",
        "academic_years",
        ["tenant_id"],
    )
    op.execute(
        """
        CREATE UNIQUE INDEX uq_active_academic_year
        ON academic_years (tenant_id)
        WHERE status = 'active'
        """
    )

    op.create_table(
        "academic_terms",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("academic_year_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "tenant_id", "id", name="uq_academic_terms_tenant_id"
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "academic_year_id",
            "code",
            name="uq_academic_terms_tenant_year_code",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "academic_year_id"],
            ["academic_years.tenant_id", "academic_years.id"],
            ondelete="CASCADE",
            name="fk_academic_terms_year_tenant",
        ),
    )
    op.create_index(
        "ix_academic_terms_tenant_id",
        "academic_terms",
        ["tenant_id"],
    )
    op.execute(
        """
        CREATE UNIQUE INDEX uq_active_academic_term
        ON academic_terms (tenant_id, academic_year_id)
        WHERE status = 'active'
        """
    )

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table in TENANT_TABLES:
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
        for table in TENANT_TABLES:
            op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{table} ON {table}")
            op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    op.drop_table("academic_terms")
    op.drop_table("academic_years")
    op.drop_table("school_settings")
    op.drop_table("school_profiles")
