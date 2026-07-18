"""Strict (`additionalProperties: False`) JSON schemas for jsonplaceholder.typicode.com
resources - rejects any unexpected response field, unlike the permissive-by-default
OpenAPI contracts and Pact schemas used elsewhere in this repo.
"""

from __future__ import annotations

POST_SCHEMA = {
    "type": "object",
    "properties": {
        "userId": {"type": "integer"},
        "id": {"type": "integer"},
        "title": {"type": "string"},
        "body": {"type": "string"},
    },
    "required": ["userId", "id", "title", "body"],
    "additionalProperties": False,
}

USER_SCHEMA = {
    "type": "object",
    "properties": {
        "id": {"type": "integer"},
        "name": {"type": "string"},
        "username": {"type": "string"},
        "email": {"type": "string"},
        "address": {
            "type": "object",
            "properties": {
                "street": {"type": "string"},
                "suite": {"type": "string"},
                "city": {"type": "string"},
                "zipcode": {"type": "string"},
                "geo": {
                    "type": "object",
                    "properties": {
                        "lat": {"type": "string"},
                        "lng": {"type": "string"},
                    },
                    "required": ["lat", "lng"],
                    "additionalProperties": False,
                },
            },
            "required": ["street", "suite", "city", "zipcode", "geo"],
            "additionalProperties": False,
        },
        "phone": {"type": "string"},
        "website": {"type": "string"},
        "company": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "catchPhrase": {"type": "string"},
                "bs": {"type": "string"},
            },
            "required": ["name", "catchPhrase", "bs"],
            "additionalProperties": False,
        },
    },
    "required": ["id", "name", "username", "email", "address", "phone", "website", "company"],
    "additionalProperties": False,
}

COMMENT_SCHEMA = {
    "type": "object",
    "properties": {
        "postId": {"type": "integer"},
        "id": {"type": "integer"},
        "name": {"type": "string"},
        "email": {"type": "string"},
        "body": {"type": "string"},
    },
    "required": ["postId", "id", "name", "email", "body"],
    "additionalProperties": False,
}

ALBUM_SCHEMA = {
    "type": "object",
    "properties": {
        "userId": {"type": "integer"},
        "id": {"type": "integer"},
        "title": {"type": "string"},
    },
    "required": ["userId", "id", "title"],
    "additionalProperties": False,
}

TODO_SCHEMA = {
    "type": "object",
    "properties": {
        "userId": {"type": "integer"},
        "id": {"type": "integer"},
        "title": {"type": "string"},
        "completed": {"type": "boolean"},
    },
    "required": ["userId", "id", "title", "completed"],
    "additionalProperties": False,
}

RESOURCE_SCHEMAS = {
    "posts": POST_SCHEMA,
    "users": USER_SCHEMA,
    "comments": COMMENT_SCHEMA,
    "albums": ALBUM_SCHEMA,
    "todos": TODO_SCHEMA,
}
