from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from myapp.database.repositories import ProductRepository, UserRepository
from myapp.models.user import UserRole
from myapp.services.auth_service import AuthService

TEST_SECRET_KEY = "unit-test-secret-key"


@pytest.fixture
def user_repository() -> UserRepository:
    return UserRepository()


@pytest.fixture
def product_repository() -> ProductRepository:
    return ProductRepository()


@pytest.fixture
def mock_user_repository():
    """Classic mock-object style: `MagicMock` + `side_effect` giving realistic
    stateful behavior, distinct from `user_repository`'s real lightweight
    object above - lets tests assert call-count/args (`.save.assert_called_once_with(...)`)
    while still behaving like a repository."""
    repository = MagicMock()
    repository.users = {}
    repository.next_id = 1

    def save(user):
        if user.id is None:
            user.id = repository.next_id
            repository.next_id += 1
        repository.users[user.id] = user
        return user

    def find_by_id(user_id):
        return repository.users.get(user_id)

    def find_by_email(email):
        return next((u for u in repository.users.values() if u.email == email), None)

    def find_by_username(username):
        return next((u for u in repository.users.values() if u.username == username), None)

    def delete(user_id):
        if user_id in repository.users:
            del repository.users[user_id]
            return True
        return False

    repository.save = MagicMock(side_effect=save)
    repository.find_by_id = MagicMock(side_effect=find_by_id)
    repository.find_by_email = MagicMock(side_effect=find_by_email)
    repository.find_by_username = MagicMock(side_effect=find_by_username)
    repository.delete = MagicMock(side_effect=delete)
    repository.find_all = MagicMock(side_effect=lambda: list(repository.users.values()))
    return repository


@pytest.fixture
def mock_product_repository():
    repository = MagicMock()
    repository.products = {}
    repository.next_id = 1

    def save(product):
        if product.id is None:
            product.id = repository.next_id
            repository.next_id += 1
        repository.products[product.id] = product
        return product

    def find_by_id(product_id):
        return repository.products.get(product_id)

    repository.save = MagicMock(side_effect=save)
    repository.find_by_id = MagicMock(side_effect=find_by_id)
    repository.find_all = MagicMock(side_effect=lambda: list(repository.products.values()))
    return repository


@pytest.fixture
def auth_service(user_repository: UserRepository) -> AuthService:
    return AuthService(
        user_repository=user_repository,
        secret_key=TEST_SECRET_KEY,
        algorithm="HS256",
        access_token_expire_minutes=15,
        refresh_token_expire_days=7,
    )


@pytest.fixture
def user_factory():
    counter = [0]

    def _make(**overrides) -> dict:
        counter[0] += 1
        n = counter[0]
        defaults = {
            "username": f"user{n}",
            "email": f"user{n}@example.com",
            "password": "Password123",
            "role": UserRole.CUSTOMER,
        }
        defaults.update(overrides)
        return defaults

    return _make


@pytest.fixture
def registered_user(auth_service: AuthService, user_factory):
    data = user_factory()
    user = auth_service.register_user(
        data["username"], data["email"], data["password"], data["role"]
    )
    return user, data["password"]
