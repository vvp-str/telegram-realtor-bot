from aiogram.fsm.state import State, StatesGroup

class RequestStates(StatesGroup):
    """Состояния для отправки сообщения"""
    waiting_for_message = State()