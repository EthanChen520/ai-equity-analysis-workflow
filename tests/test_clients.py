from __future__ import annotations

import sys
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse


SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_equity_analysis.alpha_vantage_client import AlphaVantageClient
from ai_equity_analysis.http_client import ConfigurationError, ProviderError
from ai_equity_analysis.simfin_client import SimFinClient


class FakeHttpClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get_json(self, url, headers=None):
        self.calls.append((url, dict(headers or {})))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class SimFinClientTests(unittest.TestCase):
    def test_statements_use_batch_years_and_periods(self):
        credential = "runtime-" + "credential"
        payload = [{"ticker": "CL", "statements": []}]
        http = FakeHttpClient([payload])
        client = SimFinClient.from_env(
            environ={"SIMFIN_API_KEY": credential}, http_client=http
        )

        result = client.fetch_statements("cl", [2025, 2024, 2025])

        self.assertEqual("CL", result["ticker"])
        url, headers = http.calls[0]
        query = parse_qs(urlparse(url).query)
        self.assertEqual(["CL"], query["ticker"])
        self.assertEqual(["2024,2025"], query["fyear"])
        self.assertEqual(["FY,Q1,Q2,Q3,Q4"], query["period"])
        self.assertEqual(["PL,BS,CF,DERIVED"], query["statements"])
        self.assertEqual(credential, headers["Authorization"])
        self.assertNotIn(credential, url)

    def test_missing_environment_key_is_rejected(self):
        with self.assertRaises(ConfigurationError):
            SimFinClient.from_env(environ={})

    def test_missing_ticker_returns_empty_company(self):
        client = SimFinClient("x", http_client=FakeHttpClient([[{"ticker": "IBM"}]]))
        self.assertEqual({}, client.fetch_statements("CL", [2025]))


class AlphaVantageClientTests(unittest.TestCase):
    def test_approved_endpoints_are_requested(self):
        credential = "runtime-" + "credential"
        http = FakeHttpClient(
            [
                {"symbol": "CL", "annualReports": [], "quarterlyReports": []},
                {"symbol": "CL", "annualReports": [], "quarterlyReports": []},
            ]
        )
        client = AlphaVantageClient(
            credential,
            http_client=http,
            min_interval_seconds=0,
        )

        client.fetch_cash_flow("CL")
        client.fetch_income_statement("CL")

        functions = [parse_qs(urlparse(call[0]).query)["function"][0] for call in http.calls]
        self.assertEqual(["CASH_FLOW", "INCOME_STATEMENT"], functions)

    def test_provider_error_does_not_echo_key(self):
        credential = "runtime-" + "credential"
        client = AlphaVantageClient(
            credential,
            http_client=FakeHttpClient([ProviderError("Provider network request failed")]),
            min_interval_seconds=0,
        )

        with self.assertRaises(ProviderError) as caught:
            client.fetch_cash_flow("CL")

        self.assertNotIn(credential, str(caught.exception))

    def test_rate_limit_message_retries_without_using_message(self):
        sleeps = []
        http = FakeHttpClient(
            [
                {"Information": "rate limited"},
                {"symbol": "CL", "annualReports": [], "quarterlyReports": []},
            ]
        )
        client = AlphaVantageClient(
            "x",
            http_client=http,
            min_interval_seconds=0,
            sleeper=sleeps.append,
        )

        result = client.fetch_cash_flow("CL")

        self.assertEqual("CL", result["symbol"])
        self.assertEqual([2.0], sleeps)


if __name__ == "__main__":
    unittest.main()
