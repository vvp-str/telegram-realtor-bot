from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

def get_admin_main_keyboard() -> InlineKeyboardMarkup:
    """Основная клавиатура админки"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📋 Все объявления", callback_data="admin_all_ads"),
        InlineKeyboardButton(text="📝 Активные заявки", callback_data="admin_active_requests")
    )
    builder.row(
        InlineKeyboardButton(text="↩️ Выйти из админки", callback_data="admin_exit")
    )
    return builder.as_markup()

def get_request_actions_keyboard(request_id: int, ad_id: int, buyer_id: int, seller_id: int) -> InlineKeyboardMarkup:
    """Клавиатура действий для заявки"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="👤 Связаться с покупателем", 
                           callback_data=f"admin_contact_buyer:{request_id}:{buyer_id}"),
        InlineKeyboardButton(text="👤 Связаться с продавцом", 
                           callback_data=f"admin_contact_seller:{request_id}:{seller_id}")
    )
    builder.row(
        InlineKeyboardButton(text="🗑 Удалить заявку", 
                           callback_data=f"admin_delete_request:{request_id}"),
        InlineKeyboardButton(text="◀️ Назад", 
                           callback_data="admin_active_requests")
    )
    return builder.as_markup()

def get_admin_ad_keyboard(ad_id: int) -> InlineKeyboardMarkup:
    """Клавиатура для объявления в админке"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🗑 ПОЛНОЕ УДАЛЕНИЕ", 
                           callback_data=f"admin_delete_ad:{ad_id}"),
        InlineKeyboardButton(text="◀️ Назад", 
                           callback_data="admin_all_ads")
    )
    return builder.as_markup()

def get_admin_back_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура назад"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="◀️ Назад", callback_data="admin_main")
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