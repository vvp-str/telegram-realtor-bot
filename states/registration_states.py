from aiogram.fsm.state import State, StatesGroup

class RegistrationStates(StatesGroup):
    """Состояния для регистрации по номеру телефона"""
    waiting_for_phone = State()