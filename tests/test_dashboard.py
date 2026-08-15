"""Dashboard artifact adapter tests。"""

from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path


SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_equity_analysis.dashboard import (
    RESEARCH_VALIDATION_CONFIG,
    build_research_validation,
    dcf_scenario_view,
    format_metric,
    load_dashboard_artifacts,
    transform_finding_cards,
)


class DashboardTests(unittest.TestCase):
    def test_artifact_loading(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            research = root / "research"
            research.mkdir()
            csv_specs = {
                "CL_FINANCIAL_DATA_SAMPLE.csv": (["ticker", "field"], ["CL", "revenue"]),
                "CL_METRIC_SAMPLE.csv": (["ticker", "name"], ["CL", "roic"]),
                "CL_PEER_COMPARISON_SAMPLE.csv": (["ticker", "metric"], ["CL", "roic"]),
                "CL_FINDING_CANDIDATES_SAMPLE.csv": (["metric", "severity"], ["roic", "high"]),
            }
            for filename, (header, row) in csv_specs.items():
                with (root / filename).open("w", newline="", encoding="utf-8") as handle:
                    writer = csv.writer(handle)
                    writer.writerow(header)
                    writer.writerow(row)
            (root / "CL_DCF_SAMPLE.json").write_text(
                json.dumps({"ticker": "CL", "scenarios": []}), encoding="utf-8"
            )
            for group in RESEARCH_VALIDATION_CONFIG:
                (research / f"CL_{group.upper()}_RESEARCH.json").write_text(
                    json.dumps(
                        {
                            "research_group": group,
                            "research_status": "llm_not_run",
                            "findings": [],
                            "evidence": [],
                        }
                    ),
                    encoding="utf-8",
                )
            loaded = load_dashboard_artifacts(root)
            self.assertFalse(loaded.issues)
            self.assertEqual("roic", loaded.metric_rows[0]["name"])
            self.assertEqual("CL", loaded.dcf["ticker"])
            self.assertEqual(3, len(loaded.research_packages))

    def test_missing_artifacts_are_reported_without_exception(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            loaded = load_dashboard_artifacts(Path(directory))
            self.assertGreaterEqual(len(loaded.issues), 8)
            self.assertEqual([], loaded.metric_rows)
            self.assertIsNone(loaded.dcf)

    def test_metric_formatting(self) -> None:
        self.assertEqual("32.2%", format_metric("roic", 0.3219))
        self.assertEqual("1.27x", format_metric("net_debt_to_ebitda", 1.269))
        self.assertEqual("$3.86bn", format_metric("fcf", 3_858_000_000))
        self.assertEqual("Unavailable", format_metric("roic", None, "unavailable"))

    def test_finding_card_transformation_preserves_both_references(self) -> None:
        rows = [
            {
                "metric": "net_margin",
                "signal_type": "combined",
                "current_value": "0.0968",
                "reference_value": "",
                "severity": "high",
                "peer_count": "3",
                "period": "2026-06-30",
                "status": "available",
                "historical_reference_value": "0.1455",
                "peer_reference_value": "0.1188",
                "historical_absolute_difference": "-0.0487",
                "peer_absolute_difference": "-0.0220",
                "absolute_difference": "",
            },
            {
                "metric": "roic",
                "signal_type": "peer_deviation",
                "current_value": "0.3219",
                "reference_value": "0.1204",
                "severity": "medium",
                "peer_count": "3",
                "period": "2026-06-30",
                "status": "available",
                "historical_reference_value": "",
                "peer_reference_value": "0.1204",
                "historical_absolute_difference": "",
                "peer_absolute_difference": "0.2015",
                "absolute_difference": "0.2015",
            },
        ]
        cards = transform_finding_cards(rows)
        self.assertEqual("combined", cards[0]["signal_type"])
        self.assertEqual("14.5%", cards[0]["historical_reference"])
        self.assertEqual("11.9%", cards[0]["peer_reference"])
        self.assertEqual(3, cards[0]["peer_count"])

    def test_research_validation_mapping_uses_official_evidence(self) -> None:
        evidence = {
            "evidence_id": "ev_test",
            "source_date": "2026-01-30",
            "source_type": "earnings_release",
            "evidence_summary": "Goodwill and intangible assets impairment charges reduced reported earnings.",
            "evidence_text": "Impairment charges were recorded.",
            "document_url": "https://www.sec.gov/example",
        }
        packages = {
            "earnings_profitability": {
                "research_status": "llm_not_run",
                "findings": [{"metric": "diluted_eps_growth"}],
                "evidence": [evidence],
            }
        }
        results = build_research_validation(packages)
        earnings = results[0]
        self.assertIn("HUMAN-REVIEWED", earnings["validation_label"])
        self.assertEqual("ev_test", earnings["drivers"][0]["evidence"]["evidence_id"])
        cash = next(item for item in results if item["research_group"] == "cash_conversion")
        self.assertEqual("Insufficient direct evidence — Human Review required", cash["limitation"])

    def test_dcf_scenario_formatting(self) -> None:
        view = dcf_scenario_view(
            {
                "scenarios": [
                    {
                        "scenario": "base",
                        "implied_value_per_share": 114.2199,
                        "upside_downside": 0.242,
                        "terminal_value_concentration": 0.8366,
                    }
                ]
            }
        )
        self.assertEqual("Base", view[0]["scenario"])
        self.assertEqual("$114.22", view[0]["implied_value_label"])
        self.assertEqual("+24.2%", view[0]["upside_downside_label"])


if __name__ == "__main__":
    unittest.main()

