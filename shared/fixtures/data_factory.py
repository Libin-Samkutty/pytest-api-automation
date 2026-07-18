from __future__ import annotations

import string
import uuid
from dataclasses import dataclass
from typing import Any

from api_test_data_generator.generator.field_types import (
    FakerFieldGenerator,
    FieldGeneratorRegistry,
)

from shared.utils.identifiers import generate_unique_id


@dataclass
class UserData:
    username: str
    email: str
    password: str
    first_name: str
    last_name: str


class DataFactory:
    """Schema-driven test data builder shared across every test layer.

    Builds on the `FieldGeneratorRegistry`/`FakerFieldGenerator` engine published as the
    `api-test-data-generator` PyPI package. One factory, reused unmodified by unit,
    integration, contract, and e2e tests.
    """

    _faker = FakerFieldGenerator()
    _registry = FieldGeneratorRegistry()

    @staticmethod
    def _prefix() -> str:
        return f"pyapi_{uuid.uuid4().hex[:8]}"

    @classmethod
    def create_user(cls, **overrides) -> UserData:
        prefix = cls._prefix()
        defaults = {
            "username": prefix,
            "email": f"{prefix}@test.example.com",
            "password": cls._faker.generate({"faker": "password"}),
            "first_name": cls._faker.generate({"faker": "first_name"}),
            "last_name": cls._faker.generate({"faker": "last_name"}),
        }
        defaults.update(overrides)
        return UserData(**defaults)

    @classmethod
    def create_gorest_user(cls, **overrides) -> dict:
        """GoREST's user payload shape (name/email/gender/status) is
        structurally different from DummyJSON's (username/first_name/last_name)."""
        prefix = cls._prefix()
        defaults = {
            "name": f"{cls._faker.generate({'faker': 'first_name'})} "
            f"{cls._faker.generate({'faker': 'last_name'})}",
            "email": f"{prefix}@test.example.com",
            "gender": "male",
            "status": "active",
        }
        defaults.update(overrides)
        return defaults

    @classmethod
    def create_article(cls, **overrides) -> dict:
        defaults = {
            "title": f"[{cls._prefix()}] {cls._faker.generate({'faker': 'sentence'})}",
            "body": cls._faker.generate({"faker": "paragraph"}),
        }
        defaults.update(overrides)
        return defaults

    @classmethod
    def create_article_payload(cls, **overrides) -> dict:
        """In-process social-domain `Article` shape (slug/title/body/tags) -
        distinct from `create_article`'s GoREST post shape (title/body only)."""
        prefix = cls._prefix()
        defaults = {
            "slug": f"{prefix}-{generate_unique_id(6)}",
            "title": f"[{prefix}] {cls._faker.generate({'faker': 'sentence'})}",
            "description": cls._faker.generate({"faker": "sentence"}),
            "body": cls._faker.generate({"faker": "paragraph"}),
            "tag_list": ["testing", "pytest"],
        }
        defaults.update(overrides)
        return defaults

    @classmethod
    def create_product(cls, **overrides) -> dict:
        defaults = {
            "title": cls._faker.generate({"faker": "word"}),
            "price": cls._registry.generate_field({"type": "number", "minimum": 1, "maximum": 999}),
            "stock": cls._registry.generate_field(
                {"type": "integer", "minimum": 1, "maximum": 100}
            ),
        }
        defaults.update(overrides)
        return defaults

    @classmethod
    def invalid_payload(cls, kind: str) -> dict:
        """Negative-path fixtures for boundary/malformed-input tests."""
        builders = {
            "empty": lambda: {},
            "missing_required": lambda: {"email": "no-username@example.com"},
            "wrong_types": lambda: {"username": 12345, "email": True, "password": None},
            "sql_injection": lambda: {
                "username": "' OR '1'='1",
                "email": "attacker@example.com",
                "password": "pw",
            },
            "xss": lambda: {
                "username": "<script>alert(1)</script>",
                "email": "attacker@example.com",
                "password": "pw",
            },
        }
        if kind not in builders:
            raise ValueError(f"unknown invalid payload kind: {kind!r} (known: {sorted(builders)})")
        return builders[kind]()

    @classmethod
    def null_fields(cls, fields: list[str]) -> dict[str, None]:
        return {field: None for field in fields}

    @classmethod
    def boundary_strings(cls) -> list[str]:
        return ["", " ", "a", "a" * 256, "a" * 10_000, "   leading_trailing   "]

    @classmethod
    def boundary_ages(cls) -> list[Any]:
        return [-1, 0, 1, 17, 18, 120, 150, 999, -999, 0.5, "eighteen"]

    @classmethod
    def special_characters_payload(cls) -> dict[str, str]:
        specials = string.punctuation + "€£¥©®™"
        return {"username": specials, "email": specials, "password": specials}

    @classmethod
    def unicode_payload(cls) -> dict[str, str]:
        return {
            "username": "用户_тест",
            "email": "ünïcödé@test.example",
            "password": "パスワード123",
        }

    @classmethod
    def all_negative_payloads(cls, valid_template: dict) -> list[dict]:
        """Auto-fuzz every field of a valid payload template plus the fixed kinds."""
        payloads = [
            cls.invalid_payload("empty"),
            cls.invalid_payload("wrong_types"),
            cls.special_characters_payload(),
            cls.unicode_payload(),
            cls.null_fields(list(valid_template.keys())),
        ]
        for field in valid_template:
            copy = dict(valid_template)
            copy.pop(field, None)
            payloads.append(copy)
        return payloads
