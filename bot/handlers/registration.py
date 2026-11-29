
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
)

from bot.states.registration import Registration
from bot.services.registration_service import RegistrationService
from bot.keyboards.registration import (
    sex_keyboard,
    goal_keyboard,
    activity_keyboard,
    training_duration_keyboard,
    daily_activity_keyboard,
    confirmation_keyboard,
    edit_profile_keyboard,
    navigation_keyboard,
)
from database.session import async_session_factory

from bot.keyboards.main_menu import main_menu_keyboard

router = Router()


# --------------------------------------------------
# Вспомогательные функции
# --------------------------------------------------

def add_navigation(keyboard=None) -> ReplyKeyboardMarkup:
    """Добавляет кнопки Назад и Отмена к клавиатуре."""

    rows = (
        [list(row) for row in keyboard.keyboard]
        if keyboard is not None
        else []
    )

    existing = {
        button.text
        for row in rows
        for button in row
    }

    navigation = []

    if "⬅️ Назад" not in existing:
        navigation.append(KeyboardButton(text="⬅️ Назад"))

    if "❌ Отмена" not in existing:
        navigation.append(KeyboardButton(text="❌ Отмена"))

    if navigation:
        rows.append(navigation)

    return ReplyKeyboardMarkup(
        keyboard=rows,
        resize_keyboard=True,
    )


async def save_user_field(
    message: Message,
    state: FSMContext,
    field: str,
    value,
    create_if_missing: bool = False,
) -> bool:
    telegram_user = message.from_user

    if telegram_user is None:
        return False

    async with async_session_factory() as session:
        service = RegistrationService(session)
        user = await service.get_user(telegram_user.id)

        if user is None:
            if not create_if_missing:
                await message.answer(
                    "Профиль не найден. Отправь /start."
                )
                await state.clear()
                return False

            user = await service.create_user(
                telegram_id=telegram_user.id,
                username=telegram_user.username,
            )

        setattr(user, field, value)
        await session.commit()

    return True


async def show_confirmation(
    message: Message,
    state: FSMContext,
) -> None:
    telegram_user = message.from_user

    if telegram_user is None:
        return

    async with async_session_factory() as session:
        service = RegistrationService(session)
        user = await service.get_user(telegram_user.id)

        if user is None:
            await message.answer(
                "Профиль не найден. Отправь /start."
            )
            await state.clear()
            return

        sex_names = {
            "male": "Мужской",
            "female": "Женский",
        }

        activity_names = {
            "0": "0 тренировок",
            "1-2": "1–2 тренировки",
            "3-4": "3–4 тренировки",
            "5-6": "5–6 тренировок",
            "7+": "7 и более тренировок",
        }

        duration_names = {
            "0-30": "До 30 минут",
            "30-60": "30–60 минут",
            "60-90": "60–90 минут",
            "90-120": "90–120 минут",
            "120+": "Более 120 минут",
        }

        daily_names = {
            "under_3000": "Менее 3 000 шагов",
            "3000-5000": "3 000–5 000 шагов",
            "5000-8000": "5 000–8 000 шагов",
            "8000-12000": "8 000–12 000 шагов",
            "over_12000": "Более 12 000 шагов",
            "physical_work": "Физическая работа",
        }

        goal_names = {
            "lean_bulk": "Контролируемый набор (Lean Bulk)",
            "mass_gain": "Набор мышечной массы",
            "maintenance": "Поддержание веса",
            "weight_loss": "Похудение",
        }

        summary = (
            "ПРОВЕРКА АНКЕТЫ\n\n"
            f"Имя: {user.name}\n"
            f"Пол: {sex_names.get(user.sex or "", "Не указан")}\n"
            f"Возраст: {user.age}\n"
            f"Рост: {user.height_cm} см\n"
            f"Вес: {user.current_weight_kg} кг\n"
            f"Желаемый вес: {user.target_weight_kg or 'Не указан'} кг\n"
            f"Часовой пояс: {user.timezone}\n\n"
            "ФИЗИЧЕСКАЯ АКТИВНОСТЬ\n"
            f"Тренировки: {activity_names.get(user.activity_level or '', 'Не указано')}\n"
            f"Продолжительность: {duration_names.get(user.training_duration or '', 'Не указано')}\n"
            f"Повседневная активность: {daily_names.get(user.daily_activity or '', 'Не указана')}\n\n"
            f"Цель: {goal_names.get(user.goal_type or '', 'Не указана')}\n\n"
            f"Желаемый вес: {user.target_weight_kg or 'Не указан'} кг\n"
            f"Режим питания: {user.nutrition_mode or 'Не указан'}\n"
            f"Часовой пояс: {user.timezone}\n\n"
            "Проверь данные. Всё правильно?"
        )

    await state.set_state(Registration.confirmation)

    await message.answer(
        summary,
        reply_markup=add_navigation(confirmation_keyboard()),
    )


async def show_edit_menu(
    message: Message,
    state: FSMContext,
) -> None:
    await state.set_state(Registration.editing)

    await message.answer(
        "Какой параметр хочешь изменить?",
        reply_markup=edit_profile_keyboard(),
    )


async def continue_registration(
    message: Message,
    state: FSMContext,
    next_state,
    prompt: str,
    keyboard=None,
) -> None:
    data = await state.get_data()

    if data.get("editing_profile"):
        await state.update_data(editing_profile=False)
        await show_confirmation(message, state)
        return

    await state.set_state(next_state)

    await message.answer(
        prompt,
        reply_markup=add_navigation(keyboard),
    )


# --------------------------------------------------
# Отмена и возврат назад
# --------------------------------------------------

@router.message(
    StateFilter(Registration),
    F.text == "❌ Отмена",
)
async def cancel_registration(
    message: Message,
    state: FSMContext,
) -> None:
    await state.clear()

    await message.answer(
        "Регистрация приостановлена.\n"
        "Введённые данные сохранены. "
        "Чтобы продолжить, отправь /start.",
        reply_markup=ReplyKeyboardRemove(),
    )


@router.message(
    StateFilter(Registration),
    F.text == "⬅️ Назад",
)
async def go_back_registration(
    message: Message,
    state: FSMContext,
) -> None:
    current_state = await state.get_state()
    data = await state.get_data()

    if current_state == Registration.confirmation.state:
        await show_edit_menu(message, state)
        return

    if current_state == Registration.editing.state:
        await show_confirmation(message, state)
        return

    if data.get("editing_profile"):
        await state.update_data(editing_profile=False)
        await show_edit_menu(message, state)
        return

    previous_steps = {
        Registration.sex.state: Registration.name,
        Registration.age.state: Registration.sex,
        Registration.height.state: Registration.age,
        Registration.weight.state: Registration.height,
        Registration.activity.state: Registration.weight,
        Registration.training_duration.state: Registration.activity,
        Registration.daily_activity.state: Registration.training_duration,
        Registration.goal.state: Registration.daily_activity,
        Registration.target_weight.state: Registration.goal,
        Registration.nutrition_mode.state: Registration.target_weight,
        Registration.timezone.state: Registration.nutrition_mode,
    }

    previous = previous_steps.get(current_state)

    if previous is None:
        await message.answer(
            "На этом шаге нельзя вернуться назад."
        )
        return

    prompts = {
        Registration.name: ("Как тебя зовут?", None),
        Registration.sex: ("Укажи свой пол.", sex_keyboard()),
        Registration.age: ("Сколько тебе полных лет?", None),
        Registration.height: (
            "Какой у тебя рост в сантиметрах?",
            None,
        ),
        Registration.weight: (
            "Какой у тебя текущий вес в килограммах?",
            None,
        ),
        Registration.activity: (
            "Сколько тренировок ты проводишь в неделю?",
            activity_keyboard(),
        ),
        Registration.training_duration: (
            "Сколько в среднем длится одна тренировка?",
            training_duration_keyboard(),
        ),
        Registration.daily_activity: (
            "Сколько шагов ты проходишь за день "
            "или насколько активна твоя работа?",
            daily_activity_keyboard(),
        ),
        Registration.goal: ("Какая у тебя цель?", goal_keyboard()),
        Registration.target_weight: (
            "Какой у тебя желаемый вес в килограммах?\nНапример: 72",
            None,
        ),
        Registration.nutrition_mode: (
            "Выбери предпочтительный режим питания.",
            ReplyKeyboardMarkup(
                keyboard=[
                    [KeyboardButton(text="3 основных приёма")],
                    [KeyboardButton(text="Интервальное питание")],
                    [KeyboardButton(text="Свободный режим")],
                ],
                resize_keyboard=True,
            ),
        ),
        Registration.timezone: (
            "Укажи часовой пояс.\nНапример: Europe/Moscow",
            None,
        ),
    }

    prompt, keyboard = prompts[previous]

    await state.set_state(previous)

    await message.answer(
        prompt,
        reply_markup=add_navigation(keyboard),
    )


# --------------------------------------------------
# Имя
# --------------------------------------------------

@router.message(Registration.name)
async def process_name(
    message: Message,
    state: FSMContext,
) -> None:
    if message.text is None:
        await message.answer("Отправь имя обычным текстом.")
        return

    name = message.text.strip()

    if not name or len(name) > 100:
        await message.answer(
            "Имя должно содержать от 1 до 100 символов."
        )
        return

    saved = await save_user_field(
        message,
        state,
        "name",
        name,
        create_if_missing=True,
    )

    if not saved:
        return

    await continue_registration(
        message,
        state,
        Registration.sex,
        f"Приятно познакомиться, {name}!\n\nТеперь укажи свой пол.",
        sex_keyboard(),
    )


# --------------------------------------------------
# Пол
# --------------------------------------------------

@router.message(Registration.sex)
async def process_sex(
    message: Message,
    state: FSMContext,
) -> None:
    if message.text not in ("Мужской", "Женский"):
        await message.answer(
            "Выбери один из предложенных вариантов.",
            reply_markup=add_navigation(sex_keyboard()),
        )
        return

    sex_value = (
        "male" if message.text == "Мужской" else "female"
    )

    saved = await save_user_field(
        message,
        state,
        "sex",
        sex_value,
    )

    if not saved:
        return

    await continue_registration(
        message,
        state,
        Registration.age,
        "Сколько тебе полных лет?",
    )


# --------------------------------------------------
# Возраст
# --------------------------------------------------

@router.message(Registration.age)
async def process_age(
    message: Message,
    state: FSMContext,
) -> None:
    if message.text is None:
        await message.answer("Введи возраст числом.")
        return

    try:
        age = int(message.text.strip())
    except ValueError:
        await message.answer(
            "Возраст должен быть целым числом."
        )
        return

    if not 18 <= age <= 100:
        await message.answer(
            "Стандартные расчёты доступны пользователям от 18 до 100 лет."
        )
        return

    saved = await save_user_field(
        message,
        state,
        "age",
        age,
    )

    if not saved:
        return

    await continue_registration(
        message,
        state,
        Registration.height,
        "Какой у тебя рост в сантиметрах?\nНапример: 180",
    )


# --------------------------------------------------
# Рост
# --------------------------------------------------

@router.message(Registration.height)
async def process_height(
    message: Message,
    state: FSMContext,
) -> None:
    if message.text is None:
        await message.answer("Введи рост числом.")
        return

    try:
        height = Decimal(
            message.text.strip().replace(",", ".")
        )
    except InvalidOperation:
        await message.answer(
            "Не удалось распознать рост. Например: 180 или 180,5."
        )
        return

    if (
        not height.is_finite()
        or not Decimal("100") <= height <= Decimal("250")
    ):
        await message.answer(
            "Укажи рост от 100 до 250 сантиметров."
        )
        return

    saved = await save_user_field(
        message,
        state,
        "height_cm",
        height,
    )

    if not saved:
        return

    await continue_registration(
        message,
        state,
        Registration.weight,
        "Какой у тебя текущий вес в килограммах?\nНапример: 75.5",
    )


# --------------------------------------------------
# Вес
# --------------------------------------------------

@router.message(Registration.weight)
async def process_weight(
    message: Message,
    state: FSMContext,
) -> None:
    if message.text is None:
        await message.answer("Введи вес числом.")
        return

    try:
        weight = Decimal(
            message.text.strip().replace(",", ".")
        )
    except InvalidOperation:
        await message.answer(
            "Не удалось распознать вес. Например: 75.5."
        )
        return

    if (
        not weight.is_finite()
        or not Decimal("30") <= weight <= Decimal("300")
    ):
        await message.answer("Укажи вес от 30 до 300 кг.")
        return

    saved = await save_user_field(
        message,
        state,
        "current_weight_kg",
        weight,
    )

    if not saved:
        return

    await continue_registration(
        message,
        state,
        Registration.activity,
        "Сколько тренировок ты проводишь в неделю?",
        activity_keyboard(),
    )


# --------------------------------------------------
# Количество тренировок
# --------------------------------------------------

@router.message(Registration.activity)
async def process_activity(
    message: Message,
    state: FSMContext,
) -> None:
    activities = {
        "0 тренировок": "0",
        "1–2 тренировки": "1-2",
        "3–4 тренировки": "3-4",
        "5–6 тренировок": "5-6",
        "7 и более тренировок": "7+",
    }

    if message.text not in activities:
        await message.answer(
            "Выбери количество тренировок с помощью кнопок.",
            reply_markup=add_navigation(activity_keyboard()),
        )
        return

    saved = await save_user_field(
        message,
        state,
        "activity_level",
        activities[message.text],
    )

    if not saved:
        return

    await continue_registration(
        message,
        state,
        Registration.training_duration,
        "Сколько в среднем длится одна тренировка?",
        training_duration_keyboard(),
    )


# --------------------------------------------------
# Продолжительность тренировок
# --------------------------------------------------

@router.message(Registration.training_duration)
async def process_training_duration(
    message: Message,
    state: FSMContext,
) -> None:
    durations = {
        "До 30 минут": "0-30",
        "30–60 минут": "30-60",
        "60–90 минут": "60-90",
        "90–120 минут": "90-120",
        "Более 120 минут": "120+",
    }

    if message.text not in durations:
        await message.answer(
            "Выбери продолжительность с помощью кнопок.",
            reply_markup=add_navigation(
                training_duration_keyboard()
            ),
        )
        return

    saved = await save_user_field(
        message,
        state,
        "training_duration",
        durations[message.text],
    )

    if not saved:
        return

    await continue_registration(
        message,
        state,
        Registration.daily_activity,
        "Сколько шагов ты в среднем проходишь за день "
        "или насколько активна твоя работа?",
        daily_activity_keyboard(),
    )


# --------------------------------------------------
# Повседневная активность
# --------------------------------------------------

@router.message(Registration.daily_activity)
async def process_daily_activity(
    message: Message,
    state: FSMContext,
) -> None:
    activities = {
        "Менее 3 000 шагов в день": "under_3000",
        "3 000–5 000 шагов в день": "3000-5000",
        "5 000–8 000 шагов в день": "5000-8000",
        "8 000–12 000 шагов в день": "8000-12000",
        "Более 12 000 шагов в день": "over_12000",
        "Физическая работа большую часть дня": "physical_work",
    }

    if message.text not in activities:
        await message.answer(
            "Выбери вариант с помощью кнопок.",
            reply_markup=add_navigation(
                daily_activity_keyboard()
            ),
        )
        return

    saved = await save_user_field(
        message,
        state,
        "daily_activity",
        activities[message.text],
    )

    if not saved:
        return

    await continue_registration(
        message,
        state,
        Registration.goal,
        "Какая у тебя цель?",
        goal_keyboard(),
    )


# --------------------------------------------------
# Цель
# --------------------------------------------------

@router.message(Registration.goal)
async def process_goal(
    message: Message,
    state: FSMContext,
) -> None:
    goals = {
        "Контролируемый набор (Lean Bulk)": "lean_bulk",
        "Набор мышечной массы": "mass_gain",
        "Поддержание веса": "maintenance",
        "Похудение": "weight_loss",
    }

    if message.text not in goals:
        await message.answer(
            "Пожалуйста, выбери цель с помощью кнопок.",
            reply_markup=add_navigation(goal_keyboard()),
        )
        return

    saved = await save_user_field(
        message,
        state,
        "goal_type",
        goals[message.text],
    )

    if not saved:
        return

    await continue_registration(
        message,
        state,
        Registration.target_weight,
        "Какой у тебя желаемый вес в килограммах?\nНапример: 72",
    )


@router.message(Registration.target_weight)
async def process_target_weight(
    message: Message,
    state: FSMContext,
) -> None:
    if message.text is None:
        await message.answer("Введи целевой вес числом.")
        return

    try:
        target_weight = Decimal(message.text.strip().replace(",", "."))
    except InvalidOperation:
        await message.answer("Не удалось распознать вес. Например: 72 или 72.5")
        return

    if not target_weight.is_finite() or not Decimal("30") <= target_weight <= Decimal("300"):
        await message.answer("Укажи целевой вес от 30 до 300 кг.")
        return

    if not await save_user_field(message, state, "target_weight_kg", target_weight):
        return

    await continue_registration(
        message,
        state,
        Registration.nutrition_mode,
        "Выбери предпочтительный режим питания.",
        ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="3 основных приёма")],
                [KeyboardButton(text="Интервальное питание")],
                [KeyboardButton(text="Свободный режим")],
            ],
            resize_keyboard=True,
            one_time_keyboard=True,
        ),
    )


@router.message(Registration.nutrition_mode)
async def process_nutrition_mode(
    message: Message,
    state: FSMContext,
) -> None:
    modes = {
        "3 основных приёма": "regular",
        "Интервальное питание": "intermittent",
        "Свободный режим": "flexible",
    }
    if message.text not in modes:
        await message.answer("Выбери один из предложенных режимов питания.")
        return

    if not await save_user_field(message, state, "nutrition_mode", modes[message.text]):
        return

    await continue_registration(
        message,
        state,
        Registration.timezone,
        "Укажи часовой пояс.\nНапример: Europe/Moscow, Europe/Berlin или Europe/Warsaw",
    )


@router.message(Registration.timezone)
async def process_timezone(
    message: Message,
    state: FSMContext,
) -> None:
    if message.text is None:
        await message.answer("Отправь часовой пояс текстом.")
        return

    timezone_name = message.text.strip()
    try:
        ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, ValueError):
        await message.answer(
            "Такой часовой пояс не найден. Пример: Europe/Moscow."
        )
        return

    if not await save_user_field(message, state, "timezone", timezone_name):
        return

    await show_confirmation(message, state)


# --------------------------------------------------
# Подтверждение анкеты
# --------------------------------------------------


@router.message(
    Registration.confirmation,
    F.text == "✅ Подтвердить",
)
async def confirm_registration(
    message: Message,
    state: FSMContext,
) -> None:
    telegram_user = message.from_user

    if telegram_user is None:
        return

    try:
        async with async_session_factory() as session:
            service = RegistrationService(session)

            user = await service.calculate_and_save_targets(
                telegram_user.id
            )

    except ValueError as error:
        await message.answer(
            f"Не удалось выполнить расчёт: {error}"
        )
        return

    await state.clear()

    await message.answer(
        "Анкета подтверждена!\n\n"
        "ТВОИ РАСЧЁТЫ\n\n"
        f"Базовый обмен веществ: {user.bmr} ккал\n"
        f"Суточный расход (TDEE): {user.tdee} ккал\n\n"
        f"BMI: {user.bmi}\n"
        f"Рекомендуемый темп: {user.recommended_weekly_change_kg} кг/неделю\n\n"
        f"Целевая калорийность: {user.target_calories} ккал\n\n"
        "НОРМА БЖУ\n"
        f"Белки: {user.target_protein_g} г\n"
        f"Жиры: {user.target_fat_g} г\n"
        f"Углеводы: {user.target_carbs_g} г\n\n"
        "Теперь выбери действие в главном меню.",
        reply_markup=main_menu_keyboard(),
    )


@router.message(
    Registration.confirmation,
    F.text == "✏️ Изменить данные",
)
async def edit_registration(
    message: Message,
    state: FSMContext,
) -> None:
    await show_edit_menu(message, state)


# --------------------------------------------------
# Выбор поля для редактирования
# --------------------------------------------------

@router.message(Registration.editing)
async def select_field_to_edit(
    message: Message,
    state: FSMContext,
) -> None:
    fields = {
        "Имя": (
            Registration.name,
            "Введи новое имя.",
            None,
        ),
        "Пол": (
            Registration.sex,
            "Укажи пол.",
            sex_keyboard(),
        ),
        "Возраст": (
            Registration.age,
            "Введи новый возраст.",
            None,
        ),
        "Рост": (
            Registration.height,
            "Введи новый рост в сантиметрах.",
            None,
        ),
        "Вес": (
            Registration.weight,
            "Введи новый вес в килограммах.",
            None,
        ),
        "Тренировки": (
            Registration.activity,
            "Сколько тренировок ты проводишь в неделю?",
            activity_keyboard(),
        ),
        "Длительность тренировки": (
            Registration.training_duration,
            "Сколько в среднем длится одна тренировка?",
            training_duration_keyboard(),
        ),
        "Повседневная активность": (
            Registration.daily_activity,
            "Сколько шагов ты проходишь за день "
            "или насколько активна твоя работа?",
            daily_activity_keyboard(),
        ),
        "Цель": (
            Registration.goal,
            "Какая у тебя цель?",
            goal_keyboard(),
        ),
        "Желаемый вес": (
            Registration.target_weight,
            "Введи новый желаемый вес.",
            None,
        ),
        "Режим питания": (
            Registration.nutrition_mode,
            "Выбери режим питания.",
            ReplyKeyboardMarkup(
                keyboard=[
                    [KeyboardButton(text="3 основных приёма")],
                    [KeyboardButton(text="Интервальное питание")],
                    [KeyboardButton(text="Свободный режим")],
                ],
                resize_keyboard=True,
            ),
        ),
        "Часовой пояс": (
            Registration.timezone,
            "Введи часовой пояс IANA.",
            None,
        ),
    }

    if message.text not in fields:
        await message.answer(
            "Выбери параметр с помощью кнопок.",
            reply_markup=edit_profile_keyboard(),
        )
        return

    next_state, prompt, keyboard = fields[message.text]

    await state.update_data(editing_profile=True)
    await state.set_state(next_state)

    await message.answer(
        prompt,
        reply_markup=add_navigation(keyboard),
    )
