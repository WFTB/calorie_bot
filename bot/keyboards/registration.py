from aiogram.types import KeyboardButton, ReplyKeyboardMarkup



def sex_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="Мужской"),
                KeyboardButton(text="Женский"),
            ],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
def goal_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Контролируемый набор (Lean Bulk)")],
            [KeyboardButton(text="Набор мышечной массы")],
            [KeyboardButton(text="Поддержание веса")],
            [KeyboardButton(text="Похудение")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )

def activity_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="0 тренировок")],
            [KeyboardButton(text="1–2 тренировки")],
            [KeyboardButton(text="3–4 тренировки")],
            [KeyboardButton(text="5–6 тренировок")],
            [KeyboardButton(text="7 и более тренировок")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )

def training_duration_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="До 30 минут")],
            [KeyboardButton(text="30–60 минут")],
            [KeyboardButton(text="60–90 минут")],
            [KeyboardButton(text="90–120 минут")],
            [KeyboardButton(text="Более 120 минут")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def daily_activity_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Менее 3 000 шагов в день")],
            [KeyboardButton(text="3 000–5 000 шагов в день")],
            [KeyboardButton(text="5 000–8 000 шагов в день")],
            [KeyboardButton(text="8 000–12 000 шагов в день")],
            [KeyboardButton(text="Более 12 000 шагов в день")],
            [KeyboardButton(text="Физическая работа большую часть дня")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def navigation_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="⬅️ Назад"),
                KeyboardButton(text="❌ Отмена"),
            ],
        ],
        resize_keyboard=True,
    )


def confirmation_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✅ Подтвердить")],
            [KeyboardButton(text="✏️ Изменить данные")],
            [KeyboardButton(text="❌ Отмена")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def edit_profile_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Имя"), KeyboardButton(text="Пол")],
            [KeyboardButton(text="Возраст"), KeyboardButton(text="Рост")],
            [KeyboardButton(text="Вес"), KeyboardButton(text="Тренировки")],
            [KeyboardButton(text="Длительность тренировки")],
            [KeyboardButton(text="Повседневная активность")],
            [KeyboardButton(text="Цель")],
            [KeyboardButton(text="Желаемый вес")],
            [KeyboardButton(text="Режим питания")],
            [KeyboardButton(text="Часовой пояс")],
            [KeyboardButton(text="⬅️ Назад")],
            [KeyboardButton(text="❌ Отмена")],
        ],
        resize_keyboard=True,
    )