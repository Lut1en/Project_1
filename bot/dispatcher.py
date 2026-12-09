from aiogram import Dispatcher, Router
from aiogram.filters import CommandStart
from aiogram.types import Message
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from db.models.user import User


async def start_handler(
    message: Message,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    if message.from_user is None:
        return

    statement = (
        insert(User)
        .values(
            telegram_id=message.from_user.id,
        )
        .on_conflict_do_nothing(
            index_elements=[User.telegram_id],
        )
    )

    async with session_factory.begin() as session:
        await session.execute(statement)

    await message.answer("Привет! Бот работает.")


def create_dispatcher() -> Dispatcher:
    router = Router()
    router.message.register(start_handler, CommandStart())

    dispatcher = Dispatcher()
    dispatcher.include_router(router)
    return dispatcher
