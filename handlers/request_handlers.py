from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from database.crud import get_ad_by_id, get_or_create_user, create_request
from database.core import get_session
from states.request_states import RequestStates
from keyboards.inline import get_cancel_message_keyboard, get_ad_keyboard
from keyboards.reply import cancel_kb, view_ads_kb
from utils.ad_card import get_ad_photos
import logging

router = Router()
logger = logging.getLogger(__name__)

async def check_registration(user_id: int, session: AsyncSession) -> bool:
    """Проверить, зарегистрирован ли пользователь"""
    user = await get_or_create_user(session, user_id)
    return bool(user.phone)

# === ОБРАБОТКА ОТПРАВКИ СООБЩЕНИЙ ТОЛЬКО ДЛЯ БЕСПЛАТНЫХ ОБЪЯВЛЕНИЙ ===

@router.callback_query(F.data.startswith("send_message:"))
async def start_send_message(callback: CallbackQuery, state: FSMContext):
    """Начать отправку сообщения - ТОЛЬКО для бесплатных объявлений"""
    async for session in get_session():
        # Проверяем регистрацию
        if not await check_registration(callback.from_user.id, session):
            await callback.message.answer(
                "📱 <b>Требуется регистрация</b>\n\n"
                "Для отправки сообщений необходимо подтвердить номер телефона.\n\n"
                "Нажмите /start для регистрации.",
                reply_markup=ReplyKeyboardMarkup(
                    keyboard=[[KeyboardButton(text="/start")]],
                    resize_keyboard=True
                )
            )
            await callback.answer()
            return
        
        ad_id = int(callback.data.split(":")[1])
        ad = await get_ad_by_id(session, ad_id)
        
        if not ad:
            await callback.answer("Объявление не найдено")
            return
        
        # Для платных объявлений - ничего не делаем (кнопка уже ссылка)
        if ad.is_paid_ad:
            await callback.answer("✅ Используйте кнопку 'Написать продавцу'")
            return
        
        # Для бесплатных объявлений - отправка через админку
        await callback.message.answer(
            "✉️ <b>Отправка сообщения</b>\n\n"
            "Напишите ваше сообщение для продавца.\n"
            "Оно будет передано через нашего агента.\n\n"
            "Напишите сообщение и нажмите Отправить:",
            reply_markup=cancel_kb
        )
        await state.set_state(RequestStates.waiting_for_message)
        await state.update_data(ad_id=ad_id)
    
    await callback.answer()

@router.message(RequestStates.waiting_for_message)
async def process_message(message: Message, state: FSMContext):
    """Обработка сообщения пользователя для бесплатных объявлений"""
    if message.text == "Отмена":
        await state.clear()
        # Возвращаем правильную клавиатуру
        await message.answer("❌ Отправка сообщения отменена.", reply_markup=view_ads_kb)
        return
    
    data = await state.get_data()
    ad_id = data.get('ad_id')
    
    if not message.text or len(message.text.strip()) < 5:
        await message.answer("❌ Сообщение слишком короткое. Пожалуйста, напишите более развернутое сообщение:")
        return
    
    async for session in get_session():
        # Получаем объявление
        ad = await get_ad_by_id(session, ad_id)
        
        if not ad:
            await message.answer("❌ Объявление не найдено.")
            await state.clear()
            # Возвращаем правильную клавиатуру
            await message.answer("Используйте кнопки ниже:", reply_markup=view_ads_kb)
            return
        
        # Получаем или создаем пользователя
        user = await get_or_create_user(session, message.from_user.id)
        
        # Создаем заявку
        request = await create_request(
            session=session,
            ad_id=ad_id,
            buyer_id=user.id,
            message=message.text.strip()
        )
        
        await message.answer(
            "✅ Ваше сообщение отправлено!\n\n"
            "Наш агент свяжется с вами в ближайшее время.\n"
            "Вы можете продолжить просмотр объявлений:",
            reply_markup=view_ads_kb  # ВОЗВРАЩАЕМ ПРАВИЛЬНУЮ КЛАВИАТУРУ
        )
        
        # Возвращаем к объявлению
        await return_to_ad(message, ad_id, session)
    
    await state.clear()

async def return_to_ad(message: Message, ad_id: int, session: AsyncSession):
    """Возврат к просмотру объявления"""
    from handlers.buyer_handlers import show_ad
    
    # Получаем все объявления для навигации
    from database.crud import get_all_active_ads
    all_ads = await get_all_active_ads(session)
    
    # Находим индекс текущего объявления
    ad_index = next((i for i, a in enumerate(all_ads) if a.id == ad_id), 0)
    
    # Показываем объявление снова (без дополнительной клавиатуры)
    await show_ad(message, ad_id, session, ad_index=ad_index)

@router.callback_query(F.data == "cancel_message")
async def cancel_message(callback: CallbackQuery, state: FSMContext):
    """Отмена отправки сообщения"""
    await state.clear()
    await callback.message.edit_text("❌ Отправка сообщения отменена.")
    # После отмены возвращаем правильную клавиатуру
    await callback.message.answer("Используйте кнопки ниже:", reply_markup=view_ads_kb)
    await callback.answer()