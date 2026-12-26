from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

task_type_inline_kb = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="Напоминание", callback_data="one-time"),
        ],
        [
            InlineKeyboardButton(text="Интервальная задача", callback_data="interval"),
        ],
        [
            InlineKeyboardButton(text="Календарная задача", callback_data="recurring"),
        ],
    ]
)

task_confirmation_kb = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="confirm", callback_data="confirm"),
        ],
        [
            InlineKeyboardButton(text="decline", callback_data="decline"),
        ],
    ]
)
