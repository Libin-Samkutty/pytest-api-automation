from __future__ import annotations

import pytest

from shared.fixtures.data_factory import DataFactory


@pytest.fixture
def new_user_data():
    return DataFactory.create_user()
