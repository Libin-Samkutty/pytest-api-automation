from __future__ import annotations

from myapp.database.repositories import ProductRepository, UserRepository
from myapp.models.article import Article
from myapp.models.product import Product
from myapp.models.user import User, UserRole
from myapp.services.auth_service import AuthService, TokenPair
from myapp.services.social_service import SocialService


class AuthHandler:
    def __init__(self, auth_service: AuthService) -> None:
        self.auth_service = auth_service

    def register(
        self, username: str, email: str, password: str, role: UserRole = UserRole.CUSTOMER
    ) -> User:
        return self.auth_service.register_user(username, email, password, role)

    def login(self, username: str, password: str) -> TokenPair:
        return self.auth_service.authenticate(username, password)

    def refresh(self, refresh_token: str) -> TokenPair:
        return self.auth_service.refresh(refresh_token)

    def logout(self, refresh_token: str) -> None:
        self.auth_service.revoke(refresh_token)

    def whoami(self, access_token: str) -> User:
        return self.auth_service.verify_access_token(access_token)


class UserHandler:
    def __init__(self, user_repository: UserRepository) -> None:
        self.user_repository = user_repository

    def get_user(self, user_id: int) -> User | None:
        return self.user_repository.find_by_id(user_id)

    def list_users(self, skip: int = 0, limit: int = 100) -> list[User]:
        return self.user_repository.find_all()[skip : skip + limit]


class ProductHandler:
    def __init__(self, product_repository: ProductRepository) -> None:
        self.product_repository = product_repository

    def get_product(self, product_id: int) -> Product | None:
        return self.product_repository.find_by_id(product_id)

    def get_product_by_sku(self, sku: str) -> Product | None:
        return self.product_repository.find_by_sku(sku)

    def list_products(self, in_stock_only: bool = False) -> list[Product]:
        if in_stock_only:
            return self.product_repository.find_in_stock()
        return self.product_repository.find_all()


class SocialHandler:
    def __init__(self, social_service: SocialService) -> None:
        self.social_service = social_service

    def create_article(
        self,
        author_id: int,
        slug: str,
        title: str,
        body: str,
        description: str = "",
        tag_list: list[str] | None = None,
    ) -> Article:
        return self.social_service.create_article(
            author_id, slug, title, body, description=description, tag_list=tag_list
        )

    def get_article(self, slug: str) -> Article | None:
        return self.social_service.article_repository.find_by_slug(slug)

    def update_article(self, slug: str, user_id: int, **updates) -> Article:
        return self.social_service.update_article(slug, user_id, **updates)

    def delete_article(self, slug: str, user_id: int) -> None:
        self.social_service.delete_article(slug, user_id)

    def favorite_article(self, user_id: int, slug: str) -> Article:
        return self.social_service.favorite_article(user_id, slug)

    def unfavorite_article(self, user_id: int, slug: str) -> Article:
        return self.social_service.unfavorite_article(user_id, slug)

    def follow_user(self, follower_id: int, followee_id: int) -> None:
        self.social_service.follow_user(follower_id, followee_id)

    def unfollow_user(self, follower_id: int, followee_id: int) -> None:
        self.social_service.unfollow_user(follower_id, followee_id)
