from aiogram.fsm.state import State, StatesGroup

class FilterStates(StatesGroup):
    """Состояния для фильтрации объявлений"""
    waiting_for_districts = State()  # Выбор районов
    waiting_for_rooms = State()      # Выбор количества комнат
    waiting_for_price = State()      # Ввод максимальной цены