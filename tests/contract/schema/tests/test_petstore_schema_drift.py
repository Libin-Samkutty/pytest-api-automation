"""Petstore contract triad: a second, non-DummyJSON contract pair purely to
demonstrate a *pure* non-breaking diff and a *pure* breaking diff in
isolation - DummyJSON's own v1.0.0/v1.1.0 pair mixes one breaking change with
two non-breaking ones in the same diff, so it can't demonstrate either case
cleanly on its own.
"""

from __future__ import annotations

from src.diff_engine import DiffEngine


class TestPureNonBreakingDiff:
    def test_v1_0_to_v1_1_is_pure_non_breaking(self, contract_manager):
        old = contract_manager.load_spec("petstore", "v1.0.0")
        new = contract_manager.load_spec("petstore", "v1.1.0")

        report = DiffEngine().diff(old, new)

        assert report.breaking == [], f"expected zero breaking changes:\n{report.summary()}"
        assert report.score == 100
        change_types = {c.change_type for c in report.non_breaking}
        assert "endpoint_added" in change_types  # /pet/findByTags
        assert "field_added" in change_types  # Pet.updatedAt


class TestPureBreakingDiff:
    def test_v1_1_to_v2_0_is_pure_breaking(self, contract_manager):
        old = contract_manager.load_spec("petstore", "v1.1.0")
        new = contract_manager.load_spec("petstore", "v2.0.0")

        report = DiffEngine().diff(old, new)

        assert (
            len(report.breaking) >= 2
        ), f"expected at least 2 breaking changes:\n{report.summary()}"
        change_types = {c.change_type for c in report.breaking}
        assert "type_changed" in change_types  # Pet.id integer -> string
        assert "endpoint_removed" in change_types or "method_removed" in change_types
        assert report.score < 100
