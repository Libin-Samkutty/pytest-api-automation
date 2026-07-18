from __future__ import annotations

import pytest

from shared.utils.identifiers import generate_test_prefix, generate_unique_email, generate_unique_id

pytestmark = pytest.mark.unit


def test_generate_unique_id_respects_length():
    assert len(generate_unique_id(8)) == 8
    assert len(generate_unique_id()) == 12


def test_generate_unique_id_is_unique():
    assert generate_unique_id() != generate_unique_id()


def test_generate_test_prefix_shape():
    prefix = generate_test_prefix()
    assert prefix.startswith("pyapi_")
    assert generate_test_prefix() != prefix


def test_generate_unique_email_default_prefix():
    email = generate_unique_email()
    assert email.startswith("pyapi_")
    assert email.endswith("@test.pyapi.example")


def test_generate_unique_email_custom_prefix():
    email = generate_unique_email("custom")
    assert email.startswith("custom_")
