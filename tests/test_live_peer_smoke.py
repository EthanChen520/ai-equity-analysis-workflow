"""显式启用的 Core Peer Comparison provider smoke test。"""

from __future__ import annotations

from datetime import date, timedelta
import os
import unittest

from ai_equity_analysis.ingestion import FinancialDataIngestion
from ai_equity_analysis.metric_engine import FinancialMetricEngine
from ai_equity_analysis.peer_comparison import CORE_PEER_GROUP, CorePeerComparisonEngine


@unittest.skipUnless(
    os.environ.get("RUN_LIVE_PROVIDER_TESTS") == "1",
    "Set RUN_LIVE_PROVIDER_TESTS=1 for provider smoke tests",
)
class CorePeerLiveSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        today = date.today()
        cls.records = FinancialDataIngestion.from_env().fetch_many(
            CORE_PEER_GROUP,
            start_year=today.year - 3,
            end_year=today.year,
            price_start=(today - timedelta(days=45)).isoformat(),
            price_end=today.isoformat(),
        )
        cls.metric_reports = FinancialMetricEngine().calculate_many(
            cls.records,
            tickers=CORE_PEER_GROUP,
            annual_start_year=today.year - 2,
            annual_end_year=today.year - 1,
            target_market_date=today.isoformat(),
        )
        cls.comparison = CorePeerComparisonEngine().calculate(
            cls.metric_reports,
            target_market_date=today.isoformat(),
        )

    def test_all_four_companies_produce_peer_rows(self) -> None:
        self.assertEqual(set(CORE_PEER_GROUP), {row.ticker for row in self.comparison.rows})
        self.assertEqual(76, len(self.comparison.rows))

    def test_ttm_and_market_dates_are_present(self) -> None:
        for ticker in CORE_PEER_GROUP:
            ttm = next(
                result
                for report in self.metric_reports
                if report.ticker == ticker
                for result in report.results
                if result.frequency == "ttm" and result.name == "revenue_growth"
            )
            valuation = next(
                result
                for report in self.metric_reports
                if report.ticker == ticker
                for result in report.results
                if result.frequency == "current" and result.name == "pe"
            )
            self.assertIsNotNone(ttm.period)
            self.assertIsNotNone(valuation.period)

    def test_pragmatic_rules_restore_chd_coverage(self) -> None:
        available = {
            ticker: sum(
                row.ticker == ticker and row.status == "available"
                for row in self.comparison.rows
            )
            for ticker in CORE_PEER_GROUP
        }
        self.assertEqual(19, available["CL"])
        self.assertEqual(19, available["PG"])
        self.assertEqual(19, available["CHD"])
        self.assertGreaterEqual(available["KVUE"], 15)


if __name__ == "__main__":
    unittest.main()
