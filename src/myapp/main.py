from __future__ import annotations

from fastapi import FastAPI

from myapp.api.routes import router
from myapp.config import Settings, get_settings
from myapp.database.repositories import ArticleRepository, ProductRepository, UserRepository
from myapp.services.auth_service import AuthService
from myapp.services.email_service import InMemoryEmailService
from myapp.services.payment_service import PaymentService
from myapp.services.social_service import SocialService


def create_app(settings: Settings | None = None) -> FastAPI:
    """App factory. Repositories/services are created once per app instance
    and stored on `app.state`, so state persists across requests within a
    single running app (required for the e2e register->login->refresh->logout
    workflow) but each `create_app()` call gets a clean slate - used by tests.
    """
    settings = settings or get_settings()
    app = FastAPI(title="HealthSaaS API", version="0.1.0")

    app.state.user_repository = UserRepository()
    app.state.product_repository = ProductRepository()
    app.state.article_repository = ArticleRepository()
    app.state.social_service = SocialService(
        user_repository=app.state.user_repository,
        article_repository=app.state.article_repository,
    )
    app.state.auth_service = AuthService(
        user_repository=app.state.user_repository,
        secret_key=settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
        access_token_expire_minutes=settings.jwt_access_token_expire_minutes,
        refresh_token_expire_days=settings.jwt_refresh_token_expire_days,
    )
    app.state.email_service = InMemoryEmailService()
    app.state.payment_service = PaymentService()

    app.include_router(router)

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    return app


app = create_app()
