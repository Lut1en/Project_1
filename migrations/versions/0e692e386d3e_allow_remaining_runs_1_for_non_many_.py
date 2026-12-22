"""Allow remaining_runs = 1 for non many-time tasks

Revision ID: 0e692e386d3e
Revises: 35f4977fbcba
Create Date: 2026-12-22 11:55:26.839925

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0e692e386d3e'
down_revision: Union[str, Sequence[str], None] = '35f4977fbcba'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("ck_tasks_remaining_runs", "tasks", type_="check")
    op.create_check_constraint(
        "ck_tasks_remaining_runs",
        "tasks",
        "(type = 'many-time' AND remaining_runs IS NOT NULL AND remaining_runs >= 0) "
        "OR (type <> 'many-time' AND (remaining_runs IS NULL OR remaining_runs = 1))",
    )

def downgrade() -> None:
    op.drop_constraint("ck_tasks_remaining_runs", "tasks", type_="check")
    op.create_check_constraint(
        "ck_tasks_remaining_runs",
        "tasks",
        "(type = 'many-time' AND remaining_runs IS NOT NULL AND remaining_runs >= 0) "
        "OR (type <> 'many-time' AND remaining_runs IS NULL)",
    )
