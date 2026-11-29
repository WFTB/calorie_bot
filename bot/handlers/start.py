from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.services.registration_service import RegistrationService
from bot.states.registration import Registration
from bot.keyboards.registration import (
    sex_keyboard,
    goal_keyboard,
    activity_keyboard,
    training_duration_keyboard,
    daily_activity_keyboard,
)
from bot.keyboards.main_menu import main_menu_keyboard
from database.session import async_session_factory

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    telegram_user = message.from_user

    if telegram_user is None:
        return

    async with async_session_factory() as session:
        service = RegistrationService(session)
        user = await service.get_user(telegram_user.id)

        if user is None:
            user = await service.create_user(
                telegram_id=telegram_user.id,
                username=telegram_user.username,
            )
            await session.commit()

        missing_step = None

        if user.name is None:
            missing_step = Registration.name
            prompt = "Как тебя зовут?"
            keyboard = None

        elif user.sex is None:
            missing_step = Registration.sex
            prompt = "Теперь укажи свой пол."
            keyboard = sex_keyboard()

        elif user.age is None:
            missing_step = Registration.age
            prompt = "Сколько тебе полных лет?"
            keyboard = None

        elif user.height_cm is None:
            missing_step = Registration.height
            prompt = "Какой у тебя рост в сантиметрах?"
            keyboard = None

        elif user.current_weight_kg is None:
            missing_step = Registration.weight
            prompt = "Какой у тебя текущий вес в килограммах?"
            keyboard = None

        elif user.activity_level is None:
            missing_step = Registration.activity
            prompt = "Сколько тренировок ты проводишь в неделю?"
            keyboard = activity_keyboard()

        elif user.training_duration is None:
            missing_step = Registration.training_duration
            prompt = "Сколько в среднем длится одна тренировка?"
            keyboard = training_duration_keyboard()

        elif user.daily_activity is None:
            missing_step = Registration.daily_activity
            prompt = "Сколько шагов ты проходишь за день или насколько активна твоя работа?"
            keyboard = daily_activity_keyboard()

        elif user.goal_type is None:
            missing_step = Registration.goal
            prompt = "Какая у тебя цель?"
            keyboard = goal_keyboard()
        elif user.target_weight_kg is None:
            missing_step = Registration.target_weight
            prompt = "Какой у тебя желаемый вес?"
            keyboard = None
        elif user.nutrition_mode is None:
            missing_step = Registration.nutrition_mode
            prompt = "Выбери предпочтительный режим питания."
            keyboard = None
        elif user.timezone == "Europe/Warsaw":
            missing_step = Registration.timezone
            prompt = "Укажи часовой пояс, например Europe/Moscow или Europe/Berlin."
            keyboard = None

        if missing_step is None:
            await state.clear()
            await message.answer(
                f"С возвращением, {user.name}!\n\n"
                "Выбери нужное действие в меню.",
                reply_markup=main_menu_keyboard(),
            )
            return

    await state.set_state(missing_step)

    if missing_step == Registration.name:
        await message.answer(
            "Привет! Этот бот поможет вести дневник питания,\n"
            "контролировать вес и физическую форму.\n\n"
            "Здесь ты сможешь:\n"
            "• вести дневник питания;\n"
            "• отслеживать калории и БЖУ;\n"
            "• записывать вес;\n"
            "• смотреть прогресс и активность.\n\n"
            "Начнём настройку профиля.\n\n"
            "Как тебя зовут?"
        )
    else:
        await message.answer(prompt, reply_markup=keyboard)