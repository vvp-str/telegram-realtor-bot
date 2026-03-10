from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, FSInputFile
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from database.core import get_session
from database.crud import (
    get_or_create_user, save_user_phone, get_profile_info,
    check_realtor_application_status
)
from states.registration_states import RegistrationStates
from states.realtor_states import RealtorApplicationStates
from keyboards.reply import (
    main_kb, main_without_realtor_kb, main_realtor_kb, view_ads_kb, seller_kb,
    realtor_application_kb, cancel_kb, mortgage_kb
)
from utils.file_worker import load_agency_contacts
import os

router = Router()

# Создаем клавиатуру для запроса номера
phone_kb = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(
                text="📱 Поделиться номером телефона",
                request_contact=True
            )
        ]
    ],
    resize_keyboard=True,
    one_time_keyboard=True
)

# Путь к фото агентства по умолчанию
AGENCY_PHOTO_PATH = "agency_photo.jpg"

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    """Команда /start с проверкой регистрации"""
    async for session in get_session():
        user = await get_or_create_user(session, message.from_user.id)
        
        if user.phone:
            if user.is_realtor:
                kb = main_realtor_kb
            else:
                app_status = await check_realtor_application_status(session, message.from_user.id)
                if app_status.get('exists') and app_status.get('status') == 'pending':
                    kb = main_without_realtor_kb
                else:
                    kb = main_kb
            
            await message.answer(
                "🏠 <b>Добро пожаловать в бот недвижимости!</b>\n\n"
                "Выберите действие ниже:",
                reply_markup=kb
            )
        else:
            await state.set_state(RegistrationStates.waiting_for_phone)
            await message.answer(
                "📱 <b>Регистрация в боте недвижимости</b>\n\n"
                "Для начала работы необходимо подтвердить ваш номер телефона.\n\n"
                "Это нужно для:\n"
                "• 📞 Связи с продавцами/покупателями\n"
                "• 🔐 Защиты от мошенников\n"
                "• 📨 Получения уведомлений\n\n"
                "<i>Нажмите кнопку ниже чтобы поделиться номером:</i>",
                reply_markup=phone_kb
            )

@router.message(RegistrationStates.waiting_for_phone, F.contact)
async def process_contact_registration(message: Message, state: FSMContext):
    """Обработка контакта при регистрации"""
    contact = message.contact
    
    if contact.user_id == message.from_user.id:
        phone_number = contact.phone_number
        
        if phone_number.startswith('8'):
            phone_number = '+7' + phone_number[1:]
        elif phone_number.startswith('7'):
            phone_number = '+' + phone_number
        
        async for session in get_session():
            await save_user_phone(session, message.from_user.id, phone_number)
        
        await state.clear()
        
        await message.answer(
            f"✅ <b>Регистрация завершена!</b>\n\n"
            f"Номер телефона: {phone_number}\n\n"
            f"🏠 <b>Добро пожаловать в бот недвижимости!</b>\n\n"
            f"Выберите действие ниже:",
            reply_markup=main_kb
        )
    else:
        await message.answer(
            "❌ <b>Вы отправили не свой номер телефона!</b>\n\n"
            "Пожалуйста, поделитесь своим номером телефона.",
            reply_markup=phone_kb
        )

@router.message(RegistrationStates.waiting_for_phone)
async def wrong_input_during_registration(message: Message):
    """Неправильный ввод во время регистрации"""
    await message.answer(
        "📱 <b>Пожалуйста, используйте кнопку ниже</b>\n\n"
        "Нажмите '📱 Поделиться номером телефона' для регистрации.",
        reply_markup=phone_kb
    )

@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "📋 <b>Доступные команды:</b>\n\n"
        "/start - Главное меню\n"
        "/help - Эта справка\n"
        "/cancel - Отменить текущее действие\n\n"
        "<b>Для продавцов:</b>\n"
        "• До 2 активных объявлений\n"
        "• Срок размещения: 30 дней\n\n"
        "<b>Для риелторов:</b>\n"
        "• До 5 активных объявлений\n"
        "• Срок размещения: 60 дней\n"
        "• Требуется подтверждение\n\n"
        "Используйте кнопки для навигации."
    )

@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state == RegistrationStates.waiting_for_phone:
        await state.clear()
        await message.answer(
            "❌ Регистрация отменена.\n"
            "Без номера телефона функционал бота будет ограничен.\n\n"
            "Для регистрации нажмите /start",
            reply_markup=ReplyKeyboardMarkup(
                keyboard=[[KeyboardButton(text="/start")]],
                resize_keyboard=True
            )
        )
    else:
        await state.clear()
        await message.answer(
            "❌ Текущее действие отменено.",
            reply_markup=main_kb
        )

@router.message(F.text == "В меню")
async def back_to_main_menu(message: Message, state: FSMContext):
    """Возврат в главное меню"""
    await state.clear()
    
    # Очищаем данные режима просмотра если они были
    from handlers.buyer_handlers import user_view_mode, user_view_ads, user_filtered_ads, user_all_ads
    user_id = message.from_user.id
    if user_id in user_view_mode:
        del user_view_mode[user_id]
    if user_id in user_view_ads:
        del user_view_ads[user_id]
    if user_id in user_filtered_ads:
        del user_filtered_ads[user_id]
    if user_id in user_all_ads:
        del user_all_ads[user_id]
    
    async for session in get_session():
        profile_info = await get_profile_info(session, message.from_user.id)
    
    # Выбираем правильную клавиатуру в зависимости от статуса
    if profile_info.get('is_realtor'):
        kb = main_realtor_kb
    else:
        async for session in get_session():
            app_status = await check_realtor_application_status(session, message.from_user.id)
        if app_status.get('exists') and app_status.get('status') == 'pending':
            kb = main_without_realtor_kb
        else:
            kb = main_kb
    
    await message.answer(
        "📌 <b>Главное меню</b>",
        reply_markup=kb
    )

# ===== ОБРАБОТЧИКИ ДЛЯ НОВЫХ КНОПОК =====

@router.message(F.text == "👤 Частный продавец")
async def start_seller_mode(message: Message):
    """Начало работы частного продавца"""
    async for session in get_session():
        profile_info = await get_profile_info(session, message.from_user.id)
    
    status_text = "Продавец" if not profile_info.get('is_realtor') else "Риелтор"
    
    await message.answer(
        "👤 <b>Режим частного продавца</b>\n\n"
        f"<b>Статус:</b> {status_text}\n"
        f"<b>Активных объявлений:</b> {profile_info.get('current_ads', 0)} из {profile_info.get('max_ads', 2)}\n"
        f"<b>Срок размещения:</b> {profile_info.get('days', 30)} дней\n\n"
        "Выберите действие:",
        reply_markup=seller_kb
    )

@router.message(F.text == "👤 Риэлтор")
async def start_realtor_mode(message: Message, state: FSMContext):
    """Начало работы риелтора"""
    async for session in get_session():
        profile_info = await get_profile_info(session, message.from_user.id)
        
        if profile_info.get('is_realtor'):
            await message.answer(
                "👤 <b>Ваш профиль риелтора</b>\n\n"
                f"<b>Имя:</b> {profile_info.get('full_name', 'Не указано')}\n"
                f"<b>Телефон:</b> {profile_info.get('phone', 'Не указан')}\n"
                f"<b>Описание:</b> {profile_info.get('description', 'Не указано')}\n\n"
                f"<b>Статус:</b> Риелтор\n"
                f"<b>Активных объявлений:</b> {profile_info.get('current_ads', 0)} из {profile_info.get('max_ads', 5)}\n"
                f"<b>Срок размещения:</b> {profile_info.get('days', 60)} дней\n\n"
                "Выберите действие:",
                reply_markup=seller_kb
            )
            return
        
        app_status = await check_realtor_application_status(session, message.from_user.id)
        
        if app_status.get('exists'):
            if app_status['status'] == 'pending':
                await message.answer(
                    "⏳ <b>Заявка на рассмотрении</b>\n\n"
                    "Ваша заявка на статус риелтора уже отправлена и находится на рассмотрении.\n"
                    "Мы уведомим вас, когда она будет обработана.",
                    reply_markup=main_without_realtor_kb
                )
            elif app_status['status'] == 'rejected':
                await message.answer(
                    "❌ <b>Заявка отклонена</b>\n\n"
                    "К сожалению, ваша заявка на статус риелтора была отклонена.\n"
                    "Вы можете подать заявку повторно.",
                    reply_markup=realtor_application_kb
                )
        else:
            await message.answer(
                "👤 <b>Стать риелтором</b>\n\n"
                "Для получения статуса риелтора необходимо подать заявку.\n\n"
                "🔹 <b>Преимущества риелтора:</b>\n"
                "• До 5 активных объявлений\n"
                "• Срок размещения: 60 дней\n"
                "• Бесплатно\n\n"
                "После подачи заявки она будет рассмотрена администратором.",
                reply_markup=realtor_application_kb
            )

@router.message(F.text == "📝 Подать заявку")
async def start_realtor_application(message: Message, state: FSMContext):
    """Начать подачу заявки на риелтора"""
    async for session in get_session():
        user = await get_or_create_user(session, message.from_user.id)
        
        if not user.full_name or not user.photo_file_id or not user.description:
            missing_fields = []
            if not user.full_name:
                missing_fields.append("полное имя")
            if not user.photo_file_id:
                missing_fields.append("фото (обязательно ваше личное фото)")
            if not user.description:
                missing_fields.append("описание о себе")
            
            text = "📝 <b>Заполнение профиля для заявки</b>\n\n"
            
            if not user.full_name:
                text += "Укажите ваше полное имя:"
                await message.answer(text, reply_markup=cancel_kb)
                await state.set_state(RealtorApplicationStates.waiting_for_full_name)
            elif not user.photo_file_id:
                text += "Отправьте ваше личное фото для профиля (обязательно ваше фото, не агентства):"
                await message.answer(text, reply_markup=cancel_kb)
                await state.set_state(RealtorApplicationStates.waiting_for_photo)
            elif not user.description:
                text += "Напишите краткое описание о себе (до 200 символов):"
                await message.answer(text, reply_markup=cancel_kb)
                await state.set_state(RealtorApplicationStates.waiting_for_description)
            
            await state.update_data(user_id=user.id)
            return
        
        await submit_realtor_application(message, state, user)

async def submit_realtor_application(message: Message, state: FSMContext, user):
    """Подача заявки на риелтора"""
    from database.crud import create_realtor_application
    
    async for session in get_session():
        application = await create_realtor_application(
            session,
            message.from_user.id,
            user.full_name,
            user.phone,
            user.photo_file_id,
            user.description
        )
        
        if application:
            await message.answer(
                "✅ <b>Заявка успешно отправлена!</b>\n\n"
                "Ваша заявка на статус риелтора принята и находится на рассмотрении.\n"
                "Мы уведомим вас, когда она будет обработана.\n\n"
                "Обычно рассмотрение занимает не более 24 часов.",
                reply_markup=main_without_realtor_kb
            )
        else:
            from database.crud import check_realtor_application_status
            status = await check_realtor_application_status(session, message.from_user.id)
            
            if status.get('exists') and status['status'] == 'pending':
                await message.answer(
                    "⏳ <b>Заявка уже на рассмотрении</b>\n\n"
                    "Вы уже отправили заявку на статус риелтора. Ожидайте решения администратора.",
                    reply_markup=main_without_realtor_kb
                )
            elif status.get('exists') and status['status'] == 'approved':
                await message.answer(
                    "✅ <b>Вы уже являетесь риелтором</b>",
                    reply_markup=main_realtor_kb
                )
            else:
                await message.answer(
                    "❌ Произошла ошибка при подаче заявки. Попробуйте позже.",
                    reply_markup=main_kb
                )
    
    await state.clear()

@router.message(F.text == "👤 Мой профиль")
async def show_my_profile(message: Message):
    """Показать профиль риелтора"""
    async for session in get_session():
        profile_info = await get_profile_info(session, message.from_user.id)
        
        if not profile_info.get('is_realtor'):
            await message.answer(
                "❌ Этот раздел доступен только для риелторов.",
                reply_markup=main_kb
            )
            return
        
        text = (
            f"👤 <b>Ваш профиль риелтора</b>\n\n"
            f"<b>Имя:</b> {profile_info.get('full_name', 'Не указано')}\n"
            f"📞 <b>Телефон:</b> {profile_info.get('phone', 'Не указан')}\n"
            f"📝 <b>Описание:</b>\n{profile_info.get('description', 'Не указано')}\n\n"
            f"<b>Статус:</b> Риелтор\n"
            f"<b>Активных объявлений:</b> {profile_info.get('current_ads', 0)} из {profile_info.get('max_ads', 5)}\n"
            f"<b>Срок размещения:</b> {profile_info.get('days', 60)} дней"
        )
        
        if profile_info.get('photo_file_id'):
            try:
                await message.answer_photo(
                    photo=profile_info['photo_file_id'],
                    caption=text,
                    reply_markup=seller_kb
                )
                return
            except:
                pass
        
        await message.answer(text=text, reply_markup=seller_kb)

# ===== ИСПРАВЛЕННЫЙ ОБРАБОТЧИК ДЛЯ КНОПКИ "🏢 Агентство недвижимости Этажи" =====
@router.message(F.text == "🏢 Агентство недвижимости Этажи")
async def agency_contacts(message: Message):
    """Показать информацию об агентстве недвижимости"""
    contacts = load_agency_contacts()
    
    text = (
        f"🏢 <b>Агентство недвижимости Этажи</b>\n\n"
        f"{contacts.get('description', 'Профессиональное агентство недвижимости')}\n\n"
        f"📞 <b>Телефон:</b> {contacts['phone']}\n"
        f"📧 <b>Email:</b> {contacts['email']}\n"
        f"📍 <b>Адрес:</b> {contacts.get('address', 'Не указан')}\n\n"
        f"🕒 <b>Режим работы:</b> {contacts.get('work_hours', 'Пн-Пт 9:00-20:00, Сб-Вс 10:00-18:00')}\n\n"
        f"<i>По всем вопросам обращайтесь в агентство</i>"
    )
    
    photo_file_id = contacts.get('photo_file_id')
    
    # Определяем правильную клавиатуру для возврата
    async for session in get_session():
        profile_info = await get_profile_info(session, message.from_user.id)
    
    if profile_info.get('is_realtor'):
        return_kb = main_realtor_kb
    else:
        async for session in get_session():
            app_status = await check_realtor_application_status(session, message.from_user.id)
        if app_status.get('exists') and app_status.get('status') == 'pending':
            return_kb = main_without_realtor_kb
        else:
            return_kb = main_kb
    
    if photo_file_id and photo_file_id.strip():
        try:
            await message.answer_photo(
                photo=photo_file_id,
                caption=text,
                reply_markup=return_kb
            )
            return
        except:
            pass
    
    if os.path.exists(AGENCY_PHOTO_PATH):
        try:
            photo = FSInputFile(AGENCY_PHOTO_PATH)
            await message.answer_photo(
                photo=photo,
                caption=text,
                reply_markup=return_kb
            )
            return
        except:
            pass
    
    await message.answer(text=text, reply_markup=return_kb)

# ===== НОВЫЙ ОБРАБОТЧИК ДЛЯ КНОПКИ "🏦 Ипотека" =====
@router.message(F.text == "🏦 Ипотека")
async def mortgage_info(message: Message, state: FSMContext):
    """Показать меню ипотеки"""
    await state.clear()
    
    from keyboards.reply import mortgage_kb
    await message.answer(
        "🏦 <b>Ипотечное кредитование</b>\n\n"
        "Выберите тип ипотеки, который вас интересует.\n\n"
        "После выбора вы оставите заявку, и наш специалист свяжется с вами в течение суток.",
        reply_markup=mortgage_kb
    )

# ===== ОБРАБОТЧИК ДЛЯ КНОПКИ "Фильтры" =====
@router.message(F.text == "Фильтры")
async def show_filters(message: Message, state: FSMContext):
    """Показать меню фильтров"""
    await state.clear()
    
    from handlers.buyer_handlers import user_view_mode
    user_id = message.from_user.id
    mode = user_view_mode.get(user_id, "secondary")
    mode_text = "НОВОСТРОЕК" if mode == "new" else "ВТОРИЧНОГО ЖИЛЬЯ"
    
    from keyboards.reply import filter_main_kb
    await message.answer(
        f"⚙️ <b>Фильтры для {mode_text}</b>\n\n"
        "Выберите параметры для фильтрации:",
        reply_markup=filter_main_kb
    )

# ===== ОБРАБОТЧИКИ ДЛЯ СОСТОЯНИЙ ЗАЯВКИ НА РИЕЛТОРА =====

@router.message(RealtorApplicationStates.waiting_for_full_name)
async def process_application_full_name(message: Message, state: FSMContext):
    """Обработка полного имени для заявки"""
    if message.text == "Отмена":
        await state.clear()
        await back_to_main_menu(message, state)
        return
    
    if len(message.text.strip()) < 2:
        await message.answer("❌ Имя слишком короткое. Введите ваше полное имя:", reply_markup=cancel_kb)
        return
    
    await state.update_data(full_name=message.text.strip())
    await state.set_state(RealtorApplicationStates.waiting_for_photo)
    
    await message.answer(
        "Отправьте ваше личное фото для профиля (обязательно ваше фото, не агентства):",
        reply_markup=cancel_kb
    )

@router.message(RealtorApplicationStates.waiting_for_photo, F.photo)
async def process_application_photo(message: Message, state: FSMContext):
    """Обработка фото для заявки"""
    photo_file_id = message.photo[-1].file_id
    data = await state.get_data()
    
    await state.update_data(photo_file_id=photo_file_id)
    await state.set_state(RealtorApplicationStates.waiting_for_description)
    
    await message.answer(
        "Напишите краткое описание о себе (до 200 символов):",
        reply_markup=cancel_kb
    )

@router.message(RealtorApplicationStates.waiting_for_photo)
async def process_application_photo_wrong(message: Message, state: FSMContext):
    """Неправильный ввод при загрузке фото"""
    if message.text == "Отмена":
        await state.clear()
        await back_to_main_menu(message, state)
        return
    
    await message.answer(
        "❌ Пожалуйста, отправьте фото, а не текст.\n"
        "Отправьте ваше личное фото для профиля:",
        reply_markup=cancel_kb
    )

@router.message(RealtorApplicationStates.waiting_for_description)
async def process_application_description(message: Message, state: FSMContext):
    """Обработка описания для заявки"""
    if message.text == "Отмена":
        await state.clear()
        await back_to_main_menu(message, state)
        return
    
    if len(message.text.strip()) < 10:
        await message.answer("❌ Описание слишком короткое. Напишите хотя бы 10 символов:", reply_markup=cancel_kb)
        return
    
    if len(message.text.strip()) > 200:
        await message.answer(f"❌ Описание слишком длинное. Максимум 200 символов. Сейчас {len(message.text.strip())} символов:", reply_markup=cancel_kb)
        return
    
    description = message.text.strip()
    data = await state.get_data()
    
    async for session in get_session():
        user = await get_or_create_user(session, message.from_user.id)
        
        from database.crud import update_user_profile
        await update_user_profile(
            session,
            message.from_user.id,
            full_name=data.get('full_name'),
            photo_file_id=data.get('photo_file_id'),
            description=description
        )
        
        await submit_realtor_application(message, state, user)