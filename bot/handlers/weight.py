
import re
from datetime import date

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.states.weight import WeightStates
from bot.services.weight_service import (
    WeightService,
    MEASUREMENT_TYPES,
)
from bot.keyboards.weight import weight_measurement_keyboard
from bot.keyboards.main_menu import main_menu_keyboard
from database.session import async_session_factory
from bot.services.timezone_utils import local_date
from bot.services.registration_service import RegistrationService


router = Router()

MEASUREMENT_BUTTONS = {
    "🌅 Утро": "morning",
    "☀️ День": "afternoon",
    "🌙 Вечер": "evening",
}

REMINDER_PATTERN = re.compile(
    r"^(🌅 Утро|☀️ День|🌙 Вечер) "
    r"\((\d{2}\.\d{2}\.\d{4})\)$"
)


async def get_day_status(
    telegram_id: int,
    logged_date: date | None = None,
) -> str:
    async with async_session_factory() as session:
        service = WeightService(session)

        measurements = await service.get_day_measurements(
            telegram_id=telegram_id,
            logged_date=logged_date,
        )

        average = await service.get_daily_average(
            telegram_id=telegram_id,
            logged_date=logged_date,
        )

    saved = {
        entry.measurement_type: entry.raw_weight_kg
        for entry in measurements
    }

    lines = ["ИЗМЕРЕНИЯ ЗА ДЕНЬ"]

    for measurement_type, name in MEASUREMENT_TYPES.items():
        weight = saved.get(measurement_type)

        if weight is not None:
            lines.append(f"{name}: {weight} кг")
        else:
            lines.append(f"{name}: не заполнено")

    if average is not None:
        lines.append(f"\nСредний вес за день: {average} кг")

    return "\n".join(lines)


@router.message(F.text.in_(("⚖️ Записать вес", "⚖️ Мой вес")))
async def start_weight_input(
    message: Message,
    state: FSMContext,
) -> None:
    await state.clear()
    await state.set_state(
        WeightStates.waiting_for_measurement_type
    )

    telegram_user = message.from_user

    if telegram_user is None:
        return

    status = await get_day_status(telegram_user.id)

    await message.answer(
        f"{status}\n\nВыбери время измерения веса:",
        reply_markup=weight_measurement_keyboard(),
    )


@router.message(F.text == "📈 История веса")
async def show_weight_history(message: Message) -> None:
    telegram_user = message.from_user

    if telegram_user is None:
        return

    try:
        async with async_session_factory() as session:
            service = WeightService(session)

            history = await service.get_weight_history(
                telegram_id=telegram_user.id,
                limit=30,
            )

    except ValueError as error:
        await message.answer(str(error))
        return

    if not history:
        await message.answer(
            "История веса пока пуста.\n"
            "Сначала запиши свой вес."
        )
        return

    lines = ["ТВОЯ ИСТОРИЯ ВЕСА\n"]

    for entry in history:
        period = MEASUREMENT_TYPES.get(
            entry.measurement_type,
            entry.measurement_type,
        )

        lines.append(
            f"{entry.logged_date.strftime('%d.%m.%Y')} — "
            f"{period}: {entry.raw_weight_kg} кг"
        )

    await message.answer("\n".join(lines))


@router.message(F.text.regexp(REMINDER_PATTERN))
async def start_reminder_input(
    message: Message,
    state: FSMContext,
) -> None:
    match = REMINDER_PATTERN.fullmatch(message.text or "")

    if match is None:
        return

    button_text, date_text = match.groups()

    measurement_type = MEASUREMENT_BUTTONS[button_text]

    try:
        logged_date = date.fromisoformat(
            date_text[6:10] + "-"
            + date_text[3:5] + "-"
            + date_text[0:2]
        )
    except ValueError:
        await message.answer("Некорректная дата измерения.")
        return

    await state.set_state(WeightStates.waiting_for_weight)

    await state.update_data(
        measurement_type=measurement_type,
        logged_date=logged_date.isoformat(),
    )

    await message.answer(
        f"Введи вес за период «{MEASUREMENT_TYPES[measurement_type]}» "
        f"за {logged_date.strftime('%d.%m.%Y')}.\n\n"
        "Например: 75.5"
    )


@router.message(WeightStates.waiting_for_measurement_type)
async def choose_measurement_type(
    message: Message,
    state: FSMContext,
) -> None:
    if message.text == "🗑 Удалить сегодняшнее":
        await state.set_state(WeightStates.waiting_for_delete_measurement)
        await message.answer(
            "Выбери период для удаления:",
            reply_markup=weight_measurement_keyboard(),
        )
        return
    if message.text == "↩️ Назад":
        await state.clear()

        await message.answer(
            "Возвращаемся в главное меню.",
            reply_markup=main_menu_keyboard(),
        )
        return

    measurement_type = MEASUREMENT_BUTTONS.get(
        message.text or ""
    )

    if measurement_type is None:
        await message.answer(
            "Выбери один из вариантов: утро, день или вечер."
        )
        return

    await state.update_data(
        measurement_type=measurement_type,
        logged_date=None,
    )

    await state.set_state(WeightStates.waiting_for_weight)

    await message.answer(
        f"Введи вес за период «{MEASUREMENT_TYPES[measurement_type]}» "
        "в килограммах.\n\n"
        "Например: 75.5"
    )


@router.message(WeightStates.waiting_for_delete_measurement)
async def delete_today_weight(
    message: Message,
    state: FSMContext,
) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await message.answer("Возвращаемся в главное меню.", reply_markup=main_menu_keyboard())
        return
    measurement_type = MEASUREMENT_BUTTONS.get(message.text or "")
    if measurement_type is None:
        await message.answer("Выбери утро, день или вечер.")
        return
    telegram_user = message.from_user
    if telegram_user is None:
        return
    try:
        async with async_session_factory() as session:
            user = await RegistrationService(session).get_user(telegram_user.id)
            logged_date = local_date(user.timezone if user else None)
            deleted = await WeightService(session).delete_weight(
                telegram_user.id,
                logged_date,
                measurement_type,
            )
    except ValueError as error:
        await message.answer(str(error))
        return
    await state.clear()
    await message.answer(
        "Запись веса удалена." if deleted else "Запись за выбранный период не найдена.",
        reply_markup=main_menu_keyboard(),
    )


@router.message(WeightStates.waiting_for_weight)
async def save_weight(
    message: Message,
    state: FSMContext,
) -> None:
    if message.text == "↩️ Назад":
        await state.set_state(
            WeightStates.waiting_for_measurement_type
        )
        await state.update_data(
            measurement_type=None,
            logged_date=None,
        )

        await message.answer(
            "Выбери время измерения веса:",
            reply_markup=weight_measurement_keyboard(),
        )
        return

    if message.text is None:
        await message.answer(
            "Отправь вес текстом, например 75.5."
        )
        return

    telegram_user = message.from_user

    if telegram_user is None:
        return

    data = await state.get_data()

    measurement_type = data.get("measurement_type")
    logged_date_text = data.get("logged_date")

    if measurement_type not in MEASUREMENT_TYPES:
        await state.set_state(
            WeightStates.waiting_for_measurement_type
        )
        await state.update_data(
            measurement_type=None,
            logged_date=None,
        )

        await message.answer(
            "Не удалось определить время измерения. "
            "Выбери период ещё раз.",
            reply_markup=weight_measurement_keyboard(),
        )
        return

    try:
        logged_date = (
            date.fromisoformat(logged_date_text)
            if logged_date_text
            else None
        )

        async with async_session_factory() as session:
            service = WeightService(session)

            weight_log = await service.save_weight(
                telegram_id=telegram_user.id,
                weight_kg=message.text.strip(),
                measurement_type=measurement_type,
                logged_date=logged_date,
            )

    except ValueError as error:
        await message.answer(str(error))
        return

    await state.set_state(
        WeightStates.waiting_for_measurement_type
    )

    await state.update_data(
        measurement_type=None,
        logged_date=None,
    )

    status = await get_day_status(
        telegram_user.id,
        weight_log.logged_date,
    )

    await message.answer(
        "Вес успешно записан!\n\n"
        f"Период: {MEASUREMENT_TYPES[measurement_type]}\n"
        f"Вес: {weight_log.raw_weight_kg} кг\n"
        f"Дата: {weight_log.logged_date.strftime('%d.%m.%Y')}\n\n"
        f"{status}\n\n"
        "Можешь записать следующий период или нажать «Назад».",
        reply_markup=weight_measurement_keyboard(),
    )
