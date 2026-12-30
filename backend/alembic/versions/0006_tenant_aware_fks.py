"""add tenant-aware RBAC foreign keys

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-22
"""

from alembic import op


revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    op.create_unique_constraint(
        "uq_school_users_tenant_id",
        "school_users",
        ["tenant_id", "id"],
    )
    op.create_unique_constraint(
        "uq_school_roles_tenant_id",
        "school_roles",
        ["tenant_id", "id"],
    )
    op.create_unique_constraint(
        "uq_school_permissions_tenant_id",
        "school_permissions",
        ["tenant_id", "id"],
    )

    op.drop_constraint(
        "school_role_permissions_role_id_fkey",
        "school_role_permissions",
        type_="foreignkey",
    )
    op.drop_constraint(
        "school_role_permissions_permission_id_fkey",
        "school_role_permissions",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "fk_school_role_permissions_role_tenant",
        "school_role_permissions",
        "school_roles",
        ["tenant_id", "role_id"],
        ["tenant_id", "id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_school_role_permissions_permission_tenant",
        "school_role_permissions",
        "school_permissions",
        ["tenant_id", "permission_id"],
        ["tenant_id", "id"],
        ondelete="CASCADE",
    )

    op.drop_constraint(
        "school_user_roles_user_id_fkey",
        "school_user_roles",
        type_="foreignkey",
    )
    op.drop_constraint(
        "school_user_roles_role_id_fkey",
        "school_user_roles",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "fk_school_user_roles_user_tenant",
        "school_user_roles",
        "school_users",
        ["tenant_id", "user_id"],
        ["tenant_id", "id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_school_user_roles_role_tenant",
        "school_user_roles",
        "school_roles",
        ["tenant_id", "role_id"],
        ["tenant_id", "id"],
        ondelete="CASCADE",
    )

    op.drop_constraint(
        "school_sessions_user_id_fkey",
        "school_sessions",
        type_="foreignkey",
    )
    op.drop_constraint(
        "school_sessions_role_id_fkey",
        "school_sessions",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "fk_school_sessions_user_tenant",
        "school_sessions",
        "school_users",
        ["tenant_id", "user_id"],
        ["tenant_id", "id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_school_sessions_role_tenant",
        "school_sessions",
        "school_roles",
        ["tenant_id", "role_id"],
        ["tenant_id", "id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    op.drop_constraint(
        "fk_school_sessions_user_tenant",
        "school_sessions",
        type_="foreignkey",
    )
    op.drop_constraint(
        "fk_school_sessions_role_tenant",
        "school_sessions",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "school_sessions_user_id_fkey",
        "school_sessions",
        "school_users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "school_sessions_role_id_fkey",
        "school_sessions",
        "school_roles",
        ["role_id"],
        ["id"],
        ondelete="CASCADE",
    )

    op.drop_constraint(
        "fk_school_user_roles_user_tenant",
        "school_user_roles",
        type_="foreignkey",
    )
    op.drop_constraint(
        "fk_school_user_roles_role_tenant",
        "school_user_roles",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "school_user_roles_user_id_fkey",
        "school_user_roles",
        "school_users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "school_user_roles_role_id_fkey",
        "school_user_roles",
        "school_roles",
        ["role_id"],
        ["id"],
        ondelete="CASCADE",
    )

    op.drop_constraint(
        "fk_school_role_permissions_role_tenant",
        "school_role_permissions",
        type_="foreignkey",
    )
    op.drop_constraint(
        "fk_school_role_permissions_permission_tenant",
        "school_role_permissions",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "school_role_permissions_role_id_fkey",
        "school_role_permissions",
        "school_roles",
        ["role_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "school_role_permissions_permission_id_fkey",
        "school_role_permissions",
        "school_permissions",
        ["permission_id"],
        ["id"],
        ondelete="CASCADE",
    )

    op.drop_constraint(
        "uq_school_permissions_tenant_id",
        "school_permissions",
        type_="unique",
    )
    op.drop_constraint(
        "uq_school_roles_tenant_id",
        "school_roles",
        type_="unique",
    )
    op.drop_constraint(
        "uq_school_users_tenant_id",
        "school_users",
        type_="unique",
    )
