from typing import Optional, Tuple
# Убираем импорт get_ad_keyboard, так как он не используется в этом файле
from utils.file_worker import load_agency_contacts
import json
import logging

logger = logging.getLogger(__name__)

def format_ad_text(ad, ad_index: int = 0, total_ads: int = 1, show_type: bool = False) -> str:
    """Форматирование текста объявления"""
    photos = get_ad_photos(ad)
    
    # Начинаем текст с заголовка
    text = f"🏠 <b>Объявление {ad_index + 1} из {total_ads}</b>\n\n"
    
    # Преобразуем номер комнат в текст
    rooms_text = get_rooms_text(ad.rooms)
    
    # Основная информация
    text += (
        f"<b>Цена:</b> {ad.price:,} руб.\n"
        f"<b>Комнат:</b> {rooms_text}\n"
        f"<b>Район:</b> {ad.district}\n"
        f"<b>Адрес:</b> {ad.address or 'Не указан'}\n"
        f"<b>Площадь:</b> {ad.square} м²\n"
        f"<b>Этаж:</b> {ad.floor}\n"
    )
    
    if ad.description:
        text += f"\n<b>Описание:</b>\n{ad.description}\n"
    
    return text

def get_rooms_text(rooms_value: int) -> str:
    """Преобразовать числовое значение комнат в текст"""
    rooms_mapping = {
        1: "1-комнатная, Студия, Евро",
        2: "2-комнатная",
        3: "3-комнатная",
        4: "4+ комнат",
        5: "Дом-Участок"
    }
    return rooms_mapping.get(rooms_value, f"{rooms_value} комн.")

def format_contacts_text(ad) -> str:
    """Форматирование текста контактов"""
    # Всегда показываем контакты продавца
    seller = ad.seller
    rooms_text = get_rooms_text(ad.rooms)
    
    text = (
        f"📞 <b>Контакты продавца</b>\n\n"
        f"<b>Объявление:</b>\n"
        f"🏠 {rooms_text}\n"
        f"📍 {ad.district}\n"
        f"🏠 Адрес: {ad.address or 'Не указан'}\n\n"
        f"<b>Контакты продавца:</b>\n"
        f"👤 <b>Имя:</b> {seller.full_name or 'Не указано'}\n"
        f"📞 <b>Телефон:</b> {seller.phone or 'Не указан'}\n\n"
        f"<i>Нажмите кнопку 'Написать продавцу' чтобы открыть его профиль в Telegram</i>"
    )
    
    return text

def get_ad_photos(ad):
    """Получить ВСЕ фото из объявления"""
    try:
        # Если есть метод get_photos_list (из модели)
        if hasattr(ad, 'get_photos_list'):
            photos = ad.get_photos_list()
            if photos and isinstance(photos, list):
                # Фильтруем фото - удаляем пустые и некорректные
                valid_photos = [p for p in photos if p and isinstance(p, str) and len(p) > 10]
                logger.info(f"get_photos_list вернул: {len(photos)} фото, валидных: {len(valid_photos)}")
                return valid_photos
        
        # Если photos это уже список
        if hasattr(ad, 'photos'):
            if isinstance(ad.photos, list):
                valid_photos = [p for p in ad.photos if p and isinstance(p, str) and len(p) > 10]
                logger.info(f"photos список: {len(ad.photos)} фото, валидных: {len(valid_photos)}")
                return valid_photos
            
            # Если photos это строка
            elif isinstance(ad.photos, str):
                # Проверяем, не пустая ли строка
                if not ad.photos or ad.photos == "" or ad.photos == "[]":
                    return []
                
                # Пробуем распарсить JSON
                try:
                    photos = json.loads(ad.photos)
                    if isinstance(photos, list):
                        valid_photos = [p for p in photos if p and isinstance(p, str) and len(p) > 10]
                        logger.info(f"JSON распарсен: {len(photos)} фото, валидных: {len(valid_photos)}")
                        return valid_photos
                except json.JSONDecodeError:
                    # Если не JSON, проверяем является ли строка валидным file_id
                    if ad.photos and len(ad.photos) > 10:
                        logger.info(f"Одиночный file_id: {ad.photos[:20]}...")
                        return [ad.photos]
                    return []
        
        return []
    except Exception as e:
        logger.error(f"Ошибка в get_ad_photos: {e}")
        return []