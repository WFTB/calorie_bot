
from aiogram.types import (
    KeyboardButton,
    ReplyKeyboardMarkup,
)


def weight_measurement_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🌅 Утро"),
                KeyboardButton(text="☀️ День"),
            ],
            [
                KeyboardButton(text="🌙 Вечер"),
            ],
            [
                KeyboardButton(text="🗑 Удалить сегодняшнее"),
            ],
            [
                KeyboardButton(text="↩️ Назад"),
            ],
        ],
        resize_keyboard=True,
    )
