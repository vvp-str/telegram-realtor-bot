from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import StateFilter, Command
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import update
from database.crud import (
    get_or_create_user, update_user_profile, create_ad, get_user_ads,
    delete_ad, get_ad_by_id, check_user_limits, get_profile_info, update_ad
)
from database.core import get_session
from database.models import User
from states.seller_states import CreateAdStates, EditProfileStates, EditAdStates
from keyboards.reply import (
    seller_kb, back_to_seller_kb, cancel_kb, rooms_kb, districts_kb,
    photos_done_kb, publish_kb, description_kb, edit_profile_kb,
    edit_ad_choice_kb, edit_ad_save_cancel_kb, next_kb, property_type_kb  # Добавлен импорт property_type_kb
)
from keyboards.inline import get_my_ad_keyboard, get_confirmation_keyboard
from utils.ad_card import format_ad_text, get_ad_photos, get_rooms_text
import json
import logging

router = Router()
logger = logging.getLogger(__name__)

# ===== ОБРАБОТКА КНОПОК МЕНЮ ПРОДАВЦА =====

@router.message(F.text == "В меню продавца")
async def back_to_seller_menu(message: Message):
    """Возврат в меню продавца"""
    async for session in get_session():
        profile_info = await get_profile_info(session, message.from_user.id)
    
    status_text = "Продавец" if profile_info.get('user_type') == 'regular' else profile_info.get('user_type_name')
    
    await message.answer(
        f"👤 <b>Меню продавца</b>\n\n"
        f"<b>Статус:</b> {status_text}\n"
        f"<b>Активных объявлений:</b> {profile_info.get('current_ads', 0)} из {profile_info.get('max_ads', 2)}",
        reply_markup=seller_kb
    )

@router.message(F.text == "📝 Создать объявление")
async def start_create_ad(message: Message, state: FSMContext):
    """Начать создание объявления"""
    async for session in get_session():
        # Проверяем лимиты пользователя
        limits = await check_user_limits(session, message.from_user.id)
        
        if not limits["can_create"]:
            await message.answer(
                f"❌ <b>Вы достигли лимита объявлений!</b>\n\n"
                f"У вас уже {limits['current']} из {limits['max']} активных объявлений.\n\n"
                f"Чтобы создать новое объявление, удалите одно из существующих.",
                reply_markup=seller_kb
            )
            return
        
        # Проверяем, заполнен ли профиль
        user = await get_or_create_user(session, message.from_user.id)
        
        missing_fields = []
        if not user.full_name:
            missing_fields.append("полное имя")
        if not user.photo_file_id:
            missing_fields.append("фото")
        
        if missing_fields:
            text = "📝 <b>Заполнение профиля</b>\n\n"
            
            if not user.full_name:
                text += "Укажите ваше полное имя:"
                await message.answer(text, reply_markup=cancel_kb)
                await state.set_state(CreateAdStates.waiting_for_full_name)
            else:
                text += "Отправьте ваше фото для профиля:"
                await message.answer(text, reply_markup=cancel_kb)
                await state.set_state(CreateAdStates.waiting_for_photo)
            
            await state.update_data(user_id=user.id)
            return
        
        # Профиль заполнен, начинаем создание объявления с выбора типа
        await message.answer(
            "🏠 <b>Создание объявления</b>\n\n"
            f"<b>Ваши лимиты:</b>\n"
            f"• Можно создать еще {limits['max'] - limits['current']} объявлений\n"
            f"• Срок размещения: {limits['days']} дней\n\n"
            f"<b>Выберите тип недвижимости:</b>",
            reply_markup=property_type_kb  # Новая клавиатура для выбора типа
        )
        await state.set_state(CreateAdStates.waiting_for_property_type)
        await state.update_data(user_id=user.id)


# ===== НОВЫЙ ОБРАБОТЧИК: ВЫБОР ТИПА НЕДВИЖИМОСТИ =====
@router.message(CreateAdStates.waiting_for_property_type)
async def process_property_type(message: Message, state: FSMContext):
    """Обработка выбора типа недвижимости"""
    if message.text == "Отмена":
        await cancel_handler(message, state)
        return
    
    # Маппинг текста кнопок на значения для БД
    property_mapping = {
        "🏢 Новостройка": "new",
        "🏠 Вторичное жильё": "secondary"
    }
    
    if message.text in property_mapping:
        property_type = property_mapping[message.text]
        await state.update_data(property_type=property_type)
        
        # Переходим к вводу цены
        await message.answer(
            f"✅ Выбрано: {message.text}\n\n"
            f"💰 <b>Укажите цену квартиры</b> (в рублях):",
            reply_markup=cancel_kb
        )
        await state.set_state(CreateAdStates.waiting_for_price)
    else:
        await message.answer(
            "❌ Пожалуйста, выберите тип недвижимости из кнопок ниже:",
            reply_markup=property_type_kb
        )


# ===== FSM ДЛЯ СОЗДАНИЯ ОБЪЯВЛЕНИЯ =====

@router.message(F.text == "Далее")
async def next_to_price(message: Message, state: FSMContext):
    """Переход к вводу цены (если нужно)"""
    current_state = await state.get_state()
    if current_state == CreateAdStates.waiting_for_price:
        await message.answer(
            "Укажите цену квартиры (в рублях):",
            reply_markup=cancel_kb
        )

@router.message(CreateAdStates.waiting_for_full_name)
async def process_full_name(message: Message, state: FSMContext):
    """Обработка полного имени"""
    if message.text == "Отмена":
        await cancel_handler(message, state)
        return
    
    if len(message.text.strip()) < 2:
        await message.answer("❌ Имя слишком короткое. Введите ваше полное имя:", reply_markup=cancel_kb)
        return
    
    await state.update_data(full_name=message.text.strip())
    await state.set_state(CreateAdStates.waiting_for_photo)
    
    await message.answer(
        "Отправьте ваше фото для профиля:",
        reply_markup=cancel_kb
    )

@router.message(CreateAdStates.waiting_for_photo, F.photo)
async def process_photo(message: Message, state: FSMContext):
    """Обработка фото профиля"""
    photo_file_id = message.photo[-1].file_id
    data = await state.get_data()
    
    logger.info(f"Получено фото для пользователя {message.from_user.id}")
    
    async for session in get_session():
        user = await get_or_create_user(session, message.from_user.id)
        
        update_data = {}
        if 'full_name' in data:
            update_data['full_name'] = data['full_name']
        update_data['photo_file_id'] = photo_file_id
        
        if update_data:
            await session.execute(
                update(User)
                .where(User.id == user.id)
                .values(**update_data)
            )
            await session.commit()
        
        logger.info(f"Профиль обновлен: имя={data.get('full_name')}, фото=сохранено")
        
        limits = await check_user_limits(session, message.from_user.id)
    
    await message.answer(
        "✅ Профиль успешно заполнен!\n\n"
        f"<b>Ваши лимиты:</b>\n"
        f"• Можно создать еще {limits['max'] - limits['current']} объявлений\n"
        f"• Срок размещения: {limits['days']} дней\n\n"
        f"<b>Выберите тип недвижимости:</b>",
        reply_markup=property_type_kb  # Сразу переходим к выбору типа
    )
    await state.set_state(CreateAdStates.waiting_for_property_type)
    await state.update_data(user_id=user.id)

@router.message(CreateAdStates.waiting_for_photo)
async def process_photo_wrong(message: Message, state: FSMContext):
    """Неправильный ввод при загрузке фото"""
    if message.text == "Отмена":
        await cancel_handler(message, state)
        return
    
    await message.answer(
        "❌ Пожалуйста, отправьте фото, а не текст.\n"
        "Нажмите на значок скрепки 📎 и выберите фото.",
        reply_markup=cancel_kb
    )

@router.message(CreateAdStates.waiting_for_price)
async def process_price(message: Message, state: FSMContext):
    """Обработка цены"""
    if message.text == "Отмена":
        await cancel_handler(message, state)
        return
    
    try:
        clean_text = message.text.replace(" ", "").replace(",", "")
        price = int(clean_text)
        
        if price <= 0:
            await message.answer("❌ Цена должна быть больше 0. Введите цену:", reply_markup=cancel_kb)
            return
        
        await state.update_data(price=price)
        await state.set_state(CreateAdStates.waiting_for_rooms)
        
        await message.answer(
            "🏠 <b>Выберите количество комнат:</b>",
            reply_markup=rooms_kb
        )
    except ValueError:
        await message.answer("❌ Пожалуйста, введите корректную цену (только цифры):", reply_markup=cancel_kb)

@router.message(CreateAdStates.waiting_for_rooms)
async def process_rooms(message: Message, state: FSMContext):
    """Обработка количества комнат"""
    logger.info(f"Получен текст: {message.text} в состоянии waiting_for_rooms")
    
    if message.text == "Отмена":
        await cancel_handler(message, state)
        return
    
    rooms_mapping = {
        "🏠 1-комнатная,Студия,Евро": 1,
        "🏠 2-комнатная": 2,
        "🏠 3-комнатная": 3,
        "🏠 4+ комнат": 4,
        "🏠 Дом-Участок": 5
    }
    
    if message.text in rooms_mapping:
        rooms = rooms_mapping[message.text]
        await state.update_data(rooms=rooms)
        await state.set_state(CreateAdStates.waiting_for_district)
        
        await message.answer(
            "📍 <b>Выберите район:</b>",
            reply_markup=districts_kb
        )
    else:
        await message.answer(
            "❌ Пожалуйста, выберите количество комнат из кнопок ниже:",
            reply_markup=rooms_kb
        )

@router.message(CreateAdStates.waiting_for_district)
async def process_district(message: Message, state: FSMContext):
    """Обработка района"""
    logger.info(f"Получен текст: {message.text} в состоянии waiting_for_district")
    
    if message.text == "Отмена":
        await cancel_handler(message, state)
        return
    
    districts = ["Центральный", "Левобережный", "Советский", "Коминтерновский",
                 "Ленинский", "Железнодорожный", "Пригород", "Другой район"]
    
    if message.text in districts:
        await state.update_data(district=message.text)
        await state.set_state(CreateAdStates.waiting_for_address)
        
        await message.answer(
            "🏠 <b>Теперь укажите точный адрес квартиры:</b>\n\n"
            "Например: г. Воронеж, ул. Ленина, д. 15, кв. 42\n\n"
            "<i>Можно указать ориентиры: 'рядом с ТЦ Галерея'</i>",
            reply_markup=cancel_kb
        )
    else:
        await message.answer(
            "❌ Пожалуйста, выберите район из кнопок ниже:",
            reply_markup=districts_kb
        )

@router.message(CreateAdStates.waiting_for_address)
async def process_address(message: Message, state: FSMContext):
    """Обработка точного адреса"""
    if message.text == "Отмена":
        await cancel_handler(message, state)
        return
    
    if len(message.text.strip()) < 5:
        await message.answer("❌ Адрес слишком короткий. Пожалуйста, укажите полный адрес:", reply_markup=cancel_kb)
        return
    
    await state.update_data(address=message.text.strip())
    await state.set_state(CreateAdStates.waiting_for_square)
    
    await message.answer(
        "📐 Укажите площадь квартиры (в м²):",
        reply_markup=cancel_kb
    )

@router.message(CreateAdStates.waiting_for_square)
async def process_square(message: Message, state: FSMContext):
    """Обработка площади"""
    if message.text == "Отмена":
        await cancel_handler(message, state)
        return
    
    try:
        clean_text = message.text.replace(",", ".")
        square = float(clean_text)
        if square <= 0:
            raise ValueError
        
        await state.update_data(square=square)
        await state.set_state(CreateAdStates.waiting_for_floor)
        await message.answer("🛗 Укажите этаж:", reply_markup=cancel_kb)
    except:
        await message.answer("❌ Пожалуйста, введите корректную площадь:", reply_markup=cancel_kb)

@router.message(CreateAdStates.waiting_for_floor)
async def process_floor(message: Message, state: FSMContext):
    """Обработка этажа"""
    if message.text == "Отмена":
        await cancel_handler(message, state)
        return
    
    try:
        floor = int(message.text)
        await state.update_data(floor=floor)
        await state.set_state(CreateAdStates.waiting_for_photos)
        
        await message.answer(
            "📷 <b>Загрузите фотографии квартиры</b>\n\n"
            "Отправьте фотографии по одной.\n"
            "Когда закончите, нажмите кнопку 'Готово'.", 
            reply_markup=photos_done_kb
        )
    except:
        await message.answer("❌ Пожалуйста, введите корректный этаж:", reply_markup=cancel_kb)

@router.message(CreateAdStates.waiting_for_photos, F.photo)
async def process_ad_photo_upload(message: Message, state: FSMContext):
    """Обработка загрузки фото для объявления"""
    data = await state.get_data()
    photos = data.get('photos', [])
    
    photo_file_id = message.photo[-1].file_id
    logger.info(f"Получен file_id фото: {photo_file_id}")
    
    photos.append(photo_file_id)
    await state.update_data(photos=photos)
    
    await message.answer(f"✅ Фото {len(photos)} добавлено.", reply_markup=photos_done_kb)

@router.message(CreateAdStates.waiting_for_photos, F.text == "Готово")
async def process_photos_done(message: Message, state: FSMContext):
    """Завершение загрузки фото"""
    data = await state.get_data()
    
    if not data.get('photos'):
        await message.answer(
            "❌ Пожалуйста, отправьте хотя бы одну фотографию.",
            reply_markup=photos_done_kb
        )
        return
    
    await state.set_state(CreateAdStates.waiting_for_description)
    await message.answer(
        "📝 <b>Добавьте описание квартиры:</b>\n\n"
        "Опишите особенности квартиры, ремонт, мебель и т.д.",
        reply_markup=description_kb
    )

@router.message(CreateAdStates.waiting_for_description)
async def process_description(message: Message, state: FSMContext):
    """Обработка описания"""
    if message.text == "Отмена":
        await cancel_handler(message, state)
        return
    
    if not message.text or message.text.strip() == "":
        await message.answer("❌ Описание не может быть пустым. Пожалуйста, добавьте описание:", reply_markup=description_kb)
        return
    
    await state.update_data(description=message.text.strip())
    
    await state.set_state(CreateAdStates.preview)
    await show_preview(message, state)

async def show_preview(message: Message, state: FSMContext):
    """Показать предпросмотр объявления"""
    data = await state.get_data()
    
    async for session in get_session():
        limits = await check_user_limits(session, message.from_user.id)
    
    rooms_mapping_reverse = {
        1: "1-комнатная, Студия, Евро",
        2: "2-комнатная",
        3: "3-комнатная",
        4: "4+ комнат",
        5: "Дом-Участок"
    }
    rooms_text = rooms_mapping_reverse.get(data.get('rooms', 1), "Не указано")
    
    # Определяем текст типа недвижимости
    property_type_text = "🏢 Новостройка" if data.get('property_type') == "new" else "🏠 Вторичное жильё"
    
    text = (
        f"👁‍🗨 <b>ПРЕДПРОСМОТР ОБЪЯВЛЕНИЯ</b>\n\n"
        f"<b>Тип:</b> {property_type_text}\n"
        f"<b>Цена:</b> {data['price']:,} руб.\n"
        f"<b>Комнат:</b> {rooms_text}\n"
        f"<b>Район:</b> {data['district']}\n"
        f"<b>Адрес:</b> {data.get('address', 'Не указан')}\n"
        f"<b>Площадь:</b> {data['square']} м²\n"
        f"<b>Этаж:</b> {data['floor']}\n"
        f"<b>Фото:</b> {len(data.get('photos', []))} шт.\n"
        f"\n<b>Описание:</b>\n{data['description']}"
    )
    
    if data.get('photos'):
        await message.answer_photo(
            photo=data['photos'][0],
            caption=text,
            reply_markup=publish_kb
        )
    else:
        await message.answer(text=text, reply_markup=publish_kb)
        
@router.message(CreateAdStates.preview)
async def handle_publish_decision(message: Message, state: FSMContext):
    """Обработка решения о публикации"""
    if message.text == "✅ Опубликовать":
        await publish_ad(message, state)
    elif message.text == "❌ Не публиковать":
        await cancel_ad_creation(message, state)
    else:
        await show_preview(message, state)

async def publish_ad(message: Message, state: FSMContext):
    """Публикация объявления"""
    data = await state.get_data()
    
    try:
        async for session in get_session():
            limits = await check_user_limits(session, message.from_user.id)
            
            if not limits["can_create"]:
                await message.answer(
                    "❌ Вы достигли лимита объявлений!",
                    reply_markup=seller_kb
                )
                await state.clear()
                return
            
            photos = data.get('photos', [])
            logger.info(f"Исходные фото: {photos}")
            
            valid_photos = []
            for photo in photos:
                if photo and isinstance(photo, str) and len(photo) > 10:
                    valid_photos.append(photo)
                else:
                    logger.warning(f"Отбрасываем некорректное фото: {photo}")
            
            logger.info(f"Валидных фото для сохранения: {len(valid_photos)}")
            
            # Добавляем property_type в данные объявления
            ad_data = {
                'seller_id': data['user_id'],
                'property_type': data.get('property_type', 'secondary'),  # НОВОЕ поле
                'price': data['price'],
                'rooms': data['rooms'],
                'district': data['district'],
                'address': data.get('address', ''),
                'square': data['square'],
                'floor': data['floor'],
                'photos': json.dumps(valid_photos),
                'description': data.get('description', '')
            }
            
            ad = await create_ad(session, ad_data, message.from_user.id)
            
            if ad:
                saved_photos = ad.get_photos_list()
                logger.info(f"Сохраненные фото в БД: {saved_photos}")
                
                status_text = "Продавец" if limits.get('user_type') == 'regular' else limits.get('user_type_name')
                await message.answer(
                    f"✅ <b>Объявление #{ad.id} успешно опубликовано!</b>\n\n"
                    f"Загружено {len(saved_photos)} фото.\n"
                    f"<b>Статус:</b> {status_text}\n"
                    f"<b>Срок размещения:</b> {limits['days']} дней",
                    reply_markup=seller_kb
                )
            else:
                await message.answer(
                    "❌ Не удалось создать объявление.",
                    reply_markup=seller_kb
                )
        
        await state.clear()
    except Exception as e:
        logger.error(f"Ошибка при публикации объявления: {e}")
        await message.answer(
            "❌ Произошла ошибка при публикации объявления. Попробуйте еще раз.",
            reply_markup=seller_kb
        )
        await state.clear()

async def cancel_ad_creation(message: Message, state: FSMContext):
    """Отмена создания объявления"""
    await state.clear()
    await message.answer(
        "❌ Создание объявления отменено.",
        reply_markup=seller_kb
    )

# ===== РЕДАКТИРОВАНИЕ ПРОФИЛЯ =====

@router.message(F.text == "✏️ Изменить профиль")
async def edit_profile_start(message: Message, state: FSMContext):
    """Начать редактирование профиля"""
    async for session in get_session():
        user = await get_or_create_user(session, message.from_user.id)
        
        text = (
            "✏️ <b>Редактирование профиля</b>\n\n"
            f"<b>Текущие данные:</b>\n"
            f"👤 <b>Имя:</b> {user.full_name or 'Не указано'}\n"
            f"📞 <b>Телефон:</b> {user.phone or 'Не указан'}\n"
            f"📷 <b>Фото:</b> {'✅ Загружено' if user.photo_file_id else '❌ Не загружено'}\n"
            f"📝 <b>Описание:</b> {user.description or 'Не указано'}\n\n"
            f"Выберите, что хотите изменить:"
        )
        
        await message.answer(text, reply_markup=edit_profile_kb)
        await state.set_state(EditProfileStates.choosing_field)

@router.message(EditProfileStates.choosing_field)
async def process_edit_profile_choice(message: Message, state: FSMContext):
    """Обработка выбора поля для редактирования"""
    if message.text == "◀️ Назад":
        await state.clear()
        await back_to_seller_menu(message)
        return
    
    if message.text == "👤 Имя":
        await message.answer(
            "Введите ваше полное имя:",
            reply_markup=cancel_kb
        )
        await state.set_state(EditProfileStates.editing_name)
    
    elif message.text == "📞 Телефон":
        await message.answer(
            "📱 <b>Изменение номера телефона</b>\n\n"
            "Введите новый номер телефона в формате 79991234567:",
            reply_markup=cancel_kb
        )
        await state.set_state(EditProfileStates.editing_phone)
    
    elif message.text == "📷 Фото":
        await message.answer(
            "Отправьте новое фото для профиля:",
            reply_markup=cancel_kb
        )
        await state.set_state(EditProfileStates.editing_photo)
    
    elif message.text == "📝 Описание":
        await message.answer(
            "Введите новое описание о себе (до 200 символов):",
            reply_markup=cancel_kb
        )
        await state.set_state(EditProfileStates.editing_description)
    
    else:
        await message.answer("Пожалуйста, выберите пункт из меню:", reply_markup=edit_profile_kb)

@router.message(EditProfileStates.editing_name)
async def process_edit_name(message: Message, state: FSMContext):
    """Обработка редактирования имени"""
    if message.text == "Отмена":
        await state.clear()
        await back_to_seller_menu(message)
        return
    
    if len(message.text.strip()) < 2:
        await message.answer("❌ Имя слишком короткое. Введите корректное имя:", reply_markup=cancel_kb)
        return
    
    new_name = message.text.strip()
    
    async for session in get_session():
        await update_user_profile(session, message.from_user.id, full_name=new_name)
    
    await message.answer(f"✅ Имя изменено на: {new_name}", reply_markup=seller_kb)
    await state.clear()

@router.message(EditProfileStates.editing_phone)
async def process_edit_phone(message: Message, state: FSMContext):
    """Обработка редактирования телефона"""
    if message.text == "Отмена":
        await state.clear()
        await back_to_seller_menu(message)
        return
    
    phone = message.text.strip().replace(" ", "").replace("-", "").replace("(", "").replace(")", "").replace("+", "")
    
    if not (phone.startswith('7') or phone.startswith('8')):
        await message.answer("❌ Номер должен начинаться с 7 или 8", reply_markup=cancel_kb)
        return
    
    if len(phone) != 11:
        await message.answer("❌ Номер должен содержать 11 цифр", reply_markup=cancel_kb)
        return
    
    if phone.startswith('8'):
        phone = '+7' + phone[1:]
    else:
        phone = '+' + phone
    
    async for session in get_session():
        await update_user_profile(session, message.from_user.id, full_name=None, phone=phone)
    
    await message.answer(f"✅ Номер телефона изменен на: {phone}", reply_markup=seller_kb)
    await state.clear()

@router.message(EditProfileStates.editing_photo, F.photo)
async def process_edit_photo(message: Message, state: FSMContext):
    """Обработка редактирования фото"""
    photo_file_id = message.photo[-1].file_id
    
    async for session in get_session():
        await update_user_profile(session, message.from_user.id, full_name=None, photo_file_id=photo_file_id)
    
    await message.answer("✅ Фото профиля обновлено!", reply_markup=seller_kb)
    await state.clear()

@router.message(EditProfileStates.editing_photo)
async def process_edit_photo_wrong(message: Message, state: FSMContext):
    """Неправильный ввод при редактировании фото"""
    if message.text == "Отмена":
        await state.clear()
        await back_to_seller_menu(message)
        return
    
    await message.answer(
        "❌ Пожалуйста, отправьте фото (изображение).",
        reply_markup=cancel_kb
    )

@router.message(EditProfileStates.editing_description)
async def process_edit_description(message: Message, state: FSMContext):
    """Обработка редактирования описания"""
    if message.text == "Отмена":
        await state.clear()
        await back_to_seller_menu(message)
        return
    
    if len(message.text.strip()) < 10:
        await message.answer("❌ Описание слишком короткое. Минимум 10 символов:", reply_markup=cancel_kb)
        return
    
    if len(message.text.strip()) > 200:
        await message.answer(f"❌ Описание слишком длинное. Максимум 200 символов. Сейчас {len(message.text.strip())} символов:", reply_markup=cancel_kb)
        return
    
    new_description = message.text.strip()
    
    async for session in get_session():
        await update_user_profile(session, message.from_user.id, description=new_description)
    
    await message.answer("✅ Описание обновлено!", reply_markup=seller_kb)
    await state.clear()

# ===== ПРОСМОТР МОИХ ОБЪЯВЛЕНИЙ =====

@router.message(F.text == "📋 Мои объявления")
async def show_my_ads(message: Message):
    """Показать объявления пользователя"""
    async for session in get_session():
        ads = await get_user_ads(session, message.from_user.id)
        profile_info = await get_profile_info(session, message.from_user.id)
        
        if not ads:
            status_text = "Продавец" if profile_info.get('user_type') == 'regular' else profile_info.get('user_type_name')
            await message.answer(
                f"📭 <b>У вас пока нет объявлений.</b>\n\n"
                f"<b>Статус:</b> {status_text}\n"
                f"<b>Лимит:</b> {profile_info.get('current_ads', 0)} из {profile_info.get('max_ads', 2)}\n"
                f"<b>Срок размещения:</b> {profile_info.get('days', 30)} дней\n\n"
                f"Нажмите 'Создать объявление' чтобы разместить первое объявление!",
                reply_markup=seller_kb
            )
            return
        
        await message.answer(
            f"📋 <b>Ваши объявления</b> ({len(ads)} из {profile_info.get('max_ads', 2)}):",
            reply_markup=back_to_seller_kb
        )
        
        for ad in ads:
            days_left = ad.days_left()
            text = format_ad_text(ad, show_type=False)
            
            # Добавляем информацию о типе недвижимости
            property_type_text = "🏢 Новостройка" if ad.property_type == "new" else "🏠 Вторичка"
            text = text.replace("🏠 <b>Объявление", f"{property_type_text} <b>Объявление")
            
            text += f"\n\n⏳ <b>Удаление через:</b> {days_left} дн."
            
            photos = get_ad_photos(ad)
            logger.info(f"Объявление #{ad.id}: получено {len(photos)} фото из БД")
            
            keyboard = get_my_ad_keyboard(ad.id)
            
            if photos and len(photos) > 0:
                try:
                    await message.answer_photo(
                        photo=photos[0],
                        caption=text,
                        reply_markup=keyboard
                    )
                    logger.info(f"Фото отправлено для объявления #{ad.id}")
                except Exception as e:
                    logger.error(f"Ошибка отправки фото для объявления #{ad.id}: {e}")
                    await message.answer(
                        text=text,
                        reply_markup=keyboard
                    )
            else:
                await message.answer(
                    text=text,
                    reply_markup=keyboard
                )

# ===== РЕДАКТИРОВАНИЕ ОБЪЯВЛЕНИЯ =====

@router.callback_query(F.data.startswith("edit_ad:"))
async def edit_ad_start(callback: CallbackQuery, state: FSMContext):
    """Начать редактирование объявления"""
    ad_id = int(callback.data.split(":")[1])
    
    async for session in get_session():
        ad = await get_ad_by_id(session, ad_id)
        
        if not ad:
            await callback.answer("Объявление не найдено")
            return
        
        await state.update_data(
            ad_id=ad_id,
            property_type=ad.property_type,
            price=ad.price,
            rooms=ad.rooms,
            district=ad.district,
            address=ad.address,
            square=ad.square,
            floor=ad.floor,
            photos=ad.get_photos_list(),
            description=ad.description
        )
        
        rooms_text = get_rooms_text(ad.rooms)
        property_type_text = "🏢 Новостройка" if ad.property_type == "new" else "🏠 Вторичное жильё"
        
        text = (
            f"✏️ <b>Редактирование объявления #{ad_id}</b>\n\n"
            f"<b>Текущие данные:</b>\n"
            f"<b>Тип:</b> {property_type_text}\n"
            f"💰 <b>Цена:</b> {ad.price:,} руб.\n"
            f"🏠 <b>Комнат:</b> {rooms_text}\n"
            f"📍 <b>Район:</b> {ad.district}\n"
            f"🏠 <b>Адрес:</b> {ad.address or 'Не указан'}\n"
            f"📐 <b>Площадь:</b> {ad.square} м²\n"
            f"🛗 <b>Этаж:</b> {ad.floor}\n"
            f"📷 <b>Фото:</b> {len(ad.get_photos_list())} шт.\n"
            f"📝 <b>Описание:</b> {ad.description[:50]}...\n\n"
            f"Выберите, что хотите изменить:"
        )
        
        await callback.message.answer(text, reply_markup=edit_ad_choice_kb)
        await state.set_state(EditAdStates.choosing_field)
    
    await callback.answer()

@router.message(EditAdStates.choosing_field)
async def process_edit_ad_choice(message: Message, state: FSMContext):
    """Обработка выбора поля для редактирования"""
    if message.text == "◀️ Назад к объявлениям":
        await state.clear()
        await show_my_ads(message)
        return
    
    if message.text == "✅ Сохранить":
        await save_ad_changes(message, state)
        return
    
    field_mapping = {
        "💰 Цена": ("price", "Введите новую цену (в рублях):", "waiting_for_price"),
        "🏠 Количество комнат": ("rooms", "Выберите количество комнат:", "waiting_for_rooms"),
        "📍 Район": ("district", "Выберите район:", "waiting_for_district"),
        "🏠 Адрес": ("address", "Введите новый адрес:", "waiting_for_address"),
        "📐 Площадь": ("square", "Введите новую площадь (в м²):", "waiting_for_square"),
        "🛗 Этаж": ("floor", "Введите новый этаж:", "waiting_for_floor"),
        "📷 Фото": ("photos", "Отправьте новые фотографии (можно несколько, по одной). Когда закончите, нажмите 'Готово':", "waiting_for_photos"),
        "📝 Описание": ("description", "Введите новое описание:", "waiting_for_description"),
    }
    
    if message.text in field_mapping:
        field, prompt, state_name = field_mapping[message.text]
        await state.update_data(editing_field=field)
        
        if field == "rooms":
            await message.answer(prompt, reply_markup=rooms_kb)
        elif field == "district":
            await message.answer(prompt, reply_markup=districts_kb)
        elif field == "photos":
            await state.update_data(new_photos=[])
            await message.answer(prompt, reply_markup=photos_done_kb)
            await state.set_state(EditAdStates.editing_photos)
            return
        else:
            await message.answer(prompt, reply_markup=edit_ad_save_cancel_kb)
        
        state_map = {
            "waiting_for_price": EditAdStates.editing_price,
            "waiting_for_rooms": EditAdStates.editing_rooms,
            "waiting_for_district": EditAdStates.editing_district,
            "waiting_for_address": EditAdStates.editing_address,
            "waiting_for_square": EditAdStates.editing_square,
            "waiting_for_floor": EditAdStates.editing_floor,
            "waiting_for_description": EditAdStates.editing_description,
        }
        await state.set_state(state_map[state_name])
    else:
        await message.answer("Пожалуйста, выберите пункт из меню:", reply_markup=edit_ad_choice_kb)

@router.message(EditAdStates.editing_price)
async def process_edit_price(message: Message, state: FSMContext):
    """Обработка редактирования цены"""
    if message.text == "❌ Отмена":
        await state.set_state(EditAdStates.choosing_field)
        await message.answer("Выберите, что хотите изменить:", reply_markup=edit_ad_choice_kb)
        return
    
    try:
        clean_text = message.text.replace(" ", "").replace(",", "")
        price = int(clean_text)
        
        if price <= 0:
            await message.answer("❌ Цена должна быть больше 0. Введите цену:", reply_markup=edit_ad_save_cancel_kb)
            return
        
        await state.update_data(price=price)
        await message.answer(f"✅ Цена изменена на {price:,} руб.\n\nМожете продолжить редактирование или нажмите '✅ Сохранить' для завершения.", reply_markup=edit_ad_choice_kb)
        await state.set_state(EditAdStates.choosing_field)
    except ValueError:
        await message.answer("❌ Пожалуйста, введите корректную цену:", reply_markup=edit_ad_save_cancel_kb)

@router.message(EditAdStates.editing_rooms)
async def process_edit_rooms(message: Message, state: FSMContext):
    """Обработка редактирования количества комнат"""
    if message.text == "❌ Отмена":
        await state.set_state(EditAdStates.choosing_field)
        await message.answer("Выберите, что хотите изменить:", reply_markup=edit_ad_choice_kb)
        return
    
    rooms_mapping = {
        "🏠 1-комнатная,Студия,Евро": 1,
        "🏠 2-комнатная": 2,
        "🏠 3-комнатная": 3,
        "🏠 4+ комнат": 4,
        "🏠 Дом-Участок": 5
    }
    
    if message.text in rooms_mapping:
        rooms = rooms_mapping[message.text]
        await state.update_data(rooms=rooms)
        await message.answer(f"✅ Количество комнат изменено на {message.text}\n\nМожете продолжить редактирование или нажмите '✅ Сохранить' для завершения.", reply_markup=edit_ad_choice_kb)
        await state.set_state(EditAdStates.choosing_field)
    else:
        await message.answer("❌ Пожалуйста, выберите из кнопок:", reply_markup=rooms_kb)

@router.message(EditAdStates.editing_district)
async def process_edit_district(message: Message, state: FSMContext):
    """Обработка редактирования района"""
    if message.text == "❌ Отмена":
        await state.set_state(EditAdStates.choosing_field)
        await message.answer("Выберите, что хотите изменить:", reply_markup=edit_ad_choice_kb)
        return
    
    districts = ["Центральный", "Левобережный", "Советский", "Коминтерновский",
                 "Ленинский", "Железнодорожный", "Пригород", "Другой район"]
    
    if message.text in districts:
        await state.update_data(district=message.text)
        await message.answer(f"✅ Район изменен на {message.text}\n\nМожете продолжить редактирование или нажмите '✅ Сохранить' для завершения.", reply_markup=edit_ad_choice_kb)
        await state.set_state(EditAdStates.choosing_field)
    else:
        await message.answer("❌ Пожалуйста, выберите из кнопок:", reply_markup=districts_kb)

@router.message(EditAdStates.editing_address)
async def process_edit_address(message: Message, state: FSMContext):
    """Обработка редактирования адреса"""
    if message.text == "❌ Отмена":
        await state.set_state(EditAdStates.choosing_field)
        await message.answer("Выберите, что хотите изменить:", reply_markup=edit_ad_choice_kb)
        return
    
    if len(message.text.strip()) < 5:
        await message.answer("❌ Адрес слишком короткий. Введите полный адрес:", reply_markup=edit_ad_save_cancel_kb)
        return
    
    await state.update_data(address=message.text.strip())
    await message.answer(f"✅ Адрес изменен\n\nМожете продолжить редактирование или нажмите '✅ Сохранить' для завершения.", reply_markup=edit_ad_choice_kb)
    await state.set_state(EditAdStates.choosing_field)

@router.message(EditAdStates.editing_square)
async def process_edit_square(message: Message, state: FSMContext):
    """Обработка редактирования площади"""
    if message.text == "❌ Отмена":
        await state.set_state(EditAdStates.choosing_field)
        await message.answer("Выберите, что хотите изменить:", reply_markup=edit_ad_choice_kb)
        return
    
    try:
        clean_text = message.text.replace(",", ".")
        square = float(clean_text)
        if square <= 0:
            raise ValueError
        
        await state.update_data(square=square)
        await message.answer(f"✅ Площадь изменена на {square} м²\n\nМожете продолжить редактирование или нажмите '✅ Сохранить' для завершения.", reply_markup=edit_ad_choice_kb)
        await state.set_state(EditAdStates.choosing_field)
    except:
        await message.answer("❌ Введите корректную площадь:", reply_markup=edit_ad_save_cancel_kb)

@router.message(EditAdStates.editing_floor)
async def process_edit_floor(message: Message, state: FSMContext):
    """Обработка редактирования этажа"""
    if message.text == "❌ Отмена":
        await state.set_state(EditAdStates.choosing_field)
        await message.answer("Выберите, что хотите изменить:", reply_markup=edit_ad_choice_kb)
        return
    
    try:
        floor = int(message.text)
        await state.update_data(floor=floor)
        await message.answer(f"✅ Этаж изменен на {floor}\n\nМожете продолжить редактирование или нажмите '✅ Сохранить' для завершения.", reply_markup=edit_ad_choice_kb)
        await state.set_state(EditAdStates.choosing_field)
    except:
        await message.answer("❌ Введите корректный этаж:", reply_markup=edit_ad_save_cancel_kb)

@router.message(EditAdStates.editing_photos, F.photo)
async def process_edit_photos_upload(message: Message, state: FSMContext):
    """Обработка загрузки новых фото"""
    data = await state.get_data()
    new_photos = data.get('new_photos', [])
    
    new_photos.append(message.photo[-1].file_id)
    await state.update_data(new_photos=new_photos)
    
    await message.answer(f"✅ Фото {len(new_photos)} добавлено. Отправьте еще или нажмите 'Готово'.", reply_markup=photos_done_kb)

@router.message(EditAdStates.editing_photos, F.text == "Готово")
async def process_edit_photos_done(message: Message, state: FSMContext):
    """Завершение загрузки фото"""
    data = await state.get_data()
    new_photos = data.get('new_photos', [])
    
    if not new_photos:
        await message.answer("❌ Добавьте хотя бы одно фото или нажмите 'Отмена'", reply_markup=photos_done_kb)
        return
    
    await state.update_data(photos=new_photos)
    await message.answer(f"✅ Фото обновлены ({len(new_photos)} шт.)\n\nМожете продолжить редактирование или нажмите '✅ Сохранить' для завершения.", reply_markup=edit_ad_choice_kb)
    await state.set_state(EditAdStates.choosing_field)

@router.message(EditAdStates.editing_description)
async def process_edit_description(message: Message, state: FSMContext):
    """Обработка редактирования описания"""
    if message.text == "❌ Отмена":
        await state.set_state(EditAdStates.choosing_field)
        await message.answer("Выберите, что хотите изменить:", reply_markup=edit_ad_choice_kb)
        return
    
    if not message.text or message.text.strip() == "":
        await message.answer("❌ Описание не может быть пустым. Введите описание:", reply_markup=edit_ad_save_cancel_kb)
        return
    
    await state.update_data(description=message.text.strip())
    await message.answer(f"✅ Описание обновлено\n\nМожете продолжить редактирование или нажмите '✅ Сохранить' для завершения.", reply_markup=edit_ad_choice_kb)
    await state.set_state(EditAdStates.choosing_field)

async def save_ad_changes(message: Message, state: FSMContext):
    """Сохранить изменения объявления"""
    data = await state.get_data()
    ad_id = data.get('ad_id')
    
    if not ad_id:
        await message.answer("❌ Ошибка: не найден ID объявления")
        await state.clear()
        return
    
    update_data = {}
    fields = ['price', 'rooms', 'district', 'address', 'square', 'floor', 'description']
    
    for field in fields:
        if field in data and data[field] is not None:
            if field == 'description' and data[field] == "":
                continue
            update_data[field] = data[field]
    
    if 'new_photos' in data and data['new_photos']:
        valid_photos = [p for p in data['new_photos'] if p and isinstance(p, str) and len(p) > 10]
        update_data['photos'] = json.dumps(valid_photos)
    
    if not update_data:
        await message.answer("❌ Нет изменений для сохранения")
        await state.clear()
        await show_my_ads(message)
        return
    
    async for session in get_session():
        success = await update_ad(session, ad_id, message.from_user.id, update_data)
        
        if success:
            await message.answer("✅ Изменения сохранены!", reply_markup=seller_kb)
        else:
            await message.answer("❌ Не удалось сохранить изменения", reply_markup=seller_kb)
    
    await state.clear()

# ===== ОБРАБОТКА ОТМЕНЫ =====

@router.message(StateFilter("*"), F.text == "Отмена")
async def cancel_handler(message: Message, state: FSMContext):
    """Обработка отмены в любом состоянии"""
    current_state = await state.get_state()
    if current_state is not None:
        await state.clear()
    await message.answer(
        "❌ Действие отменено.",
        reply_markup=seller_kb
    )

# ===== УДАЛЕНИЕ ОБЪЯВЛЕНИЙ =====

@router.callback_query(F.data.startswith("delete_my_ad:"))
async def delete_my_ad_handler(callback: CallbackQuery):
    """Обработка удаления объявления"""
    ad_id = int(callback.data.split(":")[1])
    
    keyboard = get_confirmation_keyboard(ad_id)
    
    if callback.message.photo:
        await callback.message.edit_caption(
            caption=f"❓ <b>Вы уверены, что хотите удалить объявление #{ad_id}?</b>",
            reply_markup=keyboard
        )
    else:
        await callback.message.edit_text(
            text=f"❓ <b>Вы уверены, что хотите удалить объявление #{ad_id}?</b>",
            reply_markup=keyboard
        )
    await callback.answer()

@router.callback_query(F.data.startswith("confirm_delete:"))
async def confirm_delete_handler(callback: CallbackQuery):
    """Подтверждение удаления"""
    ad_id = int(callback.data.split(":")[1])
    
    async for session in get_session():
        success = await delete_ad(session, ad_id, callback.from_user.id)
        
        if success:
            if callback.message.photo:
                await callback.message.edit_caption(
                    caption=f"✅ Объявление #{ad_id} удалено."
                )
            else:
                await callback.message.edit_text(
                    text=f"✅ Объявление #{ad_id} удалено."
                )
            await callback.answer("Объявление удалено")
        else:
            await callback.answer("❌ Не удалось удалить объявление")

@router.callback_query(F.data == "cancel_delete")
async def cancel_delete_handler(callback: CallbackQuery):
    """Отмена удаления"""
    await callback.message.delete()
    await callback.answer("Удаление отменено")