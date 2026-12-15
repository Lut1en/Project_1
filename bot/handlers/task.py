from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.filters.state import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.keyboards.task_callback_kb import task_type_inline_kb
from bot.states.task_states import TaskConfiguration
from bot.utils.edit_meessage_on_resopnce import (
    edit_message_on_answer,
    edit_message_on_callback,
)
from bot.utils.get_callback_button_text import get_button_text

router = Router()


@router.message(Command("new_task"))
async def create_new_task_handler(message: Message, state: FSMContext) -> None:
    sent_message = await message.answer("Введите название задачи")
    await state.update_data(prompt_msg_id=sent_message.message_id)
    await state.update_data(prompt_msg_text=sent_message.text)
    await state.set_state(TaskConfiguration.waiting_for_task_name)


@router.message(StateFilter(TaskConfiguration.waiting_for_task_name), F.text)
async def read_task_name_handler(message: Message, state: FSMContext, bot: Bot) -> None:
    await state.update_data(task_name=message.text)
    try:
        data = await state.get_data()
        prompt_msg_id = data["prompt_msg_id"]
        prompt_msg_text = data["prompt_msg_text"]
        message_text = message.text
        await edit_message_on_answer(
            bot, message.chat.id, message_text, prompt_msg_id, prompt_msg_text
        )
        await message.answer(
            text="Выберите тип задачи",
            reply_markup=task_type_inline_kb,
        )
        await state.set_state(TaskConfiguration.waiting_for_task_type)
        await message.delete()
    except KeyError:
        await message.answer(
            "Приразрыве соединения были потеряны данные. Возвращаю пользователя из в default-state"
        )
        await state.clear()


@router.callback_query(StateFilter(TaskConfiguration.waiting_for_task_type))
async def get_task_type_handler(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.update_data(task_type=callback.data)
    try:
        btn_text = await get_button_text(callback)
        await edit_message_on_callback(callback, btn_text)
        data = await state.get_data()
        await callback.message.answer(
            f"Выберите дату\n\n[task_name={data['task_name']}, task_type={data['task_type']}]"
        )
    except KeyError:
        await callback.message.answer(
            "Приразрыве соединения были потеряны данные. Возвращаю пользователя из в default-state"
        )
        await state.clear()
    await state.clear()
