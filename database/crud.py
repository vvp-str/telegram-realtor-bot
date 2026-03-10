from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, func, desc, and_
from sqlalchemy.orm import selectinload
from .models import User, Ad, Request, RealtorApplication, MortgageRequest
from config import USER_LIMITS, USER_TYPE_REGULAR, USER_TYPE_REALTOR
from datetime import datetime, timedelta
import json
import logging

logger = logging.getLogger(__name__)

# === Работа с пользователями ===

async def get_or_create_user(session: AsyncSession, telegram_id: int) -> User:
    """Получить пользователя или создать нового"""
    result = await session.execute(
        select(User).where(User.telegram_id == telegram_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        user = User(
            telegram_id=telegram_id,
            full_name=None,
            phone=None,
            photo_file_id="",
            description=None,
            user_type="regular",
            is_realtor=False
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        logger.info(f"Создан новый пользователь: {telegram_id}")
    
    return user

async def update_user_profile(session: AsyncSession, telegram_id: int, full_name: str = None, phone: str = None, photo_file_id: str = None, description: str = None) -> User:
    """Обновить профиль пользователя"""
    update_data = {}
    if full_name:
        update_data['full_name'] = full_name
    if phone:
        update_data['phone'] = phone
    if photo_file_id is not None:
        update_data['photo_file_id'] = photo_file_id if photo_file_id else ""
    if description is not None:
        update_data['description'] = description
    
    if update_data:
        await session.execute(
            update(User)
            .where(User.telegram_id == telegram_id)
            .values(**update_data)
        )
        await session.commit()
    
    result = await session.execute(
        select(User).where(User.telegram_id == telegram_id)
    )
    return result.scalar_one()

async def save_user_phone(session: AsyncSession, telegram_id: int, phone: str) -> User:
    """Сохранить номер телефона пользователя"""
    return await update_user_profile(session, telegram_id, None, phone, None, None)

async def get_user_by_id(session: AsyncSession, user_id: int) -> User:
    """Получить пользователя по ID"""
    result = await session.execute(
        select(User).where(User.id == user_id)
    )
    return result.scalar_one_or_none()

async def get_user_by_telegram_id(session: AsyncSession, telegram_id: int) -> User:
    """Получить пользователя по Telegram ID"""
    result = await session.execute(
        select(User).where(User.telegram_id == telegram_id)
    )
    return result.scalar_one_or_none()

async def approve_realtor(session: AsyncSession, telegram_id: int) -> User:
    """Подтвердить пользователя как риелтора"""
    await session.execute(
        update(User)
        .where(User.telegram_id == telegram_id)
        .values(
            user_type=USER_TYPE_REALTOR,
            is_realtor=True
        )
    )
    await session.commit()
    
    result = await session.execute(
        select(User).where(User.telegram_id == telegram_id)
    )
    return result.scalar_one()

async def check_user_limits(session: AsyncSession, telegram_id: int) -> dict:
    """Проверить лимиты пользователя"""
    user = await get_user_by_telegram_id(session, telegram_id)
    
    if not user:
        return {"can_create": False, "current": 0, "max": 0, "days": 0}
    
    result = await session.execute(
        select(func.count()).select_from(Ad)
        .where(
            and_(
                Ad.seller_id == user.id,
                Ad.is_active == True
            )
        )
    )
    active_count = result.scalar() or 0
    
    if user.is_realtor:
        limits = USER_LIMITS[USER_TYPE_REALTOR]
    else:
        limits = USER_LIMITS[USER_TYPE_REGULAR]
    
    return {
        "can_create": active_count < limits["max_ads"],
        "current": active_count,
        "max": limits["max_ads"],
        "days": limits["days"],
        "user_type": user.user_type,
        "user_type_name": limits["name"],
        "is_realtor": user.is_realtor
    }

async def get_profile_info(session: AsyncSession, telegram_id: int) -> dict:
    """Получить информацию о профиле пользователя"""
    user = await get_user_by_telegram_id(session, telegram_id)
    
    if not user:
        return {}
    
    limits = await check_user_limits(session, telegram_id)
    
    return {
        "full_name": user.full_name,
        "phone": user.phone,
        "photo_file_id": user.photo_file_id,
        "description": user.description,
        "user_type": user.user_type,
        "user_type_name": limits["user_type_name"],
        "current_ads": limits["current"],
        "max_ads": limits["max"],
        "days": limits["days"],
        "is_realtor": user.is_realtor
    }

# === Работа с заявками на риелтора ===

async def create_realtor_application(session: AsyncSession, telegram_id: int, full_name: str, phone: str, photo_file_id: str, description: str) -> RealtorApplication:
    """Создать заявку на риелтора"""
    user = await get_user_by_telegram_id(session, telegram_id)
    
    if not user:
        return None
    
    result = await session.execute(
        select(RealtorApplication).where(RealtorApplication.user_id == user.id)
    )
    existing = result.scalar_one_or_none()
    
    if existing:
        if existing.status == "pending":
            return None
        elif existing.status == "approved":
            return None
        else:
            await session.delete(existing)
            await session.commit()
    
    application = RealtorApplication(
        user_id=user.id,
        full_name=full_name,
        phone=phone,
        photo_file_id=photo_file_id,
        description=description,
        status="pending"
    )
    
    session.add(application)
    await session.commit()
    await session.refresh(application)
    
    logger.info(f"Создана заявка на риелтора #{application.id} для пользователя {telegram_id}")
    return application

async def get_pending_realtor_applications(session: AsyncSession) -> list[RealtorApplication]:
    """Получить все ожидающие заявки на риелтора"""
    result = await session.execute(
        select(RealtorApplication)
        .where(RealtorApplication.status == "pending")
        .order_by(RealtorApplication.created_at.desc())
        .options(selectinload(RealtorApplication.user))
    )
    return result.scalars().all()

async def get_realtor_application_by_id(session: AsyncSession, app_id: int) -> RealtorApplication:
    """Получить заявку по ID"""
    result = await session.execute(
        select(RealtorApplication)
        .where(RealtorApplication.id == app_id)
        .options(selectinload(RealtorApplication.user))
    )
    return result.scalar_one_or_none()

async def process_realtor_application(session: AsyncSession, app_id: int, admin_id: int, approve: bool) -> bool:
    """Обработать заявку на риелтора"""
    result = await session.execute(
        select(RealtorApplication)
        .where(RealtorApplication.id == app_id)
        .options(selectinload(RealtorApplication.user))
    )
    application = result.scalar_one_or_none()
    
    if not application:
        return False
    
    user = application.user
    
    if approve:
        application.status = "approved"
        application.processed_at = datetime.now()
        application.processed_by = admin_id
        
        user.user_type = USER_TYPE_REALTOR
        user.is_realtor = True
        user.full_name = application.full_name
        user.phone = application.phone
        user.photo_file_id = application.photo_file_id
        user.description = application.description
        
        await session.commit()
        logger.info(f"Заявка #{app_id} одобрена администратором {admin_id}")
    else:
        application.status = "rejected"
        application.processed_at = datetime.now()
        application.processed_by = admin_id
        await session.commit()
        logger.info(f"Заявка #{app_id} отклонена администратором {admin_id}")
    
    return True

async def check_realtor_application_status(session: AsyncSession, telegram_id: int) -> dict:
    """Проверить статус заявки на риелтора"""
    user = await get_user_by_telegram_id(session, telegram_id)
    
    if not user:
        return {"exists": False}
    
    if user.is_realtor:
        return {"exists": True, "status": "approved", "is_realtor": True}
    
    result = await session.execute(
        select(RealtorApplication).where(RealtorApplication.user_id == user.id)
    )
    application = result.scalar_one_or_none()
    
    if not application:
        return {"exists": False}
    
    return {
        "exists": True,
        "status": application.status,
        "created_at": application.created_at,
        "is_realtor": False
    }

# === НОВЫЕ ФУНКЦИИ: Работа с заявками на ипотеку ===

async def create_mortgage_request(session: AsyncSession, telegram_id: int, mortgage_type: str) -> MortgageRequest:
    """Создать заявку на ипотеку"""
    user = await get_user_by_telegram_id(session, telegram_id)
    
    if not user:
        return None
    
    mortgage_request = MortgageRequest(
        user_id=user.id,
        mortgage_type=mortgage_type,
        status="new"
    )
    
    session.add(mortgage_request)
    await session.commit()
    await session.refresh(mortgage_request)
    
    logger.info(f"Создана заявка на ипотеку #{mortgage_request.id} для пользователя {telegram_id}, тип: {mortgage_type}")
    return mortgage_request

async def get_new_mortgage_requests(session: AsyncSession) -> list[MortgageRequest]:
    """Получить все новые заявки на ипотеку"""
    result = await session.execute(
        select(MortgageRequest)
        .where(MortgageRequest.status == "new")
        .order_by(MortgageRequest.created_at.desc())
        .options(selectinload(MortgageRequest.user))
    )
    return result.scalars().all()

async def get_mortgage_request_by_id(session: AsyncSession, request_id: int) -> MortgageRequest:
    """Получить заявку на ипотеку по ID"""
    result = await session.execute(
        select(MortgageRequest)
        .where(MortgageRequest.id == request_id)
        .options(selectinload(MortgageRequest.user))
    )
    return result.scalar_one_or_none()

async def process_mortgage_request(session: AsyncSession, request_id: int, admin_id: int) -> bool:
    """Отметить заявку на ипотеку как обработанную"""
    result = await session.execute(
        select(MortgageRequest).where(MortgageRequest.id == request_id)
    )
    mortgage_request = result.scalar_one_or_none()
    
    if not mortgage_request:
        return False
    
    mortgage_request.status = "processed"
    mortgage_request.processed_at = datetime.now()
    mortgage_request.processed_by = admin_id
    await session.commit()
    
    logger.info(f"Заявка на ипотеку #{request_id} обработана администратором {admin_id}")
    return True

# === Работа с объявлениями ===

async def create_ad(session: AsyncSession, ad_data: dict, telegram_id: int) -> Ad:
    """Создать новое объявление"""
    user = await get_user_by_telegram_id(session, telegram_id)
    
    if not user:
        logger.error(f"Пользователь {telegram_id} не найден")
        return None
    
    limits = await check_user_limits(session, telegram_id)
    if not limits["can_create"]:
        logger.warning(f"Пользователь {telegram_id} достиг лимита объявлений")
        return None
    
    days = limits["days"]
    expires_at = datetime.now() + timedelta(days=days)
    
    photos_json = ad_data.get('photos', '[]')
    if isinstance(photos_json, list):
        photos_json = json.dumps(photos_json)
    elif not isinstance(photos_json, str):
        photos_json = '[]'
    
    logger.info(f"Сохраняем фото в БД: {photos_json}")
    
    ad = Ad(
        seller_id=user.id,
        property_type=ad_data.get('property_type', 'secondary'),
        price=ad_data['price'],
        rooms=ad_data['rooms'],
        district=ad_data['district'],
        address=ad_data.get('address', ''),
        square=ad_data['square'],
        floor=ad_data['floor'],
        photos=photos_json,
        description=ad_data.get('description', ''),
        is_active=True,
        expires_at=expires_at
    )
    
    session.add(ad)
    await session.commit()
    await session.refresh(ad)
    
    saved_photos = ad.get_photos_list()
    logger.info(f"Создано новое объявление #{ad.id} для пользователя {telegram_id} с фото: {saved_photos}")
    
    return ad

async def get_ads_by_property_type(session: AsyncSession, property_type: str) -> list[Ad]:
    """Получить все активные объявления по типу недвижимости"""
    result = await session.execute(
        select(Ad)
        .where(
            and_(
                Ad.is_active == True,
                Ad.property_type == property_type
            )
        )
        .order_by(Ad.created_at.desc())
        .options(selectinload(Ad.seller))
    )
    ads = result.scalars().all()
    
    for ad in ads:
        photos = ad.get_photos_list()
        logger.info(f"Объявление #{ad.id} ({property_type}): загружено {len(photos)} фото")
    
    return ads

async def get_user_ads(session: AsyncSession, telegram_id: int) -> list[Ad]:
    """Получить все активные объявления пользователя"""
    result = await session.execute(
        select(Ad)
        .join(User, User.id == Ad.seller_id)
        .where(
            and_(
                User.telegram_id == telegram_id,
                Ad.is_active == True
            )
        )
        .order_by(Ad.created_at.desc())
        .options(selectinload(Ad.seller))
    )
    ads = result.scalars().all()
    
    for ad in ads:
        photos = ad.get_photos_list()
        logger.info(f"Объявление #{ad.id}: загружено {len(photos)} фото")
    
    return ads

async def get_all_active_ads(session: AsyncSession) -> list[Ad]:
    """Получить все активные объявления"""
    result = await session.execute(
        select(Ad)
        .where(Ad.is_active == True)
        .order_by(Ad.created_at.desc())
        .options(selectinload(Ad.seller))
    )
    return result.scalars().all()

async def get_all_ads(session: AsyncSession) -> list[Ad]:
    """Получить ВСЕ объявления"""
    result = await session.execute(
        select(Ad)
        .order_by(desc(Ad.created_at))
        .options(selectinload(Ad.seller))
    )
    return result.scalars().all()

async def get_ad_by_id(session: AsyncSession, ad_id: int) -> Ad:
    """Получить объявление по ID"""
    result = await session.execute(
        select(Ad)
        .where(Ad.id == ad_id)
        .options(selectinload(Ad.seller))
    )
    ad = result.scalar_one_or_none()
    
    if ad:
        photos = ad.get_photos_list()
        logger.info(f"Объявление #{ad_id}: загружено {len(photos)} фото")
    
    return ad

async def delete_ad(session: AsyncSession, ad_id: int, telegram_id: int = None) -> bool:
    """Удалить объявление"""
    if telegram_id:
        result = await session.execute(
            select(Ad)
            .join(User, User.id == Ad.seller_id)
            .where(
                and_(
                    Ad.id == ad_id,
                    User.telegram_id == telegram_id
                )
            )
        )
        ad = result.scalar_one_or_none()
    else:
        result = await session.execute(
            select(Ad).where(Ad.id == ad_id)
        )
        ad = result.scalar_one_or_none()
    
    if ad:
        await session.delete(ad)
        await session.commit()
        logger.info(f"Удалено объявление #{ad_id}")
        return True
    return False

async def update_ad(session: AsyncSession, ad_id: int, telegram_id: int, update_data: dict) -> Ad:
    """Обновить объявление"""
    result = await session.execute(
        select(Ad)
        .join(User, User.id == Ad.seller_id)
        .where(
            and_(
                Ad.id == ad_id,
                User.telegram_id == telegram_id
            )
        )
    )
    ad = result.scalar_one_or_none()
    
    if not ad:
        logger.warning(f"Объявление #{ad_id} не найдено или не принадлежит пользователю {telegram_id}")
        return None
    
    for key, value in update_data.items():
        if hasattr(ad, key):
            setattr(ad, key, value)
    
    await session.commit()
    await session.refresh(ad)
    
    logger.info(f"Обновлено объявление #{ad_id}")
    return ad

async def cleanup_expired_ads(session: AsyncSession) -> int:
    """Удалить истекшие объявления"""
    now = datetime.now()
    
    result = await session.execute(
        select(Ad).where(
            and_(
                Ad.is_active == True,
                Ad.expires_at < now
            )
        )
    )
    expired_ads = result.scalars().all()
    
    count = 0
    for ad in expired_ads:
        await session.delete(ad)
        count += 1
        logger.info(f"Автоматически удалено истекшее объявление #{ad.id}")
    
    if count > 0:
        await session.commit()
    
    return count

# === Работа с заявками на объявления ===

async def create_request(session: AsyncSession, ad_id: int, buyer_id: int, message: str) -> Request:
    """Создать новую заявку"""
    request = Request(
        ad_id=ad_id,
        buyer_id=buyer_id,
        message=message,
        status="new"
    )
    session.add(request)
    await session.commit()
    await session.refresh(request)
    return request

async def get_active_requests(session: AsyncSession) -> list[Request]:
    """Получить все активные (новые) заявки"""
    result = await session.execute(
        select(Request)
        .where(Request.status == "new")
        .order_by(Request.created_at.desc())
        .options(
            selectinload(Request.ad).selectinload(Ad.seller),
            selectinload(Request.buyer)
        )
    )
    return result.scalars().all()

async def delete_request(session: AsyncSession, request_id: int) -> bool:
    """Удалить заявку"""
    result = await session.execute(
        select(Request).where(Request.id == request_id)
    )
    request = result.scalar_one_or_none()
    
    if request:
        request.status = "deleted"
        await session.commit()
        return True
    return False