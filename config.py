import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent

BOT_TOKEN = os.getenv('BOT_TOKEN')
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не найден в .env файле")

# ID администраторов
ADMIN_IDS = [
    893054600,    # Первый админ
    154186302,    # Второй админ (добавлен)
]

# База данных
DB_NAME = "realty.db"
DB_PATH = f"sqlite+aiosqlite:///{BASE_DIR / DB_NAME}"

# Файл контактов агентства
AGENCY_CONTACTS_FILE = BASE_DIR / "agency_contacts.json"

# Типы пользователей
USER_TYPE_REGULAR = "regular"  # 2 объявления, 30 дней
USER_TYPE_REALTOR = "realtor"  # 5 объявлений, 60 дней

# Лимиты для разных типов пользователей
USER_LIMITS = {
    USER_TYPE_REGULAR: {
        "max_ads": 2,
        "days": 30,
        "name": "Продавец",
        "description": "• До 2 активных объявлений\n• Срок размещения: 30 дней"
    },
    USER_TYPE_REALTOR: {
        "max_ads": 5,
        "days": 60,
        "name": "Риелтор",
        "description": "• До 5 активных объявлений\n• Срок размещения: 60 дней"
    }
}