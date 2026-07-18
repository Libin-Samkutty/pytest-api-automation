from __future__ import annotations

import pytest

from shared.fixtures.data_factory import DataFactory

pytestmark = pytest.mark.unit


def test_create_user_builds_unique_username_and_email():
    user = DataFactory.create_user()
    assert user.username in user.email
    assert user.password
    assert user.first_name
    assert user.last_name


def test_create_user_accepts_overrides():
    user = DataFactory.create_user(username="fixed_name")
    assert user.username == "fixed_name"


def test_create_gorest_user_uses_gorest_shape():
    user = DataFactory.create_gorest_user()
    assert set(user) == {"name", "email", "gender", "status"}
    assert user["status"] == "active"


def test_create_gorest_user_accepts_overrides():
    user = DataFactory.create_gorest_user(status="inactive")
    assert user["status"] == "inactive"


def test_create_article_uses_gorest_post_shape():
    article = DataFactory.create_article()
    assert set(article) == {"title", "body"}


def test_create_article_payload_uses_social_domain_shape():
    payload = DataFactory.create_article_payload()
    assert set(payload) == {"slug", "title", "description", "body", "tag_list"}
    assert payload["tag_list"] == ["testing", "pytest"]


def test_create_article_payload_accepts_overrides():
    payload = DataFactory.create_article_payload(tag_list=["custom"])
    assert payload["tag_list"] == ["custom"]


def test_create_product_builds_positive_price_and_stock():
    product = DataFactory.create_product()
    assert product["price"] >= 1
    assert product["stock"] >= 1


@pytest.mark.parametrize(
    "kind",
    ["empty", "missing_required", "wrong_types", "sql_injection", "xss"],
)
def test_invalid_payload_known_kinds(kind):
    payload = DataFactory.invalid_payload(kind)
    assert isinstance(payload, dict)


def test_invalid_payload_unknown_kind_raises_value_error():
    with pytest.raises(ValueError, match="unknown invalid payload kind"):
        DataFactory.invalid_payload("not-a-real-kind")


def test_null_fields():
    result = DataFactory.null_fields(["username", "email"])
    assert result == {"username": None, "email": None}


def test_boundary_strings_includes_empty_and_oversized():
    strings = DataFactory.boundary_strings()
    assert "" in strings
    assert any(len(s) >= 10_000 for s in strings)


def test_boundary_ages_includes_negative_and_fractional():
    ages = DataFactory.boundary_ages()
    assert -1 in ages
    assert 0.5 in ages
    assert "eighteen" in ages


def test_special_characters_payload():
    payload = DataFactory.special_characters_payload()
    assert "€" in payload["username"]


def test_unicode_payload():
    payload = DataFactory.unicode_payload()
    assert payload["username"] == "用户_тест"


def test_all_negative_payloads_covers_every_field_plus_fixed_kinds():
    template = {"username": "alice", "email": "alice@example.com", "password": "Password123"}
    payloads = DataFactory.all_negative_payloads(template)

    # 5 fixed kinds + one missing-field payload per template field
    assert len(payloads) == 5 + len(template)
    assert {} in payloads
    for field in template:
        assert any(field not in payload for payload in payloads[5:])
