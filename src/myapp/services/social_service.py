from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from myapp.database.repositories import ArticleRepository, UserRepository
from myapp.models.article import Article
from myapp.services.exceptions import ForbiddenError


class SocialService:
    """Follow/favorite relationships and author-only mutation enforcement.

    New in-process domain: DummyJSON (the live provider this repo otherwise
    targets) has no social/relational endpoints, so this models it entirely
    against the repo's own in-memory repositories rather than a real backend.
    """

    def __init__(
        self, user_repository: UserRepository, article_repository: ArticleRepository
    ) -> None:
        self.user_repository = user_repository
        self.article_repository = article_repository

    # --- follow / unfollow -----------------------------------------------------

    def follow_user(self, follower_id: int, followee_id: int) -> None:
        if follower_id == followee_id:
            raise ValueError("cannot follow yourself")
        follower = self._get_user(follower_id)
        followee = self._get_user(followee_id)
        follower.following.add(followee_id)
        followee.followers.add(follower_id)

    def unfollow_user(self, follower_id: int, followee_id: int) -> None:
        follower = self._get_user(follower_id)
        followee = self._get_user(followee_id)
        follower.following.discard(followee_id)
        followee.followers.discard(follower_id)

    def is_following(self, follower_id: int, followee_id: int) -> bool:
        follower = self._get_user(follower_id)
        return followee_id in follower.following

    # --- articles ---------------------------------------------------------------

    def create_article(
        self,
        author_id: int,
        slug: str,
        title: str,
        body: str,
        description: str = "",
        tag_list: list[str] | None = None,
    ) -> Article:
        self._get_user(author_id)
        if self.article_repository.find_by_slug(slug) is not None:
            raise ValueError(f"slug '{slug}' already exists")
        article = Article(
            slug=slug,
            title=title,
            body=body,
            author_id=author_id,
            description=description,
            tag_list=tag_list or [],
        )
        return self.article_repository.save(article)

    def update_article(self, slug: str, user_id: int, **updates: Any) -> Article:
        article = self._get_article(slug)
        self._require_author(article, user_id)
        for key, value in updates.items():
            if value is not None:
                setattr(article, key, value)
        article.updated_at = datetime.now(UTC)
        return self.article_repository.save(article)

    def delete_article(self, slug: str, user_id: int) -> None:
        article = self._get_article(slug)
        self._require_author(article, user_id)
        assert article.id is not None
        self.article_repository.delete(article.id)

    def is_author(self, article: Article, user_id: int) -> bool:
        return article.author_id == user_id

    # --- favorites ---------------------------------------------------------------

    def favorite_article(self, user_id: int, slug: str) -> Article:
        self._get_user(user_id)
        article = self._get_article(slug)
        article.favorited_by.add(user_id)
        return article

    def unfavorite_article(self, user_id: int, slug: str) -> Article:
        article = self._get_article(slug)
        article.favorited_by.discard(user_id)
        return article

    # --- internals -----------------------------------------------------------

    def _get_user(self, user_id: int):
        user = self.user_repository.find_by_id(user_id)
        if user is None:
            raise ValueError(f"user {user_id} not found")
        return user

    def _get_article(self, slug: str) -> Article:
        article = self.article_repository.find_by_slug(slug)
        if article is None:
            raise ValueError(f"article '{slug}' not found")
        return article

    def _require_author(self, article: Article, user_id: int) -> None:
        if not self.is_author(article, user_id):
            raise ForbiddenError(f"user {user_id} is not the author of '{article.slug}'")
