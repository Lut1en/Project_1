from aiogram import Bot
from aiogram.types import Message
from aiogram.types.callback_query import CallbackQuery
from aiogram.types.inline_keyboard_markup import InlineKeyboardMarkup
from pygments.token import Error


async def edit_message_on_callback(
    call: CallbackQuery, keyboard: InlineKeyboardMarkup = None
) -> None:
    try:
        btn_text = call.data.split(":", 1)[1]
        new_text = f"{call.message.text}\n➪ {btn_text}"
        if keyboard is None:
            await call.message.edit_text(new_text)
        else:
            await call.message.edit_text(new_text, reply_markup=keyboard)
    except Error as _e:
        print("ERROR WITH edit_message_on_callback !!!")
        print(_e)
        print(type(_e))


async def edit_message_on_answer(
    bot: Bot,
    chat_id: int,
    message: Message,
    prompt_msg_id: int,
    prompt_msg_text: str,
    keyboard: InlineKeyboardMarkup,
) -> None:
    try:
        if keyboard is None:
            await bot.edit_message_text(
                chat_id=chat_id,
                message_id=prompt_msg_id,
                text=f"{prompt_msg_text}\n➪ {message.text}",
            )
        else:
            await bot.edit_message_text(
                chat_id=chat_id,
                message_id=prompt_msg_id,
                text=f"{prompt_msg_text}\n➪ {message.text}",
                reply_markup=keyboard,
            )
    except Error as _e:
        print("ERROR WITH edit_message_on_answer!!!!!!!!!!!!")
        print(_e)
        print(type(_e))
