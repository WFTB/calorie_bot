from datetime import date
import csv
import io
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)
from aiogram.enums import ParseMode
from aiogram.types import BufferedInputFile

from bot.keyboards.main_menu import main_menu_keyboard
from bot.services.body_service import BodyService
from bot.services.nutrition_service import MEAL_NAMES, NutritionService
from bot.services.training_service import TrainingService, valid_training_types
from bot.services.water_service import WaterService
from bot.services.goal_service import GOAL_NAMES, GoalService
from bot.services.weight_service import WeightService
from bot.services.registration_service import RegistrationService
from bot.services.achievement_service import AchievementService
from bot.services.analytics_service import AnalyticsService
from bot.services.lifestyle_service import LifestyleService
from bot.services.chart_service import ChartService
from bot.states.tracking import (
    BodyStates,
    AccountStates,
    GoalStates,
    NutritionStates,
    SettingsStates,
    TrainingStates,
    WaterStates,
    ProductStates,
    RecipeStates,
    LifestyleStates,
)
from database.session import async_session_factory


router = Router()


def back_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="↩️ Назад")]],
        resize_keyboard=True,
    )


@router.message(F.text == "💧 Вода")
async def water_menu(message: Message) -> None:
    await message.answer(
        "ВОДА\n\n"
        "Выбери объём или введи произвольный:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="+100 мл"), KeyboardButton(text="+200 мл")],
                [KeyboardButton(text="+300 мл"), KeyboardButton(text="+500 мл")],
                [KeyboardButton(text="Ввести объём"), KeyboardButton(text="Удалить запись")],
                [KeyboardButton(text="История воды")],
                [KeyboardButton(text="↩️ Назад")],
            ],
            resize_keyboard=True,
        ),
    )


@router.message(F.text.regexp(r"^\+(100|200|300|500) мл$"))
async def add_quick_water(message: Message) -> None:
    if message.from_user is None:
        return
    amount = (message.text or "").replace("+", "").replace(" мл", "")
    try:
        async with async_session_factory() as session:
            entry, total = await WaterService(session).add(message.from_user.id, amount)
        await message.answer(f"Добавлено {entry.amount_ml} мл.\nВыпито сегодня: {total} мл.")
    except ValueError as error:
        await message.answer(str(error))


@router.message(F.text == "Ввести объём")
async def ask_water(message: Message, state: FSMContext) -> None:
    await state.set_state(WaterStates.waiting_for_amount)
    await message.answer("Введи объём воды в мл, например 350.", reply_markup=back_keyboard())


@router.message(WaterStates.waiting_for_amount)
async def save_water(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await water_menu(message)
        return
    if message.from_user is None or message.text is None:
        return
    try:
        async with async_session_factory() as session:
            entry, total = await WaterService(session).add(message.from_user.id, message.text)
    except ValueError as error:
        await message.answer(str(error))
        return
    await state.clear()
    await message.answer(
        f"Добавлено {entry.amount_ml} мл.\nВыпито сегодня: {total} мл.",
        reply_markup=main_menu_keyboard(),
    )


@router.message(F.text == "Удалить запись")
async def delete_water(message: Message) -> None:
    if message.from_user is None:
        return
    try:
        async with async_session_factory() as session:
            deleted = await WaterService(session).delete_latest(message.from_user.id)
        await message.answer("Последняя запись воды удалена." if deleted else "За сегодня записей воды нет.")
    except ValueError as error:
        await message.answer(str(error))


@router.message(F.text == "История воды")
async def water_history(message: Message) -> None:
    if message.from_user is None:
        return
    try:
        async with async_session_factory() as session:
            history = await WaterService(session).get_history(message.from_user.id)
    except ValueError as error:
        await message.answer(str(error))
        return
    if not history:
        await message.answer("История воды пуста.")
        return
    await message.answer(
        "ИСТОРИЯ ВОДЫ\n\n"
        + "\n".join(
            f"{entry.logged_date.strftime('%d.%m.%Y')}: {entry.amount_ml} мл"
            for entry in history
        )
    )


@router.message(F.text == "🧍 Форма тела")
async def body_menu(message: Message) -> None:
    await message.answer(
        "ФОРМА ТЕЛА\n\n"
        "Выбери область для добавления или просмотра:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Плечи"), KeyboardButton(text="Грудь")],
                [KeyboardButton(text="Живот"), KeyboardButton(text="Талия")],
                [KeyboardButton(text="Бёдра"), KeyboardButton(text="Шея")],
                [KeyboardButton(text="Руки"), KeyboardButton(text="Ноги")],
                [KeyboardButton(text="Посмотреть схематично"), KeyboardButton(text="↩️ Назад")],
                [KeyboardButton(text="История измерений")],
                [KeyboardButton(text="Удалить измерение")],
            ],
            resize_keyboard=True,
        ),
    )


@router.message(F.text.in_(("Плечи", "Грудь", "Живот", "Талия", "Бёдра", "Шея", "Руки", "Ноги")))
async def ask_body_measurement(message: Message, state: FSMContext) -> None:
    field = (message.text or "").lower()
    await state.update_data(body_field=field)
    await state.set_state(BodyStates.waiting_for_measurements)
    await message.answer(
        f"Введи окружность области «{message.text}» в см.\nНапример: 75.5",
        reply_markup=back_keyboard(),
    )


@router.message(BodyStates.waiting_for_measurements)
async def save_body_measurement(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await body_menu(message)
        return
    if message.from_user is None or message.text is None:
        return
    data = await state.get_data()
    try:
        async with async_session_factory() as session:
            entry = await BodyService(session).save_one(
                message.from_user.id,
                data["body_field"],
                message.text,
            )
    except (KeyError, ValueError) as error:
        await message.answer(str(error))
        return
    await state.clear()
    await message.answer("Измерение сохранено. Текущая дата: " + entry.measured_date.strftime("%d.%m.%Y"))


@router.message(F.text == "Посмотреть схематично")
async def body_schema(message: Message) -> None:
    if message.from_user is None:
        return
    try:
        async with async_session_factory() as session:
            body_service = BodyService(session)
            entry = await body_service.get_latest(message.from_user.id)
            user = await RegistrationService(session).get_user(message.from_user.id)
    except ValueError as error:
        await message.answer(str(error))
        return
    if entry is None:
        await message.answer(
            "Схематичная модель появится после первого измерения. "
            "Никакие неизвестные параметры не будут выдуманы."
        )
        return
    svg = BodyService.render_svg(entry, user.sex if user else None, user.height_cm if user else None)
    await message.answer_document(
        BufferedInputFile(svg.encode("utf-8"), filename="body_model.svg"),
        caption="Приблизительная параметризованная схематичная модель.",
    )
    await message.answer(
        "ПРИБЛИЗИТЕЛЬНАЯ СХЕМАТИЧНАЯ МОДЕЛЬ\n\n"
        "Фигура строится только по сохранённым данным.\n"
        f"Дата: {entry.measured_date.strftime('%d.%m.%Y')}\n"
        f"Талия: {entry.waist_cm or 'не указана'} см\n"
        f"Бёдра: {entry.hips_cm or 'не указаны'} см\n"
        f"Грудь: {entry.chest_cm or 'не указана'} см",
    )


@router.message(F.text == "История измерений")
async def body_history(message: Message) -> None:
    if message.from_user is None:
        return
    try:
        async with async_session_factory() as session:
            history = await BodyService(session).get_history(message.from_user.id)
    except ValueError as error:
        await message.answer(str(error))
        return
    if not history:
        await message.answer("История измерений пуста.")
        return
    lines = ["ИСТОРИЯ ИЗМЕРЕНИЙ"]
    for entry in history:
        parts = [
            f"ID {entry.id}: {entry.measured_date.strftime('%d.%m.%Y')}",
        ]
        for label, value in (
            ("талия", entry.waist_cm),
            ("бёдра", entry.hips_cm),
            ("грудь", entry.chest_cm),
            ("живот", entry.abdomen_cm),
            ("плечи", entry.shoulders_cm),
            ("шея", entry.neck_cm),
            ("руки", entry.arms_cm),
            ("ноги", entry.legs_cm),
        ):
            if value is not None:
                parts.append(f"{label}: {value} см")
        lines.append(" — ".join(parts))
    await message.answer("\n".join(lines))


@router.message(F.text == "Удалить измерение")
async def ask_body_delete(message: Message, state: FSMContext) -> None:
    await state.set_state(BodyStates.waiting_for_delete)
    await message.answer("Введи ID измерения из истории.", reply_markup=back_keyboard())


@router.message(BodyStates.waiting_for_delete)
async def delete_body_entry(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await body_menu(message)
        return
    if message.from_user is None:
        return
    try:
        entry_id = int(message.text or "")
        async with async_session_factory() as session:
            deleted = await BodyService(session).delete_entry(
                message.from_user.id,
                entry_id,
            )
    except (ValueError, TypeError):
        await message.answer("ID измерения должен быть целым числом.")
        return
    await state.clear()
    await message.answer(
        "Измерение удалено." if deleted else "Измерение не найдено."
    )


@router.message(F.text == "🏋️ Тренировки")
async def training_menu(message: Message) -> None:
    await message.answer(
        "ТРЕНИРОВКИ\n\n",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Добавить тренировку"), KeyboardButton(text="История тренировок")],
                [KeyboardButton(text="Добавить упражнение")],
                [KeyboardButton(text="Удалить тренировку")],
                [KeyboardButton(text="↩️ Назад")],
            ],
            resize_keyboard=True,
        ),
    )


@router.message(F.text == "История тренировок")
async def training_history(message: Message) -> None:
    if message.from_user is None:
        return
    try:
        async with async_session_factory() as session:
            history = await TrainingService(session).history(message.from_user.id)
    except ValueError as error:
        await message.answer(str(error))
        return
    if not history:
        await message.answer("История тренировок пока пуста.")
        return
    lines = ["ИСТОРИЯ ТРЕНИРОВОК"]
    for item in history:
        lines.append(
            f"{item.trained_date.strftime('%d.%m.%Y')} — "
            f"{item.training_type}: {item.duration_minutes} мин"
        )
    await message.answer("\n".join(lines))


@router.message(F.text == "Удалить тренировку")
async def ask_training_delete(message: Message, state: FSMContext) -> None:
    await state.set_state(TrainingStates.waiting_for_training_delete)
    await message.answer(
        "Введи ID тренировки из истории.",
        reply_markup=back_keyboard(),
    )


@router.message(TrainingStates.waiting_for_training_delete)
async def delete_training(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await training_menu(message)
        return
    if message.from_user is None:
        return
    try:
        training_id = int(message.text or "")
        async with async_session_factory() as session:
            deleted = await TrainingService(session).delete_training(
                message.from_user.id,
                training_id,
            )
    except ValueError:
        await message.answer("ID тренировки должен быть целым числом.")
        return
    await state.clear()
    await message.answer(
        "Тренировка удалена." if deleted else "Тренировка не найдена.",
    )


@router.message(F.text == "Добавить упражнение")
async def ask_exercise(message: Message, state: FSMContext) -> None:
    await state.set_state(TrainingStates.waiting_for_exercise)
    await message.answer(
        "Введи данные упражнения:\n"
        "ID тренировки;название;подходы;повторы;рабочий вес\n"
        "Например: 12;Жим лёжа;3;8;75",
        reply_markup=back_keyboard(),
    )


@router.message(TrainingStates.waiting_for_exercise)
async def save_exercise(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await training_menu(message)
        return
    if message.from_user is None or not message.text:
        return
    parts = [part.strip() for part in message.text.split(";")]
    if len(parts) not in (4, 5):
        await message.answer("Формат: ID;название;подходы;повторы;рабочий вес")
        return
    try:
        training_id = int(parts[0])
        async with async_session_factory() as session:
            exercise = await TrainingService(session).add_exercise(
                training_id=training_id,
                telegram_id=message.from_user.id,
                name=parts[1],
                sets=parts[2],
                reps=parts[3],
                weight=parts[4] if len(parts) == 5 else None,
            )
    except (ValueError, IndexError) as error:
        await message.answer(str(error))
        return
    await state.clear()
    await message.answer(
        f"Упражнение сохранено: {exercise.name}, "
        f"{exercise.sets_count} подхода × {exercise.reps_count}, "
        f"{exercise.weight_kg or 0} кг",
    )


@router.message(F.text == "Добавить тренировку")
async def ask_training_type(message: Message, state: FSMContext) -> None:
    await state.set_state(TrainingStates.waiting_for_type)
    await message.answer(
        "Выбери тип тренировки:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text=name.title()) for name in sorted(valid_training_types())[:3]],
                [KeyboardButton(text=name.title()) for name in sorted(valid_training_types())[3:6]],
                [KeyboardButton(text=name.title()) for name in sorted(valid_training_types())[6:]],
                [KeyboardButton(text="↩️ Назад")],
            ],
            resize_keyboard=True,
        ),
    )


@router.message(TrainingStates.waiting_for_type)
async def ask_training_duration(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await training_menu(message)
        return
    training_type = (message.text or "").lower()
    if training_type not in valid_training_types():
        await message.answer("Выбери тип с помощью кнопок.")
        return
    await state.update_data(training_type=training_type)
    await state.set_state(TrainingStates.waiting_for_duration)
    await message.answer("Введи продолжительность в минутах, например 60.", reply_markup=back_keyboard())


@router.message(TrainingStates.waiting_for_duration)
async def save_training(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await training_menu(message)
        return
    if message.from_user is None:
        return
    try:
        duration = int(message.text or "")
    except ValueError:
        await message.answer("Продолжительность должна быть целым числом.")
        return
    data = await state.get_data()
    try:
        async with async_session_factory() as session:
            training = await TrainingService(session).create(
                message.from_user.id,
                data["training_type"],
                duration,
            )
    except (KeyError, ValueError) as error:
        await message.answer(str(error))
        return
    await state.clear()
    await state.update_data(last_training_id=training.id)
    await message.answer(
        f"Тренировка сохранена: {training.training_type}, "
        f"{training.duration_minutes} мин.",
        reply_markup=main_menu_keyboard(),
    )


@router.message(F.text == "🍎 Питание")
async def nutrition_menu(message: Message) -> None:
    await message.answer(
        "ПИТАНИЕ\n",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Завтрак"), KeyboardButton(text="Обед")],
                [KeyboardButton(text="Ужин"), KeyboardButton(text="Перекус")],
                [KeyboardButton(text="Итоги за день"), KeyboardButton(text="Удалить последнюю запись")],
                [KeyboardButton(text="Поиск продукта"), KeyboardButton(text="Создать рецепт")],
                [KeyboardButton(text="Копировать вчера"), KeyboardButton(text="Шаблоны приёмов")],
                [KeyboardButton(text="Добавить свой продукт")],
                [KeyboardButton(text="Создать шаблон")],
                [KeyboardButton(text="История питания")],
                [KeyboardButton(text="Изменить запись питания"), KeyboardButton(text="Удалить запись питания")],
                [KeyboardButton(text="↩️ Назад")],
            ],
            resize_keyboard=True,
        ),
    )


@router.message(F.text.in_(tuple(MEAL_NAMES.values())))
async def ask_manual_nutrition(message: Message, state: FSMContext) -> None:
    names_to_slots = {name: slot for slot, name in MEAL_NAMES.items()}
    await state.update_data(meal_slot=names_to_slots[message.text or ""])
    await state.set_state(NutritionStates.waiting_for_manual_entry)
    await message.answer(
        "Введи вручную через точку с запятой:\n"
        "название; граммы; калории; белки; жиры; углеводы\n"
        "Например: Каша;150;220;7;6;35",
        reply_markup=back_keyboard(),
    )


@router.message(NutritionStates.waiting_for_manual_entry)
async def save_manual_nutrition(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await nutrition_menu(message)
        return
    if message.from_user is None or message.text is None:
        return
    parts = [part.strip() for part in message.text.split(";")]
    if len(parts) != 6:
        await message.answer("Нужен формат: название; граммы; калории; белки; жиры; углеводы")
        return
    data = await state.get_data()
    try:
        async with async_session_factory() as session:
            entry = await NutritionService(session).add_manual(
                message.from_user.id,
                data["meal_slot"],
                parts[0],
                parts[1],
                parts[2],
                parts[3],
                parts[4],
                parts[5],
            )
    except (KeyError, ValueError) as error:
        await message.answer(str(error))
        return
    await state.clear()
    await message.answer(
        f"Запись сохранена: {entry.raw_text}\n"
        f"{entry.calories} ккал; Б {entry.protein_g} г; Ж {entry.fat_g} г; У {entry.carbs_g} г",
        reply_markup=main_menu_keyboard(),
    )


@router.message(F.text == "Итоги за день")
async def nutrition_summary(message: Message) -> None:
    if message.from_user is None:
        return
    try:
        async with async_session_factory() as session:
            service = NutritionService(session)
            user = await service.get_user(message.from_user.id)
            totals = await service.totals(message.from_user.id)
    except ValueError as error:
        await message.answer(str(error))
        return
    await message.answer(
        "ИТОГИ ПИТАНИЯ\n\n"
        f"Калории: {totals['calories']} / {user.target_calories or '—'} ккал\n"
        f"Белки: {totals['protein']} / {user.target_protein_g or '—'} г\n"
        f"Жиры: {totals['fat']} / {user.target_fat_g or '—'} г\n"
        f"Углеводы: {totals['carbs']} / {user.target_carbs_g or '—'} г",
    )


@router.message(F.text == "Удалить последнюю запись")
async def delete_nutrition(message: Message) -> None:
    if message.from_user is None:
        return
    try:
        async with async_session_factory() as session:
            deleted = await NutritionService(session).delete_latest(message.from_user.id)
    except ValueError as error:
        await message.answer(str(error))
        return
    await message.answer("Последняя запись питания удалена." if deleted else "Записей питания пока нет.")


@router.message(F.text == "История питания")
async def nutrition_history(message: Message) -> None:
    if message.from_user is None:
        return
    try:
        async with async_session_factory() as session:
            history = await NutritionService(session).get_history(message.from_user.id)
    except ValueError as error:
        await message.answer(str(error))
        return
    if not history:
        await message.answer("История питания пуста.")
        return
    await message.answer(
        "ИСТОРИЯ ПИТАНИЯ\n\n"
        + "\n".join(
            f"ID {entry.id}: {entry.logged_at.strftime('%d.%m.%Y %H:%M')} "
            f"{MEAL_NAMES.get(entry.meal_slot, entry.meal_slot)}: "
            f"{entry.raw_text or 'Запись'}, {entry.calories} ккал"
            for entry in history
        )
    )


@router.message(F.text == "Изменить запись питания")
async def ask_nutrition_edit(message: Message, state: FSMContext) -> None:
    await state.set_state(NutritionStates.waiting_for_edit)
    await message.answer(
        "Введи: ID;калории;белки;жиры;углеводы\n"
        "Например: 42;350;25;12;48",
        reply_markup=back_keyboard(),
    )


@router.message(NutritionStates.waiting_for_edit)
async def edit_nutrition_entry(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await nutrition_menu(message)
        return
    if message.from_user is None or not message.text:
        return
    parts = [part.strip() for part in message.text.split(";")]
    if len(parts) != 5:
        await message.answer("Формат: ID;калории;белки;жиры;углеводы")
        return
    try:
        entry_id = int(parts[0])
        async with async_session_factory() as session:
            entry = await NutritionService(session).update_entry(
                message.from_user.id,
                entry_id,
                parts[1],
                parts[2],
                parts[3],
                parts[4],
            )
    except (ValueError, TypeError) as error:
        await message.answer(str(error))
        return
    await state.clear()
    await message.answer(
        f"Запись ID {entry.id} изменена: {entry.calories} ккал."
    )


@router.message(F.text == "Удалить запись питания")
async def ask_nutrition_delete(message: Message, state: FSMContext) -> None:
    await state.set_state(NutritionStates.waiting_for_delete)
    await message.answer("Введи ID записи из истории питания.", reply_markup=back_keyboard())


@router.message(NutritionStates.waiting_for_delete)
async def delete_nutrition_entry(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await nutrition_menu(message)
        return
    if message.from_user is None:
        return
    try:
        entry_id = int(message.text or "")
        async with async_session_factory() as session:
            deleted = await NutritionService(session).delete_entry(
                message.from_user.id,
                entry_id,
            )
    except (ValueError, TypeError):
        await message.answer("ID записи должен быть целым числом.")
        return
    await state.clear()
    await message.answer(
        "Запись питания удалена." if deleted else "Запись питания не найдена."
    )


@router.message(F.text == "Поиск продукта")
async def ask_product_search(message: Message, state: FSMContext) -> None:
    await state.set_state(ProductStates.waiting_for_query)
    await message.answer(
        "Введите название продукта для поиска.",
        reply_markup=back_keyboard(),
    )


@router.message(ProductStates.waiting_for_query)
async def search_products(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await nutrition_menu(message)
        return
    if message.from_user is None or not message.text:
        return
    try:
        async with async_session_factory() as session:
            products = await NutritionService(session).search_products(
                message.from_user.id,
                message.text,
            )
    except ValueError as error:
        await message.answer(str(error))
        return
    if not products:
        await message.answer(
            "Продукты не найдены. Можно использовать ручной ввод или добавить пользовательский продукт.",
        )
        return
    await state.update_data(product_search_results={
        str(product.id): product.name for product in products
    })
    await state.set_state(ProductStates.waiting_for_grams)
    await message.answer(
        "\n".join(
            f"{product.id}. {product.name} — "
            f"{product.calories_per_100g} ккал/100 г"
            for product in products
        )
        + "\n\nОтветь: ID;граммы;приём\n"
        "Например: 12;150;breakfast",
        reply_markup=back_keyboard(),
    )


@router.message(ProductStates.waiting_for_grams)
async def add_product_from_search(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await nutrition_menu(message)
        return
    if message.from_user is None or not message.text:
        return
    parts = [part.strip() for part in message.text.split(";")]
    if len(parts) != 3 or parts[2] not in MEAL_NAMES:
        await message.answer("Формат: ID;граммы;breakfast/lunch/dinner/snack")
        return
    try:
        product_id = int(parts[0])
        async with async_session_factory() as session:
            entry = await NutritionService(session).add_from_product(
                message.from_user.id,
                product_id,
                parts[1],
                parts[2],
            )
    except (ValueError, TypeError) as error:
        await message.answer(str(error))
        return
    await state.clear()
    await message.answer(
        f"Продукт сохранён: {entry.raw_text}\n"
        f"{entry.calories} ккал; Б {entry.protein_g} г; "
        f"Ж {entry.fat_g} г; У {entry.carbs_g} г",
    )


@router.message(F.text == "Копировать вчера")
async def copy_yesterday(message: Message) -> None:
    if message.from_user is None:
        return
    try:
        async with async_session_factory() as session:
            copied = await NutritionService(session).copy_previous_day(
                message.from_user.id,
                date.today(),
            )
    except ValueError as error:
        await message.answer(str(error))
        return
    await message.answer(
        f"Скопировано записей за предыдущий день: {copied}",
    )


@router.message(F.text == "Создать рецепт")
async def ask_recipe(message: Message, state: FSMContext) -> None:
    await state.set_state(RecipeStates.waiting_for_data)
    await message.answer(
        "Введи рецепт:\n"
        "название; порции; калории; белки; жиры; углеводы\n"
        "Например: Овсянка с бананом;2;420;18;12;68",
        reply_markup=back_keyboard(),
    )


@router.message(RecipeStates.waiting_for_data)
async def save_recipe(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await nutrition_menu(message)
        return
    if message.from_user is None or not message.text:
        return
    parts = [part.strip() for part in message.text.split(";")]
    if len(parts) != 6:
        await message.answer("Нужен формат: название;порции;калории;белки;жиры;углеводы")
        return
    try:
        async with async_session_factory() as session:
            recipe = await NutritionService(session).create_recipe(
                message.from_user.id,
                parts[0],
                parts[2],
                parts[3],
                parts[4],
                parts[5],
                parts[1],
            )
    except ValueError as error:
        await message.answer(str(error))
        return
    await state.clear()
    await message.answer(
        f"Рецепт сохранён: {recipe.name}, {recipe.servings} порц.",
    )


@router.message(F.text == "Добавить свой продукт")
async def ask_custom_product(message: Message, state: FSMContext) -> None:
    await state.set_state(ProductStates.waiting_for_custom)
    await message.answer(
        "Введи пользовательский продукт:\n"
        "название;калории/100г;белки/100г;жиры/100г;углеводы/100г;порция г\n"
        "Например: Домашний салат;120;5;8;10;200",
        reply_markup=back_keyboard(),
    )


@router.message(ProductStates.waiting_for_custom)
async def save_custom_product(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await nutrition_menu(message)
        return
    if message.from_user is None or not message.text:
        return
    parts = [part.strip() for part in message.text.split(";")]
    if len(parts) not in (5, 6):
        await message.answer(
            "Нужен формат: название;калории;белки;жиры;углеводы;порция(необязательно)"
        )
        return
    try:
        async with async_session_factory() as session:
            product = await NutritionService(session).add_product(
                message.from_user.id,
                parts[0],
                parts[1],
                parts[2],
                parts[3],
                parts[4],
                parts[5] if len(parts) == 6 else None,
            )
    except ValueError as error:
        await message.answer(str(error))
        return
    await state.clear()
    await message.answer(
        f"Продукт сохранён: {product.name}. "
        "Пользовательские значения отмечены как ручной ввод."
    )


@router.message(F.text == "Создать шаблон")
async def ask_template(message: Message, state: FSMContext) -> None:
    await state.set_state(RecipeStates.waiting_for_template)
    await message.answer(
        "Введи шаблон:\n"
        "название;breakfast/lunch/dinner/snack;калории;белки;жиры;углеводы",
        reply_markup=back_keyboard(),
    )


@router.message(RecipeStates.waiting_for_template)
async def save_template(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await nutrition_menu(message)
        return
    if message.from_user is None or not message.text:
        return
    parts = [part.strip() for part in message.text.split(";")]
    if len(parts) != 6:
        await message.answer(
            "Нужен формат: название;приём;калории;белки;жиры;углеводы"
        )
        return
    try:
        async with async_session_factory() as session:
            template = await NutritionService(session).create_template(
                message.from_user.id,
                parts[0],
                parts[1],
                parts[2],
                parts[3],
                parts[4],
                parts[5],
            )
    except ValueError as error:
        await message.answer(str(error))
        return
    await state.clear()
    await message.answer(f"Шаблон сохранён: {template.name}")


@router.message(F.text == "Шаблоны приёмов")
async def meal_templates(message: Message) -> None:
    if message.from_user is None:
        return
    try:
        async with async_session_factory() as session:
            templates = await NutritionService(session).list_templates(message.from_user.id)
    except ValueError as error:
        await message.answer(str(error))
        return
    if not templates:
        await message.answer(
            "Шаблонов пока нет.\n"
            "Формат создания: название;приём;калории;белки;жиры;углеводы\n"
            "Например: Быстрый завтрак;breakfast;450;30;15;55"
        )
        return
    await message.answer(
        "ШАБЛОНЫ ПРИЁМОВ\n\n"
        + "\n".join(
            f"{template.name}: {template.calories} ккал, "
            f"Б {template.protein_g}, Ж {template.fat_g}, У {template.carbs_g}"
            for template in templates
        )
    )


@router.message(F.text == "😴 Сон и шаги")
async def lifestyle_menu(message: Message) -> None:
    await message.answer(
        "СОН И ШАГИ",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Записать сон"), KeyboardButton(text="Записать шаги")],
                [KeyboardButton(text="История сна и шагов")],
                [KeyboardButton(text="↩️ Назад")],
            ],
            resize_keyboard=True,
        ),
    )


@router.message(F.text == "Записать сон")
async def ask_sleep(message: Message, state: FSMContext) -> None:
    await state.set_state(LifestyleStates.waiting_for_sleep)
    await message.answer(
        "Введи сон: длительность в часах и минутах и качество 1–5.\n"
        "Например: 7ч30м;4",
        reply_markup=back_keyboard(),
    )


@router.message(LifestyleStates.waiting_for_sleep)
async def save_sleep(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await lifestyle_menu(message)
        return
    if message.from_user is None or not message.text:
        return
    parts = [part.strip() for part in message.text.split(";")]
    try:
        import re

        duration_match = re.fullmatch(r"(?:(\d+)ч)?\s*(?:(\d+)м)?", parts[0])
        if duration_match is None:
            raise ValueError
        hours = int(duration_match.group(1) or 0)
        minutes = int(duration_match.group(2) or 0)
        duration_minutes = hours * 60 + minutes
        quality = int(parts[1]) if len(parts) == 2 else None
    except (ValueError, IndexError):
        await message.answer("Формат: 7ч30м;4")
        return
    try:
        async with async_session_factory() as session:
            entry = await LifestyleService(session).save_sleep(
                message.from_user.id,
                duration_minutes,
                quality,
            )
    except ValueError as error:
        await message.answer(str(error))
        return
    await state.clear()
    await message.answer(
        f"Сон сохранён: {entry.duration_minutes // 60} ч "
        f"{entry.duration_minutes % 60} м"
        + (f", качество {entry.quality}/5" if entry.quality is not None else "")
    )


@router.message(F.text == "Записать шаги")
async def ask_steps(message: Message, state: FSMContext) -> None:
    await state.set_state(LifestyleStates.waiting_for_steps)
    await message.answer(
        "Введи количество шагов за день.",
        reply_markup=back_keyboard(),
    )


@router.message(LifestyleStates.waiting_for_steps)
async def save_steps(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await lifestyle_menu(message)
        return
    if message.from_user is None:
        return
    try:
        steps = int(message.text or "")
        async with async_session_factory() as session:
            entry = await LifestyleService(session).save_steps(
                message.from_user.id,
                steps,
            )
    except (ValueError, TypeError):
        await message.answer("Укажи целое число шагов.")
        return
    await state.clear()
    await message.answer(f"Шаги сохранены: {entry.steps}")


@router.message(F.text == "История сна и шагов")
async def lifestyle_history(message: Message) -> None:
    if message.from_user is None:
        return
    try:
        async with async_session_factory() as session:
            sleep_history, step_history = await LifestyleService(session).get_history(
                message.from_user.id
            )
    except ValueError as error:
        await message.answer(str(error))
        return
    lines = ["СОН И ШАГИ"]
    if sleep_history:
        lines.append("Сон:")
        lines.extend(
            f"{entry.logged_date.strftime('%d.%m.%Y')}: "
            f"{(entry.duration_minutes or 0) // 60}ч "
            f"{(entry.duration_minutes or 0) % 60}м"
            for entry in sleep_history
        )
    if step_history:
        lines.append("Шаги:")
        lines.extend(
            f"{entry.logged_date.strftime('%d.%m.%Y')}: {entry.steps}"
            for entry in step_history
        )
    if len(lines) == 1:
        lines.append("Данных пока нет.")
    await message.answer("\n".join(lines))


@router.message(F.text == "↩️ Назад")
async def back_to_menu(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Главное меню", reply_markup=main_menu_keyboard())


@router.message(F.text == "👤 Профиль")
async def profile_card(message: Message, state: FSMContext) -> None:
    if message.from_user is None:
        return
    try:
        async with async_session_factory() as session:
            user = await RegistrationService(session).get_user(message.from_user.id)
    except Exception:
        await message.answer("Не удалось загрузить профиль.")
        return
    if user is None:
        await message.answer("Профиль не найден. Отправь /start.")
        return
    await message.answer(
        "МОЙ ПРОФИЛЬ\n\n"
        f"Имя: {user.name or 'Не указано'}\n"
        f"Пол: {'Мужской' if user.sex == 'male' else 'Женский' if user.sex == 'female' else 'Не указан'}\n"
        f"Возраст: {user.age or '—'}\n"
        f"Рост: {user.height_cm or '—'} см\n"
        f"Текущий вес: {user.current_weight_kg or '—'} кг\n"
        f"Желаемый вес: {user.target_weight_kg or '—'} кг\n"
        f"Часовой пояс: {user.timezone}\n"
        f"BMR: {user.bmr or '—'} ккал\n"
        f"TDEE: {user.tdee or '—'} ккал\n"
        f"BMI: {user.bmi or '—'}\n"
        f"Рекомендуемый темп: {user.recommended_weekly_change_kg or '—'} кг/неделю\n"
        f"Цель по калориям: {user.target_calories or '—'} ккал",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Изменить профиль")],
                [KeyboardButton(text="Экспорт данных")],
                [KeyboardButton(text="↩️ Назад")],
            ],
            resize_keyboard=True,
        ),
    )


@router.message(F.text == "Изменить профиль")
async def edit_profile(message: Message, state: FSMContext) -> None:
    from bot.handlers.registration import show_edit_menu

    await show_edit_menu(message, state)


@router.message(F.text == "🎯 Мои цели")
async def goals_menu(message: Message) -> None:
    await message.answer(
        "МОИ ЦЕЛИ\n",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Добавить цель"), KeyboardButton(text="Показать цели")],
                [KeyboardButton(text="↩️ Назад")],
            ],
            resize_keyboard=True,
        ),
    )


@router.message(F.text == "Показать цели")
async def show_goals(message: Message) -> None:
    if message.from_user is None:
        return
    try:
        async with async_session_factory() as session:
            goals = await GoalService(session).list(message.from_user.id)
    except ValueError as error:
        await message.answer(str(error))
        return
    if not goals:
        await message.answer("Активных целей пока нет.")
        return
    await message.answer(
        "\n".join(
            f"{GOAL_NAMES.get(goal.goal_type, goal.goal_type)}: "
            f"{goal.target_value}"
            f"{' кг' if goal.goal_type == 'weight' else ' мл' if goal.goal_type == 'water' else ''}"
            for goal in goals
        )
    )


@router.message(F.text == "Добавить цель")
async def ask_goal_type(message: Message, state: FSMContext) -> None:
    await state.set_state(GoalStates.waiting_for_type)
    await message.answer(
        "Выбери тип цели:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Целевой вес")],
                [KeyboardButton(text="Окружность талии")],
                [KeyboardButton(text="Тренировки в неделю")],
                [KeyboardButton(text="Суточная норма воды")],
                [KeyboardButton(text="Цель по калориям")],
                [KeyboardButton(text="↩️ Назад")],
            ],
            resize_keyboard=True,
        ),
    )


@router.message(GoalStates.waiting_for_type)
async def ask_goal_value(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await goals_menu(message)
        return
    names_to_types = {name: code for code, name in GOAL_NAMES.items()}
    goal_type = names_to_types.get(message.text or "")
    if goal_type is None:
        await message.answer("Выбери цель с помощью кнопок.")
        return
    await state.update_data(goal_type=goal_type)
    await state.set_state(GoalStates.waiting_for_value)
    await message.answer("Введи целевое значение.", reply_markup=back_keyboard())


@router.message(GoalStates.waiting_for_value)
async def save_goal(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await goals_menu(message)
        return
    if message.from_user is None or message.text is None:
        return
    data = await state.get_data()
    try:
        async with async_session_factory() as session:
            goal = await GoalService(session).add(
                message.from_user.id,
                data["goal_type"],
                message.text,
            )
    except (KeyError, ValueError) as error:
        await message.answer(str(error))
        return
    await state.clear()
    await message.answer(
        f"Цель сохранена: {GOAL_NAMES[goal.goal_type]} — {goal.target_value}",
        reply_markup=main_menu_keyboard(),
    )


@router.message(F.text == "📊 Мой прогресс")
async def progress_charts_menu(message: Message) -> None:
    await message.answer(
        "ГРАФИКИ И АНАЛИТИКА",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="График веса 30"), KeyboardButton(text="График веса 365")],
                [KeyboardButton(text="График питания 30")],
                [KeyboardButton(text="График тела 90")],
                [KeyboardButton(text="Аналитика периода")],
                [KeyboardButton(text="↩️ Назад")],
            ],
            resize_keyboard=True,
        ),
    )


async def send_chart(message: Message, kind: str, days: int) -> None:
    if message.from_user is None:
        return
    try:
        async with async_session_factory() as session:
            service = ChartService(session)
            if kind == "weight":
                chart = await service.weight_chart(message.from_user.id, days)
                filename = f"weight_{days}.png"
            elif kind == "nutrition":
                chart = await service.nutrition_chart(message.from_user.id, days)
                filename = f"nutrition_{days}.png"
            else:
                chart = await service.body_chart(message.from_user.id, days)
                filename = f"body_{days}.png"
    except ValueError as error:
        await message.answer(str(error))
        return
    await message.answer_photo(
        BufferedInputFile(chart, filename=filename),
        caption="График за выбранный период.",
    )


@router.message(F.text == "График веса 30")
async def weight_chart_30(message: Message) -> None:
    await send_chart(message, "weight", 30)


@router.message(F.text == "График веса 365")
async def weight_chart_365(message: Message) -> None:
    await send_chart(message, "weight", 365)


@router.message(F.text == "График питания 30")
async def nutrition_chart_30(message: Message) -> None:
    await send_chart(message, "nutrition", 30)


@router.message(F.text == "График тела 90")
async def body_chart_90(message: Message) -> None:
    await send_chart(message, "body", 90)


@router.message(F.text == "Аналитика периода")
async def period_analytics(message: Message) -> None:
    if message.from_user is None:
        return
    try:
        async with async_session_factory() as session:
            analytics = AnalyticsService(session)
            weight_7 = await analytics.weight_summary(message.from_user.id, 7)
            weight_30 = await analytics.weight_summary(message.from_user.id, 30)
            weight_90 = await analytics.weight_summary(message.from_user.id, 90)
            weight_365 = await analytics.weight_summary(message.from_user.id, 365)
            nutrition = await analytics.nutrition_summary(message.from_user.id, 30)
            activity = await analytics.activity_summary(message.from_user.id, 30)
            recommendations = await analytics.recommendations(message.from_user.id)
            weekly_nutrition = await analytics.weekly_nutrition_analysis(
                message.from_user.id,
                7,
            )
            body_30 = await analytics.body_comparison(message.from_user.id, 30)
            body_90 = await analytics.body_comparison(message.from_user.id, 90)
    except ValueError as error:
        await message.answer(str(error))
        return

    def weight_line(summary: dict) -> str:
        if summary["average"] is None:
            return f"{summary['days']} дн.: данных нет"
        return (
            f"{summary['days']} дн.: среднее {summary['average']} кг, "
            f"изменение {summary['change']:+.2f} кг"
        )

    def body_line(summary: dict) -> str:
        if not summary["changes"]:
            return f"{summary['days']} дн.: недостаточно измерений"
        changes = [
            f"{label}: {value:+.1f} см"
            if value is not None
            else f"{label}: нет данных"
            for label, value in summary["changes"].items()
        ]
        return f"{summary['days']} дн.: " + ", ".join(changes)

    weekly_line = "Неделя питания: данных нет"
    if weekly_nutrition["average_calories"] is not None:
        delta = (
            f", отклонение от цели {weekly_nutrition['target_delta']:+.0f} ккал"
            if weekly_nutrition["target_delta"] is not None
            else ""
        )
        weekly_line = (
            f"Неделя питания: {weekly_nutrition['average_calories']} ккал/среднее"
            f", белок {weekly_nutrition['average_protein']} г/среднее"
            f"{delta}"
        )

    await message.answer(
        "АНАЛИТИКА\n\n"
        + "\n".join(weight_line(item) for item in (
            weight_7,
            weight_30,
            weight_90,
            weight_365,
        ))
        + "\n\n"
        + (
            f"Питание за 30 дней: средние калории "
            f"{nutrition['average_calories']} ккал"
            if nutrition["average_calories"] is not None
            else "Питание за 30 дней: данных нет"
        )
        + "\n"
        + f"Активность за 30 дней: тренировок {activity['count']}, "
        f"{activity['duration']} мин"
        + "\n" + weekly_line
        + "\n" + body_line(body_30)
        + "\n" + body_line(body_90)
        + "\n\nРекомендации:\n"
        + "\n".join(f"• {item}" for item in recommendations)
    )


@router.message(F.text == "🏆 Достижения")
async def achievements(message: Message) -> None:
    if message.from_user is None:
        return
    try:
        async with async_session_factory() as session:
            service = AchievementService(session)
            await service.evaluate(message.from_user.id)
            items = await service.list(message.from_user.id)
    except ValueError as error:
        await message.answer(str(error))
        return
    if not items:
        await message.answer(
            "Достижений пока нет. Это нормально — продолжайте фиксировать "
            "первые шаги без наказания за пропуски."
        )
        return
    await message.answer(
        "ДОСТИЖЕНИЯ\n\n"
        + "\n".join(
            f"• {item.title} — {item.awarded_at.strftime('%d.%m.%Y')}"
            for item in items
        )
    )


@router.message(F.text == "⚙️ Настройки")
async def settings_menu(message: Message) -> None:
    await message.answer(
        "НАСТРОЙКИ\n",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Цель по воде")],
                [KeyboardButton(text="Часовой пояс")],
                [KeyboardButton(text="Уведомления вкл/выкл")],
                [KeyboardButton(text="Тихие часы")],
                [KeyboardButton(text="Типы уведомлений")],
                [KeyboardButton(text="Удалить аккаунт")],
                [KeyboardButton(text="↩️ Назад")],
            ],
            resize_keyboard=True,
        ),
    )


@router.message(F.text == "Цель по воде")
async def ask_water_target(message: Message, state: FSMContext) -> None:
    await state.set_state(SettingsStates.waiting_for_water_target)
    await message.answer("Введи суточную цель воды в мл, например 2500.", reply_markup=back_keyboard())


@router.message(SettingsStates.waiting_for_water_target)
async def save_water_target(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await settings_menu(message)
        return
    if message.from_user is None:
        return
    try:
        value = int(message.text or "")
        if not 500 <= value <= 10000:
            raise ValueError
    except ValueError:
        await message.answer("Цель должна быть целым числом от 500 до 10000 мл.")
        return
    async with async_session_factory() as session:
        user = await RegistrationService(session).get_user(message.from_user.id)
        if user is None:
            await message.answer("Профиль не найден.")
            await state.clear()
            return
        user.water_target_ml = value
        await session.commit()
    await state.clear()
    await message.answer(f"Цель по воде сохранена: {value} мл.", reply_markup=main_menu_keyboard())


@router.message(F.text == "Часовой пояс")
async def ask_timezone(message: Message, state: FSMContext) -> None:
    await state.set_state(SettingsStates.waiting_for_timezone)
    await message.answer("Введи часовой пояс IANA, например Europe/Moscow.", reply_markup=back_keyboard())


@router.message(SettingsStates.waiting_for_timezone)
async def save_timezone(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await settings_menu(message)
        return
    if message.from_user is None:
        return
    timezone_name = (message.text or "").strip()
    try:
        ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, ValueError):
        await message.answer("Часовой пояс не найден.")
        return
    async with async_session_factory() as session:
        user = await RegistrationService(session).get_user(message.from_user.id)
        if user is None:
            await message.answer("Профиль не найден.")
            await state.clear()
            return
        user.timezone = timezone_name
        await session.commit()
    await state.clear()
    await message.answer(f"Часовой пояс сохранён: {timezone_name}", reply_markup=main_menu_keyboard())


@router.message(F.text == "Уведомления вкл/выкл")
async def toggle_notifications(message: Message) -> None:
    if message.from_user is None:
        return
    async with async_session_factory() as session:
        user = await RegistrationService(session).get_user(message.from_user.id)
        if user is None:
            await message.answer("Профиль не найден.")
            return
        user.notifications_enabled = not user.notifications_enabled
        await session.commit()
        enabled = user.notifications_enabled
    await message.answer("Уведомления включены." if enabled else "Уведомления отключены.")


@router.message(F.text == "Типы уведомлений")
async def notification_types(message: Message, state: FSMContext) -> None:
    await state.set_state(SettingsStates.waiting_for_notification_type)
    await message.answer(
        "Введи тип и действие: water/meal/training/daily_summary/weekly_summary\n"
        "Например: water on или training off",
        reply_markup=back_keyboard(),
    )


@router.message(SettingsStates.waiting_for_notification_type)
async def save_notification_type(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await settings_menu(message)
        return
    if message.from_user is None:
        return
    parts = (message.text or "").lower().split()
    allowed = {"water", "meal", "training", "daily_summary", "weekly_summary"}
    if len(parts) != 2 or parts[0] not in allowed or parts[1] not in {"on", "off"}:
        await message.answer("Формат: water on или training off")
        return
    async with async_session_factory() as session:
        user = await RegistrationService(session).get_user(message.from_user.id)
        if user is None:
            await message.answer("Профиль не найден.")
            await state.clear()
            return
        settings = dict(user.notification_settings or {})
        settings[parts[0]] = parts[1] == "on"
        user.notification_settings = settings
        await session.commit()
    await state.clear()
    await message.answer(
        f"Уведомление «{parts[0]}» {'включено' if parts[1] == 'on' else 'отключено'}.",
        reply_markup=main_menu_keyboard(),
    )


@router.message(F.text == "Тихие часы")
async def ask_quiet_hours(message: Message, state: FSMContext) -> None:
    await state.set_state(SettingsStates.waiting_for_quiet_hours)
    await message.answer(
        "Введи тихие часы в формате 23:00-07:00.",
        reply_markup=back_keyboard(),
    )


@router.message(SettingsStates.waiting_for_quiet_hours)
async def save_quiet_hours(message: Message, state: FSMContext) -> None:
    if message.text == "↩️ Назад":
        await state.clear()
        await settings_menu(message)
        return
    if message.from_user is None:
        return
    try:
        start_text, end_text = (message.text or "").split("-", 1)
        from datetime import time

        start = time.fromisoformat(start_text.strip())
        end = time.fromisoformat(end_text.strip())
    except (AttributeError, ValueError):
        await message.answer("Формат: 23:00-07:00.")
        return
    async with async_session_factory() as session:
        user = await RegistrationService(session).get_user(message.from_user.id)
        if user is None:
            await message.answer("Профиль не найден.")
            await state.clear()
            return
        user.quiet_hours_start = start.strftime("%H:%M")
        user.quiet_hours_end = end.strftime("%H:%M")
        await session.commit()
    await state.clear()
    await message.answer(
        f"Тихие часы сохранены: {start.strftime('%H:%M')}-{end.strftime('%H:%M')}",
        reply_markup=main_menu_keyboard(),
    )


@router.message(F.text == "Удалить аккаунт")
async def confirm_account_delete(message: Message, state: FSMContext) -> None:
    await state.set_state(AccountStates.waiting_for_confirmation)
    await message.answer(
        "Это удалит профиль и все связанные данные без возможности восстановления.\n"
        "Для подтверждения отправь УДАЛИТЬ.",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="УДАЛИТЬ")], [KeyboardButton(text="Отмена")]],
            resize_keyboard=True,
        ),
    )


@router.message(AccountStates.waiting_for_confirmation)
async def delete_account(message: Message, state: FSMContext) -> None:
    if message.text == "Отмена":
        await state.clear()
        await settings_menu(message)
        return
    if message.text != "УДАЛИТЬ" or message.from_user is None:
        await message.answer("Для удаления отправь точную команду УДАЛИТЬ.")
        return
    async with async_session_factory() as session:
        user = await RegistrationService(session).get_user(message.from_user.id)
        if user is not None:
            await session.delete(user)
            await session.commit()
    await state.clear()
    await message.answer("Аккаунт и связанные данные удалены.")


@router.message(F.text == "Экспорт данных")
async def export_menu(message: Message) -> None:
    await message.answer(
        "ЭКСПОРТ ДАННЫХ",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Экспорт CSV")],
                [KeyboardButton(text="Экспорт Excel")],
                [KeyboardButton(text="Экспорт PDF")],
                [KeyboardButton(text="↩️ Назад")],
            ],
            resize_keyboard=True,
        ),
    )


async def get_weight_export(message: Message) -> list:
    if message.from_user is None:
        return []
    try:
        async with async_session_factory() as session:
            return await WeightService(session).get_weight_history(
                message.from_user.id,
                limit=10000,
            )
    except ValueError as error:
        await message.answer(str(error))
        return []


@router.message(F.text == "Экспорт CSV")
async def export_csv(message: Message) -> None:
    weights = await get_weight_export(message)
    if not weights:
        await message.answer("Истории веса пока нет.")
        return
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["date", "measurement_type", "weight_kg"])
    for entry in weights:
        writer.writerow([
            entry.logged_date.isoformat(),
            entry.measurement_type,
            str(entry.raw_weight_kg),
        ])
    await message.answer_document(
        BufferedInputFile(output.getvalue().encode("utf-8-sig"), filename="weight_history.csv"),
        caption="Экспорт истории веса.",
    )


@router.message(F.text == "Экспорт Excel")
async def export_excel(message: Message) -> None:
    weights = await get_weight_export(message)
    if not weights:
        await message.answer("Истории веса пока нет.")
        return
    try:
        from openpyxl import Workbook
    except ImportError:
        await message.answer("Excel-экспорт временно недоступен: пакет openpyxl не установлен.")
        return

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Вес"
    sheet.append(["Дата", "Тип измерения", "Вес, кг"])
    for entry in weights:
        sheet.append([
            entry.logged_date.isoformat(),
            entry.measurement_type,
            float(entry.raw_weight_kg),
        ])
    target = io.BytesIO()
    workbook.save(target)
    await message.answer_document(
        BufferedInputFile(target.getvalue(), filename="weight_history.xlsx"),
        caption="Экспорт истории веса в Excel.",
    )


@router.message(F.text == "Экспорт PDF")
async def export_pdf(message: Message) -> None:
    weights = await get_weight_export(message)
    if not weights:
        await message.answer("Истории веса пока нет.")
        return
    current_weight = weights[0].raw_weight_kg
    first_weight = weights[-1].raw_weight_kg
    weight_change = current_weight - first_weight
    if message.from_user is not None:
        try:
            async with async_session_factory() as session:
                analytics = AnalyticsService(session)
                nutrition = await analytics.nutrition_summary(message.from_user.id, 30)
                activity = await analytics.activity_summary(message.from_user.id, 30)
                achievements = await AchievementService(session).list(message.from_user.id)
                body = await BodyService(session).get_latest(message.from_user.id)
                water = await WaterService(session).get_total(message.from_user.id)
        except ValueError:
            nutrition = {"average_calories": None}
            activity = {"count": 0, "duration": 0}
            achievements = []
            body = None
            water = 0
    else:
        nutrition = {"average_calories": None}
        activity = {"count": 0, "duration": 0}
        achievements = []
        body = None
        water = 0
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfgen import canvas
    except ImportError:
        await message.answer("PDF-экспорт временно недоступен: пакет reportlab не установлен.")
        return

    target = io.BytesIO()
    pdf = canvas.Canvas(target, pagesize=A4)
    width, height = A4
    pdf.setTitle("Отчёт по прогрессу")
    pdf.drawString(40, height - 50, "Отчёт по прогрессу")
    pdf.drawString(40, height - 70, f"Текущий вес: {current_weight} кг")
    pdf.drawString(40, height - 88, f"Изменение за доступный период: {weight_change:+.2f} кг")
    pdf.drawString(
        40,
        height - 106,
        "Средняя калорийность за 30 дней: "
        + (f"{nutrition['average_calories']} ккал" if nutrition["average_calories"] is not None else "нет данных"),
    )
    pdf.drawString(
        40,
        height - 124,
        f"Тренировочная активность за 30 дней: {activity['count']} тренировок, "
        f"{activity['duration']} мин",
    )
    pdf.drawString(
        40,
        height - 142,
        "Достижения: " + (", ".join(item.title for item in achievements) if achievements else "нет данных"),
    )
    pdf.drawString(
        40,
        height - 160,
        f"Вода сегодня: {water} мл"
        + (
            f"; текущие окружности: талия {body.waist_cm or '—'} см, "
            f"бёдра {body.hips_cm or '—'} см"
            if body is not None
            else "; измерения тела: нет данных"
        ),
    )
    y = height - 170
    for entry in weights[:100]:
        pdf.drawString(
            40,
            y,
            f"{entry.logged_date.strftime('%d.%m.%Y')} "
            f"{entry.measurement_type}: {entry.raw_weight_kg} кг",
        )
        y -= 18
        if y < 50:
            pdf.showPage()
            y = height - 50
    pdf.save()
    await message.answer_document(
        BufferedInputFile(target.getvalue(), filename="weight_history.pdf"),
        caption="Экспорт истории веса в PDF.",
    )
