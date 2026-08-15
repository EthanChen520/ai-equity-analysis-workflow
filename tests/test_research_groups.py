"""Research Group 与 combined schema deterministic tests。"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_equity_analysis.finding_candidates import FindingCandidateEngine, Signal
from ai_equity_analysis.research_groups import (
    ResearchGroupEngine,
    write_research_groups_csv,
)


def finding(
    metric: str,
    *,
    signal_type: str = "peer_deviation",
    severity: str = "medium",
    period: str = "2026-06-30",
    threshold_multiple: float = 1.0,
):
    signal = Signal(
        metric=metric,
        signal_type=signal_type,
        current_value=2.0,
        reference_value=1.0,
        absolute_difference=1.0,
        relative_difference=1.0,
        severity=severity,
        peer_count=3 if signal_type == "peer_deviation" else None,
        period=period,
        threshold_multiple=threshold_multiple,
    )
    return FindingCandidateEngine._single(signal)


class ResearchGroupTests(unittest.TestCase):
    def test_combined_preserves_both_references_without_generic_reference(self) -> None:
        historical = Signal(
            "net_margin", "historical_change", 0.10, 0.15, -0.05, -1 / 3,
            "high", None, "2026-06-30", 2.5,
        )
        peer = Signal(
            "net_margin", "peer_deviation", 0.10, 0.12, -0.02, -1 / 6,
            "medium", 3, "2026-06-30", 1.0,
        )
        combined = FindingCandidateEngine._combined(historical, peer)
        self.assertIsNone(combined.reference_value)
        self.assertIsNone(combined.absolute_difference)
        self.assertIsNone(combined.relative_difference)
        self.assertEqual(0.15, combined.historical_reference_value)
        self.assertEqual(-0.05, combined.historical_absolute_difference)
        self.assertEqual(-1 / 3, combined.historical_relative_difference)
        self.assertEqual(0.12, combined.peer_reference_value)
        self.assertEqual(-0.02, combined.peer_absolute_difference)
        self.assertEqual(-1 / 6, combined.peer_relative_difference)
        self.assertEqual(3, combined.peer_count)

    def test_grouping_and_finding_mapping(self) -> None:
        report = ResearchGroupEngine().calculate(
            (finding("revenue_growth"), finding("roic"), finding("asset_turnover"))
        )
        indexed = {group.research_group: group for group in report.groups}
        self.assertEqual(("revenue_growth",), indexed["growth"].included_metrics)
        self.assertEqual(
            ("asset_turnover", "roic"),
            indexed["returns_efficiency"].included_metrics,
        )
        self.assertEqual(3, len(report.finding_mappings))
        self.assertEqual(
            "growth",
            next(
                mapping.research_group
                for mapping in report.finding_mappings
                if mapping.metric == "revenue_growth"
            ),
        )

    def test_empty_groups_are_suppressed(self) -> None:
        report = ResearchGroupEngine().calculate((finding("pe"),))
        self.assertEqual(("valuation",), tuple(group.research_group for group in report.groups))

    def test_severity_aggregation_and_priority(self) -> None:
        report = ResearchGroupEngine().calculate(
            (
                finding("cfo_margin", severity="medium", threshold_multiple=2.0),
                finding("fcf_growth", severity="high", threshold_multiple=1.5),
                finding(
                    "cfo_to_net_income",
                    signal_type="historical_change",
                    severity="high",
                    threshold_multiple=1.0,
                ),
            )
        )
        group = report.groups[0]
        self.assertEqual("high", group.max_severity)
        self.assertEqual(
            ("fcf_growth", "cfo_to_net_income", "cfo_margin"),
            group.included_metrics,
        )
        self.assertEqual("pending", group.research_status)

    def test_output_is_deterministic(self) -> None:
        first = (finding("pe"), finding("net_margin", severity="high"))
        second = tuple(reversed(first))
        engine = ResearchGroupEngine()
        with tempfile.TemporaryDirectory() as directory:
            first_path = Path(directory) / "first.csv"
            second_path = Path(directory) / "second.csv"
            write_research_groups_csv(engine.calculate(first), first_path)
            write_research_groups_csv(engine.calculate(second), second_path)
            self.assertEqual(first_path.read_bytes(), second_path.read_bytes())


if __name__ == "__main__":
    unittest.main()
