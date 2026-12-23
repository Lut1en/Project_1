import asyncio
import logging
import random
import signal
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
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from config import database_url, require_env
from db.repositories.tasks import claim_task, finish_task, retry_task
from db.session import create_db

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


async def claim_task_as_worker(
    session_factory: async_sessionmaker[AsyncSession],
    token: UUID,
) -> tuple[int, int, int, str, str] | None:
    async with session_factory() as session, session.begin():
        return await claim_task(session, token=token)


async def finish_task_as_worker(
    session_factory: async_sessionmaker[AsyncSession],
    task_id: int,
    attempt: int,
    token: UUID,
    reason: str,
) -> None:
    async with session_factory() as session, session.begin():
        updated = await finish_task(session, task_id=task_id, token=token)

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


# STOPED HERE
async def retry_task_as_worker(
    session_factory: async_sessionmaker[AsyncSession],
    task_id: int,
    attempt: int,
    token: UUID,
    delay: float,
    reason: str,
) -> None:

    async with session_factory() as session, session.begin():
        updated = await retry_task(
            session, task_id=task_id, attempt=attempt, token=token, delay=delay
        )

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
            task = await claim_task_as_worker(session_factory, token)
            if task is None:
                await wait_or_stop(stop, POLL_INTERVAL)
                continue

            task_id, telegram_id, reminder_attempts, name, type = task

            try:
                await bot.send_message(
                    chat_id=telegram_id,
                    text=f"Name = {name}",
                )
            except TelegramRetryAfter as exc:
                delay = float(max(1, exc.retry_after) + 1)
                telegram_paused_until = loop.time() + delay
                await retry_task_as_worker(
                    session_factory,
                    task_id,
                    reminder_attempts,
                    token,
                    delay,
                    "rate_limit",
                )
            except TelegramUnauthorizedError:
                raise FatalWorkerError("BOT_TOKEN was declined by Telegram") from None
            except (
                TelegramForbiddenError,
                TelegramNotFound,
                TelegramBadRequest,
            ) as exc:
                await finish_task_as_worker(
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
                await retry_task_as_worker(
                    session_factory,
                    task_id,
                    reminder_attempts,
                    token,
                    retry_delay(reminder_attempts),
                    type(exc).__name__,
                )
            except TelegramAPIError as exc:
                await retry_task_as_worker(
                    session_factory,
                    task_id,
                    reminder_attempts,
                    token,
                    retry_delay(reminder_attempts),
                    type(exc).__name__,
                )
            else:
                await finish_task_as_worker(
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
    # Init token and database
    bot_token = require_env("BOT_TOKEN")
    if not database_url or not bot_token:
        raise FatalWorkerError("DATABASE_URL or BOT_TOKEN was not set")

    # Graseful shut down
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    registered_signals = []

    def request_stop(sig: signal.Signals) -> None:
        if not stop.is_set():
            logger.info("Received %s, worker is grasefully stoping", sig.name)
            stop.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, request_stop, sig)
        except (
            NotImplementedError
        ):  # loop.add_signal_handler is not implemented on windows!
            continue
        registered_signals.append(sig)

    try:
        # Init client and database
        async with AiohttpSession(
            timeout=TELEGRAM_TIMEOUT,
            proxy=require_env("TELEGRAM_PROXY_URL"),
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

                logger.info("Reminder worker has started")
                await run_worker(session_factory, bot, stop)
            finally:
                await engine.dispose()
                logger.info("Postgres connections were closed")
    finally:
        for sig in registered_signals:
            loop.remove_signal_handler(sig)
        logger.info("Remider worker was stopped")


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
        logger.error("Unhandled error: %s", type(exc).__name__)
        raise SystemExit(1) from None
