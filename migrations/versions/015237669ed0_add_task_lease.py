"""add task lease

Revision ID: 015237669ed0
Revises: c2560e452a89
Create Date: 2026-12-14 14:08:23.098315

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "015237669ed0"
down_revision: str | Sequence[str] | None = "c2560e452a89"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column("tasks", "next_run_at", nullable=True)
    op.add_column(
        "tasks", sa.Column("lease_until", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column("tasks", sa.Column("lease_token", sa.Uuid(), nullable=True))
    op.create_index(
        "tasks_next_run_at_idx",
        "tasks",
        ["next_run_at", "task_id"],
        postgresql_where=sa.text("next_run_at IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("tasks_netx_run_at_idx", table_name="tasks")
    op.drop_column("tasks", "lease_token")
    op.drop_column("tasks", "lease_until")
    op.alter_column("tasks", "netx_run_at", nullable=False)
