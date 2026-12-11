from datetime import datetime

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Task


async def insert_task(
    session: AsyncSession,
    *,
    telegram_id: int,
    type: str,
    name: str,
    comment: str | None,
    remaining_runs: int,
    next_run_at: datetime,
) -> None:
    statement = insert(Task).values(
        telegram_id=telegram_id,
        type=type,
        name=name,
        comment=comment,
        remaining_runs=remaining_runs,
        next_run_at=next_run_at,
    )

    await session.execute(statement)
