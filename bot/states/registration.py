from aiogram.fsm.state import State, StatesGroup


class Registration(StatesGroup):
    name = State()
    sex = State()
    age = State()
    height = State()
    weight = State()
    activity = State()
    training_duration = State()
    daily_activity = State()
    goal = State()
    target_weight = State()
    nutrition_mode = State()
    timezone = State()

    # Подтверждение и редактирование
    confirmation = State()
    editing = State()