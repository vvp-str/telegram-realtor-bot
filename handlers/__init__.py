from .common import router as common_router
from .buyer_handlers import router as buyer_router
from .seller_handlers import router as seller_router
from .request_handlers import router as request_router
from .admin_handlers import router as admin_router
from .filter_handlers import router as filter_router
from .mortgage_handlers import router as mortgage_router  # НОВЫЙ ИМПОРТ

__all__ = [
    'common_router', 
    'buyer_router', 
    'seller_router', 
    'request_router', 
    'admin_router',
    'filter_router',
    'mortgage_router'  # НОВЫЙ
]