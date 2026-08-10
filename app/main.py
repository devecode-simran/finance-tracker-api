"""FastAPI application entry point.

Step 1 scope: app factory, CORS, and a health-check endpoint. Feature
routers (auth, accounts, transactions, ...) are registered here in later
steps once each module exists, keeping this file the single place that
wires the app together.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.exception_handlers import app_error_handler
from app.db import registry as _model_registry  # noqa: F401  (see module docstring)
from app.features.analytics.router import router as analytics_router
from app.features.auth.router import router as auth_router
from app.features.budgets.router import router as budgets_router
from app.features.categories.router import router as categories_router
from app.features.dashboard.router import router as dashboard_router
from app.features.export.router import router as export_router
from app.features.goals.router import router as goals_router
from app.features.notifications.router import router as notifications_router
from app.features.search.router import router as search_router
from app.features.transactions.router import router as transactions_router
from app.features.users.router import router as users_router
from app.shared.exceptions import AppError

settings = get_settings()


def create_app() -> FastAPI:
    """Application factory.

    Using a factory (instead of a module-level app instance) makes it easy
    to build multiple app instances with different settings for tests.
    """
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
        docs_url=f"{settings.api_v1_prefix}/docs",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_exception_handler(AppError, app_error_handler)

    app.include_router(auth_router, prefix=settings.api_v1_prefix)
    app.include_router(categories_router, prefix=settings.api_v1_prefix)
    app.include_router(transactions_router, prefix=settings.api_v1_prefix)
    app.include_router(budgets_router, prefix=settings.api_v1_prefix)
    app.include_router(goals_router, prefix=settings.api_v1_prefix)
    app.include_router(analytics_router, prefix=settings.api_v1_prefix)
    app.include_router(notifications_router, prefix=settings.api_v1_prefix)
    app.include_router(search_router, prefix=settings.api_v1_prefix)
    app.include_router(export_router, prefix=settings.api_v1_prefix)
    app.include_router(users_router, prefix=settings.api_v1_prefix)
    app.include_router(dashboard_router, prefix=settings.api_v1_prefix)

    @app.get("/health", tags=["health"])
    def health_check() -> dict[str, str]:
        return {"status": "ok", "environment": settings.environment}

    return app


app = create_app()
