"""Core Peer Comparison Engine deterministic tests。"""

from __future__ import annotations

import unittest

from ai_equity_analysis.ingestion import FinancialDataIngestion
from ai_equity_analysis.metric_engine import FinancialMetricEngine, MetricReport, MetricResult
from ai_equity_analysis.peer_comparison import (
    COMPARISON_METRICS,
    CorePeerComparisonEngine,
)
from ai_equity_analysis.records import FinancialRecord


def metric_result(
    ticker: str,
    name: str,
    value: float | None,
    *,
    frequency: str = "ttm",
    period: str = "2025-12-31",
    status: str = "available",
) -> MetricResult:
    return MetricResult(
        ticker=ticker,
        result_type="metric",
        name=name,
        value=value,
        period=period,
        fiscal_year=2025 if frequency == "annual" else None,
        frequency=frequency,
        status=status,
    )


def report(ticker: str, revenue_growth: float | None, period: str) -> MetricReport:
    status = "available" if revenue_growth is not None else "unavailable"
    return MetricReport(
        ticker,
        (
            metric_result(
                ticker,
                "revenue_growth",
                revenue_growth,
                period=period,
                status=status,
            ),
            metric_result(
                ticker,
                "pe",
                20.0,
                frequency="current",
                period="2026-01-09",
            ),
            metric_result(
                ticker,
                "interest_coverage",
                10.0,
                frequency="annual",
                period="2025-06-30" if ticker == "PG" else "2025-12-31",
            ),
        ),
    )


class StubBatchIngestion(FinancialDataIngestion):
    def __init__(self) -> None:
        self.calls: list[tuple[str, str | None]] = []

    def fetch(self, ticker: str, **kwargs) -> list[FinancialRecord]:
        self.calls.append((ticker, kwargs.get("benchmark_ticker")))
        return [
            FinancialRecord(
                ticker=ticker,
                field="close",
                value=1.0,
                period="2026-01-09",
                fiscal_year=None,
                fiscal_quarter=None,
                frequency="daily",
                source="simfin",
                status="available",
            )
        ]


class PeerComparisonTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = CorePeerComparisonEngine()

    def test_multi_ticker_ingestion_execution(self) -> None:
        ingestion = StubBatchIngestion()
        records = ingestion.fetch_many(
            ["cl", "PG", "kvue"],
            start_year=2024,
            end_year=2026,
            benchmark_ticker="SPY",
        )
        self.assertEqual({"CL", "PG", "KVUE"}, {record.ticker for record in records})
        self.assertEqual(
            [("CL", "SPY"), ("PG", None), ("KVUE", None)],
            ingestion.calls,
        )

    def test_peer_median_excludes_cl_and_unavailable_peer(self) -> None:
        reports = (
            report("CL", 100.0, "2025-12-31"),
            report("PG", 1.0, "2025-12-31"),
            report("CHD", None, "2025-12-31"),
            report("KVUE", 3.0, "2025-12-31"),
        )
        comparison = self.engine.calculate(
            reports,
            target_market_date="2026-01-10",
        )
        cl_row = next(
            row
            for row in comparison.rows
            if row.ticker == "CL" and row.metric == "revenue_growth"
        )
        chd_row = next(
            row
            for row in comparison.rows
            if row.ticker == "CHD" and row.metric == "revenue_growth"
        )
        self.assertEqual(2.0, cl_row.peer_median)
        self.assertEqual(2, cl_row.peer_count)
        self.assertEqual(98.0, cl_row.cl_vs_peer_median)
        self.assertEqual(1.0, cl_row.rank)
        self.assertEqual(100.0, cl_row.percentile)
        self.assertEqual("unavailable", chd_row.status)
        self.assertIsNone(chd_row.rank)

    def test_different_fiscal_year_ends_are_compared_as_ttm(self) -> None:
        comparison = self.engine.calculate(
            (
                report("CL", 0.05, "2026-03-31"),
                report("PG", 0.04, "2026-06-30"),
                report("CHD", 0.03, "2026-03-31"),
                report("KVUE", 0.02, "2026-04-30"),
            ),
            target_market_date="2026-07-01",
        )
        rows = [row for row in comparison.rows if row.metric == "revenue_growth"]
        self.assertEqual({"ttm"}, {row.frequency for row in rows})
        self.assertEqual(
            {"2026-03-31", "2026-06-30", "2026-04-30"},
            {row.metric_period for row in rows},
        )

    def test_target_market_date_uses_same_date_or_previous_trading_day(self) -> None:
        records = [
            self._price("CL", 10.0, "2026-01-09"),
            self._price("CL", 11.0, "2026-01-10"),
            self._price("CL", 12.0, "2026-01-11"),
            self._price("PG", 20.0, "2026-01-09"),
        ]
        reports = FinancialMetricEngine().calculate_many(
            records,
            tickers=("CL", "PG"),
            annual_start_year=2025,
            annual_end_year=2025,
            target_market_date="2026-01-10",
        )
        periods = {
            item.ticker: next(
                result.period
                for result in item.results
                if result.name == "pe" and result.frequency == "current"
            )
            for item in reports
        }
        self.assertEqual("2026-01-10", periods["CL"])
        self.assertEqual("2026-01-09", periods["PG"])

    def test_output_contains_only_defined_comparison_metrics(self) -> None:
        comparison = self.engine.calculate(
            tuple(report(ticker, 0.05, "2025-12-31") for ticker in ("CL", "PG", "CHD", "KVUE")),
            target_market_date="2026-01-10",
        )
        self.assertEqual(len(COMPARISON_METRICS) * 4, len(comparison.rows))
        self.assertNotIn("interest_coverage", {row.metric for row in comparison.rows})
        self.assertIn(
            "latest_fy_interest_coverage",
            {row.metric for row in comparison.rows},
        )

    @staticmethod
    def _price(ticker: str, value: float, period: str) -> FinancialRecord:
        return FinancialRecord(
            ticker=ticker,
            field="close",
            value=value,
            period=period,
            fiscal_year=None,
            fiscal_quarter=None,
            frequency="daily",
            source="simfin",
            status="available",
        )


if __name__ == "__main__":
    unittest.main()
