import json
from pathlib import Path
from config import AGENCY_CONTACTS_FILE

def load_agency_contacts() -> dict:
    """Загрузить контакты агентства из файла"""
    try:
        with open(AGENCY_CONTACTS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        # Создаем файл с дефолтными контактами
        default_contacts = {
            "full_name": "Агентство Недвижимости 'Домовой'",
            "description": "Профессиональное агентство недвижимости с 10-летним опытом работы. Поможем купить, продать или арендовать квартиру.",
            "phone": "+7 (999) 123-45-67",
            "email": "info@domovoy.ru",
            "address": "г. Воронеж, ул. Примерная, д. 1, офис 101",
            "work_hours": "Пн-Пт 9:00-20:00, Сб-Вс 10:00-18:00",
            "photo_file_id": "",
            "website": "www.domovoy.ru"
        }
        save_agency_contacts(default_contacts)
        return default_contacts

def save_agency_contacts(contacts: dict):
    """Сохранить контакты агентства в файл"""
    with open(AGENCY_CONTACTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(contacts, f, ensure_ascii=False, indent=2)

def update_agency_photo(file_id: str):
    """Обновить photo_file_id в контактах агентства"""
    contacts = load_agency_contacts()
    contacts["photo_file_id"] = file_id
    save_agency_contacts(contacts)