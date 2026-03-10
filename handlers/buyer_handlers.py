from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InputMediaPhoto
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from database.crud import get_all_active_ads, get_ad_by_id, get_ads_by_property_type
from database.core import get_session
from keyboards.reply import view_ads_kb, main_kb
from keyboards.inline import get_ad_keyboard, get_contacts_keyboard
from utils.ad_card import format_ad_text, format_contacts_text, get_ad_photos
import logging

router = Router()
logger = logging.getLogger(__name__)

photo_index_cache = {}
user_view_mode = {}
user_view_ads = {}  # Текущий список для показа (сначала фильтрованные, потом все)
user_filtered_ads = {}  # Только отфильтрованные
user_all_ads = {}  # Все объявления категории


@router.message(F.text == "🏢 Новостройки")
async def show_new_buildings(message: Message):
    """Показать объявления новостроек"""
    try:
        await message.delete()
    except:
        pass
    
    user_id = message.from_user.id
    user_view_mode[user_id] = "new"
    
    await message.answer(
        "🏢 <b>Режим просмотра НОВОСТРОЕК</b>\n\n"
        "Используйте кнопки под полем ввода для навигации:",
        reply_markup=view_ads_kb
    )
    
    async for session in get_session():
        ads = await get_ads_by_property_type(session, "new")
        
        if not ads:
            await message.answer(
                "📭 Пока нет объявлений о новостройках.\n"
                "Будьте первым, кто разместит объявление!"
            )
            return
        
        # Сохраняем все объявления категории
        user_all_ads[user_id] = [ad.id for ad in ads]
        # Изначально показываем все
        user_view_ads[user_id] = [ad.id for ad in ads]
        
        await show_ad_by_mode(message, ads[0].id, session, ad_index=0, mode="new")


@router.message(F.text == "🏠 Вторичное жильё")
async def show_secondary_housing(message: Message):
    """Показать объявления вторичного жилья"""
    try:
        await message.delete()
    except:
        pass
    
    user_id = message.from_user.id
    user_view_mode[user_id] = "secondary"
    
    await message.answer(
        "🏠 <b>Режим просмотра ВТОРИЧНОГО ЖИЛЬЯ</b>\n\n"
        "Используйте кнопки под полем ввода для навигации:",
        reply_markup=view_ads_kb
    )
    
    async for session in get_session():
        ads = await get_ads_by_property_type(session, "secondary")
        
        if not ads:
            await message.answer(
                "📭 Пока нет объявлений о вторичном жилье.\n"
                "Будьте первым, кто разместит объявление!"
            )
            return
        
        user_all_ads[user_id] = [ad.id for ad in ads]
        user_view_ads[user_id] = [ad.id for ad in ads]
        
        await show_ad_by_mode(message, ads[0].id, session, ad_index=0, mode="secondary")


async def show_ad_by_mode(message: Message, ad_id: int, session: AsyncSession, 
                         edit_message: bool = False, photo_index: int = 0, 
                         ad_index: int = None, mode: str = None):
    """Показать объявление с учетом режима просмотра"""
    ad = await get_ad_by_id(session, ad_id)
    
    if not ad or not ad.is_active:
        await message.answer("Объявление не найдено или было удалено.", reply_markup=view_ads_kb)
        return
    
    user_id = message.from_user.id
    
    if mode is None:
        mode = user_view_mode.get(user_id, "secondary")
    
    # Получаем текущий список для показа
    if user_id in user_view_ads and user_view_ads[user_id]:
        ad_ids = user_view_ads[user_id]
    else:
        # Если нет списка, берем все объявления категории
        if user_id in user_all_ads:
            ad_ids = user_all_ads[user_id]
        else:
            ads = await get_ads_by_property_type(session, mode)
            ad_ids = [a.id for a in ads]
            user_all_ads[user_id] = ad_ids
            user_view_ads[user_id] = ad_ids
    
    total_ads = len(ad_ids)
    
    if ad_index is None:
        try:
            ad_index = ad_ids.index(ad_id)
        except ValueError:
            ad_index = 0
            ad_id = ad_ids[0]
            ad = await get_ad_by_id(session, ad_id)
    
    text = format_ad_text(ad, ad_index, total_ads, show_type=True)
    
    photos = get_ad_photos(ad)
    photos_count = len(photos)
    
    photo_index_cache[f"{user_id}_{ad_id}"] = photo_index
    
    keyboard = get_ad_keyboard(
        ad_id=ad_id,
        photos_count=photos_count,
        current_photo_index=photo_index if photo_index < photos_count else 0,
        total_ads=total_ads,
        ad_index=ad_index
    )
    
    if photos and photo_index < len(photos):
        current_photo = photos[photo_index]
        try:
            if edit_message and hasattr(message, 'photo') and message.photo:
                try:
                    await message.edit_media(
                        InputMediaPhoto(media=current_photo, caption=text),
                        reply_markup=keyboard
                    )
                except:
                    await message.answer_photo(
                        photo=current_photo,
                        caption=text,
                        reply_markup=keyboard
                    )
            else:
                await message.answer_photo(
                    photo=current_photo,
                    caption=text,
                    reply_markup=keyboard
                )
        except Exception as e:
            logger.error(f"Ошибка отправки фото для объявления #{ad_id}: {e}")
            if photo_index + 1 < len(photos):
                await show_ad_by_mode(message, ad_id, session, edit_message, photo_index + 1, ad_index, mode)
            else:
                await send_text_only(message, text, keyboard, edit_message)
    else:
        await send_text_only(message, text, keyboard, edit_message)


async def send_text_only(message: Message, text: str, keyboard, edit_message: bool):
    """Отправка только текста"""
    if edit_message and hasattr(message, 'text') and message.text:
        try:
            await message.edit_text(text=text, reply_markup=keyboard)
        except:
            await message.answer(text=text, reply_markup=keyboard)
    else:
        await message.answer(text=text, reply_markup=keyboard)


@router.callback_query(F.data.startswith("prev_ad:") | F.data.startswith("next_ad:"))
async def navigate_ads(callback: CallbackQuery):
    """Навигация между объявлениями"""
    action, ad_id = callback.data.split(":")
    ad_id = int(ad_id)
    
    user_id = callback.from_user.id
    
    if user_id not in user_view_ads or not user_view_ads[user_id]:
        await callback.answer("Нет объявлений для навигации")
        return
    
    ad_ids = user_view_ads[user_id]
    
    try:
        current_index = ad_ids.index(ad_id)
    except ValueError:
        current_index = 0
        ad_id = ad_ids[0]
    
    total_ads = len(ad_ids)
    
    if "prev" in action:
        next_index = (current_index - 1) % total_ads
    else:
        next_index = (current_index + 1) % total_ads
    
    next_ad_id = ad_ids[next_index]
    
    async for session in get_session():
        await show_ad_by_mode(
            callback.message, 
            next_ad_id, 
            session, 
            edit_message=True, 
            ad_index=next_index,
            mode=user_view_mode.get(user_id, "secondary")
        )
    
    await callback.answer()


@router.callback_query(F.data.startswith("prev_photo:") | F.data.startswith("next_photo:"))
async def navigate_photos(callback: CallbackQuery):
    """Навигация по фото"""
    parts = callback.data.split(":")
    action, ad_id, current_index = parts[0], int(parts[1]), int(parts[2])
    
    user_id = callback.from_user.id
    mode = user_view_mode.get(user_id, "secondary")
    
    async for session in get_session():
        ad = await get_ad_by_id(session, ad_id)
        
        if not ad:
            await callback.answer("Объявление не найдено")
            return
        
        photos = get_ad_photos(ad)
        photos_count = len(photos)
        
        if photos_count == 0:
            await callback.answer("Нет фото")
            return
        
        if "prev" in action:
            new_index = (current_index - 1) % photos_count
        else:
            new_index = (current_index + 1) % photos_count
        
        if user_id in user_view_ads:
            ad_ids = user_view_ads[user_id]
            try:
                ad_index = ad_ids.index(ad_id)
            except ValueError:
                ad_index = 0
        else:
            ad_index = 0
        
        await show_ad_by_mode(callback.message, ad_id, session, edit_message=True,
                             photo_index=new_index, ad_index=ad_index, mode=mode)
        await callback.answer()


@router.callback_query(F.data.startswith("show_contacts:"))
async def show_ad_contacts(callback: CallbackQuery):
    """Показать контакты для объявления"""
    ad_id = int(callback.data.split(":")[1])
    
    async for session in get_session():
        ad = await get_ad_by_id(session, ad_id)
        
        if not ad:
            await callback.answer("Объявление не найдено")
            return
        
        text = format_contacts_text(ad)
        
        keyboard = get_contacts_keyboard(
            ad_id=ad_id,
            seller_telegram_id=ad.seller.telegram_id if ad.seller else None
        )
        
        try:
            seller_photo = ad.seller.photo_file_id if ad.seller else None
            if seller_photo:
                try:
                    await callback.message.answer_photo(
                        photo=seller_photo,
                        caption=text,
                        reply_markup=keyboard
                    )
                    await callback.message.delete()
                except:
                    await callback.message.answer(
                        text=text,
                        reply_markup=keyboard
                    )
                    await callback.message.delete()
            else:
                await callback.message.answer(
                    text=text,
                    reply_markup=keyboard
                )
                await callback.message.delete()
        except Exception as e:
            logger.error(f"Ошибка при показе контактов: {e}")
            await callback.message.answer(
                text=text,
                reply_markup=keyboard
            )
        
        await callback.answer()


@router.callback_query(F.data.startswith("back_to_ad:"))
async def back_to_ad_from_contacts(callback: CallbackQuery):
    """Вернуться к объявлению из контактов"""
    ad_id = int(callback.data.split(":")[1])
    
    user_id = callback.from_user.id
    mode = user_view_mode.get(user_id, "secondary")
    photo_index = photo_index_cache.get(f"{user_id}_{ad_id}", 0)
    
    async for session in get_session():
        if user_id in user_view_ads:
            ad_ids = user_view_ads[user_id]
            try:
                ad_index = ad_ids.index(ad_id)
            except ValueError:
                ad_index = 0
        else:
            ad_index = 0
        
        await show_ad_by_mode(callback.message, ad_id, session, edit_message=True,
                             photo_index=photo_index, ad_index=ad_index, mode=mode)
        await callback.answer()


@router.callback_query(F.data == "no_action")
async def no_action(callback: CallbackQuery):
    await callback.answer()


@router.message(F.text == "В меню")
async def back_to_main_from_view(message: Message, state: FSMContext):
    """Возврат в главное меню из режима просмотра"""
    user_id = message.from_user.id
    
    if user_id in user_view_mode:
        del user_view_mode[user_id]
    if user_id in user_view_ads:
        del user_view_ads[user_id]
    if user_id in user_filtered_ads:
        del user_filtered_ads[user_id]
    if user_id in user_all_ads:
        del user_all_ads[user_id]
    if user_id in photo_index_cache:
        keys_to_delete = [k for k in photo_index_cache.keys() if k.startswith(f"{user_id}_")]
        for key in keys_to_delete:
            del photo_index_cache[key]
    
    await state.clear()
    await message.answer(
        "📌 <b>Главное меню</b>",
        reply_markup=main_kb
    )