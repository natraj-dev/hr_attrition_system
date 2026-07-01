from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.openapi.utils import get_openapi
from contextlib import asynccontextmanager
import logging

from app.core.config import settings
from app.core.logging import setup_logging
from app.db.session import init_db
from app.routers.router import api_router
from app.middleware.middleware import (
    RateLimitMiddleware, RequestLoggingMiddleware, SecurityHeadersMiddleware
)

setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    try:
        init_db()
        logger.info("Database initialized")
    except Exception as e:
        logger.error(f"DB init error: {e}")

    # Start scheduler for auto-retraining
    if settings.ML_AUTO_RETRAIN:
        try:
            from apscheduler.schedulers.asyncio import AsyncIOScheduler
            scheduler = AsyncIOScheduler()
            scheduler.add_job(
                _scheduled_retrain,
                "cron",
                hour=2, minute=0, day_of_week="sun",
                id="auto_retrain",
            )
            scheduler.start()
            logger.info("APScheduler started (weekly auto-retrain)")
            app.state.scheduler = scheduler
        except Exception as e:
            logger.warning(f"Scheduler not started: {e}")

    yield

    if hasattr(app.state, "scheduler"):
        app.state.scheduler.shutdown()
    logger.info("Application shutdown")


async def _scheduled_retrain():
    """Automated weekly model retraining."""
    from app.db.session import SessionLocal
    from app.ml.ml_service import MLService
    db = SessionLocal()
    try:
        logger.info("Running scheduled model retraining...")
        MLService(db).train_all_models(
            ["logistic_regression", "random_forest", "xgboost"],
            notes="Automated weekly retraining",
        )
    except Exception as e:
        logger.error(f"Scheduled retraining failed: {e}")
    finally:
        db.close()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Enterprise HR Attrition Prediction System API",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom middleware
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(RequestLoggingMiddleware)

# Include API routes
app.include_router(api_router)


# Global exception handlers
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. Please try again later."},
    )


@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
    }


@app.get("/", tags=["Root"])
async def root():
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "docs": "/docs",
        "version": settings.APP_VERSION,
    }


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    schema = get_openapi(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="Complete HR Attrition Prediction API with ML, AI Recommendations, and Analytics",
        routes=app.routes,
    )
    schema["info"]["x-logo"] = {
        "url": "https://fastapi.tiangolo.com/img/logo-margin/logo-teal.png"}
    schema["components"]["securitySchemes"] = {
        "BearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
    }
    schema["security"] = [{"BearerAuth": []}]
    app.openapi_schema = schema
    return app.openapi_schema


app.openapi = custom_openapi
