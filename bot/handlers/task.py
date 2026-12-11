from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.filters.state import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.states.task_states import TaskConfiguration
from bot.utils.edit_meessage_on_resopnce import edit_message_on_answer

router = Router()


@router.message(Command("new_task"))
async def create_new_task_handler(message: Message, state: FSMContext) -> None:
    sent_message = await message.answer("Введите название задачи")
    await state.update_data(prompt_msg_id=sent_message.message_id)
    await state.update_data(prompt_msg_text=sent_message.text)
    await state.set_state(TaskConfiguration.waiting_for_task_name)


@router.message(StateFilter(TaskConfiguration.waiting_for_task_name), F.text)
async def read_task_name_handler(message: Message, state: FSMContext, bot: Bot) -> None:

    try:
        data = await state.get_data()
        prompt_msg_id = data["prompt_msg_id"]
        prompt_msg_text = data["prompt_msg_text"]
        message_text = message.text
        await edit_message_on_answer(
            bot, message.chat.id, message_text, prompt_msg_id, prompt_msg_text
        )
        await message.answer(
            f"Отлично, название {message_text}\nid сообщения: {data['prompt_msg_id']}"
        )
    except KeyError:
        await message.answer(
            "Приразрыве соединения были потеряны данные. Возвращаю пользователя из в default-state"
        )
    finally:
        await state.clear()
