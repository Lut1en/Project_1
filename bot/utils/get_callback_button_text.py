from aiogram.types import CallbackQuery


async def get_button_text(callback: CallbackQuery) -> str | None:
    if not callback.message or not callback.message.reply_markup:
        return None

    for row in callback.message.reply_markup.inline_keyboard:
        for button in row:
            if button.callback_data == callback.data:
                return button.text
    return None
