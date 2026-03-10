from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

def get_ad_keyboard(ad_id: int, photos_count: int, current_photo_index: int = 0, 
                   total_ads: int = 1, ad_index: int = 0) -> InlineKeyboardMarkup:
    """Клавиатура для навигации по объявлению"""
    builder = InlineKeyboardBuilder()
    
    # Навигация по фотографиям
    if photos_count > 0:
        row = []
        prev_photo_index = (current_photo_index - 1) % photos_count
        row.append(InlineKeyboardButton(
            text="⬅️ Фото", 
            callback_data=f"prev_photo:{ad_id}:{current_photo_index}"
        ))
        
        row.append(InlineKeyboardButton(
            text=f"{current_photo_index + 1}/{photos_count}", 
            callback_data="no_action"
        ))
        
        row.append(InlineKeyboardButton(
            text="Фото ➡️", 
            callback_data=f"next_photo:{ad_id}:{current_photo_index}"
        ))
        
        builder.row(*row)
    
    # Навигация по объявлениям
    builder.row(
        InlineKeyboardButton(
            text="⬅️ Пред. объявл", 
            callback_data=f"prev_ad:{ad_id}"
        ),
        InlineKeyboardButton(
            text="След. объявл ➡️", 
            callback_data=f"next_ad:{ad_id}"
        )
    )
    
    # Кнопка контактов
    builder.row(InlineKeyboardButton(
        text="📞 Контакты", 
        callback_data=f"show_contacts:{ad_id}"
    ))
    
    return builder.as_markup()

def get_contacts_keyboard(ad_id: int, seller_telegram_id: int = None) -> InlineKeyboardMarkup:
    """Клавиатура на экране контактов"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(
            text="⬅️ Назад к объявлению", 
            callback_data=f"back_to_ad:{ad_id}"
        )
    )
    
    # Кнопка-ссылка на профиль продавца
    if seller_telegram_id:
        builder.row(
            InlineKeyboardButton(
                text="✉️ Написать продавцу", 
                url=f"tg://user?id={seller_telegram_id}"
            )
        )
    
    return builder.as_markup()

def get_my_ad_keyboard(ad_id: int) -> InlineKeyboardMarkup:
    """Клавиатура для объявления в 'Мои объявления'"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="✏️ Редактировать", 
            callback_data=f"edit_ad:{ad_id}"
        ),
        InlineKeyboardButton(
            text="❌ Удалить", 
            callback_data=f"delete_my_ad:{ad_id}"
        )
    )
    return builder.as_markup()

def get_confirmation_keyboard(ad_id: int) -> InlineKeyboardMarkup:
    """Клавиатура подтверждения удаления"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="✅ Да, удалить", 
            callback_data=f"confirm_delete:{ad_id}"
        ),
        InlineKeyboardButton(
            text="❌ Нет, отмена", 
            callback_data="cancel_delete"
        )
    )
    return builder.as_markup()

def get_cancel_message_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура отмены отправки сообщения"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="❌ Отмена", 
            callback_data="cancel_message"
        )
    )
    return builder.as_markup()

def get_admin_ad_keyboard(ad_id: int) -> InlineKeyboardMarkup:
    """Клавиатура для объявления в админке"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="🗑 ПОЛНОЕ УДАЛЕНИЕ", 
            callback_data=f"admin_delete_ad:{ad_id}"
        )
    )
    return builder.as_markup()

def get_request_actions_keyboard(request_id: int, seller_telegram_id: str = None, 
                               buyer_telegram_id: str = None) -> InlineKeyboardMarkup:
    """Клавиатура действий для заявки в админке"""
    builder = InlineKeyboardBuilder()
    
    if seller_telegram_id and seller_telegram_id != "None":
        builder.row(
            InlineKeyboardButton(
                text="👤 Профиль продавца", 
                url=f"tg://user?id={seller_telegram_id}"
            )
        )
    
    if buyer_telegram_id and buyer_telegram_id != "None":
        builder.row(
            InlineKeyboardButton(
                text="👤 Профиль покупателя", 
                url=f"tg://user?id={buyer_telegram_id}"
            )
        )
    
    builder.row(
        InlineKeyboardButton(
            text="🗑 Удалить заявку", 
            callback_data=f"admin_delete_request:{request_id}"
        )
    )
    
    return builder.as_markup()

def get_realtor_application_keyboard(app_id: int, user_telegram_id: int) -> InlineKeyboardMarkup:
    """Клавиатура для заявки на риелтора"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(
            text="👤 Профиль заявителя", 
            url=f"tg://user?id={user_telegram_id}"
        )
    )
    
    builder.row(
        InlineKeyboardButton(
            text="✅ Подтвердить", 
            callback_data=f"realtor_app_approve:{app_id}"
        ),
        InlineKeyboardButton(
            text="❌ Отклонить", 
            callback_data=f"realtor_app_reject:{app_id}"
        )
    )
    return builder.as_markup()


# ===== НОВАЯ КЛАВИАТУРА: Для заявок на ипотеку =====
def get_mortgage_request_keyboard(request_id: int, user_telegram_id: int) -> InlineKeyboardMarkup:
    """Клавиатура для заявки на ипотеку"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(
            text="👤 Профиль заявителя", 
            url=f"tg://user?id={user_telegram_id}"
        )
    )
    
    builder.row(
        InlineKeyboardButton(
            text="✅ Отметить как обработанную", 
            callback_data=f"admin_mortgage_process:{request_id}"
        )
    )
    
    return builder.as_markup()


def get_admin_navigation_keyboard(current_index: int, total_items: int, callback_prefix: str) -> InlineKeyboardMarkup:
    """Клавиатура навигации для админки"""
    builder = InlineKeyboardBuilder()
    
    if total_items > 1:
        row = []
        if current_index > 0:
            row.append(InlineKeyboardButton(
                text="⬅️", 
                callback_data=f"{callback_prefix}_prev:{current_index}"
            ))
        
        row.append(InlineKeyboardButton(
            text=f"{current_index + 1}/{total_items}", 
            callback_data="no_action"
        ))
        
        if current_index < total_items - 1:
            row.append(InlineKeyboardButton(
                text="➡️", 
                callback_data=f"{callback_prefix}_next:{current_index}"
            ))
        
        builder.row(*row)
    
    builder.row(
        InlineKeyboardButton(text="◀️ Назад", callback_data="admin_main")
    )
    
    return builder.as_markup()