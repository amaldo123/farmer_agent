from app.routers.auth import router as auth_router
from app.routers.farmers import router as farmers_router
from app.routers.crops import router as crops_router
from app.routers.crop_history import router as crop_history_router
from app.routers.weather import router as weather_router
from app.routers.interactions import router as interactions_router
from app.routers.chat import router as chat_router
from app.routers.hitl import router as hitl_router
from app.routers.admin import router as admin_router
from app.routers.ws_orchestrator import router as ws_router
from app.routers.predictions import router as predictions_router

__all__ = [
    "auth_router",
    "farmers_router",
    "crops_router",
    "crop_history_router",
    "weather_router",
    "interactions_router",
    "chat_router",
    "hitl_router",
    "admin_router",
    "ws_router",
    "predictions_router",
]
