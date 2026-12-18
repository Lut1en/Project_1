import asyncio
import logging
import os
import random
import signal
from uuid import uuid4

import asyncpg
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

logger = logging.getLogger("reminder_worker")

POLL_INTERVAL = 1.0
DB_RETRY_DELAY = 5.0
DB_TIMEOUT = 10.0
TELEGRAM_TIMEOUT = 20.0

CLAIM_TASK = """
WITH candidate AS (
    SELECT task_id
    FROM tasks
    WHERE next_run_at <= now()
      AND (lease_until IS NULL OR lease_until <= now())
    ORDER BY next_run_at, task_id
    LIMIT 1
    FOR UPDATE SKIP LOCKED
)
UPDATE tasks AS t
SET lease_until = now() + interval '2 minutes',
    lease_token = $1,
    reminder_attempts = t.reminder_attempts + 1
FROM candidate
WHERE t.task_id = candidate.task_id
RETURNING t.task_id, t.telegram_id, t.reminder_attempts;
"""

FINISH_TASK = """
UPDATE tasks
SET next_run_at = NULL,
    lease_until = NULL,
    lease_token = NULL,
    reminder_attempts = 0
WHERE task_id = $1 AND lease_token = $2
RETURNING task_id;
"""

RETRY_TASK = """
UPDATE tasks
SET lease_until = now() + make_interval(secs => $3::double precision),
    lease_token = NULL
WHERE task_id = $1 AND lease_token = $2
RETURNING task_id;
"""

DB_ERRORS = (
    asyncpg.PostgresError,
    asyncpg.InterfaceError,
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


async def finish_task(
    pool: asyncpg.Pool,
    task: asyncpg.Record,
    token,
    reason: str,
) -> None:
    updated = await pool.fetchval(FINISH_TASK, task["task_id"], token)

    if updated is None:
        logger.warning(
            "task_id=%s result=%s state_not_updated=lease_changed",
            task["task_id"],
            reason,
        )
        return

    level = logging.INFO if reason == "sent" else logging.WARNING
    logger.log(
        level,
        "task_id=%s attempt=%s result=%s",
        task["task_id"],
        task["reminder_attempts"],
        reason,
    )


async def retry_task(
    pool: asyncpg.Pool,
    task: asyncpg.Record,
    token,
    delay: float,
    reason: str,
) -> None:
    updated = await pool.fetchval(RETRY_TASK, task["task_id"], token, delay)

    if updated is None:
        logger.warning(
            "task_id=%s error=%s retry_not_scheduled=lease_changed",
            task["task_id"],
            reason,
        )
        return

    logger.warning(
        "task_id=%s attempt=%s error=%s retry_in=%.1fs",
        task["task_id"],
        task["reminder_attempts"],
        reason,
        delay,
    )


async def run_worker(
    pool: asyncpg.Pool,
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
            task = await pool.fetchrow(CLAIM_TASK, token)
            if task is None:
                await wait_or_stop(stop, POLL_INTERVAL)
                continue

            task_id = task["task_id"]

            try:
                await bot.send_message(
                    chat_id=task["telegram_id"],
                    text="У вас есть запланированное напоминание.",
                )
            except TelegramRetryAfter as exc:
                delay = float(max(1, exc.retry_after) + 1)
                telegram_paused_until = loop.time() + delay
                await retry_task(pool, task, token, delay, "rate_limit")
            except TelegramUnauthorizedError:
                raise FatalWorkerError(
                    "Telegram отклонил токен бота. Проверьте BOT_TOKEN."
                ) from None
            except (
                TelegramForbiddenError,
                TelegramNotFound,
                TelegramBadRequest,
            ) as exc:
                await finish_task(pool, task, token, type(exc).__name__)
            except (
                TelegramNetworkError,
                TelegramServerError,
                TimeoutError,
                OSError,
            ) as exc:
                await retry_task(
                    pool,
                    task,
                    token,
                    retry_delay(task["reminder_attempts"]),
                    type(exc).__name__,
                )
            except TelegramAPIError as exc:
                await retry_task(
                    pool,
                    task,
                    token,
                    retry_delay(task["reminder_attempts"]),
                    type(exc).__name__,
                )
            else:
                # Telegram уже принял сообщение. Если запись в БД не удастся,
                # после истечения аренды возможна повторная отправка.
                await finish_task(pool, task, token, "sent")
        except DB_ERRORS as exc:
            logger.error(
                "postgres_error=%s sqlstate=%s task_id=%s retry_in=%.1fs",
                type(exc).__name__,
                getattr(exc, "sqlstate", None),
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

            pool = None
            while not stop.is_set():
                try:
                    pool = await asyncpg.create_pool(
                        dsn=database_url,
                        min_size=1,
                        max_size=2,
                        timeout=DB_TIMEOUT,
                        command_timeout=DB_TIMEOUT,
                    )
                    break
                except DB_ERRORS as exc:
                    logger.error(
                        "postgres_connect_error=%s sqlstate=%s retry_in=%.1fs",
                        type(exc).__name__,
                        getattr(exc, "sqlstate", None),
                        DB_RETRY_DELAY,
                    )
                    await wait_or_stop(stop, DB_RETRY_DELAY)

            if pool is None:
                return

            try:
                logger.info("Воркер напоминаний запущен")
                await run_worker(pool, bot, stop)
            finally:
                try:
                    await asyncio.wait_for(pool.close(), timeout=DB_TIMEOUT)
                except TimeoutError:
                    pool.terminate()
                    logger.warning("Пул Postgres закрыт принудительно")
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
        # Не выводим текст исключения: он может содержать URL или секреты.
        logger.error("Необработанная ошибка: %s", type(exc).__name__)
        raise SystemExit(1) from None
