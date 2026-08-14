"""SEC client 的 cache、User-Agent 与 retry 测试。"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_equity_analysis.sec_client import SECClient


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def read(self) -> bytes:
        return self.payload


class SECClientTests(unittest.TestCase):
    def test_user_agent_requires_contact(self) -> None:
        with self.assertRaises(ValueError):
            SECClient("anonymous")

    def test_download_is_cached_and_cache_avoids_second_request(self) -> None:
        calls = []

        def opener(request: object, timeout: float) -> FakeResponse:
            calls.append((request, timeout))
            return FakeResponse({"cik": 21665, "facts": {}})

        with tempfile.TemporaryDirectory() as directory:
            client = SECClient(
                "ai-equity-analysis research@example.com",
                Path(directory),
                opener=opener,
                min_interval_seconds=0,
            )
            first = client.get_company_facts(21665)
            second = client.get_company_facts(21665)
        self.assertEqual(first, second)
        self.assertEqual(1, len(calls))

    def test_retry_on_server_error(self) -> None:
        calls = 0
        sleeps = []

        def opener(request: object, timeout: float) -> FakeResponse:
            nonlocal calls
            calls += 1
            if calls == 1:
                raise HTTPError("https://example.test", 500, "error", {}, io.BytesIO())
            return FakeResponse({"cik": 21665})

        with tempfile.TemporaryDirectory() as directory:
            client = SECClient(
                "ai-equity-analysis research@example.com",
                Path(directory),
                opener=opener,
                sleep=sleeps.append,
                min_interval_seconds=0,
            )
            result = client.get_company_facts(21665)
        self.assertEqual(21665, result["cik"])
        self.assertEqual(2, calls)
        self.assertEqual([1], sleeps)

    def test_rate_limit_waits_between_network_requests(self) -> None:
        times = iter((10.0, 10.0, 10.02, 10.02, 10.10))
        sleeps = []

        def opener(request: object, timeout: float) -> FakeResponse:
            return FakeResponse({"cik": 21665})

        with tempfile.TemporaryDirectory() as directory:
            client = SECClient(
                "ai-equity-analysis research@example.com",
                Path(directory),
                opener=opener,
                sleep=sleeps.append,
                clock=lambda: next(times),
                min_interval_seconds=0.1,
            )
            client.get_company_facts(21665, force_refresh=True)
            client.get_company_facts(21665, force_refresh=True)
        self.assertAlmostEqual(0.08, sleeps[0])


if __name__ == "__main__":
    unittest.main()
