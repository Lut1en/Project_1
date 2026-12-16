from aiogram import Dispatcher
from aiogram.fsm.storage.redis import RedisStorage
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from bot.handlers.error import router as error_router
from bot.handlers.start import router as start_router
from bot.handlers.task import router as task_router
from bot.middlewares.db_middlewares import DatabaseSessionMiddleware
from config import redis_url


def create_dispatcher(
    session_factory: async_sessionmaker[AsyncSession],
) -> Dispatcher:
    # create storage
    storage = RedisStorage.from_url(redis_url, state_ttl=3600, data_ttl=3600)
    # create dispatcher
    dispatcher = Dispatcher(storage=storage)
    dispatcher.message.middleware(DatabaseSessionMiddleware(session_factory))
    dispatcher.callback_query.middleware(DatabaseSessionMiddleware(session_factory))
    dispatcher.include_router(error_router)
    dispatcher.include_router(start_router)
    dispatcher.include_router(task_router)
    return dispatcher
