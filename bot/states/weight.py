
from aiogram.fsm.state import State, StatesGroup


class WeightStates(StatesGroup):
    waiting_for_measurement_type = State()
    waiting_for_weight = State()
    waiting_for_delete_measurement = State()
