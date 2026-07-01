from fastapi import APIRouter

from app.routers.auth import router as auth_router
from app.routers.employees import router as employees_router
from app.routers.ml import router as ml_router
from app.routers.other import (
    departments_router,
    analytics_router,
    notifications_router,
    reports_router,
    ai_router,
    admin_router,
)

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth_router)
api_router.include_router(employees_router)
api_router.include_router(ml_router)
api_router.include_router(departments_router)
api_router.include_router(analytics_router)
api_router.include_router(notifications_router)
api_router.include_router(reports_router)
api_router.include_router(ai_router)
api_router.include_router(admin_router)
