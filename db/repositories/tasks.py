from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import delete, func, insert, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Task


async def insert_task(
    session: AsyncSession,
    *,
    telegram_id: int,
    type: str,
    name: str,
    comment: str | None,
    interval: timedelta | None,
    remaining_runs: int,
    next_run_at: datetime,
) -> None:
    statement = insert(Task).values(
        telegram_id=telegram_id,
        type=type,
        name=name,
        comment=comment,
        interval=interval,
        remaining_runs=remaining_runs,
        next_run_at=next_run_at,
    )

    await session.execute(statement)


async def delete_task(session: AsyncSession, *, task_id: int) -> None:
    statement = delete(Task).where(Task.task_id == task_id)
    await session.execute(statement)


async def claim_task(
    session: AsyncSession,
    *,
    token: UUID,
) -> tuple[int, int, int, str, str] | None:
    candidate = (
        select(Task.task_id)
        .where(
            Task.next_run_at <= func.now(),
            or_(Task.lease_until.is_(None), Task.lease_until <= func.now()),
        )
        .order_by(Task.next_run_at, Task.task_id)
        .limit(1)
        .with_for_update(skip_locked=True)
        .cte("candidate")
    )

    statement = (
        update(Task)
        .where(Task.task_id == candidate.c.task_id)
        .values(
            lease_until=func.now() + timedelta(minutes=2),
            lease_token=token,
            reminder_attempts=Task.reminder_attempts + 1,
        )
        .returning(
            Task.task_id, Task.telegram_id, Task.reminder_attempts, Task.name, Task.type
        )
    )

    result = await session.execute(statement)
    row = result.one_or_none()
    return (
        (row.task_id, row.telegram_id, row.reminder_attempts, row.name, row.type)
        if row
        else None
    )


async def finish_task(
    session: AsyncSession,
    *,
    task_id: int,
    token: UUID,
) -> None | Any:
    statement = (
        update(Task)
        .where(Task.task_id == task_id, Task.lease_token == token)
        .values(
            next_run_at=None,
            lease_until=None,
            lease_token=None,
            reminder_attempts=0,
        )
        .returning(Task.task_id)
    )
    result = await session.execute(statement)
    return result.scalar_one_or_none()


async def retry_task(
    session: AsyncSession,
    *,
    task_id: int,
    attempt: int,
    token: UUID,
    delay: float,
) -> int | None:
    statement = (
        update(Task)
        .where(Task.task_id == task_id, Task.lease_token == token)
        .values(
            lease_until=func.now() + timedelta(seconds=delay),
            lease_token=None,
        )
        .returning(Task.task_id)
    )
    result = await session.execute(statement)
    return result.scalar_one_or_none()
