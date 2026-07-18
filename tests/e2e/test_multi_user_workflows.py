"""E2E: multi-user social workflows over real HTTP (author vs. non-author
permission enforcement, follow/favorite) - the same `app_client` shared by
two independently registered/authenticated users, mirroring
`test_user_workflows.py`'s real-HTTP, no-mocking convention.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.e2e


def _register_and_login(app_client, username: str, email: str, password: str) -> dict:
    app_client.post(
        "/auth/register", json={"username": username, "email": email, "password": password}
    )
    login_response = app_client.post(
        "/auth/login", json={"username": username, "password": password}
    )
    tokens = login_response.json()
    me_response = app_client.get(
        "/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"}
    )
    return {
        "user": me_response.json(),
        "headers": {"Authorization": f"Bearer {tokens['access_token']}"},
    }


@pytest.fixture
def user_a(app_client):
    return _register_and_login(app_client, "author_a", "author_a@example.com", "Password123")


@pytest.fixture
def user_b(app_client):
    return _register_and_login(app_client, "user_b", "user_b@example.com", "Password123")


class TestArticleOwnership:
    def test_author_creates_non_author_cannot_mutate(self, app_client, user_a, user_b):
        create_response = app_client.post(
            "/articles",
            json={"slug": "owned-post", "title": "Original", "body": "body text"},
            headers=user_a["headers"],
        )
        assert create_response.status_code == 201
        article = create_response.json()
        assert article["author_id"] == user_a["user"]["id"]

        forbidden_update = app_client.put(
            "/articles/owned-post", json={"title": "Hijacked"}, headers=user_b["headers"]
        )
        assert forbidden_update.status_code == 403

        forbidden_delete = app_client.delete("/articles/owned-post", headers=user_b["headers"])
        assert forbidden_delete.status_code == 403

        # the author themself can update it
        author_update = app_client.put(
            "/articles/owned-post", json={"title": "Updated by author"}, headers=user_a["headers"]
        )
        assert author_update.status_code == 200
        assert author_update.json()["title"] == "Updated by author"

    def test_non_author_can_favorite_article(self, app_client, user_a, user_b):
        app_client.post(
            "/articles",
            json={"slug": "favorite-me", "title": "Favorite Me", "body": "body text"},
            headers=user_a["headers"],
        )

        favorite_response = app_client.post(
            "/articles/favorite-me/favorite", headers=user_b["headers"]
        )
        assert favorite_response.status_code == 200
        assert favorite_response.json()["favorites_count"] == 1

        unfavorite_response = app_client.delete(
            "/articles/favorite-me/favorite", headers=user_b["headers"]
        )
        assert unfavorite_response.status_code == 200
        assert unfavorite_response.json()["favorites_count"] == 0

    def test_author_deletes_own_article(self, app_client, user_a):
        app_client.post(
            "/articles",
            json={"slug": "to-delete", "title": "Bye", "body": "body text"},
            headers=user_a["headers"],
        )

        delete_response = app_client.delete("/articles/to-delete", headers=user_a["headers"])
        assert delete_response.status_code == 204

        get_response = app_client.get("/articles/to-delete")
        assert get_response.status_code == 404


class TestFollowWorkflow:
    def test_follow_then_unfollow_user(self, app_client, user_a, user_b):
        follow_response = app_client.post(
            f"/users/{user_a['user']['id']}/follow", headers=user_b["headers"]
        )
        assert follow_response.status_code == 204

        unfollow_response = app_client.delete(
            f"/users/{user_a['user']['id']}/follow", headers=user_b["headers"]
        )
        assert unfollow_response.status_code == 204

    def test_cannot_follow_self(self, app_client, user_a):
        response = app_client.post(
            f"/users/{user_a['user']['id']}/follow", headers=user_a["headers"]
        )
        assert response.status_code == 400
