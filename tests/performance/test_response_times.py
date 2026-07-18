"""Performance: p95 / sub-2s response-time assertions against DummyJSON.

`pytest-benchmark` micro-benchmarks measure in-process client-call timing,
complementary to (not a replacement for) the JMeter load-testing sibling repo
`performance-test-suite`, which covers real load/soak testing with a
trend-monitoring gate.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.performance

RESPONSE_TIME_LIMIT_MS = 2000
P95_SAMPLE_SIZE = 10


class TestResponseTimeThresholds:
    @pytest.mark.live
    def test_product_get_is_under_2s(self, dummyjson_client):
        response = dummyjson_client.get_product(1)
        elapsed_ms = response.elapsed.total_seconds() * 1000
        assert elapsed_ms < RESPONSE_TIME_LIMIT_MS, f"took {elapsed_ms:.0f}ms"

    @pytest.mark.live
    def test_product_list_p95_is_under_2s(self, dummyjson_client):
        samples_ms = []
        for _ in range(P95_SAMPLE_SIZE):
            response = dummyjson_client.list_products(limit=10)
            samples_ms.append(response.elapsed.total_seconds() * 1000)

        samples_ms.sort()
        p95_index = max(0, int(len(samples_ms) * 0.95) - 1)
        p95_ms = samples_ms[p95_index]
        assert (
            p95_ms < RESPONSE_TIME_LIMIT_MS
        ), f"p95={p95_ms:.0f}ms across {len(samples_ms)} samples: {samples_ms}"


class TestClientCallBenchmarks:
    """pytest-benchmark micro-benchmarks."""

    @pytest.mark.mocked
    def test_benchmark_get_product(self, benchmark, mocked_dummyjson_client):
        result = benchmark(mocked_dummyjson_client.get_product, 1)
        assert result.status_code == 200

    @pytest.mark.mocked
    def test_benchmark_login(self, benchmark, mocked_dummyjson_client):
        result = benchmark(mocked_dummyjson_client.login, "emilys", "emilyspass")
        assert result.status_code == 200
