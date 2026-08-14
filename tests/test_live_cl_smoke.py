"""显式启用的 CL provider production smoke test。"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path


SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_equity_analysis.ingestion import FinancialDataIngestion


RUN_LIVE = os.environ.get("RUN_LIVE_PROVIDER_TESTS") == "1"


@unittest.skipUnless(RUN_LIVE, "Set RUN_LIVE_PROVIDER_TESTS=1 for provider smoke tests")
class CLProductionSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = FinancialDataIngestion.from_env().fetch(
            "CL",
            start_year=2021,
            end_year=2025,
            price_start="2025-12-01",
            price_end="2025-12-31",
        )

    def test_expected_coverage_and_unavailable_policy(self):
        annual = [record for record in self.records if record.frequency == "annual"]
        quarterly = [record for record in self.records if record.frequency == "quarterly"]
        unavailable = [record for record in quarterly if record.status == "unavailable"]
        self.assertEqual(100, len(annual))
        self.assertTrue(all(record.status == "available" for record in annual))
        self.assertEqual(400, len(quarterly))
        self.assertEqual(20, len(unavailable))
        self.assertTrue(all(record.field == "interest_expense" for record in unavailable))

    def test_validated_alpha_fallback_values_and_market_tickers(self):
        fallback = {
            (record.field, record.fiscal_year): record.value
            for record in self.records
            if record.frequency == "annual"
            and record.field in {"capex", "interest_expense"}
        }
        self.assertEqual(
            [567_000_000, 696_000_000, 705_000_000, 561_000_000, 564_000_000],
            [fallback[("capex", year)] for year in range(2021, 2026)],
        )
        self.assertEqual(
            [117_000_000, 167_000_000, 287_000_000, 292_000_000, 267_000_000],
            [fallback[("interest_expense", year)] for year in range(2021, 2026)],
        )
        market_tickers = {
            record.ticker for record in self.records if record.frequency == "daily"
        }
        self.assertEqual({"CL", "SPY"}, market_tickers)


if __name__ == "__main__":
    unittest.main()
