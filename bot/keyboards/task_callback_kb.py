from aiogram import types
from aiogram.filters.callback_data import CallbackData
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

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

UNITS = ["weeks", "days", "hours", "minutes"]
DEFAULT_DURATION = {"weeks": 0, "days": 0, "hours": 0, "minutes": 0}


class DurationCallback(CallbackData, prefix="dur"):
    unit: str
    action: str  # "dec", "inc", or "noop"


def build_duration_keyboard(
    values: dict[str, int] | None = None,
) -> types.InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if values is None:
        values = DEFAULT_DURATION

    for unit in UNITS:
        n = values.get(unit, 0)
        builder.button(
            text="-",
            callback_data=DurationCallback(unit=unit, action="dec"),
        )
        builder.button(
            text=f"{unit}[{n}]",
            callback_data=DurationCallback(unit=unit, action="noop"),
        )
        builder.button(
            text="+",
            callback_data=DurationCallback(unit=unit, action="inc"),
        )
    builder.button(
        text="Подтвердить",
        callback_data=DurationCallback(
            unit="confirm_interval", action="confirm_interval"
        ),
    )

    # Arrange buttons into 3 columns per row (4 rows total)
    builder.adjust(3)
    return builder.as_markup()
