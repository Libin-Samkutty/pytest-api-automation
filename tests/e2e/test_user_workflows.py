"""E2E: full multi-step HealthSaaS workflows, real HTTP via TestClient, no mocking."""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.e2e


class TestFullAuthWorkflow:
    def test_register_login_refresh_logout(self, app_client, new_user_data):
        # 1. register
        register_response = app_client.post(
            "/auth/register",
            json={
                "username": new_user_data.username,
                "email": new_user_data.email,
                "password": new_user_data.password,
            },
        )
        assert register_response.status_code == 201
        user = register_response.json()
        assert user["username"] == new_user_data.username

        # 2. login
        login_response = app_client.post(
            "/auth/login",
            json={"username": new_user_data.username, "password": new_user_data.password},
        )
        assert login_response.status_code == 200
        tokens = login_response.json()
        assert tokens["access_token"] and tokens["refresh_token"]

        me_response = app_client.get(
            "/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"}
        )
        assert me_response.status_code == 200
        assert me_response.json()["id"] == user["id"]

        # 3. refresh (rotates the pair)
        refresh_response = app_client.post(
            "/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
        )
        assert refresh_response.status_code == 200
        rotated = refresh_response.json()
        assert rotated["refresh_token"] != tokens["refresh_token"]

        # replaying the original (now-rotated-away) refresh token is rejected
        replay_response = app_client.post(
            "/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
        )
        assert replay_response.status_code == 401

        # 4. logout with the still-valid rotated token
        logout_response = app_client.post(
            "/auth/logout", json={"refresh_token": rotated["refresh_token"]}
        )
        assert logout_response.status_code == 204

        # refresh token is dead post-logout
        post_logout_response = app_client.post(
            "/auth/refresh", json={"refresh_token": rotated["refresh_token"]}
        )
        assert post_logout_response.status_code == 401

    def test_registering_twice_with_same_username_is_rejected(self, app_client, new_user_data):
        payload = {
            "username": new_user_data.username,
            "email": new_user_data.email,
            "password": new_user_data.password,
        }
        first = app_client.post("/auth/register", json=payload)
        assert first.status_code == 201

        second = app_client.post(
            "/auth/register",
            json={**payload, "email": "different-" + new_user_data.email},
        )
        assert second.status_code == 400

    def test_login_with_wrong_password_is_rejected(self, app_client, new_user_data):
        app_client.post(
            "/auth/register",
            json={
                "username": new_user_data.username,
                "email": new_user_data.email,
                "password": new_user_data.password,
            },
        )
        response = app_client.post(
            "/auth/login", json={"username": new_user_data.username, "password": "wrong"}
        )
        assert response.status_code == 401


class TestLifoTeardown:
    def test_sessions_are_cleaned_up_in_reverse_order(self, app_client, lifecycle):
        """Registers 3 login sessions and tears them down via LifecycleManager,
        proving cleanup runs LIFO (last registered, first torn down)."""
        teardown_order: list[int] = []
        username, email, password = "lifo_user", "lifo_user@example.com", "Password123"
        app_client.post(
            "/auth/register", json={"username": username, "email": email, "password": password}
        )

        sessions = [
            app_client.post("/auth/login", json={"username": username, "password": password}).json()
            for _ in range(3)
        ]

        for index, tokens in enumerate(sessions):
            lifecycle.register(
                "session",
                index,
                lambda idx, refresh_token=tokens["refresh_token"]: (
                    teardown_order.append(idx),
                    app_client.post("/auth/logout", json={"refresh_token": refresh_token}),
                ),
            )

        lifecycle.cleanup_all()
        assert teardown_order == [2, 1, 0]
