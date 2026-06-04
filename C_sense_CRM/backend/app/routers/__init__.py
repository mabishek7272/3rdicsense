# Router exports
from .auth import router as auth_router
from .customers import router as customers_router
from .devices import router as devices_router
from .alerts import router as alerts_router
from .subscriptions import router as subscriptions_router
from .dashboard import router as dashboard_router
from .resellers import router as resellers_router
from .usecases import router as usecases_router

__all__ = [
    "auth_router",
    "customers_router", 
    "devices_router",
    "alerts_router",
    "subscriptions_router",
    "dashboard_router",
    "resellers_router",
    "usecases_router"
]
