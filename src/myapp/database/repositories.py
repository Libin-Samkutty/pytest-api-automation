from __future__ import annotations

from myapp.database.connection import InMemoryConnection
from myapp.models.article import Article
from myapp.models.product import Product
from myapp.models.user import User


class UserRepository:
    def __init__(self, connection: InMemoryConnection | None = None) -> None:
        self.connection = connection
        self._users: dict[int, User] = {}
        self._next_id = 1

    def save(self, user: User) -> User:
        if user.id is None:
            user.id = self._next_id
            self._next_id += 1
        self._users[user.id] = user
        return user

    def find_by_id(self, user_id: int) -> User | None:
        return self._users.get(user_id)

    def find_by_email(self, email: str) -> User | None:
        return next((u for u in self._users.values() if u.email == email), None)

    def find_by_username(self, username: str) -> User | None:
        return next((u for u in self._users.values() if u.username == username), None)

    def find_all(self) -> list[User]:
        return list(self._users.values())

    def delete(self, user_id: int) -> bool:
        return self._users.pop(user_id, None) is not None


class ProductRepository:
    def __init__(self, connection: InMemoryConnection | None = None) -> None:
        self.connection = connection
        self._products: dict[int, Product] = {}
        self._next_id = 1

    def save(self, product: Product) -> Product:
        if product.id is None:
            product.id = self._next_id
            self._next_id += 1
        self._products[product.id] = product
        return product

    def find_by_id(self, product_id: int) -> Product | None:
        return self._products.get(product_id)

    def find_by_sku(self, sku: str) -> Product | None:
        return next((p for p in self._products.values() if p.sku == sku), None)

    def find_all(self) -> list[Product]:
        return list(self._products.values())

    def find_in_stock(self) -> list[Product]:
        return [p for p in self._products.values() if p.is_in_stock()]

    def delete(self, product_id: int) -> bool:
        return self._products.pop(product_id, None) is not None


class ArticleRepository:
    def __init__(self, connection: InMemoryConnection | None = None) -> None:
        self.connection = connection
        self._articles: dict[int, Article] = {}
        self._next_id = 1

    def save(self, article: Article) -> Article:
        if article.id is None:
            article.id = self._next_id
            self._next_id += 1
        self._articles[article.id] = article
        return article

    def find_by_id(self, article_id: int) -> Article | None:
        return self._articles.get(article_id)

    def find_by_slug(self, slug: str) -> Article | None:
        return next((a for a in self._articles.values() if a.slug == slug), None)

    def find_by_author(self, author_id: int) -> list[Article]:
        return [a for a in self._articles.values() if a.author_id == author_id]

    def find_all(self) -> list[Article]:
        return list(self._articles.values())

    def delete(self, article_id: int) -> bool:
        return self._articles.pop(article_id, None) is not None
