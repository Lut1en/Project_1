from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

task_type_inline_kb = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="one-time", callback_data="one-time"),
        ],
        [
            InlineKeyboardButton(text="many-time", callback_data="many-time"),
        ],
        [
            InlineKeyboardButton(text="recurring", callback_data="recurring"),
        ],
    ]
)
