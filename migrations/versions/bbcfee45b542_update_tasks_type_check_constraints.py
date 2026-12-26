"""update tasks type check constraints

Revision ID: bbcfee45b542
Revises: 94ce95d0940a
Create Date: 2026-12-26 14:01:27.503189

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'bbcfee45b542'
down_revision: Union[str, Sequence[str], None] = '94ce95d0940a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Drop the outdated constraint in PostgreSQL
    op.drop_constraint("ck_tasks_type", "tasks", type_="check")

    # 2. Recreate it matching your current Task model
    op.create_check_constraint(
        "ck_tasks_type",
        "tasks",
        "type IN ('one-time', 'interval', 'recurring')",
    )

def downgrade() -> None:
    op.drop_constraint("ck_tasks_type", "tasks", type_="check")
    op.create_check_constraint(
        "ck_tasks_type",
        "tasks",
        "type IN ('one-time', 'many-time', 'recurring')",  # your previous values
    )
