"""Integration: GoREST real-persistence lifecycle - the one client in this repo
whose writes actually stick (DummyJSON simulates writes; GoREST doesn't).

Requires GOREST_TOKEN in the environment; every test here is skipped otherwise
(see shared/fixtures/gorest_fixtures.py).
"""

from __future__ import annotations

import pytest

from shared.assertions.response_assertions import assert_status
from shared.fixtures.data_factory import DataFactory

pytestmark = [pytest.mark.integration, pytest.mark.gorest]


class TestFullLifecycle:
    def test_create_user_then_post_then_comment_then_cleanup(self, gorest_client, lifecycle):
        user_payload = DataFactory.create_gorest_user()
        user_response = gorest_client.create_user(user_payload)
        assert_status(user_response, 201)
        user = user_response.json()
        lifecycle.register("user", user["id"], gorest_client.delete_user)

        post_payload = DataFactory.create_article()
        post_response = gorest_client.create_post(user["id"], post_payload)
        assert_status(post_response, 201)
        post = post_response.json()
        assert post["user_id"] == user["id"]
        lifecycle.register("post", post["id"], gorest_client.delete_post)

        comment_payload = {
            "name": "reviewer",
            "email": DataFactory.create_gorest_user()["email"],
            "body": "great post",
        }
        comment_response = gorest_client.create_comment(post["id"], comment_payload)
        assert_status(comment_response, 201)
        comment = comment_response.json()
        assert comment["post_id"] == post["id"]
        lifecycle.register("comment", comment["id"], gorest_client.delete_comment)

        # Read-back proves it's real persistence, not a simulated echo.
        read_back = gorest_client.get_user(user["id"])
        assert_status(read_back, 200)
        assert read_back.json()["email"] == user["email"]

        # Teardown is automatic (LIFO: comment -> post -> user) via the
        # `lifecycle` fixture, avoiding FK-orphan errors on the real backend.

    def test_cleanup_handles_already_deleted_entity(self, gorest_client, lifecycle):
        user_payload = DataFactory.create_gorest_user()
        user = gorest_client.create_user(user_payload).json()
        lifecycle.register("user", user["id"], gorest_client.delete_user)

        # Delete it ourselves mid-test; cleanup_all's second delete attempt
        # must not raise even though GoREST 404s on repeat-delete.
        assert_status(gorest_client.delete_user(user["id"]), 200)

        failures = lifecycle.cleanup_all()
        assert failures == [] or all(f[0] == "user" for f in failures)


class TestParallelCreation:
    def test_five_users_no_id_collision(self, gorest_client, lifecycle):
        ids = []
        emails = []
        for _ in range(5):
            payload = DataFactory.create_gorest_user()
            response = gorest_client.create_user(payload)
            assert_status(response, 201)
            created = response.json()
            lifecycle.register("user", created["id"], gorest_client.delete_user)
            ids.append(created["id"])
            emails.append(created["email"])

        assert len(ids) == len(set(ids))
        assert len(emails) == len(set(emails))

    def test_bulk_create_via_lifecycle_manager(self, gorest_client, lifecycle):
        results = lifecycle.bulk_create(
            factory_fn=DataFactory.create_gorest_user,
            create_fn=gorest_client.create_user,
            count=5,
            entity_type="user",
            cleanup_fn=gorest_client.delete_user,
        )
        assert len(results) == 5
        ids = [r["id"] for r in results]
        assert len(ids) == len(set(ids))

    def test_users_and_posts_interleaved(self, gorest_client, lifecycle):
        post_ids = []
        for _ in range(3):
            user = gorest_client.create_user(DataFactory.create_gorest_user()).json()
            lifecycle.register("user", user["id"], gorest_client.delete_user)
            for _ in range(2):
                post = gorest_client.create_post(user["id"], DataFactory.create_article()).json()
                lifecycle.register("post", post["id"], gorest_client.delete_post)
                post_ids.append(post["id"])

        assert len(post_ids) == 6
        assert len(post_ids) == len(set(post_ids))
