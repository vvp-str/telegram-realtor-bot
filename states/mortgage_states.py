from aiogram.fsm.state import State, StatesGroup

class MortgageStates(StatesGroup):
    """Состояния для ипотеки"""
    waiting_for_confirmation = State()  # Ожидание подтверждения отправки заявки