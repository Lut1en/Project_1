import asyncio
import logging
import os
import random
import signal
from datetime import timedelta
from uuid import UUID, uuid4

from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import (
    TelegramAPIError,
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramNetworkError,
    TelegramNotFound,
    TelegramRetryAfter,
    TelegramServerError,
    TelegramUnauthorizedError,
)
from sqlalchemy import func, or_, select, text, update
from sqlalchemy.exc import DBAPIError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from your_project.models import Task
from your_project.session import create_db

logger = logging.getLogger("reminder_worker")

POLL_INTERVAL = 1.0
DB_RETRY_DELAY = 5.0
DB_TIMEOUT = 10.0
TELEGRAM_TIMEOUT = 20.0

DB_ERRORS = (
    DBAPIError,
    SQLAlchemyError,
    OSError,
    TimeoutError,
)


class FatalWorkerError(Exception):
    pass


async def wait_or_stop(stop: asyncio.Event, seconds: float) -> None:
    try:
        await asyncio.wait_for(stop.wait(), timeout=seconds)
    except TimeoutError:
        pass


def retry_delay(attempt: int) -> float:
    base = min(900, 5 * 2 ** min(max(attempt - 1, 0), 8))
    return min(900.0, base * random.uniform(0.8, 1.2))


async def claim_task(
    session_factory: async_sessionmaker[AsyncSession],
    token: UUID,
) -> tuple[int, int, int] | None:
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

    stmt = (
        update(Task)
        .where(Task.task_id == candidate.c.task_id)
        .values(
            lease_until=func.now() + timedelta(minutes=2),
            lease_token=token,
            reminder_attempts=Task.reminder_attempts + 1,
        )
        .returning(Task.task_id, Task.telegram_id, Task.reminder_attempts)
    )

    async with session_factory() as session, session.begin():
        result = await session.execute(stmt)
        row = result.one_or_none()
        return (row.task_id, row.telegram_id, row.reminder_attempts) if row else None


async def finish_task(
    session_factory: async_sessionmaker[AsyncSession],
    task_id: int,
    attempt: int,
    token: UUID,
    reason: str,
) -> None:
    stmt = (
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

    async with session_factory() as session, session.begin():
        updated = (await session.execute(stmt)).scalar_one_or_none()

    if updated is None:
        logger.warning(
            "task_id=%s result=%s state_not_updated=lease_changed",
            task_id,
            reason,
        )
        return

    level = logging.INFO if reason == "sent" else logging.WARNING
    logger.log(
        level,
        "task_id=%s attempt=%s result=%s",
        task_id,
        attempt,
        reason,
    )


async def retry_task(
    session_factory: async_sessionmaker[AsyncSession],
    task_id: int,
    attempt: int,
    token: UUID,
    delay: float,
    reason: str,
) -> None:
    stmt = (
        update(Task)
        .where(Task.task_id == task_id, Task.lease_token == token)
        .values(
            lease_until=func.now() + timedelta(seconds=delay),
            lease_token=None,
        )
        .returning(Task.task_id)
    )

    async with session_factory() as session, session.begin():
        updated = (await session.execute(stmt)).scalar_one_or_none()

    if updated is None:
        logger.warning(
            "task_id=%s error=%s retry_not_scheduled=lease_changed",
            task_id,
            reason,
        )
        return

    logger.warning(
        "task_id=%s attempt=%s error=%s retry_in=%.1fs",
        task_id,
        attempt,
        reason,
        delay,
    )


async def run_worker(
    session_factory: async_sessionmaker[AsyncSession],
    bot: Bot,
    stop: asyncio.Event,
) -> None:
    loop = asyncio.get_running_loop()
    telegram_paused_until = 0.0

    while not stop.is_set():
        remaining_pause = telegram_paused_until - loop.time()
        if remaining_pause > 0:
            await wait_or_stop(stop, remaining_pause)
            continue

        token = uuid4()
        task_id = None

        try:
            task = await claim_task(session_factory, token)
            if task is None:
                await wait_or_stop(stop, POLL_INTERVAL)
                continue

            task_id, telegram_id, reminder_attempts = task

            try:
                await bot.send_message(
                    chat_id=telegram_id,
                    text="У вас есть запланированное напоминание.",
                )
            except TelegramRetryAfter as exc:
                delay = float(max(1, exc.retry_after) + 1)
                telegram_paused_until = loop.time() + delay
                await retry_task(
                    session_factory,
                    task_id,
                    reminder_attempts,
                    token,
                    delay,
                    "rate_limit",
                )
            except TelegramUnauthorizedError:
                raise FatalWorkerError(
                    "Telegram отклонил токен бота. Проверьте BOT_TOKEN."
                ) from None
            except (
                TelegramForbiddenError,
                TelegramNotFound,
                TelegramBadRequest,
            ) as exc:
                await finish_task(
                    session_factory,
                    task_id,
                    reminder_attempts,
                    token,
                    type(exc).__name__,
                )
            except (
                TelegramNetworkError,
                TelegramServerError,
                TimeoutError,
                OSError,
            ) as exc:
                await retry_task(
                    session_factory,
                    task_id,
                    reminder_attempts,
                    token,
                    retry_delay(reminder_attempts),
                    type(exc).__name__,
                )
            except TelegramAPIError as exc:
                await retry_task(
                    session_factory,
                    task_id,
                    reminder_attempts,
                    token,
                    retry_delay(reminder_attempts),
                    type(exc).__name__,
                )
            else:
                await finish_task(
                    session_factory, task_id, reminder_attempts, token, "sent"
                )
        except DB_ERRORS as exc:
            orig = getattr(exc, "orig", exc)
            logger.error(
                "postgres_error=%s sqlstate=%s task_id=%s retry_in=%.1fs",
                type(orig).__name__,
                getattr(orig, "sqlstate", None),
                task_id,
                DB_RETRY_DELAY,
            )
            await wait_or_stop(stop, DB_RETRY_DELAY)


async def main() -> None:
    database_url = os.getenv("DATABASE_URL")
    bot_token = os.getenv("BOT_TOKEN")
    if not database_url or not bot_token:
        raise FatalWorkerError("Задайте DATABASE_URL и BOT_TOKEN.")

    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    registered_signals = []

    def request_stop(sig: signal.Signals) -> None:
        if not stop.is_set():
            logger.info("Получен %s, воркер завершает работу", sig.name)
            stop.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, request_stop, sig)
        except NotImplementedError:
            continue
        registered_signals.append(sig)

    try:
        async with AiohttpSession(
            timeout=TELEGRAM_TIMEOUT,
            proxy=os.getenv("TELEGRAM_PROXY") or None,
        ) as session:
            bot = Bot(token=bot_token, session=session)
            engine, session_factory = create_db(database_url)

            try:
                # Verify initial DB connectivity before starting the loop
                while not stop.is_set():
                    try:
                        async with engine.connect() as conn:
                            await conn.execute(text("SELECT 1"))
                        break
                    except DB_ERRORS as exc:
                        orig = getattr(exc, "orig", exc)
                        logger.error(
                            "postgres_connect_error=%s sqlstate=%s retry_in=%.1fs",
                            type(orig).__name__,
                            getattr(orig, "sqlstate", None),
                            DB_RETRY_DELAY,
                        )
                        await wait_or_stop(stop, DB_RETRY_DELAY)

                if stop.is_set():
                    return

                logger.info("Воркер напоминаний запущен")
                await run_worker(session_factory, bot, stop)
            finally:
                await engine.dispose()
                logger.info("Соединения с Postgres закрыты")
    finally:
        for sig in registered_signals:
            loop.remove_signal_handler(sig)
        logger.info("Воркер напоминаний остановлен")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
    except FatalWorkerError as exc:
        logger.error("%s", exc)
        raise SystemExit(1) from None
    except Exception as exc:
        logger.error("Необработанная ошибка: %s", type(exc).__name__)
        raise SystemExit(1) from None
