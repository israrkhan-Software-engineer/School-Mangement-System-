"""add Phase 3 database checks and indexes

Revision ID: 0021
Revises: 0020
Create Date: 2027-01-01
"""

from alembic import op


revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_audit_events_tenant_action "
            "ON audit_events (tenant_id, action, created_at)"
        )
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_school_users_tenant_status "
            "ON school_users (tenant_id, status)"
        )
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_leave_applications_tenant_staff_dates "
            "ON leave_applications (tenant_id, staff_id, start_date, end_date)"
        )
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_exam_marks_tenant_subject_student "
            "ON exam_marks (tenant_id, exam_subject_id, student_id)"
        )
        op.execute(
            "DO $$ BEGIN "
            "ALTER TABLE financial_periods ADD CONSTRAINT ck_financial_period_dates "
            "CHECK (period_end >= period_start); "
            "EXCEPTION WHEN duplicate_object THEN NULL; END $$;"
        )
        op.execute(
            "DO $$ BEGIN "
            "ALTER TABLE invoices ADD CONSTRAINT ck_invoice_amounts "
            "CHECK (total_amount >= 0 AND paid_amount >= 0 AND outstanding_amount >= 0); "
            "EXCEPTION WHEN duplicate_object THEN NULL; END $$;"
        )
        op.execute(
            "DO $$ BEGIN "
            "ALTER TABLE payments ADD CONSTRAINT ck_payment_amount_positive "
            "CHECK (amount >= 0); "
            "EXCEPTION WHEN duplicate_object THEN NULL; END $$;"
        )
        op.execute(
            "DO $$ BEGIN "
            "ALTER TABLE leave_applications ADD CONSTRAINT ck_leave_dates "
            "CHECK (end_date >= start_date); "
            "EXCEPTION WHEN duplicate_object THEN NULL; END $$;"
        )
    else:
        op.create_index(
            "ix_leave_applications_tenant_staff_dates",
            "leave_applications",
            ["tenant_id", "staff_id", "start_date", "end_date"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE financial_periods DROP CONSTRAINT IF EXISTS ck_financial_period_dates")
        op.execute("ALTER TABLE invoices DROP CONSTRAINT IF EXISTS ck_invoice_amounts")
        op.execute("ALTER TABLE payments DROP CONSTRAINT IF EXISTS ck_payment_amount_positive")
        op.execute("ALTER TABLE leave_applications DROP CONSTRAINT IF EXISTS ck_leave_dates")
        op.execute("DROP INDEX IF EXISTS ix_audit_events_tenant_action")
        op.execute("DROP INDEX IF EXISTS ix_school_users_tenant_status")
        op.execute("DROP INDEX IF EXISTS ix_leave_applications_tenant_staff_dates")
        op.execute("DROP INDEX IF EXISTS ix_exam_marks_tenant_subject_student")
    else:
        op.drop_index(
            "ix_leave_applications_tenant_staff_dates",
            table_name="leave_applications",
        )
