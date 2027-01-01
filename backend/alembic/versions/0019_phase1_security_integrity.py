"""apply Phase 1 security and integrity hardening

Revision ID: 0019
Revises: 0018
Create Date: 2027-01-01
"""

from alembic import op


revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        op.create_index(
            "uq_active_student_enrollment",
            "student_enrollments",
            ["tenant_id", "student_id", "academic_year_id"],
            unique=True,
            sqlite_where="status = 'active'",
        )
        return

    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'sms_runtime') THEN
                CREATE ROLE sms_runtime NOSUPERUSER NOBYPASSRLS NOINHERIT;
            ELSE
                ALTER ROLE sms_runtime NOSUPERUSER NOBYPASSRLS NOINHERIT;
            END IF;
        END
        $$;
        """
    )

    op.execute(
        """
        DO $$
        DECLARE table_name text;
        BEGIN
            FOR table_name IN
                SELECT c.table_name
                FROM information_schema.columns c
                WHERE c.table_schema = 'public'
                  AND c.column_name = 'tenant_id'
            LOOP
                EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', table_name);
                EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', table_name);
            END LOOP;
        END
        $$;
        """
    )

    op.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS uq_active_student_enrollment
        ON student_enrollments (tenant_id, student_id, academic_year_id)
        WHERE status = 'active'
        """
    )

    op.execute(
        """
        DROP POLICY IF EXISTS tenant_isolation_tenant_subscriptions ON tenant_subscriptions;
        CREATE POLICY tenant_isolation_tenant_subscriptions ON tenant_subscriptions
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

    op.execute(
        """
        DROP POLICY IF EXISTS tenant_isolation_audit_events ON audit_events;
        CREATE POLICY tenant_isolation_audit_events ON audit_events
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
    op.execute("DROP INDEX IF EXISTS uq_active_student_enrollment")
    if bind.dialect.name == "postgresql":
        op.execute(
            """
            DO $$
            DECLARE table_name text;
            BEGIN
                FOR table_name IN
                    SELECT c.table_name
                    FROM information_schema.columns c
                    WHERE c.table_schema = 'public'
                      AND c.column_name = 'tenant_id'
                LOOP
                    EXECUTE format('ALTER TABLE %I NO FORCE ROW LEVEL SECURITY', table_name);
                END LOOP;
            END
            $$;
            """
        )
