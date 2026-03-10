from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, Text, DateTime
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.sql import func
import json
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, index=True)
    telegram_id = Column(Integer, unique=True, nullable=False, index=True)
    full_name = Column(String(200), nullable=True)
    phone = Column(String(20), nullable=True)
    photo_file_id = Column(String(500), nullable=False, default="")
    description = Column(Text, nullable=True)
    user_type = Column(String(20), default="regular", nullable=False)
    is_realtor = Column(Boolean, default=False)
    
    ads = relationship("Ad", back_populates="seller", cascade="all, delete-orphan")
    requests_as_buyer = relationship("Request", foreign_keys="Request.buyer_id", back_populates="buyer")
    realtor_application = relationship("RealtorApplication", back_populates="user", uselist=False)
    mortgage_requests = relationship("MortgageRequest", back_populates="user", cascade="all, delete-orphan")


class Ad(Base):
    __tablename__ = 'ads'
    
    id = Column(Integer, primary_key=True, index=True)
    seller_id = Column(Integer, ForeignKey('users.id', ondelete="CASCADE"), nullable=False)
    
    property_type = Column(String(20), nullable=False, default="secondary")  # "new" или "secondary"
    
    price = Column(Integer, nullable=False)
    rooms = Column(Integer, nullable=False)
    district = Column(String(100), nullable=False)
    address = Column(String(200), nullable=True)
    square = Column(Float, nullable=False)
    floor = Column(Integer, nullable=False)
    photos = Column(Text, nullable=False, default="[]")
    description = Column(Text, nullable=True)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=True)
    
    seller = relationship("User", back_populates="ads")
    requests = relationship("Request", back_populates="ad", cascade="all, delete-orphan")
    
    def get_photos_list(self):
        """Получить список фото из JSON строки"""
        if not self.photos:
            return []
        try:
            if isinstance(self.photos, list):
                return self.photos
            if isinstance(self.photos, str):
                if not self.photos or self.photos == "":
                    return []
                photos = json.loads(self.photos)
                if isinstance(photos, list):
                    return photos
            return []
        except Exception as e:
            logger.error(f"Ошибка парсинга photos для объявления {self.id}: {e}")
            return []
    
    def days_left(self):
        """Сколько дней осталось до удаления"""
        if not self.expires_at:
            return 0
        delta = self.expires_at - datetime.now()
        return max(0, delta.days)


class Request(Base):
    __tablename__ = 'requests'
    
    id = Column(Integer, primary_key=True, index=True)
    ad_id = Column(Integer, ForeignKey('ads.id', ondelete="CASCADE"), nullable=False)
    buyer_id = Column(Integer, ForeignKey('users.id', ondelete="CASCADE"), nullable=False)
    message = Column(Text, nullable=False)
    
    status = Column(String(20), default="new", nullable=False)
    admin_id = Column(Integer, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    ad = relationship("Ad", back_populates="requests")
    buyer = relationship("User", foreign_keys=[buyer_id], back_populates="requests_as_buyer")


class RealtorApplication(Base):
    __tablename__ = 'realtor_applications'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete="CASCADE"), nullable=False, unique=True)
    full_name = Column(String(200), nullable=False)
    phone = Column(String(20), nullable=False)
    photo_file_id = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    
    status = Column(String(20), default="pending", nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)
    processed_by = Column(Integer, nullable=True)
    
    user = relationship("User", back_populates="realtor_application")


# НОВАЯ МОДЕЛЬ: Заявки на ипотеку
class MortgageRequest(Base):
    __tablename__ = 'mortgage_requests'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete="CASCADE"), nullable=False)
    mortgage_type = Column(String(50), nullable=False)  # family, military, it, new_territories, base, consultation
    status = Column(String(20), default="new", nullable=False)  # new, processed
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)
    processed_by = Column(Integer, nullable=True)
    
    user = relationship("User", foreign_keys=[user_id], back_populates="mortgage_requests")