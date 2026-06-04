# routers package
# Exports all modular FastAPI routers for CSense backend
from .auth import router as auth_router
from .users import router as users_router
from .cameras import router as cameras_router
from .notifications import router as notifications_router
from .management import router as management_router
from .detection import router as detection_router
from .edge import router as edge_router
from .parking import router as parking_router
from .misc import router as misc_router

__all__ = [
    "auth_router",
    "users_router",
    "cameras_router",
    "notifications_router",
    "management_router",
    "detection_router",
    "edge_router",
    "parking_router",
    "misc_router",
]
