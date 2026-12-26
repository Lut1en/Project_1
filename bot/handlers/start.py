from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.states.task_states import TaskConfiguration
from db.repositories.users import get_user, insert_user

router = Router()


@router.message(CommandStart())
async def start_handler(message: Message, session: AsyncSession) -> None:
    telegram_user = message.from_user
    if telegram_user is None:
        return
    telegram_id = message.from_user.id
    if (await get_user(session, telegram_id=telegram_id)) is not None:
        await message.answer(start_text_2)
    else:
        await insert_user(
            session,
            telegram_id=telegram_user.id,
            first_name=telegram_user.first_name,
            last_name=telegram_user.last_name,
            username=telegram_user.username,
        )
        await session.commit()

        await message.answer(start_text)


start_text = """
Вы были зарегистрированы

Это PoorMan's Bitrix
Здесь можно создавать задачи, получать уведомления и отслеживать прогресс

В дальнейшем будет добавлена функция делегации задачь другим исполнителям
"""

start_text_2 = """
Это PoorMan's Bitrix
Здесь можно создавать задачи, получать уведомления и отслеживать прогресс

В дальнейшем будет добавлена функция делегации задачь другим исполнителям
"""


@router.message(Command("clear"))
async def clear_state_handler(message: Message, state: FSMContext) -> None:
    sent_message = await message.answer("Введите название задачи")
    await state.update_data(prompt_msg_id=sent_message.message_id)
    await state.update_data(prompt_msg_text=sent_message.text)
    await state.set_state(TaskConfiguration.waiting_for_task_name)
