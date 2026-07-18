from __future__ import annotations

import jsonschema
import pytest

from shared.schemas.jsonplaceholder_schemas import (
    ALBUM_SCHEMA,
    COMMENT_SCHEMA,
    POST_SCHEMA,
    RESOURCE_SCHEMAS,
    TODO_SCHEMA,
    USER_SCHEMA,
)

pytestmark = pytest.mark.unit

VALID_POST = {"userId": 1, "id": 1, "title": "a title", "body": "a body"}
VALID_USER = {
    "id": 1,
    "name": "Leanne Graham",
    "username": "Bret",
    "email": "sincere@april.biz",
    "address": {
        "street": "Kulas Light",
        "suite": "Apt. 556",
        "city": "Gwenborough",
        "zipcode": "92998-3874",
        "geo": {"lat": "-37.3159", "lng": "81.1496"},
    },
    "phone": "1-770-736-8031 x56442",
    "website": "hildegard.org",
    "company": {"name": "Romaguera-Crona", "catchPhrase": "x", "bs": "y"},
}
VALID_COMMENT = {"postId": 1, "id": 1, "name": "x", "email": "x@example.com", "body": "y"}
VALID_ALBUM = {"userId": 1, "id": 1, "title": "an album"}
VALID_TODO = {"userId": 1, "id": 1, "title": "a todo", "completed": False}


@pytest.mark.parametrize(
    "schema,valid_body",
    [
        (POST_SCHEMA, VALID_POST),
        (USER_SCHEMA, VALID_USER),
        (COMMENT_SCHEMA, VALID_COMMENT),
        (ALBUM_SCHEMA, VALID_ALBUM),
        (TODO_SCHEMA, VALID_TODO),
    ],
)
def test_schema_accepts_valid_body(schema, valid_body):
    jsonschema.validate(instance=valid_body, schema=schema)


@pytest.mark.parametrize(
    "schema,valid_body",
    [
        (POST_SCHEMA, VALID_POST),
        (USER_SCHEMA, VALID_USER),
        (COMMENT_SCHEMA, VALID_COMMENT),
        (ALBUM_SCHEMA, VALID_ALBUM),
        (TODO_SCHEMA, VALID_TODO),
    ],
)
def test_schema_rejects_unexpected_field(schema, valid_body):
    body_with_extra = {**valid_body, "unexpectedField": "surprise"}
    with pytest.raises(jsonschema.ValidationError, match="Additional properties"):
        jsonschema.validate(instance=body_with_extra, schema=schema)


def test_user_schema_rejects_unexpected_nested_address_field():
    body = {**VALID_USER, "address": {**VALID_USER["address"], "extra": "nope"}}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=body, schema=USER_SCHEMA)


def test_resource_schemas_maps_every_resource_name():
    assert set(RESOURCE_SCHEMAS) == {"posts", "users", "comments", "albums", "todos"}
    assert RESOURCE_SCHEMAS["posts"] is POST_SCHEMA
    assert RESOURCE_SCHEMAS["users"] is USER_SCHEMA
