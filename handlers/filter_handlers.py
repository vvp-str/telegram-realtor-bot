from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, CallbackQuery
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from database.crud import get_all_active_ads, get_ad_by_id, get_ads_by_property_type
from database.core import get_session
from states.filter_states import FilterStates
from keyboards.reply import filter_main_kb, view_ads_kb, main_kb
from handlers.buyer_handlers import show_ad_by_mode, user_view_mode, user_view_ads
import re

router = Router()

# РАЗДЕЛЬНЫЕ хранилища фильтров для новостроек и вторички
user_filters_new = {}      # фильтры для новостроек
user_filters_secondary = {} # фильтры для вторички

# Маппинг текста кнопок на значения
DISTRICTS_MAPPING = {
    "📍 Центральный": "Центральный",
    "📍 Левобережный": "Левобережный", 
    "📍 Советский": "Советский",
    "📍 Коминтерновский": "Коминтерновский",
    "📍 Ленинский": "Ленинский",
    "📍 Железнодорожный": "Железнодорожный",
    "📍 Пригород": "Пригород",
    "📍 Другой район": "Другой район"
}

ROOMS_MAPPING = {
    "🏠 1-комнатная,Студия,Евро": 1,
    "🏠 2-комнатная": 2,
    "🏠 3-комнатная": 3,
    "🏠 4+ комнат": 4,
    "🏠 Дом-Участок": 5
}


# Вспомогательная функция для получения правильного хранилища фильтров
def get_user_filters(user_id: int, mode: str) -> dict:
    """Получить фильтры пользователя в зависимости от режима"""
    if mode == "new":
        if user_id not in user_filters_new:
            user_filters_new[user_id] = {"districts": [], "rooms": [], "max_price": None}
        return user_filters_new[user_id]
    else:  # secondary
        if user_id not in user_filters_secondary:
            user_filters_secondary[user_id] = {"districts": [], "rooms": [], "max_price": None}
        return user_filters_secondary[user_id]


# Функция для создания клавиатуры районов с галочками
def get_districts_kb_with_checks(selected_districts):
    """Создать клавиатуру районов с галочками"""
    keyboard = []
    
    for district_text, district_value in DISTRICTS_MAPPING.items():
        if district_value in selected_districts:
            button_text = f"✅ {district_text.replace('📍 ', '')}"
        else:
            button_text = district_text
        
        keyboard.append([KeyboardButton(text=button_text)])
    
    keyboard.append([KeyboardButton(text="↩️ К фильтрам")])
    
    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True
    )


# Функция для создания клавиатуры комнат с галочками
def get_rooms_kb_with_checks(selected_rooms):
    """Создать клавиатуру комнат с галочками"""
    keyboard = []
    
    for room_text, room_value in ROOMS_MAPPING.items():
        if room_value in selected_rooms:
            button_text = f"✅ {room_text.replace('🏠 ', '')}"
        else:
            button_text = room_text
        
        keyboard.append([KeyboardButton(text=button_text)])
    
    keyboard.append([KeyboardButton(text="↩️ К фильтрам")])
    
    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True
    )


# === ОСНОВНЫЕ КНОПКИ ФИЛЬТРОВ ===

@router.message(F.text == "↩️ К фильтрам")
async def back_to_filters(message: Message, state: FSMContext):
    """Вернуться к основному меню фильтров"""
    await state.clear()
    
    user_id = message.from_user.id
    mode = user_view_mode.get(user_id, "secondary")
    mode_text = "НОВОСТРОЕК" if mode == "new" else "ВТОРИЧНОГО ЖИЛЬЯ"
    
    await message.answer(
        f"⚙️ <b>Фильтры для {mode_text}</b>\n\n"
        "Выберите параметры для фильтрации:",
        reply_markup=filter_main_kb
    )


# === ФИЛЬТР ПО РАЙОНАМ ===

@router.message(F.text == "📍 Районы")
async def select_districts_filter(message: Message, state: FSMContext):
    """Выбор районов для фильтрации"""
    await state.set_state(FilterStates.waiting_for_districts)
    
    user_id = message.from_user.id
    mode = user_view_mode.get(user_id, "secondary")
    
    filters = get_user_filters(user_id, mode)
    current_districts = filters["districts"]
    
    keyboard = get_districts_kb_with_checks(current_districts)
    
    await message.answer(
        "📍 <b>Выберите районы:</b>\n"
        "(можно выбрать несколько, нажмите ещё раз чтобы убрать)",
        reply_markup=keyboard
    )


@router.message(FilterStates.waiting_for_districts)
async def process_district_selection(message: Message, state: FSMContext):
    """Обработка выбора района"""
    user_id = message.from_user.id
    mode = user_view_mode.get(user_id, "secondary")
    
    if message.text == "↩️ К фильтрам":
        await back_to_filters(message, state)
        return
    
    selected_district = None
    selected_district_value = None
    
    for district_text, district_value in DISTRICTS_MAPPING.items():
        if message.text.startswith("✅ ") and message.text[3:] == district_text.replace("📍 ", ""):
            selected_district = district_text
            selected_district_value = district_value
            break
        elif message.text == district_text:
            selected_district = district_text
            selected_district_value = district_value
            break
    
    if not selected_district:
        for district_text, district_value in DISTRICTS_MAPPING.items():
            district_name = district_text.replace("📍 ", "")
            if message.text == f"✅ {district_name}":
                selected_district = district_text
                selected_district_value = district_value
                break
    
    if not selected_district:
        await message.answer("Пожалуйста, используйте кнопки ниже:")
        return
    
    filters = get_user_filters(user_id, mode)
    
    if selected_district_value in filters["districts"]:
        filters["districts"].remove(selected_district_value)
    else:
        filters["districts"].append(selected_district_value)
    
    # Сохраняем обратно
    if mode == "new":
        user_filters_new[user_id] = filters
    else:
        user_filters_secondary[user_id] = filters
    
    keyboard = get_districts_kb_with_checks(filters["districts"])
    
    count = len(filters["districts"])
    if count > 0:
        status_text = f"✅ Выбрано районов: {count}"
    else:
        status_text = "📍 Выберите районы:"
    
    await message.answer(
        f"{status_text}\n"
        "(можно выбрать несколько, нажмите ещё раз чтобы убрать)",
        reply_markup=keyboard
    )


# === ФИЛЬТР ПО КОЛИЧЕСТВУ КОМНАТ ===

@router.message(F.text == "🏠 Количество комнат")
async def select_rooms_filter(message: Message, state: FSMContext):
    """Выбор количества комнат для фильтрации"""
    await state.set_state(FilterStates.waiting_for_rooms)
    
    user_id = message.from_user.id
    mode = user_view_mode.get(user_id, "secondary")
    
    filters = get_user_filters(user_id, mode)
    current_rooms = filters["rooms"]
    
    keyboard = get_rooms_kb_with_checks(current_rooms)
    
    await message.answer(
        "🏠 <b>Выберите количество комнат:</b>\n"
        "(можно выбрать несколько, нажмите ещё раз чтобы убрать)",
        reply_markup=keyboard
    )


@router.message(FilterStates.waiting_for_rooms)
async def process_room_selection(message: Message, state: FSMContext):
    """Обработка выбора количества комнат"""
    user_id = message.from_user.id
    mode = user_view_mode.get(user_id, "secondary")
    
    if message.text == "↩️ К фильтрам":
        await back_to_filters(message, state)
        return
    
    selected_room = None
    selected_room_value = None
    
    for room_text, room_value in ROOMS_MAPPING.items():
        if message.text.startswith("✅ ") and message.text[3:] == room_text.replace("🏠 ", ""):
            selected_room = room_text
            selected_room_value = room_value
            break
        elif message.text == room_text:
            selected_room = room_text
            selected_room_value = room_value
            break
    
    if not selected_room:
        for room_text, room_value in ROOMS_MAPPING.items():
            room_name = room_text.replace("🏠 ", "")
            if message.text == f"✅ {room_name}":
                selected_room = room_text
                selected_room_value = room_value
                break
    
    if not selected_room:
        await message.answer("Пожалуйста, используйте кнопки ниже:")
        return
    
    filters = get_user_filters(user_id, mode)
    
    if selected_room_value in filters["rooms"]:
        filters["rooms"].remove(selected_room_value)
    else:
        filters["rooms"].append(selected_room_value)
    
    if mode == "new":
        user_filters_new[user_id] = filters
    else:
        user_filters_secondary[user_id] = filters
    
    keyboard = get_rooms_kb_with_checks(filters["rooms"])
    
    count = len(filters["rooms"])
    if count > 0:
        status_text = f"✅ Выбрано вариантов: {count}"
    else:
        status_text = "🏠 Выберите количество комнат:"
    
    await message.answer(
        f"{status_text}\n"
        "(можно выбрать несколько, нажмите ещё раз чтобы убрать)",
        reply_markup=keyboard
    )


# === ФИЛЬТР ПО ЦЕНЕ ===

@router.message(F.text == "💰 Цена")
async def select_price_filter(message: Message, state: FSMContext):
    """Ввод максимальной цены для фильтрации"""
    await state.set_state(FilterStates.waiting_for_price)
    
    user_id = message.from_user.id
    mode = user_view_mode.get(user_id, "secondary")
    
    filters = get_user_filters(user_id, mode)
    current_price = filters["max_price"]
    
    if current_price:
        price_text = f"✅ Текущая максимальная цена: {current_price:,} руб."
    else:
        price_text = "💰 Введите максимальную цену в рублях:"
    
    from keyboards.reply import price_filter_kb
    await message.answer(
        f"<b>Фильтр по цене</b>\n\n{price_text}\n\n"
        "Напишите цифрами (например: 5000000):",
        reply_markup=price_filter_kb
    )


@router.message(FilterStates.waiting_for_price)
async def process_price_input(message: Message, state: FSMContext):
    """Обработка ввода цены"""
    user_id = message.from_user.id
    mode = user_view_mode.get(user_id, "secondary")
    
    if message.text == "↩️ К фильтрам":
        await back_to_filters(message, state)
        return
    
    try:
        clean_text = message.text.replace(" ", "").replace(",", "")
        price = int(clean_text)
        
        if price <= 0:
            await message.answer("❌ Цена должна быть больше 0. Введите корректную цену:")
            return
        
        filters = get_user_filters(user_id, mode)
        filters["max_price"] = price
        
        if mode == "new":
            user_filters_new[user_id] = filters
        else:
            user_filters_secondary[user_id] = filters
        
        await message.answer(
            f"<b>Фильтр по цене</b>\n\n"
            f"✅ Максимальная цена установлена: {price:,} руб.\n\n"
            f"Нажмите '↩️ К фильтрам' для возврата.",
            reply_markup=price_filter_kb
        )
    except ValueError:
        await message.answer("❌ Пожалуйста, введите корректную цену (только цифры):")


# === СБРОС ФИЛЬТРОВ ===

@router.message(F.text == "🔄 Сбросить фильтры")
async def reset_filters(message: Message, state: FSMContext):
    """Сбросить все фильтры для текущего режима"""
    user_id = message.from_user.id
    mode = user_view_mode.get(user_id, "secondary")
    
    if mode == "new":
        if user_id in user_filters_new:
            user_filters_new[user_id] = {"districts": [], "rooms": [], "max_price": None}
    else:
        if user_id in user_filters_secondary:
            user_filters_secondary[user_id] = {"districts": [], "rooms": [], "max_price": None}
    
    await state.clear()
    
    mode_text = "НОВОСТРОЕК" if mode == "new" else "ВТОРИЧНОГО ЖИЛЬЯ"
    await message.answer(
        f"✅ <b>Все фильтры для {mode_text} сброшены!</b>\n\n"
        f"Теперь будут показаны все объявления в этой категории.",
        reply_markup=filter_main_kb
    )


# === ПОЛУЧЕНИЕ ОТФИЛЬТРОВАННЫХ ОБЪЯВЛЕНИЙ ===

async def get_filtered_ads_for_user(user_id: int, session: AsyncSession, mode: str = None):
    """Получить отфильтрованные объявления для пользователя с учетом режима просмотра"""
    if mode is None:
        mode = user_view_mode.get(user_id, "secondary")
    
    filters = get_user_filters(user_id, mode)
    
    # Получаем все активные объявления нужного типа
    all_ads = await get_ads_by_property_type(session, mode)
    
    has_filters = any([
        filters["districts"],
        filters["rooms"], 
        filters["max_price"] is not None
    ])
    
    if not has_filters:
        return all_ads
    
    filtered_ads = []
    for ad in all_ads:
        if filters["districts"] and ad.district not in filters["districts"]:
            continue
        
        if filters["rooms"] and ad.rooms not in filters["rooms"]:
            continue
        
        if filters["max_price"] is not None and ad.price > filters["max_price"]:
            continue
        
        filtered_ads.append(ad)
    
    return filtered_ads


# === ПРИМЕНЕНИЕ ФИЛЬТРОВ ===

@router.message(F.text == "✅ Применить фильтры")
async def apply_filters(message: Message, state: FSMContext):
    """Применить выбранные фильтры и показать объявления"""
    user_id = message.from_user.id
    mode = user_view_mode.get(user_id, "secondary")
    
    async for session in get_session():
        # Получаем отфильтрованные объявления
        filtered_ads = await get_filtered_ads_for_user(user_id, session, mode)
        filtered_ids = [ad.id for ad in filtered_ads]
        
        # Получаем все объявления категории
        all_ads = await get_ads_by_property_type(session, mode)
        all_ids = [ad.id for ad in all_ads]
        
        # Сохраняем в глобальные переменные из buyer_handlers
        from handlers.buyer_handlers import user_filtered_ads, user_all_ads, user_view_ads
        
        user_filtered_ads[user_id] = filtered_ids
        user_all_ads[user_id] = all_ids
        
        # ВАЖНО: сначала показываем отфильтрованные, потом остальные
        if filtered_ids:
            # Берем отфильтрованные + остальные (которые не вошли в фильтр)
            other_ids = [ad_id for ad_id in all_ids if ad_id not in filtered_ids]
            user_view_ads[user_id] = filtered_ids + other_ids
        else:
            # Если ничего не нашлось по фильтру, показываем все
            user_view_ads[user_id] = all_ids
        
        filters = get_user_filters(user_id, mode)
        has_filters = any([
            filters["districts"],
            filters["rooms"], 
            filters["max_price"] is not None
        ])
        
        mode_text = "новостройкам" if mode == "new" else "вторичному жилью"
        
        if not has_filters:
            await message.answer(
                f"❌ <b>Не выбрано ни одного фильтра!</b>\n\n"
                f"Будут показаны все объявления по {mode_text}.",
                reply_markup=view_ads_kb
            )
        else:
            filter_text = f"<b>Примененные фильтры к {mode_text}:</b>\n"
            
            if filters["districts"]:
                filter_text += f"📍 Районы: {', '.join(filters['districts'])}\n"
            
            if filters["rooms"]:
                rooms_text = []
                for room in filters["rooms"]:
                    for key, value in ROOMS_MAPPING.items():
                        if value == room:
                            rooms_text.append(key.replace("🏠 ", ""))
                            break
                filter_text += f"🏠 Комнат: {', '.join(rooms_text)}\n"
            
            if filters["max_price"]:
                filter_text += f"💰 Цена до: {filters['max_price']:,} руб.\n"
            
            await message.answer(
                f"✅ <b>Фильтры применены!</b>\n\n{filter_text}\n"
                f"Найдено по фильтру: {len(filtered_ids)}\n"
                f"Всего в категории: {len(all_ids)}",
                reply_markup=view_ads_kb
            )
        
        if not filtered_ads:
            await message.answer(
                f"🔍 <b>По выбранным фильтрам ничего не найдено.</b>\n\n"
                f"Показываю все объявления в категории.",
                reply_markup=view_ads_kb
            )
        
        # Показываем первое объявление (первым будет первое отфильтрованное, если есть)
        from handlers.buyer_handlers import show_ad_by_mode
        first_ad_id = user_view_ads[user_id][0]
        
        await show_ad_by_mode(
            message, 
            first_ad_id, 
            session, 
            edit_message=False, 
            photo_index=0, 
            ad_index=0, 
            mode=mode
        )
    
    await state.clear()


# === ОБРАБОТЧИК ДЛЯ КНОПКИ "ФИЛЬТРЫ" ===

@router.message(F.text == "Фильтры")
async def show_filters(message: Message, state: FSMContext):
    """Показать меню фильтров"""
    await state.clear()
    
    user_id = message.from_user.id
    mode = user_view_mode.get(user_id, "secondary")
    mode_text = "НОВОСТРОЕК" if mode == "new" else "ВТОРИЧНОГО ЖИЛЬЯ"
    
    await message.answer(
        f"⚙️ <b>Фильтры для {mode_text}</b>\n\n"
        "Выберите параметры для фильтрации:",
        reply_markup=filter_main_kb
    )