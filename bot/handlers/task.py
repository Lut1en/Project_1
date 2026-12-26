import asyncio
import datetime
from datetime import time, timedelta
from zoneinfo import ZoneInfo

from aiogram import Bot, F, Router, types
from aiogram.filters import Command
from aiogram.filters.state import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram_calendar import SimpleCalendar
from aiogram_calendar.schemas import SimpleCalendarCallback
from sqlalchemy.ext.asyncio import AsyncSession

from bot.filters.time_validation import ValidTimeFilter
from bot.keyboards.task_callback_kb import (
    DurationCallback,
    build_duration_keyboard,
    task_confirmation_kb,
    task_type_inline_kb,
)
from bot.states.task_states import TaskConfiguration
from bot.utils.edit_meessage_on_resopnce import (
    edit_message_on_answer,
    edit_message_on_callback,
)
from bot.utils.get_callback_button_text import get_button_text
from bot.utils.parse_time import timedelta_to_units
from db.repositories.tasks import insert_task

router = Router()

user_tz = ZoneInfo("Europe/Moscow")


@router.message(Command("new_task"))
async def create_new_task_handler(message: Message, state: FSMContext) -> None:
    sent_message = await message.answer("Введите название задачи")
    await state.update_data(prompt_msg_id=sent_message.message_id)
    await state.update_data(prompt_msg_text=sent_message.text)
    await state.set_state(TaskConfiguration.waiting_for_task_name)


@router.message(StateFilter(TaskConfiguration.waiting_for_task_name), F.text)
async def read_task_name_handler(message: Message, state: FSMContext, bot: Bot) -> None:
    sent_message = await message.answer("Добавьте комментарий к задаче")
    await state.update_data(task_name=message.text)

    await message.delete()
    data = await state.get_data()
    prompt_msg_id = data.get("prompt_msg_id")
    prompt_msg_text = data.get("prompt_msg_text")
    if prompt_msg_id is None or prompt_msg_text is None:
        await message.answer("Данные потеряны, возвращаюсь в начало")
        await state.clear()
        return
    await edit_message_on_answer(
        bot, message.chat.id, message.text, prompt_msg_id, prompt_msg_text
    )

    await state.update_data(prompt_msg_id=sent_message.message_id)
    await state.update_data(prompt_msg_text=sent_message.text)

    await state.set_state(TaskConfiguration.waiting_for_comment)


@router.message(StateFilter(TaskConfiguration.waiting_for_comment))
async def read_task_comment_handler(
    message: Message, state: FSMContext, bot: Bot
) -> None:
    await message.answer(
        text="Выберите тип задачи",
        reply_markup=task_type_inline_kb,
    )

    await state.update_data(task_comment=message.text)

    await message.delete()
    data = await state.get_data()
    prompt_msg_id = data.get("prompt_msg_id")
    prompt_msg_text = data.get("prompt_msg_text")
    if prompt_msg_id is None or prompt_msg_text is None:
        await message.answer("Данные потеряны, возвращаюсь в начало")
        await state.clear()
        return
    await edit_message_on_answer(
        bot, message.chat.id, message.text, prompt_msg_id, prompt_msg_text
    )

    await state.set_state(TaskConfiguration.waiting_for_task_type)


# One-time task
@router.callback_query(
    StateFilter(TaskConfiguration.waiting_for_task_type), F.data == "one-time"
)
async def get_task_type_on_onetime_handler(
    callback: CallbackQuery, state: FSMContext
) -> None:
    await callback.answer()

    await state.update_data(task_type=callback.data)
    btn_text = await get_button_text(callback)
    await edit_message_on_callback(callback, btn_text)

    await callback.message.answer(
        text="Выберите дату", reply_markup=await SimpleCalendar().start_calendar()
    )
    await state.set_state(TaskConfiguration.waiting_for_date)


# ||||| Interval task ||||| START


@router.callback_query(
    StateFilter(TaskConfiguration.waiting_for_task_type), F.data == "interval"
)
async def get_task_type_on_interval_handler(
    callback: CallbackQuery, state: FSMContext
) -> None:
    await callback.answer()

    await state.update_data(task_type=callback.data)
    btn_text = await get_button_text(callback)
    await edit_message_on_callback(callback, btn_text)

    await callback.message.answer(
        text="Укажите интервал повторения", reply_markup=build_duration_keyboard()
    )

    await state.set_state(TaskConfiguration.waiting_for_interval)


@router.callback_query(
    StateFilter(TaskConfiguration.waiting_for_interval),
    DurationCallback.filter(F.action == "noop"),
)
async def ignore_label_click(callback: types.CallbackQuery) -> None:
    await callback.answer()


@router.callback_query(
    StateFilter(TaskConfiguration.waiting_for_interval),
    DurationCallback.filter(F.action.in_({"inc", "dec"})),
)
async def update_duration_unit(
    callback: types.CallbackQuery,
    callback_data: DurationCallback,
    state: FSMContext,
) -> None:
    data = await state.get_data()
    raw_val = data.get("delta") or timedelta(0)
    delta = (
        raw_val if isinstance(raw_val, timedelta) else timedelta(seconds=int(raw_val))
    )
    task_interval = timedelta_to_units(delta)

    unit = callback_data.unit
    if callback_data.action == "inc":
        task_interval[unit] += 1
    elif callback_data.action == "dec":
        task_interval[unit] = max(0, task_interval[unit] - 1)

    delta = timedelta(**task_interval)
    await state.update_data(delta=int(delta.total_seconds()))

    if callback.message:
        await callback.message.edit_reply_markup(
            reply_markup=build_duration_keyboard(task_interval)
        )
    await callback.answer()


@router.callback_query(
    StateFilter(TaskConfiguration.waiting_for_interval),
    DurationCallback.filter(F.action == "confirm_interval"),
)
async def get_task_interval_handler(
    callback: types.CallbackQuery, state: FSMContext
) -> None:
    await callback.answer()

    data = await state.get_data()
    raw_val = data.get("delta") or timedelta(0)
    delta = (
        raw_val if isinstance(raw_val, timedelta) else timedelta(seconds=int(raw_val))
    )

    task_interval = timedelta_to_units(delta)
    formatted = " ".join(
        f"{val} {unit}" for unit, val in task_interval.items() if val > 0
    )

    await state.update_data(task_interval=int(delta.total_seconds()))

    btn_text = formatted
    await edit_message_on_callback(callback, btn_text)

    await callback.message.answer(
        text="Выберите дату начала интервальной задачи",
        reply_markup=await SimpleCalendar().start_calendar(),
    )
    await state.set_state(TaskConfiguration.waiting_for_date)


# ||||| Interval task ||||| END


@router.callback_query(
    StateFilter(TaskConfiguration.waiting_for_date), SimpleCalendarCallback.filter()
)
async def get_task_date_handler(
    callback: CallbackQuery, callback_data: SimpleCalendarCallback, state: FSMContext
) -> None:
    selected, date = await SimpleCalendar().process_selection(callback, callback_data)
    if selected:
        await state.update_data(task_date=date.isoformat())
        await edit_message_on_callback(callback, date.strftime("%Y-%m-%d"))
        sent_message = await callback.message.answer(
            "Введите время в формате HH:MM (e.g., 14:30)"
        )
        await state.update_data(prompt_msg_id=sent_message.message_id)
        await state.update_data(prompt_msg_text=sent_message.text)
        await state.set_state(TaskConfiguration.waiting_for_time)
    else:
        await callback.answer()


# data = await state.get_data()
# task_date = datetime.fromisoformat(data["task_date"])


@router.message(
    StateFilter(TaskConfiguration.waiting_for_time), ValidTimeFilter("%H:%M")
)
async def read_valid_task_time_handler(
    message: Message, parsed_time: time, state: FSMContext, bot: Bot
) -> None:
    time_str = parsed_time.strftime("%H:%M")
    chat_id = message.from_user.id
    await state.update_data(task_time=time_str)
    data = await state.get_data()
    prompt_msg_id = data.get("prompt_msg_id")
    prompt_msg_text = data.get("prompt_msg_text")
    if prompt_msg_id is None or prompt_msg_text is None:
        await message.answer("Данные потеряны, возвращаюсь в начало.")
        await state.clear()
        return
    await message.delete()
    await edit_message_on_answer(bot, chat_id, time_str, prompt_msg_id, prompt_msg_text)
    await message.answer("Запустить задачу?", reply_markup=task_confirmation_kb)
    await state.set_state(TaskConfiguration.waitnig_for_confirmation)


@router.message(StateFilter(TaskConfiguration.waiting_for_time))
async def red_invalid_task_time_handler(message: Message) -> None:
    sent_message = await message.answer("Неверный формат времени")
    await message.delete()
    await asyncio.sleep(3)
    await sent_message.delete()


@router.callback_query(
    StateFilter(TaskConfiguration.waitnig_for_confirmation), F.data == "confirm"
)
async def get_confirmation_on_confirm_handler(
    callback: CallbackQuery, session: AsyncSession, state: FSMContext
) -> None:
    await callback.answer()
    btn_text = await get_button_text(callback)
    await edit_message_on_callback(callback, btn_text)
    # ...
    data = await state.get_data()
    telegram_id = callback.from_user.id
    task_type = data.get("task_type")
    name = data.get("task_name")
    comment = data.get("task_comment")
    raw_val = data.get("task_interval") or timedelta(0)
    interval = (
        raw_val if isinstance(raw_val, timedelta) else timedelta(seconds=int(raw_val))
    )
    remaining_runs = 1

    date_str = data.get("task_date")
    time_str = data.get("task_time")

    parsed_date = datetime.datetime.fromisoformat(date_str).date()
    parsed_time = datetime.time.fromisoformat(time_str)

    local_dt = datetime.datetime.combine(
        parsed_date,
        parsed_time,
        tzinfo=user_tz,
    )
    next_run_at = local_dt.astimezone(datetime.UTC)

    await insert_task(
        session=session,
        telegram_id=telegram_id,
        type=task_type,
        name=name,
        comment=comment,
        interval=interval,
        remaining_runs=remaining_runs,
        next_run_at=next_run_at,
    )
    await session.commit()

    await callback.message.answer(
        text=f"{telegram_id}\n{task_type}\n{name}\n{remaining_runs}\n\n{next_run_at}"
    )
    await state.clear()


@router.callback_query(
    StateFilter(TaskConfiguration.waitnig_for_confirmation), F.data == "decline"
)
async def get_confirmation_on_decline_handler(
    callback: CallbackQuery, state: FSMContext
) -> None:
    await callback.answer()
    btn_text = await get_button_text(callback)
    await edit_message_on_callback(callback, btn_text)
    await callback.message.answer("Задача отменена")
    await state.clear()
