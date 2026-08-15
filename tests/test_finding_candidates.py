"""Finding Candidate Engine deterministic tests。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path


SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_equity_analysis.finding_candidates import FindingCandidateEngine
from ai_equity_analysis.metric_engine import FinancialMetricEngine, MetricResult
from ai_equity_analysis.peer_comparison import PeerComparisonReport, PeerComparisonRow
from ai_equity_analysis.records import FinancialRecord


def metric(
    name: str,
    value: float | None,
    *,
    period: str,
    status: str = "available",
) -> MetricResult:
    return MetricResult(
        ticker="CL",
        result_type="metric",
        name=name,
        value=value,
        period=period,
        fiscal_year=None,
        frequency="ttm",
        status=status,
    )


def peer_row(
    name: str,
    value: float | None,
    peer_median: float | None,
    *,
    peer_count: int = 3,
    status: str = "available",
) -> PeerComparisonRow:
    return PeerComparisonRow(
        ticker="CL",
        metric=name,
        value=value,
        status=status,
        metric_period="2025-12-31",
        frequency="ttm",
        target_market_date="2026-01-09",
        actual_market_date="2026-01-09",
        peer_median=peer_median,
        peer_count=peer_count,
        cl_vs_peer_median=(
            value - peer_median
            if value is not None and peer_median is not None
            else None
        ),
        rank=None,
        percentile=None,
    )


def peer_report(*rows: PeerComparisonRow) -> PeerComparisonReport:
    return PeerComparisonReport(
        subject_ticker="CL",
        peer_tickers=("PG", "CHD", "KVUE"),
        target_market_date="2026-01-09",
        rows=tuple(rows),
    )


class FindingCandidateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = FindingCandidateEngine()

    def test_prior_year_ttm_and_growth_percentage_point_change(self) -> None:
        records: list[FinancialRecord] = []
        annual_totals = {2023: 100.0, 2024: 110.0, 2025: 132.0}
        for year, total in annual_totals.items():
            for quarter, month_day in zip(
                ("Q1", "Q2", "Q3", "Q4"),
                ("03-31", "06-30", "09-30", "12-31"),
            ):
                records.append(
                    FinancialRecord(
                        ticker="CL",
                        field="revenue",
                        value=total / 4,
                        period=f"{year}-{month_day}",
                        fiscal_year=year,
                        fiscal_quarter=quarter,
                        frequency="quarterly",
                        source="simfin",
                        status="available",
                    )
                )
        history = FinancialMetricEngine().calculate_ttm_history(records, ticker="CL")
        growth = [item for item in history if item.name == "revenue_growth"]
        self.assertEqual(["2025-12-31", "2024-12-31"], [item.period for item in growth])
        self.assertAlmostEqual(0.2, growth[0].value)
        self.assertAlmostEqual(0.1, growth[1].value)

        result = self.engine.calculate(
            ticker="CL", ttm_history=history, peer_comparison=peer_report()
        )
        finding = next(item for item in result.findings if item.metric == "revenue_growth")
        self.assertEqual("historical_change", finding.signal_type)
        self.assertEqual("high", finding.severity)
        self.assertEqual("2025-12-31", finding.period)

    def test_margin_threshold_boundary_is_inclusive(self) -> None:
        result = self.engine.calculate(
            ticker="CL",
            ttm_history=(
                metric("gross_margin", 0.15, period="2025-12-31"),
                metric("gross_margin", 0.10, period="2024-12-31"),
                metric("operating_margin", 0.12, period="2025-12-31"),
                metric("operating_margin", 0.10, period="2024-12-31"),
            ),
            peer_comparison=peer_report(),
        )
        findings = {item.metric: item for item in result.findings}
        self.assertEqual("high", findings["gross_margin"].severity)
        self.assertEqual("medium", findings["operating_margin"].severity)

    def test_ratio_relative_change_and_fcf_special_threshold(self) -> None:
        result = self.engine.calculate(
            ticker="CL",
            ttm_history=(
                metric("current_ratio", 1.15, period="2025-12-31"),
                metric("current_ratio", 1.0, period="2024-12-31"),
                metric("fcf_growth", 0.30, period="2025-12-31"),
                metric("fcf_growth", 0.10, period="2024-12-31"),
            ),
            peer_comparison=peer_report(),
        )
        findings = {item.metric: item for item in result.findings}
        self.assertEqual("medium", findings["current_ratio"].severity)
        self.assertAlmostEqual(0.15, findings["current_ratio"].relative_difference)
        self.assertEqual("medium", findings["fcf_growth"].severity)

    def test_peer_deviation_combines_and_suppresses_duplicates(self) -> None:
        result = self.engine.calculate(
            ticker="CL",
            ttm_history=(
                metric("net_margin", 0.16, period="2025-12-31"),
                metric("net_margin", 0.10, period="2024-12-31"),
            ),
            peer_comparison=peer_report(peer_row("net_margin", 0.16, 0.10)),
        )
        findings = [item for item in result.findings if item.metric == "net_margin"]
        self.assertEqual(1, len(findings))
        self.assertEqual("combined", findings[0].signal_type)
        self.assertEqual("high", findings[0].severity)
        self.assertEqual(3, findings[0].peer_count)
        self.assertEqual(0.10, findings[0].historical_reference_value)
        self.assertEqual(0.10, findings[0].peer_reference_value)

    def test_peer_ratio_deviation(self) -> None:
        result = self.engine.calculate(
            ticker="CL",
            ttm_history=(),
            peer_comparison=peer_report(peer_row("pe", 13.0, 10.0)),
        )
        self.assertEqual(1, len(result.findings))
        self.assertEqual("peer_deviation", result.findings[0].signal_type)
        self.assertEqual("high", result.findings[0].severity)

    def test_unavailable_not_meaningful_peer_gate_and_zero_median_are_skipped(self) -> None:
        result = self.engine.calculate(
            ticker="CL",
            ttm_history=(
                metric("gross_margin", None, period="2025-12-31", status="unavailable"),
                metric("gross_margin", 0.1, period="2024-12-31"),
                metric("roic", 0.5, period="2025-12-31", status="not_meaningful"),
                metric("roic", 0.1, period="2024-12-31"),
            ),
            peer_comparison=peer_report(
                peer_row("pe", 30.0, 10.0, peer_count=1),
                peer_row("current_ratio", 2.0, 0.0),
                peer_row("asset_turnover", None, 1.0, status="unavailable"),
                peer_row("ev_to_sales", 3.0, 1.0, status="not_meaningful"),
            ),
        )
        self.assertEqual((), result.findings)

    def test_valuation_metrics_never_create_historical_change(self) -> None:
        result = self.engine.calculate(
            ticker="CL",
            ttm_history=(
                metric("pe", 40.0, period="2025-12-31"),
                metric("pe", 10.0, period="2024-12-31"),
                metric("ev_to_ebitda", 30.0, period="2025-12-31"),
                metric("ev_to_ebitda", 10.0, period="2024-12-31"),
            ),
            peer_comparison=peer_report(),
        )
        self.assertEqual((), result.findings)

    def test_previous_quarter_ttm_is_not_used_as_historical_reference(self) -> None:
        result = self.engine.calculate(
            ticker="CL",
            ttm_history=(
                metric("gross_margin", 0.20, period="2025-12-31"),
                metric("gross_margin", 0.10, period="2025-09-30"),
            ),
            peer_comparison=peer_report(),
        )
        self.assertEqual((), result.findings)

    def test_sorting_combined_then_severity_then_magnitude(self) -> None:
        result = self.engine.calculate(
            ticker="CL",
            ttm_history=(
                metric("net_margin", 0.16, period="2025-12-31"),
                metric("net_margin", 0.10, period="2024-12-31"),
                metric("gross_margin", 0.15, period="2025-12-31"),
                metric("gross_margin", 0.10, period="2024-12-31"),
                metric("operating_margin", 0.125, period="2025-12-31"),
                metric("operating_margin", 0.10, period="2024-12-31"),
            ),
            peer_comparison=peer_report(peer_row("net_margin", 0.16, 0.10)),
        )
        self.assertEqual(
            ["combined", "historical_change", "historical_change"],
            [item.signal_type for item in result.findings],
        )
        self.assertEqual(["high", "high", "medium"], [item.severity for item in result.findings])


if __name__ == "__main__":
    unittest.main()
