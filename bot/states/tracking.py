from aiogram.fsm.state import State, StatesGroup


class WaterStates(StatesGroup):
    waiting_for_amount = State()


class BodyStates(StatesGroup):
    waiting_for_date = State()
    waiting_for_measurements = State()
    waiting_for_delete = State()


class TrainingStates(StatesGroup):
    waiting_for_type = State()
    waiting_for_duration = State()
    waiting_for_exercise = State()
    waiting_for_exercise_data = State()
    waiting_for_training_delete = State()


class NutritionStates(StatesGroup):
    waiting_for_meal = State()
    waiting_for_manual_entry = State()
    waiting_for_edit = State()
    waiting_for_delete = State()


class GoalStates(StatesGroup):
    waiting_for_type = State()
    waiting_for_value = State()


class SettingsStates(StatesGroup):
    waiting_for_water_target = State()
    waiting_for_timezone = State()
    waiting_for_quiet_hours = State()
    waiting_for_notification_type = State()


class AccountStates(StatesGroup):
    waiting_for_confirmation = State()


class ProductStates(StatesGroup):
    waiting_for_query = State()
    waiting_for_grams = State()
    waiting_for_custom = State()


class RecipeStates(StatesGroup):
    waiting_for_data = State()
    waiting_for_template = State()


class LifestyleStates(StatesGroup):
    waiting_for_sleep = State()
    waiting_for_steps = State()
