from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="⚖️ Мой вес"),
                KeyboardButton(text="🍎 Питание"),
            ],
            [
                KeyboardButton(text="💧 Вода"),
                KeyboardButton(text="🏋️ Тренировки"),
            ],
            [
                KeyboardButton(text="📊 Мой прогресс"),
                KeyboardButton(text="🧍 Форма тела"),
            ],
            [
                KeyboardButton(text="🎯 Мои цели"),
                KeyboardButton(text="👤 Профиль"),
            ],
            [
                KeyboardButton(text="🏆 Достижения"),
                KeyboardButton(text="⚙️ Настройки"),
            ],
            [
                KeyboardButton(text="😴 Сон и шаги"),
            ],
        ],
        resize_keyboard=True,
    )
