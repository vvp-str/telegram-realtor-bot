from aiogram.fsm.state import State, StatesGroup

class CreateAdStates(StatesGroup):
    """Состояния для создания объявления"""
    
    # Состояния для заполнения профиля
    waiting_for_full_name = State()
    waiting_for_phone = State()
    waiting_for_photo = State()
    
    # НОВОЕ СОСТОЯНИЕ: выбор типа недвижимости
    waiting_for_property_type = State()
    
    # Состояния для заполнения объявления
    waiting_for_price = State()
    waiting_for_rooms = State()
    waiting_for_district = State()
    waiting_for_address = State()
    waiting_for_square = State()
    waiting_for_floor = State()
    waiting_for_photos = State()
    waiting_for_description = State()
    
    # Предпросмотр
    preview = State()


class EditProfileStates(StatesGroup):
    """Состояния для редактирования профиля"""
    choosing_field = State()
    editing_name = State()
    editing_phone = State()
    editing_photo = State()
    editing_description = State()


class EditAdStates(StatesGroup):
    """Состояния для редактирования объявления"""
    choosing_field = State()
    editing_price = State()
    editing_rooms = State()
    editing_district = State()
    editing_address = State()
    editing_square = State()
    editing_floor = State()
    editing_photos = State()
    editing_description = State()
    # При необходимости можно добавить редактирование типа недвижимости
    editing_property_type = State()