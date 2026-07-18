from __future__ import annotations

from decimal import Decimal

import pytest

from myapp.api.handlers import AuthHandler, ProductHandler, SocialHandler, UserHandler
from myapp.database.repositories import ArticleRepository, ProductRepository, UserRepository
from myapp.models.product import Product
from myapp.models.user import UserRole
from myapp.services.exceptions import ForbiddenError
from myapp.services.social_service import SocialService

pytestmark = pytest.mark.unit


class TestAuthHandler:
    def test_register_delegates_to_auth_service(self, auth_service, user_factory):
        handler = AuthHandler(auth_service)
        data = user_factory()
        user = handler.register(data["username"], data["email"], data["password"])
        assert user.username == data["username"]

    def test_login_returns_token_pair(self, auth_service, registered_user):
        user, password = registered_user
        handler = AuthHandler(auth_service)
        tokens = handler.login(user.username, password)
        assert tokens.access_token

    def test_refresh_returns_new_token_pair(self, auth_service, registered_user):
        user, password = registered_user
        handler = AuthHandler(auth_service)
        tokens = handler.login(user.username, password)
        refreshed = handler.refresh(tokens.refresh_token)
        assert refreshed.access_token

    def test_logout_revokes_refresh_token(self, auth_service, registered_user):
        user, password = registered_user
        handler = AuthHandler(auth_service)
        tokens = handler.login(user.username, password)
        handler.logout(tokens.refresh_token)
        with pytest.raises(Exception):
            handler.refresh(tokens.refresh_token)

    def test_whoami_returns_user_for_valid_access_token(self, auth_service, registered_user):
        user, password = registered_user
        handler = AuthHandler(auth_service)
        tokens = handler.login(user.username, password)
        whoami_user = handler.whoami(tokens.access_token)
        assert whoami_user.id == user.id


class TestUserHandler:
    @pytest.fixture
    def repo(self):
        return UserRepository()

    def test_get_user_returns_none_when_missing(self, repo):
        handler = UserHandler(repo)
        assert handler.get_user(999) is None

    def test_get_user_returns_saved_user(self, repo, user_factory):
        from myapp.models.user import User

        saved = repo.save(User(username="alice", email="alice@example.com", password_hash="x"))
        handler = UserHandler(repo)
        assert handler.get_user(saved.id) is saved

    def test_list_users_applies_skip_and_limit(self, repo):
        from myapp.models.user import User

        for n in range(5):
            repo.save(User(username=f"user{n}", email=f"user{n}@example.com", password_hash="x"))
        handler = UserHandler(repo)
        page = handler.list_users(skip=1, limit=2)
        assert [u.username for u in page] == ["user1", "user2"]


class TestProductHandler:
    @pytest.fixture
    def repo(self):
        return ProductRepository()

    @pytest.fixture
    def in_stock_product(self, repo):
        return repo.save(
            Product(
                name="Widget", price=Decimal("9.99"), sku="SKU-1", category_id=1, stock_quantity=5
            )
        )

    @pytest.fixture
    def out_of_stock_product(self, repo):
        return repo.save(
            Product(
                name="Gadget", price=Decimal("4.99"), sku="SKU-2", category_id=1, stock_quantity=0
            )
        )

    def test_get_product_returns_saved_product(self, repo, in_stock_product):
        handler = ProductHandler(repo)
        assert handler.get_product(in_stock_product.id) is in_stock_product

    def test_get_product_by_sku(self, repo, in_stock_product):
        handler = ProductHandler(repo)
        assert handler.get_product_by_sku("SKU-1") is in_stock_product

    def test_list_products_returns_all_by_default(
        self, repo, in_stock_product, out_of_stock_product
    ):
        handler = ProductHandler(repo)
        assert len(handler.list_products()) == 2

    def test_list_products_in_stock_only_filters(
        self, repo, in_stock_product, out_of_stock_product
    ):
        handler = ProductHandler(repo)
        result = handler.list_products(in_stock_only=True)
        assert result == [in_stock_product]


class TestSocialHandler:
    @pytest.fixture
    def social_service(self):
        return SocialService(UserRepository(), ArticleRepository())

    @pytest.fixture
    def author(self, social_service):
        from myapp.models.user import User

        return social_service.user_repository.save(
            User(
                username="author",
                email="author@example.com",
                password_hash="x",
                role=UserRole.CUSTOMER,
            )
        )

    def test_create_article_delegates_to_service(self, social_service, author):
        handler = SocialHandler(social_service)
        article = handler.create_article(author.id, "my-slug", "Title", "Body")
        assert article.slug == "my-slug"

    def test_get_article_returns_none_when_missing(self, social_service):
        handler = SocialHandler(social_service)
        assert handler.get_article("missing") is None

    def test_update_article_requires_author(self, social_service, author):
        handler = SocialHandler(social_service)
        handler.create_article(author.id, "my-slug", "Title", "Body")
        with pytest.raises(ForbiddenError):
            handler.update_article("my-slug", user_id=author.id + 999, title="New")

    def test_update_article_by_author_succeeds(self, social_service, author):
        handler = SocialHandler(social_service)
        handler.create_article(author.id, "my-slug", "Title", "Body")
        updated = handler.update_article("my-slug", user_id=author.id, title="New Title")
        assert updated.title == "New Title"

    def test_delete_article_requires_author(self, social_service, author):
        handler = SocialHandler(social_service)
        handler.create_article(author.id, "my-slug", "Title", "Body")
        with pytest.raises(ForbiddenError):
            handler.delete_article("my-slug", user_id=author.id + 999)

    def test_favorite_and_unfavorite_article(self, social_service, author):
        handler = SocialHandler(social_service)
        handler.create_article(author.id, "my-slug", "Title", "Body")
        favorited = handler.favorite_article(author.id, "my-slug")
        assert author.id in favorited.favorited_by
        unfavorited = handler.unfavorite_article(author.id, "my-slug")
        assert author.id not in unfavorited.favorited_by

    def test_follow_and_unfollow_user(self, social_service, author):
        from myapp.models.user import User

        other = social_service.user_repository.save(
            User(
                username="other",
                email="other@example.com",
                password_hash="x",
                role=UserRole.CUSTOMER,
            )
        )
        handler = SocialHandler(social_service)
        handler.follow_user(author.id, other.id)
        assert social_service.is_following(author.id, other.id) is True
        handler.unfollow_user(author.id, other.id)
        assert social_service.is_following(author.id, other.id) is False
