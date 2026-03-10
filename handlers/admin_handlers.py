from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select
from database.crud import (
    get_all_ads, get_active_requests, delete_request, delete_ad,
    get_ad_by_id, get_or_create_user,
    get_pending_realtor_applications, get_realtor_application_by_id,
    process_realtor_application, approve_realtor,
    get_new_mortgage_requests, get_mortgage_request_by_id, process_mortgage_request
)
from database.core import get_session
from database.models import RealtorApplication, MortgageRequest
from keyboards.reply import admin_kb, main_kb
from keyboards.inline import (
    get_admin_ad_keyboard, get_request_actions_keyboard,
    get_realtor_application_keyboard, get_mortgage_request_keyboard  # Новый импорт
)
from utils.ad_card import get_ad_photos, get_rooms_text
from config import ADMIN_IDS
import logging

router = Router()
logger = logging.getLogger(__name__)

# Проверка прав администратора
def check_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

# ===== КОМАНДЫ АДМИНКИ =====

@router.message(Command("admin"))
async def admin_command(message: Message):
    """Команда для входа в админку"""
    if not check_admin(message.from_user.id):
        await message.answer("⛔ У вас нет доступа к админке.")
        return
    
    await message.answer(
        "🔐 <b>Админ-панель</b>\n\n"
        "Выберите раздел:",
        reply_markup=admin_kb
    )

# ===== ОБРАБОТКА КНОПОК АДМИНКИ =====

@router.message(F.text == "📋 Все объявления")
async def show_all_ads_admin(message: Message):
    """Показать ВСЕ объявления списком в админке"""
    if not check_admin(message.from_user.id):
        await message.answer("⛔ У вас нет доступа к админке.")
        return
    
    async for session in get_session():
        ads = await get_all_ads(session)
        
        if not ads:
            await message.answer(
                "📭 В базе нет объявлений.",
                reply_markup=admin_kb
            )
            return
        
        await message.answer(
            f"📊 <b>Все объявления</b> ({len(ads)} шт.):\n"
            f"────────────────",
            reply_markup=admin_kb
        )
        
        for ad in ads:
            rooms_text = get_rooms_text(ad.rooms)
            
            text = (
                f"🏠 <b>Объявление #{ad.id}</b>\n"
                f"{'✅ АКТИВНО' if ad.is_active else '❌ НЕАКТИВНО'}\n\n"
                f"<b>Цена:</b> {ad.price:,} руб.\n"
                f"<b>Комнат:</b> {rooms_text}\n"
                f"<b>Район:</b> {ad.district}\n"
                f"<b>Адрес:</b> {ad.address or 'Не указан'}\n"
                f"<b>Площадь:</b> {ad.square} м²\n"
                f"<b>Этаж:</b> {ad.floor}\n"
            )
            
            if ad.description:
                text += f"\n<b>Описание:</b>\n{ad.description[:100]}...\n"
            
            if ad.seller:
                text += f"\n<b>Продавец:</b> {ad.seller.full_name or 'Не указано'}\n"
                text += f"<b>Телефон:</b> {ad.seller.phone or 'Не указан'}\n"
                text += f"<b>Telegram:</b> <a href='tg://user?id={ad.seller.telegram_id}'>Профиль продавца</a>\n"
            
            text += f"\n<b>Создано:</b> {ad.created_at.strftime('%d.%m.%Y %H:%M')}"
            
            keyboard = get_admin_ad_keyboard(ad.id)
            photos = get_ad_photos(ad)
            
            if photos:
                try:
                    await message.answer_photo(
                        photo=photos[0],
                        caption=text,
                        reply_markup=keyboard,
                        parse_mode="HTML"
                    )
                except:
                    await message.answer(text=text, reply_markup=keyboard, parse_mode="HTML")
            else:
                await message.answer(text=text, reply_markup=keyboard, parse_mode="HTML")

@router.message(F.text == "📝 Активные заявки")
async def show_active_requests(message: Message):
    """Показать ВСЕ активные заявки списком в админке"""
    if not check_admin(message.from_user.id):
        await message.answer("⛔ У вас нет доступа к админке.")
        return
    
    async for session in get_session():
        requests = await get_active_requests(session)
        
        if not requests:
            await message.answer(
                "📭 Нет активных заявок.",
                reply_markup=admin_kb
            )
            return
        
        await message.answer(
            f"📊 <b>Активные заявки</b> ({len(requests)} шт.):\n"
            f"────────────────",
            reply_markup=admin_kb
        )
        
        for request in requests:
            ad = request.ad
            seller = ad.seller if ad else None
            buyer = request.buyer
            
            if not ad:
                continue
            
            photos = get_ad_photos(ad) if ad else []
            rooms_text = get_rooms_text(ad.rooms)
            
            text = (
                f"📝 <b>ЗАЯВКА #{request.id}</b>\n"
                f"Статус: <b>{request.status.upper()}</b>\n\n"
                f"🏠 <b>Объявление #{ad.id}</b>\n\n"
                f"<b>Цена:</b> {ad.price:,} руб.\n"
                f"<b>Комнат:</b> {rooms_text}\n"
                f"<b>Район:</b> {ad.district}\n"
                f"<b>Адрес:</b> {ad.address or 'Не указан'}\n"
                f"<b>Площадь:</b> {ad.square} м²\n"
                f"<b>Этаж:</b> {ad.floor}\n"
            )
            
            if ad.description:
                text += f"\n<b>Описание:</b>\n{ad.description[:100]}...\n"
            
            if seller:
                text += f"\n━━━━━━━━━━━━━━━━━━━━\n"
                text += f"👤 <b>ПРОДАВЕЦ:</b>\n"
                text += f"<b>Имя:</b> {seller.full_name or 'Не указано'}\n"
                text += f"<b>Телефон:</b> {seller.phone or 'Не указан'}\n"
                text += f"<b>Telegram:</b> <a href='tg://user?id={seller.telegram_id}'>Профиль продавца</a>\n"
            
            if buyer:
                text += f"\n━━━━━━━━━━━━━━━━━━━━\n"
                text += f"👤 <b>ПОКУПАТЕЛЬ:</b>\n"
                text += f"<b>Имя:</b> {buyer.full_name or 'Не указано'}\n"
                text += f"<b>Телефон:</b> {buyer.phone or 'Не указан'}\n"
                text += f"<b>Telegram:</b> <a href='tg://user?id={buyer.telegram_id}'>Профиль покупателя</a>\n"
            
            text += f"\n━━━━━━━━━━━━━━━━━━━━\n"
            text += f"💬 <b>СООБЩЕНИЕ ПОКУПАТЕЛЯ:</b>\n"
            text += f"{request.message[:200]}...\n\n"
            text += f"<b>Отправлено:</b> {request.created_at.strftime('%d.%m.%Y %H:%M')}"
            
            keyboard = get_request_actions_keyboard(
                request.id, 
                seller.telegram_id if seller else None, 
                buyer.telegram_id if buyer else None
            )
            
            if photos:
                try:
                    await message.answer_photo(
                        photo=photos[0],
                        caption=text,
                        reply_markup=keyboard,
                        parse_mode="HTML"
                    )
                except:
                    await message.answer(text=text, reply_markup=keyboard, parse_mode="HTML")
            else:
                await message.answer(text=text, reply_markup=keyboard, parse_mode="HTML")

@router.message(F.text == "👤 Заявки на риелтора")
async def show_realtor_applications(message: Message):
    """Показать заявки на риелтора"""
    if not check_admin(message.from_user.id):
        await message.answer("⛔ У вас нет доступа к админке.")
        return
    
    async for session in get_session():
        result = await session.execute(
            select(RealtorApplication)
            .where(RealtorApplication.status == "pending")
            .order_by(RealtorApplication.created_at.desc())
            .options(selectinload(RealtorApplication.user))
        )
        applications = result.scalars().all()
        
        if not applications:
            await message.answer(
                "📭 Нет ожидающих заявок на риелтора.",
                reply_markup=admin_kb
            )
            return
        
        await message.answer(
            f"📊 <b>Заявки на риелтора</b> ({len(applications)} шт.):\n"
            f"────────────────",
            reply_markup=admin_kb
        )
        
        for app in applications:
            user = app.user
            
            text = (
                f"👤 <b>ЗАЯВКА #{app.id}</b>\n"
                f"Статус: <b>ОЖИДАЕТ</b>\n\n"
                f"<b>Данные заявителя:</b>\n"
                f"👤 <b>Имя:</b> {app.full_name}\n"
                f"📞 <b>Телефон:</b> {app.phone}\n"
                f"🆔 <b>Telegram ID:</b> {user.telegram_id}\n"
                f"🔗 <b>Telegram:</b> <a href='tg://user?id={user.telegram_id}'>Профиль пользователя</a>\n"
                f"📅 <b>Подана:</b> {app.created_at.strftime('%d.%m.%Y %H:%M')}\n\n"
                f"<b>Действия:</b>"
            )
            
            keyboard = get_realtor_application_keyboard(app.id, user.telegram_id)
            
            try:
                await message.answer_photo(
                    photo=app.photo_file_id,
                    caption=text,
                    reply_markup=keyboard,
                    parse_mode="HTML"
                )
            except:
                await message.answer(text=text, reply_markup=keyboard, parse_mode="HTML")

# ===== НОВЫЙ РАЗДЕЛ: Заявки на ипотеку =====

@router.message(F.text == "🏦 Заявки на ипотеку")
async def show_mortgage_requests(message: Message):
    """Показать новые заявки на ипотеку"""
    if not check_admin(message.from_user.id):
        await message.answer("⛔ У вас нет доступа к админке.")
        return
    
    async for session in get_session():
        requests = await get_new_mortgage_requests(session)
        
        if not requests:
            await message.answer(
                "📭 Нет новых заявок на ипотеку.",
                reply_markup=admin_kb
            )
            return
        
        await message.answer(
            f"📊 <b>Заявки на ипотеку</b> ({len(requests)} шт.):\n"
            f"────────────────",
            reply_markup=admin_kb
        )
        
        # Словарь для перевода кодов в названия
        mortgage_names = {
            "family": "Семейная ипотека",
            "military": "Военная ипотека",
            "it": "IT-ипотека",
            "new_territories": "Ипотека на новых территориях",
            "base": "Базовая ипотека",
            "consultation": "Консультация специалиста"
        }
        
        for req in requests:
            user = req.user
            mortgage_type = mortgage_names.get(req.mortgage_type, req.mortgage_type)
            
            text = (
                f"🏦 <b>ЗАЯВКА НА ИПОТЕКУ #{req.id}</b>\n"
                f"Статус: <b>НОВАЯ</b>\n\n"
                f"<b>Тип ипотеки:</b> {mortgage_type}\n\n"
                f"<b>Данные заявителя:</b>\n"
                f"👤 <b>Имя:</b> {user.full_name or 'Не указано'}\n"
                f"📞 <b>Телефон:</b> {user.phone or 'Не указан'}\n"
                f"🆔 <b>Telegram ID:</b> {user.telegram_id}\n"
                f"🔗 <b>Telegram:</b> <a href='tg://user?id={user.telegram_id}'>Профиль пользователя</a>\n"
                f"📅 <b>Подана:</b> {req.created_at.strftime('%d.%m.%Y %H:%M')}\n\n"
                f"<b>Действия:</b>"
            )
            
            from keyboards.inline import get_mortgage_request_keyboard
            keyboard = get_mortgage_request_keyboard(req.id, user.telegram_id)
            
            await message.answer(
                text=text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )

@router.callback_query(F.data.startswith("admin_mortgage_process:"))
async def process_mortgage_request(callback: CallbackQuery):
    """Отметить заявку на ипотеку как обработанную"""
    if not check_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа")
        return
    
    request_id = int(callback.data.split(":")[1])
    
    async for session in get_session():
        success = await process_mortgage_request(session, request_id, callback.from_user.id)
        
        if success:
            await callback.message.edit_text(
                text=callback.message.text + "\n\n✅ <b>ЗАЯВКА ОБРАБОТАНА</b>",
                reply_markup=None,
                parse_mode="HTML"
            )
            await callback.answer("✅ Заявка отмечена как обработанная")
        else:
            await callback.answer("❌ Не удалось обработать заявку")

@router.message(F.text == "↩️ Выйти из админки")
async def admin_exit(message: Message):
    """Выход из админки"""
    if not check_admin(message.from_user.id):
        await message.answer("⛔ У вас нет доступа к админке.")
        return
    
    await message.answer(
        "✅ Вы вышли из админки.",
        reply_markup=main_kb
    )

# ===== ОБРАБОТКА ЗАЯВОК НА РИЕЛТОРА =====

@router.callback_query(F.data.startswith("realtor_app_approve:"))
async def approve_realtor_application(callback: CallbackQuery):
    """Подтвердить заявку на риелтора"""
    if not check_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа")
        return
    
    app_id = int(callback.data.split(":")[1])
    
    async for session in get_session():
        result = await session.execute(
            select(RealtorApplication)
            .where(RealtorApplication.id == app_id)
            .options(selectinload(RealtorApplication.user))
        )
        application = result.scalar_one_or_none()
        
        if not application:
            await callback.answer("❌ Заявка не найдена")
            return
        
        success = await process_realtor_application(session, app_id, callback.from_user.id, True)
        
        if success:
            try:
                await callback.bot.send_message(
                    application.user.telegram_id,
                    "✅ <b>Поздравляем!</b>\n\n"
                    "Ваша заявка на статус риелтора одобрена!\n\n"
                    "Теперь вам доступны следующие возможности:\n"
                    "• До 5 активных объявлений\n"
                    "• Срок размещения: 60 дней\n\n"
                    "Нажмите /start чтобы продолжить."
                )
            except Exception as e:
                logger.error(f"Не удалось уведомить пользователя: {e}")
            
            await callback.message.edit_caption(
                caption=callback.message.caption + "\n\n✅ <b>ЗАЯВКА ОДОБРЕНА</b>",
                reply_markup=None,
                parse_mode="HTML"
            )
            await callback.answer("✅ Заявка одобрена")
        else:
            await callback.answer("❌ Не удалось обработать заявку")

@router.callback_query(F.data.startswith("realtor_app_reject:"))
async def reject_realtor_application(callback: CallbackQuery):
    """Отклонить заявку на риелтора"""
    if not check_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа")
        return
    
    app_id = int(callback.data.split(":")[1])
    
    async for session in get_session():
        result = await session.execute(
            select(RealtorApplication)
            .where(RealtorApplication.id == app_id)
            .options(selectinload(RealtorApplication.user))
        )
        application = result.scalar_one_or_none()
        
        if not application:
            await callback.answer("❌ Заявка не найдена")
            return
        
        success = await process_realtor_application(session, app_id, callback.from_user.id, False)
        
        if success:
            try:
                await callback.bot.send_message(
                    application.user.telegram_id,
                    "❌ <b>Заявка отклонена</b>\n\n"
                    "К сожалению, ваша заявка на статус риелтора была отклонена.\n\n"
                    "Вы можете подать заявку повторно через некоторое время."
                )
            except Exception as e:
                logger.error(f"Не удалось уведомить пользователя: {e}")
            
            await callback.message.edit_caption(
                caption=callback.message.caption + "\n\n❌ <b>ЗАЯВКА ОТКЛОНЕНА</b>",
                reply_markup=None,
                parse_mode="HTML"
            )
            await callback.answer("✅ Заявка отклонена")
        else:
            await callback.answer("❌ Не удалось обработать заявку")

# ===== ПРОСТОЕ УДАЛЕНИЕ =====

@router.callback_query(F.data.startswith("admin_delete_request:"))
async def delete_request_admin(callback: CallbackQuery):
    """Удалить заявку"""
    if not check_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа")
        return
    
    request_id = int(callback.data.split(":")[1])
    
    async for session in get_session():
        success = await delete_request(session, request_id)
        
        if success:
            try:
                await callback.message.delete()
            except:
                pass
            await callback.answer("✅ Заявка удалена")
        else:
            await callback.answer("❌ Не удалось удалить заявку")

@router.callback_query(F.data.startswith("admin_delete_ad:"))
async def delete_ad_admin(callback: CallbackQuery):
    """Полное удаление объявления"""
    if not check_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа")
        return
    
    ad_id = int(callback.data.split(":")[1])
    
    async for session in get_session():
        success = await delete_ad(session, ad_id)
        
        if success:
            try:
                await callback.message.delete()
            except:
                pass
            await callback.answer("✅ Объявление удалено")
        else:
            await callback.answer("❌ Не удалось удалить объявление")

# ===== ДЕЙСТВИЯ С ЗАЯВКАМИ =====

@router.callback_query(F.data.startswith("admin_contact_seller:"))
async def contact_seller(callback: CallbackQuery):
    """Связаться с продавцом"""
    if not check_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа")
        return
    
    parts = callback.data.split(":")
    request_id = int(parts[1])
    seller_telegram_id = parts[2] if len(parts) > 2 else None
    
    if not seller_telegram_id or seller_telegram_id == "None":
        await callback.answer("❌ Telegram ID продавца не указан")
        return
    
    message_text = (
        f"👤 <b>Профиль продавца</b>\n\n"
        f"Чтобы написать продавцу:\n"
        f"1. Нажмите на ссылку ниже\n"
        f"2. Откроется профиль продавца\n"
        f"3. Нажмите 'Написать сообщение'\n\n"
        f"<a href='tg://user?id={seller_telegram_id}'>📲 Открыть профиль продавца</a>"
    )
    
    await callback.message.answer(
        text=message_text,
        disable_web_page_preview=True,
        parse_mode="HTML"
    )
    
    await callback.answer("✅ Ссылка на профиль отправлена")

@router.callback_query(F.data.startswith("admin_contact_buyer:"))
async def contact_buyer(callback: CallbackQuery):
    """Связаться с покупателем"""
    if not check_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа")
        return
    
    parts = callback.data.split(":")
    request_id = int(parts[1])
    buyer_telegram_id = parts[2] if len(parts) > 2 else None
    
    if not buyer_telegram_id or buyer_telegram_id == "None":
        await callback.answer("❌ Telegram ID покупателя не указан")
        return
    
    message_text = (
        f"👤 <b>Профиль покупателя</b>\n\n"
        f"Чтобы написать покупателю:\n"
        f"1. Нажмите на ссылку ниже\n"
        f"2. Откроется профиль покупателя\n"
        f"3. Нажмите 'Написать сообщение'\n\n"
        f"<a href='tg://user?id={buyer_telegram_id}'>📲 Открыть профиль покупателя</a>"
    )
    
    await callback.message.answer(
        text=message_text,
        disable_web_page_preview=True,
        parse_mode="HTML"
    )
    
    await callback.answer("✅ Ссылка на профиль отправлена")