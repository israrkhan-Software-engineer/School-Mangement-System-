"""complete finance operational fields

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-22
"""

from alembic import op
import sqlalchemy as sa


revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    fee_plan_columns = {
        column["name"] for column in inspector.get_columns("fee_plans")
    }
    if "grace_period_days" not in fee_plan_columns:
        op.add_column(
            "fee_plans",
            sa.Column(
                "grace_period_days",
                sa.Integer(),
                nullable=False,
                server_default="0",
            ),
        )
    if "late_fee_amount" not in fee_plan_columns:
        op.add_column(
            "fee_plans",
            sa.Column(
                "late_fee_amount",
                sa.Numeric(14, 2),
                nullable=False,
                server_default="0",
            ),
        )

    invoice_columns = {
        column["name"] for column in inspector.get_columns("invoices")
    }
    if "grace_period_days" not in invoice_columns:
        op.add_column(
            "invoices",
            sa.Column(
                "grace_period_days",
                sa.Integer(),
                nullable=False,
                server_default="0",
            ),
        )
    if "late_fee_amount" not in invoice_columns:
        op.add_column(
            "invoices",
            sa.Column(
                "late_fee_amount",
                sa.Numeric(14, 2),
                nullable=False,
                server_default="0",
            ),
        )
    if "late_fee_applied_at" not in invoice_columns:
        op.add_column(
            "invoices",
            sa.Column(
                "late_fee_applied_at",
                sa.DateTime(timezone=True),
                nullable=True,
            ),
        )

    period_columns = {
        column["name"]
        for column in inspector.get_columns("financial_periods")
    }
    if "close_reason" not in period_columns:
        op.add_column(
            "financial_periods",
            sa.Column("close_reason", sa.Text(), nullable=True),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    period_columns = {
        column["name"]
        for column in inspector.get_columns("financial_periods")
    }
    if "close_reason" in period_columns:
        with op.batch_alter_table("financial_periods") as batch:
            batch.drop_column("close_reason")

    invoice_columns = {
        column["name"] for column in inspector.get_columns("invoices")
    }
    with op.batch_alter_table("invoices") as batch:
        if "late_fee_applied_at" in invoice_columns:
            batch.drop_column("late_fee_applied_at")
        if "late_fee_amount" in invoice_columns:
            batch.drop_column("late_fee_amount")
        if "grace_period_days" in invoice_columns:
            batch.drop_column("grace_period_days")

    fee_plan_columns = {
        column["name"] for column in inspector.get_columns("fee_plans")
    }
    with op.batch_alter_table("fee_plans") as batch:
        if "late_fee_amount" in fee_plan_columns:
            batch.drop_column("late_fee_amount")
        if "grace_period_days" in fee_plan_columns:
            batch.drop_column("grace_period_days")
