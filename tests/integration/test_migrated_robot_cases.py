"""Ported from Robot Framework - see MIGRATION.md.

The original RF suite split create/update/delete across separate, ordered
`*** Test Cases ***` entries connected by a Suite Variable (the note/product
id), so a case could only pass if the whole suite ran to completion in file
order - a single skipped or reordered case broke every case after it. This
pytest port makes each scenario a single, order-independent test with its
own setup and teardown.
"""

from __future__ import annotations

import pytest

from shared.assertions.response_assertions import assert_has_keys, assert_status
from shared.fixtures.data_factory import DataFactory

pytestmark = [pytest.mark.integration, pytest.mark.migrated_robot]


class TestProductLifecycleMigratedFromRobot:
    @pytest.mark.mocked
    def test_create_update_and_delete_product_is_self_contained(self, mocked_dummyjson_client):
        product = DataFactory.create_product()
        create_response = mocked_dummyjson_client.add_product(product)
        assert_status(create_response, 201)
        product_id = create_response.json()["id"]

        update_response = mocked_dummyjson_client.update_product(
            product_id, {"title": "Migrated Title"}
        )
        assert_status(update_response, 200)
        assert update_response.json()["title"] == "Migrated Title"

        delete_response = mocked_dummyjson_client.delete_product(product_id)
        assert_status(delete_response, 200)
        assert_has_keys(delete_response.json(), ["id", "isDeleted"])

    @pytest.mark.mocked
    def test_can_run_in_isolation_in_any_order(self, mocked_dummyjson_client):
        """Same lifecycle, runnable standalone (e.g. `pytest -k
        test_can_run_in_isolation`) to prove there's no cross-test ordering
        dependency left over from the RF suite this was ported from."""
        product = DataFactory.create_product()
        product_id = mocked_dummyjson_client.add_product(product).json()["id"]
        assert mocked_dummyjson_client.delete_product(product_id).status_code == 200
