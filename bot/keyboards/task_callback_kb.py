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
