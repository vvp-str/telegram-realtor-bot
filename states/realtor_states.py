from aiogram.fsm.state import State, StatesGroup

class RealtorApplicationStates(StatesGroup):
    """Состояния для подачи заявки на риелтора"""
    waiting_for_full_name = State()
    waiting_for_photo = State()
    waiting_for_description = State()