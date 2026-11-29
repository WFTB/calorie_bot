from aiogram.types import (
    KeyboardButton,
    ReplyKeyboardMarkup,
)


def reminder_keyboard(
    button_text: str,
    logged_date: str,
) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text=f"{button_text} ({logged_date})"
                ),
            ],
        ],
        resize_keyboard=True,
    )