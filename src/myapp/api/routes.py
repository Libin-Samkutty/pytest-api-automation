from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, EmailStr

from myapp.api.handlers import AuthHandler, ProductHandler, SocialHandler, UserHandler
from myapp.models.user import UserRole
from myapp.services.exceptions import (
    ExpiredTokenError,
    ForbiddenError,
    InvalidCredentialsError,
    InvalidTokenError,
    RefreshTokenReuseError,
)

router = APIRouter()
_bearer_scheme = HTTPBearer(auto_error=True)


# --- dependency wiring (per-app-instance singletons, see myapp/main.py) -----------


def get_auth_handler(request: Request) -> AuthHandler:
    return AuthHandler(request.app.state.auth_service)


def get_user_handler(request: Request) -> UserHandler:
    return UserHandler(request.app.state.user_repository)


def get_product_handler(request: Request) -> ProductHandler:
    return ProductHandler(request.app.state.product_repository)


def get_social_handler(request: Request) -> SocialHandler:
    return SocialHandler(request.app.state.social_service)


def get_current_user(
    request: Request, credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme)
):
    try:
        return request.app.state.auth_service.verify_access_token(credentials.credentials)
    except (InvalidTokenError, ExpiredTokenError) as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


# --- schemas -----------------------------------------------------------------------


class RegisterRequest(BaseModel):
    username: str
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    role: UserRole
    is_active: bool


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price: Decimal
    sku: str
    stock_quantity: int
    is_active: bool


class ErrorResponse(BaseModel):
    detail: str


class ArticleCreateRequest(BaseModel):
    slug: str
    title: str
    body: str
    description: str = ""
    tag_list: list[str] = []


class ArticleUpdateRequest(BaseModel):
    title: str | None = None
    body: str | None = None
    description: str | None = None


class ArticleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    title: str
    body: str
    description: str
    tag_list: list[str]
    author_id: int
    favorites_count: int


# --- auth routes ---------------------------------------------------------------------


@router.post(
    "/auth/register",
    response_model=UserResponse,
    status_code=201,
    responses={400: {"model": ErrorResponse}},
)
def register(payload: RegisterRequest, handler: AuthHandler = Depends(get_auth_handler)):
    try:
        user = handler.register(payload.username, payload.email, payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return user


@router.post(
    "/auth/login",
    response_model=TokenResponse,
    responses={401: {"model": ErrorResponse}},
)
def login(payload: LoginRequest, handler: AuthHandler = Depends(get_auth_handler)):
    try:
        pair = handler.login(payload.username, payload.password)
    except InvalidCredentialsError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return TokenResponse(access_token=pair.access_token, refresh_token=pair.refresh_token)


@router.post(
    "/auth/refresh",
    response_model=TokenResponse,
    responses={401: {"model": ErrorResponse}},
)
def refresh(payload: RefreshRequest, handler: AuthHandler = Depends(get_auth_handler)):
    try:
        pair = handler.refresh(payload.refresh_token)
    except (InvalidTokenError, ExpiredTokenError, RefreshTokenReuseError) as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return TokenResponse(access_token=pair.access_token, refresh_token=pair.refresh_token)


@router.post("/auth/logout", status_code=204, responses={401: {"model": ErrorResponse}})
def logout(payload: LogoutRequest, handler: AuthHandler = Depends(get_auth_handler)):
    try:
        handler.logout(payload.refresh_token)
    except (InvalidTokenError, ExpiredTokenError) as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return None


@router.get(
    "/auth/me",
    response_model=UserResponse,
    responses={401: {"model": ErrorResponse}},
)
def whoami(
    handler: AuthHandler = Depends(get_auth_handler),
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
):
    try:
        user = handler.whoami(credentials.credentials)
    except (InvalidTokenError, ExpiredTokenError) as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return user


# --- user routes ---------------------------------------------------------------------


@router.get(
    "/users/{user_id}", response_model=UserResponse, responses={404: {"model": ErrorResponse}}
)
def get_user(user_id: int, handler: UserHandler = Depends(get_user_handler)):
    user = handler.get_user(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail=f"User with id {user_id} not found")
    return user


@router.get("/users", response_model=list[UserResponse])
def list_users(skip: int = 0, limit: int = 100, handler: UserHandler = Depends(get_user_handler)):
    return handler.list_users(skip=skip, limit=limit)


# --- product routes ------------------------------------------------------------------


@router.get("/products", response_model=list[ProductResponse])
def list_products(
    in_stock_only: bool = False, handler: ProductHandler = Depends(get_product_handler)
):
    return handler.list_products(in_stock_only=in_stock_only)


@router.get(
    "/products/sku/{sku}",
    response_model=ProductResponse,
    responses={404: {"model": ErrorResponse}},
)
def get_product_by_sku(sku: str, handler: ProductHandler = Depends(get_product_handler)):
    product = handler.get_product_by_sku(sku)
    if product is None:
        raise HTTPException(status_code=404, detail=f"Product with sku '{sku}' not found")
    return product


@router.get(
    "/products/{product_id}",
    response_model=ProductResponse,
    responses={404: {"model": ErrorResponse}},
)
def get_product(product_id: int, handler: ProductHandler = Depends(get_product_handler)):
    product = handler.get_product(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail=f"Product with id {product_id} not found")
    return product


# --- social / article routes ----------------------------------------------------------


@router.post("/articles", response_model=ArticleResponse, status_code=201)
def create_article(
    payload: ArticleCreateRequest,
    current_user=Depends(get_current_user),
    handler: SocialHandler = Depends(get_social_handler),
):
    try:
        article = handler.create_article(
            current_user.id,
            payload.slug,
            payload.title,
            payload.body,
            description=payload.description,
            tag_list=payload.tag_list,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return article


@router.get(
    "/articles/{slug}", response_model=ArticleResponse, responses={404: {"model": ErrorResponse}}
)
def get_article(slug: str, handler: SocialHandler = Depends(get_social_handler)):
    article = handler.get_article(slug)
    if article is None:
        raise HTTPException(status_code=404, detail=f"Article '{slug}' not found")
    return article


@router.put(
    "/articles/{slug}",
    response_model=ArticleResponse,
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def update_article(
    slug: str,
    payload: ArticleUpdateRequest,
    current_user=Depends(get_current_user),
    handler: SocialHandler = Depends(get_social_handler),
):
    try:
        return handler.update_article(slug, current_user.id, **payload.model_dump())
    except ForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.delete(
    "/articles/{slug}",
    status_code=204,
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def delete_article(
    slug: str,
    current_user=Depends(get_current_user),
    handler: SocialHandler = Depends(get_social_handler),
):
    try:
        handler.delete_article(slug, current_user.id)
    except ForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return None


@router.post(
    "/articles/{slug}/favorite",
    response_model=ArticleResponse,
    responses={404: {"model": ErrorResponse}},
)
def favorite_article(
    slug: str,
    current_user=Depends(get_current_user),
    handler: SocialHandler = Depends(get_social_handler),
):
    try:
        return handler.favorite_article(current_user.id, slug)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.delete(
    "/articles/{slug}/favorite",
    response_model=ArticleResponse,
    responses={404: {"model": ErrorResponse}},
)
def unfavorite_article(
    slug: str,
    current_user=Depends(get_current_user),
    handler: SocialHandler = Depends(get_social_handler),
):
    try:
        return handler.unfavorite_article(current_user.id, slug)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/users/{user_id}/follow", status_code=204, responses={400: {"model": ErrorResponse}})
def follow_user(
    user_id: int,
    current_user=Depends(get_current_user),
    handler: SocialHandler = Depends(get_social_handler),
):
    try:
        handler.follow_user(current_user.id, user_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return None


@router.delete("/users/{user_id}/follow", status_code=204)
def unfollow_user(
    user_id: int,
    current_user=Depends(get_current_user),
    handler: SocialHandler = Depends(get_social_handler),
):
    handler.unfollow_user(current_user.id, user_id)
    return None
