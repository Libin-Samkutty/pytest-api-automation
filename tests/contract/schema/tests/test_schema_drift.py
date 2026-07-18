"""Schema drift: does DiffEngine catch the deliberate v1.0.0 -> v1.1.0 breaking
change, using the real DiffReport API (`.breaking`/`.non_breaking`/`.score`/
`.should_fail_pipeline`) - not the fictional `.compare()/.get_breaking_changes()`
from an earlier draft of this spec.
"""

from __future__ import annotations

from src.diff_engine import ChangeCategory, DiffEngine, DiffReport, SchemaChange


class TestDummyJSONV1Drift:
    def test_detects_the_deliberate_breaking_change(self, contract_manager):
        old = contract_manager.load_spec("dummyjson", "v1.0.0")
        new = contract_manager.load_spec("dummyjson", "v1.1.0")

        report = DiffEngine().diff(old, new)

        assert (
            report.is_breaking
        ), f"expected the deliberate v1.1.0 breaking change to be caught:\n{report.summary()}"
        assert any(change.change_type == "response_field_removed" for change in report.breaking)
        assert any("email" in change.description for change in report.breaking)
        assert report.score < 100

    def test_also_reports_the_non_breaking_additions(self, contract_manager):
        old = contract_manager.load_spec("dummyjson", "v1.0.0")
        new = contract_manager.load_spec("dummyjson", "v1.1.0")

        report = DiffEngine().diff(old, new)

        change_types = {change.change_type for change in report.non_breaking}
        assert "endpoint_added" in change_types  # the new GET /products list endpoint
        assert "field_added" in change_types  # User.image

    def test_no_changes_means_no_breaking(self, contract_manager):
        spec = contract_manager.load_spec("dummyjson", "v1.0.0")
        report = DiffEngine().diff(spec, spec)
        assert report.is_breaking is False
        assert report.breaking == []
        assert report.score == 100


class TestDiffReportGate:
    def test_score_decreases_with_each_breaking_change(self):
        report = DiffReport()
        assert report.score == 100
        report.breaking.append(
            SchemaChange(ChangeCategory.BREAKING, "type_changed", "$.x", "x changed")
        )
        assert report.score == 85

    def test_should_fail_pipeline_flips_at_three_breaking_changes(self):
        report = DiffReport(
            breaking=[
                SchemaChange(ChangeCategory.BREAKING, "response_field_removed", "$.a", "a removed"),
                SchemaChange(ChangeCategory.BREAKING, "response_field_removed", "$.b", "b removed"),
            ]
        )
        assert report.should_fail_pipeline is False

        report.breaking.append(
            SchemaChange(ChangeCategory.BREAKING, "response_field_removed", "$.c", "c removed")
        )
        assert report.should_fail_pipeline is True
