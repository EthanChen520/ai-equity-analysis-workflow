"""显式启用的 CL Metric Engine live smoke test。"""

from __future__ import annotations

import os
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path


SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_equity_analysis.ingestion import FinancialDataIngestion
from ai_equity_analysis.metric_engine import FinancialMetricEngine
from ai_equity_analysis.metric_formulas import CORE_METRICS


RUN_LIVE = os.environ.get("RUN_LIVE_PROVIDER_TESTS") == "1"


@unittest.skipUnless(RUN_LIVE, "Set RUN_LIVE_PROVIDER_TESTS=1 for provider smoke tests")
class CLMetricProductionSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        today = date.today()
        records = FinancialDataIngestion.from_env().fetch(
            "CL",
            start_year=2020,
            end_year=today.year,
            price_start=(today - timedelta(days=45)).isoformat(),
            price_end=today.isoformat(),
        )
        cls.report = FinancialMetricEngine().calculate(
            records,
            ticker="CL",
            annual_start_year=2021,
            annual_end_year=2025,
        )

    def test_all_core_metric_names_are_present(self):
        names = {result.name for result in self.report.results}
        self.assertTrue(set(CORE_METRICS).issubset(names))
        annual = [
            result
            for result in self.report.results
            if result.frequency == "annual" and result.result_type == "metric"
        ]
        self.assertEqual(75, len(annual))

    def test_interest_policy_and_current_valuation(self):
        annual_interest = [
            result
            for result in self.report.results
            if result.name == "interest_coverage" and result.frequency == "annual"
        ]
        ttm_interest = next(
            result
            for result in self.report.results
            if result.name == "interest_coverage" and result.frequency == "ttm"
        )
        valuation = [
            result
            for result in self.report.results
            if result.frequency == "current" and result.result_type == "metric"
        ]
        self.assertTrue(all(result.status == "available" for result in annual_interest))
        self.assertEqual("unavailable", ttm_interest.status)
        self.assertEqual(4, len(valuation))
        self.assertTrue(all(result.status == "available" for result in valuation))


if __name__ == "__main__":
    unittest.main()
