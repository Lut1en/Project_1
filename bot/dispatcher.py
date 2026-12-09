from aiogram import Dispatcher
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from bot.handlers.start import router as start_router
from bot.middlewares.db_middlewares import DatabaseSessionMiddleware


def create_dispatcher(
    session_factory: async_sessionmaker[AsyncSession],
) -> Dispatcher:
    dispatcher = Dispatcher()
    dispatcher.message.middleware(DatabaseSessionMiddleware(session_factory))
    dispatcher.include_router(start_router)
    return dispatcher
