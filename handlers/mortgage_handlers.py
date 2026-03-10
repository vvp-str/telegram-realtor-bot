from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from database.core import get_session
from database.crud import create_mortgage_request, get_user_by_telegram_id
from keyboards.reply import mortgage_kb, main_kb, main_realtor_kb, main_without_realtor_kb
from states.mortgage_states import MortgageStates
import logging

router = Router()
logger = logging.getLogger(__name__)

# Маппинг типов ипотеки на русские названия
MORTGAGE_TYPES = {
    "👨‍👩‍👧‍👦 Семейная": "family",
    "🎖 Военная": "military",
    "💻 IT": "it",
    "🏠 Новые территории": "new_territories",
    "📊 Базовая": "base",
    "👨‍💼 Консультация специалиста": "consultation"
}

MORTGAGE_NAMES = {
    "family": "Семейная ипотека",
    "military": "Военная ипотека",
    "it": "IT-ипотека",
    "new_territories": "Ипотека на новых территориях",
    "base": "Базовая ипотека",
    "consultation": "Консультация специалиста"
}


@router.message(F.text == "◀️ Назад")
async def back_from_mortgage(message: Message, state: FSMContext):
    """Вернуться в главное меню из ипотеки"""
    await state.clear()
    
    # Определяем правильную клавиатуру для возврата
    async for session in get_session():
        from database.crud import get_profile_info, check_realtor_application_status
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
    
    await message.answer(
        "📌 <b>Главное меню</b>",
        reply_markup=return_kb
    )


@router.message(F.text.in_([
    "👨‍👩‍👧‍👦 Семейная",
    "🎖 Военная",
    "💻 IT",
    "🏠 Новые территории",
    "📊 Базовая",
    "👨‍💼 Консультация специалиста"
]))
async def mortgage_type_selected(message: Message, state: FSMContext):
    """Обработка выбора типа ипотеки"""
    mortgage_type_display = message.text
    mortgage_type_code = MORTGAGE_TYPES.get(mortgage_type_display)
    
    if not mortgage_type_code:
        return
    
    await state.update_data(mortgage_type=mortgage_type_code, mortgage_type_display=mortgage_type_display)
    
    # Показываем подтверждение
    await message.answer(
        f"📝 <b>Подтверждение заявки</b>\n\n"
        f"Вы выбрали: <b>{mortgage_type_display}</b>\n\n"
        f"После нажатия на кнопку ниже будет создана заявка, и наш специалист свяжется с вами в течение суток.\n\n"
        f"Для подтверждения нажмите кнопку ниже:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="✅ Отправить заявку")],
                [KeyboardButton(text="◀️ Назад")]
            ],
            resize_keyboard=True
        )
    )
    
    await state.set_state(MortgageStates.waiting_for_confirmation)


@router.message(MortgageStates.waiting_for_confirmation, F.text == "✅ Отправить заявку")
async def confirm_mortgage_request(message: Message, state: FSMContext):
    """Подтверждение и отправка заявки на ипотеку"""
    data = await state.get_data()
    mortgage_type_code = data.get('mortgage_type')
    mortgage_type_display = data.get('mortgage_type_display')
    
    if not mortgage_type_code:
        await message.answer("❌ Произошла ошибка. Пожалуйста, попробуйте снова.")
        await state.clear()
        # Возвращаемся в меню ипотеки
        await message.answer(
            "🏦 <b>Ипотечное кредитование</b>\n\n"
            "Выберите тип ипотеки:",
            reply_markup=mortgage_kb
        )
        return
    
    async for session in get_session():
        # Проверяем регистрацию пользователя
        user = await get_user_by_telegram_id(session, message.from_user.id)
        
        if not user or not user.phone:
            await message.answer(
                "📱 <b>Требуется регистрация</b>\n\n"
                "Для отправки заявки необходимо подтвердить номер телефона.\n\n"
                "Нажмите /start для регистрации.",
                reply_markup=mortgage_kb
            )
            await state.clear()
            return
        
        # Создаем заявку
        mortgage_request = await create_mortgage_request(
            session,
            message.from_user.id,
            mortgage_type_code
        )
        
        if mortgage_request:
            # Отправляем подтверждение пользователю
            await message.answer(
                f"✅ <b>Заявка успешно отправлена!</b>\n\n"
                f"Тип ипотеки: <b>{mortgage_type_display}</b>\n"
                f"Номер заявки: #{mortgage_request.id}\n\n"
                f"В течение суток с вами свяжется наш специалист.\n"
                f"Спасибо за обращение!",
                reply_markup=mortgage_kb
            )
            
            logger.info(f"Заявка на ипотеку #{mortgage_request.id} создана пользователем {message.from_user.id}")
        else:
            await message.answer(
                "❌ Произошла ошибка при создании заявки. Пожалуйста, попробуйте позже.",
                reply_markup=mortgage_kb
            )
    
    await state.set_state(None)


@router.message(MortgageStates.waiting_for_confirmation, F.text == "◀️ Назад")
async def cancel_mortgage_request(message: Message, state: FSMContext):
    """Отмена создания заявки на ипотеку"""
    await state.clear()
    await message.answer(
        "🏦 <b>Ипотечное кредитование</b>\n\n"
        "Выберите тип ипотеки:",
        reply_markup=mortgage_kb
    )


@router.message(MortgageStates.waiting_for_confirmation)
async def wrong_input_in_confirmation(message: Message, state: FSMContext):
    """Неправильный ввод при подтверждении"""
    await message.answer(
        "Пожалуйста, используйте кнопки ниже для подтверждения или отмены:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="✅ Отправить заявку")],
                [KeyboardButton(text="◀️ Назад")]
            ],
            resize_keyboard=True
        )
    )