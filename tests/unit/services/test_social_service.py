from __future__ import annotations

import pytest

from myapp.database.repositories import ArticleRepository, UserRepository
from myapp.models.user import User
from myapp.services.exceptions import ForbiddenError
from myapp.services.social_service import SocialService

pytestmark = pytest.mark.unit


@pytest.fixture
def user_repository() -> UserRepository:
    return UserRepository()


@pytest.fixture
def article_repository() -> ArticleRepository:
    return ArticleRepository()


@pytest.fixture
def social_service(user_repository, article_repository) -> SocialService:
    return SocialService(user_repository=user_repository, article_repository=article_repository)


@pytest.fixture
def author(user_repository) -> User:
    return user_repository.save(
        User(username="author", email="author@example.com", password_hash="hash")
    )


@pytest.fixture
def other_user(user_repository) -> User:
    return user_repository.save(
        User(username="other", email="other@example.com", password_hash="hash")
    )


class TestFollowUnfollow:
    def test_follow_user_updates_both_sides(self, social_service, author, other_user):
        social_service.follow_user(other_user.id, author.id)

        assert social_service.is_following(other_user.id, author.id) is True
        assert author.id in other_user.following
        assert other_user.id in author.followers

    def test_unfollow_user_removes_both_sides(self, social_service, author, other_user):
        social_service.follow_user(other_user.id, author.id)
        social_service.unfollow_user(other_user.id, author.id)

        assert social_service.is_following(other_user.id, author.id) is False
        assert author.id not in other_user.following
        assert other_user.id not in author.followers

    def test_cannot_follow_yourself(self, social_service, author):
        with pytest.raises(ValueError, match="cannot follow yourself"):
            social_service.follow_user(author.id, author.id)

    def test_follow_unknown_user_raises(self, social_service, author):
        with pytest.raises(ValueError, match="not found"):
            social_service.follow_user(author.id, 9999)


class TestArticleAuthorship:
    def test_create_article_assigns_author(self, social_service, author):
        article = social_service.create_article(
            author.id, slug="my-post", title="My Post", body="body text"
        )
        assert article.author_id == author.id
        assert article.id is not None

    def test_create_article_duplicate_slug_raises(self, social_service, author):
        social_service.create_article(author.id, slug="dup", title="First", body="body")
        with pytest.raises(ValueError, match="already exists"):
            social_service.create_article(author.id, slug="dup", title="Second", body="body")

    def test_author_can_update_own_article(self, social_service, author):
        social_service.create_article(author.id, slug="my-post", title="Old", body="body")
        updated = social_service.update_article(
            "my-post", author.id, title="New Title", body=None, description=None
        )
        assert updated.title == "New Title"

    def test_non_author_cannot_update_article(self, social_service, author, other_user):
        social_service.create_article(author.id, slug="my-post", title="Old", body="body")

        with pytest.raises(ForbiddenError):
            social_service.update_article("my-post", other_user.id, title="Hijacked")

    def test_non_author_cannot_delete_article(self, social_service, author, other_user):
        social_service.create_article(author.id, slug="my-post", title="Title", body="body")

        with pytest.raises(ForbiddenError):
            social_service.delete_article("my-post", other_user.id)

    def test_author_can_delete_own_article(self, social_service, article_repository, author):
        social_service.create_article(author.id, slug="my-post", title="Title", body="body")
        social_service.delete_article("my-post", author.id)

        assert article_repository.find_by_slug("my-post") is None

    def test_is_author(self, social_service, author, other_user):
        article = social_service.create_article(
            author.id, slug="my-post", title="Title", body="body"
        )
        assert social_service.is_author(article, author.id) is True
        assert social_service.is_author(article, other_user.id) is False


class TestFavorites:
    def test_favorite_article_adds_user(self, social_service, author, other_user):
        social_service.create_article(author.id, slug="my-post", title="Title", body="body")

        article = social_service.favorite_article(other_user.id, "my-post")

        assert article.is_favorited_by(other_user.id)
        assert article.favorites_count == 1

    def test_unfavorite_article_removes_user(self, social_service, author, other_user):
        social_service.create_article(author.id, slug="my-post", title="Title", body="body")
        social_service.favorite_article(other_user.id, "my-post")

        article = social_service.unfavorite_article(other_user.id, "my-post")

        assert not article.is_favorited_by(other_user.id)
        assert article.favorites_count == 0

    def test_non_author_can_favorite(self, social_service, author, other_user):
        """Favoriting is not an author-only mutation - anyone can favorite."""
        social_service.create_article(author.id, slug="my-post", title="Title", body="body")

        article = social_service.favorite_article(other_user.id, "my-post")

        assert article.favorites_count == 1

    def test_favorite_unknown_article_raises(self, social_service, other_user):
        with pytest.raises(ValueError, match="not found"):
            social_service.favorite_article(other_user.id, "does-not-exist")
