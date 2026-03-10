from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

# НОВОЕ Главное меню
main_kb = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="🏢 Новостройки"),
            KeyboardButton(text="🏠 Вторичное жильё")
        ],
        [
            KeyboardButton(text="👤 Частный продавец"),
            KeyboardButton(text="👤 Риэлтор")
        ],
        [
            KeyboardButton(text="🏢 Агентство недвижимости Этажи")
        ],
        [
            KeyboardButton(text="🏦 Ипотека")
        ]
    ],
    resize_keyboard=True,
    input_field_placeholder="Выберите действие..."
)

# Главное меню для риелторов
main_realtor_kb = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="🏢 Новостройки"),
            KeyboardButton(text="🏠 Вторичное жильё")
        ],
        [
            KeyboardButton(text="👤 Мой профиль")
        ],
        [
            KeyboardButton(text="🏢 Агентство недвижимости Этажи")
        ],
        [
            KeyboardButton(text="🏦 Ипотека")
        ]
    ],
    resize_keyboard=True,
    input_field_placeholder="Выберите действие..."
)

# Меню без кнопки "Риэлтор" (после подачи заявки)
main_without_realtor_kb = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="🏢 Новостройки"),
            KeyboardButton(text="🏠 Вторичное жильё")
        ],
        [
            KeyboardButton(text="👤 Частный продавец")
        ],
        [
            KeyboardButton(text="🏢 Агентство недвижимости Этажи")
        ],
        [
            KeyboardButton(text="🏦 Ипотека")
        ]
    ],
    resize_keyboard=True,
    input_field_placeholder="Выберите действие..."
)

# ===== НОВАЯ КЛАВИАТУРА ДЛЯ ИПОТЕКИ =====
mortgage_kb = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="👨‍👩‍👧‍👦 Семейная"),
            KeyboardButton(text="🎖 Военная")
        ],
        [
            KeyboardButton(text="💻 IT"),
            KeyboardButton(text="🏠 Новые территории")
        ],
        [
            KeyboardButton(text="📊 Базовая"),
            KeyboardButton(text="👨‍💼 Консультация специалиста")
        ],
        [
            KeyboardButton(text="◀️ Назад")
        ]
    ],
    resize_keyboard=True,
    input_field_placeholder="Выберите тип ипотеки..."
)

# Меню просмотра объявлений
view_ads_kb = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="В меню"),
            KeyboardButton(text="Фильтры")
        ]
    ],
    resize_keyboard=True,
    input_field_placeholder="Навигация по объявлениям..."
)

# Меню продавца/риелтора
seller_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="В меню")],
        [
            KeyboardButton(text="📝 Создать объявление"),
            KeyboardButton(text="📋 Мои объявления")
        ],
        [KeyboardButton(text="✏️ Изменить профиль")]
    ],
    resize_keyboard=True,
    input_field_placeholder="Выберите действие..."
)

# Клавиатура для выбора типа недвижимости
property_type_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🏢 Новостройка")],
        [KeyboardButton(text="🏠 Вторичное жильё")],
        [KeyboardButton(text="Отмена")]
    ],
    resize_keyboard=True
)

# Клавиатура для подачи заявки на риелтора
realtor_application_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📝 Подать заявку")],
        [KeyboardButton(text="В меню")]
    ],
    resize_keyboard=True
)

# Клавиатура для выбора что редактировать в профиле
edit_profile_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="👤 Имя")],
        [KeyboardButton(text="📞 Телефон")],
        [KeyboardButton(text="📷 Фото")],
        [KeyboardButton(text="📝 Описание")],
        [KeyboardButton(text="◀️ Назад")]
    ],
    resize_keyboard=True
)

# Клавиатура для выбора поля редактирования объявления
edit_ad_choice_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="💰 Цена")],
        [KeyboardButton(text="🏠 Количество комнат")],
        [KeyboardButton(text="📍 Район")],
        [KeyboardButton(text="🏠 Адрес")],
        [KeyboardButton(text="📐 Площадь")],
        [KeyboardButton(text="🛗 Этаж")],
        [KeyboardButton(text="📷 Фото")],
        [KeyboardButton(text="📝 Описание")],
        [KeyboardButton(text="✅ Сохранить")],
        [KeyboardButton(text="◀️ Назад к объявлениям")]
    ],
    resize_keyboard=True
)

# Клавиатура для сохранения/отмены при редактировании
edit_ad_save_cancel_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="✅ Сохранить")],
        [KeyboardButton(text="❌ Отмена")]
    ],
    resize_keyboard=True
)

# Клавиатура возврата в меню продавца
back_to_seller_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="В меню продавца")]
    ],
    resize_keyboard=True
)

# Клавиатура отмены
cancel_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Отмена")]
    ],
    resize_keyboard=True
)

# Клавиатура "Далее"
next_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Далее")],
        [KeyboardButton(text="Отмена")]
    ],
    resize_keyboard=True
)

# Клавиатура для выбора оставить или изменить
keep_or_change_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="✅ Оставить"), KeyboardButton(text="✏️ Изменить")],
        [KeyboardButton(text="Отмена")]
    ],
    resize_keyboard=True
)

# Админ-панель
admin_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📋 Все объявления")],
        [KeyboardButton(text="📝 Активные заявки")],
        [KeyboardButton(text="👤 Заявки на риелтора")],
        [KeyboardButton(text="🏦 Заявки на ипотеку")],
        [KeyboardButton(text="↩️ Выйти из админки")]
    ],
    resize_keyboard=True,
    input_field_placeholder="Админ-панель..."
)

# Кнопки для выбора количества комнат
rooms_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🏠 1-комнатная,Студия,Евро")],
        [KeyboardButton(text="🏠 2-комнатная")],
        [KeyboardButton(text="🏠 3-комнатная")],
        [KeyboardButton(text="🏠 4+ комнат")],
        [KeyboardButton(text="🏠 Дом-Участок")],
        [KeyboardButton(text="Отмена")]
    ],
    resize_keyboard=True
)

# Районы Воронежа
districts_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Центральный"), KeyboardButton(text="Левобережный")],
        [KeyboardButton(text="Советский"), KeyboardButton(text="Коминтерновский")],
        [KeyboardButton(text="Ленинский"), KeyboardButton(text="Железнодорожный")],
        [KeyboardButton(text="Пригород"), KeyboardButton(text="Другой район")],
        [KeyboardButton(text="Отмена")]
    ],
    resize_keyboard=True
)

# Клавиатура для завершения загрузки фото
photos_done_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Готово")],
        [KeyboardButton(text="Отмена")]
    ],
    resize_keyboard=True
)

# Клавиатура подтверждения публикации
publish_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="✅ Опубликовать")],
        [KeyboardButton(text="❌ Не публиковать")]
    ],
    resize_keyboard=True
)

# Клавиатура для описания
description_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Отмена")]
    ],
    resize_keyboard=True
)

# ===== КЛАВИАТУРЫ ДЛЯ ФИЛЬТРОВ =====

# Основное меню фильтров
filter_main_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📍 Районы")],
        [KeyboardButton(text="🏠 Количество комнат")],
        [KeyboardButton(text="💰 Цена")],
        [KeyboardButton(text="✅ Применить фильтры")],
        [KeyboardButton(text="🔄 Сбросить фильтры")],
        [KeyboardButton(text="В меню")]
    ],
    resize_keyboard=True,
    input_field_placeholder="Выберите фильтр..."
)

# Клавиатура для выбора районов
districts_filter_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📍 Центральный")],
        [KeyboardButton(text="📍 Левобережный")],
        [KeyboardButton(text="📍 Советский")],
        [KeyboardButton(text="📍 Коминтерновский")],
        [KeyboardButton(text="📍 Ленинский")],
        [KeyboardButton(text="📍 Железнодорожный")],
        [KeyboardButton(text="📍 Пригород")],
        [KeyboardButton(text="📍 Другой район")],
        [KeyboardButton(text="↩️ К фильтрам")]
    ],
    resize_keyboard=True
)

# Клавиатура для выбора количества комнат
rooms_filter_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🏠 1-комнатная,Студия,Евро")],
        [KeyboardButton(text="🏠 2-комнатная")],
        [KeyboardButton(text="🏠 3-комнатная")],
        [KeyboardButton(text="🏠 4+ комнат")],
        [KeyboardButton(text="🏠 Дом-Участок")],
        [KeyboardButton(text="↩️ К фильтрам")]
    ],
    resize_keyboard=True
)

# Клавиатура для ввода цены
price_filter_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="↩️ К фильтрам")]
    ],
    resize_keyboard=True,
    input_field_placeholder="Введите максимальную цену в рублях..."
)