from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from db.repositories.users import get_user, insert_user

router = Router()


@router.message(CommandStart())
async def start_handler(message: Message, session: AsyncSession) -> None:
    telegram_user = message.from_user
    if telegram_user is None:
        return
    telegram_id = message.from_user.id
    if (await get_user(session, telegram_id=telegram_id)) is not None:
        await message.answer("Мы уже здаровались!.")
    else:
        await insert_user(
            session,
            telegram_id=telegram_user.id,
            first_name=telegram_user.first_name,
            last_name=telegram_user.last_name,
            username=telegram_user.username,
        )
        await session.commit()

        await message.answer("Привет! Твой профиль сохранён.")
