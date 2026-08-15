"""全部 V1 Research Groups Evidence Pipeline tests。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path


SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_equity_analysis.finding_candidates import FindingCandidate
from ai_equity_analysis.research_layer import (
    GROUP_KEYWORDS,
    OfficialDocument,
    RelevantTextRetriever,
    build_research_artifact,
    build_research_window,
    latest_reporting_quarter,
    route_findings,
)


GROUP_METRICS = {
    "earnings_profitability": "gross_margin",
    "cash_conversion": "cfo_to_net_income",
    "growth": "revenue_growth",
    "returns_efficiency": "roic",
    "leverage_liquidity": "current_ratio",
    "valuation": "pe",
}


def finding(metric: str, *, period: str = "2026-06-30") -> FindingCandidate:
    return FindingCandidate(
        metric=metric,
        signal_type="peer_deviation",
        current_value=2.0,
        reference_value=1.0,
        absolute_difference=1.0,
        relative_difference=1.0,
        severity="high",
        peer_count=3,
        period=period,
        peer_reference_value=1.0,
        peer_absolute_difference=1.0,
        peer_relative_difference=1.0,
        threshold_multiple=2.0,
    )


class TextTransport:
    def __init__(self, text: str) -> None:
        self.text = text

    def get_text(self, url: str) -> str:
        return self.text

    def get_json(self, url: str):
        return {}


class ResearchGroupPipelineTests(unittest.TestCase):
    def test_all_six_groups_route_to_one_primary_group(self) -> None:
        findings = tuple(finding(metric) for metric in GROUP_METRICS.values())
        routed = route_findings(findings)
        self.assertEqual(set(GROUP_METRICS), set(routed))
        self.assertEqual(6, sum(len(items) for items in routed.values()))

    def test_group_specific_keyword_families_retrieve_evidence(self) -> None:
        snippets = {
            "earnings_profitability": "Gross margin decreased because cost increased.",
            "cash_conversion": "Operating cash flow changed due to working capital and inventory.",
            "growth": "Net sales and organic sales grew due to pricing and volume.",
            "returns_efficiency": "Asset utilization improved as inventory and working capital declined.",
            "leverage_liquidity": "Liquidity included cash, commercial paper and debt maturities.",
            "valuation": "EPS growth guidance excluded impairment and one-time charges.",
        }
        document = OfficialDocument(
            "10-q",
            "2026-07-31",
            "10-Q",
            "https://www.sec.gov/quarter.htm",
            "q",
            2,
        )
        for research_group, snippet in snippets.items():
            with self.subTest(research_group=research_group):
                retriever = RelevantTextRetriever(TextTransport(f"<h2>Results</h2><p>{snippet}</p>"))
                chunks = retriever.retrieve(
                    (document,),
                    supported_metrics=(GROUP_METRICS[research_group],),
                    research_group=research_group,
                )
                self.assertEqual(1, len(chunks))
                self.assertEqual(research_group, chunks[0].research_group)
                self.assertTrue(
                    any(
                        keyword in chunks[0].evidence_text.lower()
                        for keyword in GROUP_KEYWORDS[research_group]
                    )
                )
                self.assertEqual(
                    (GROUP_METRICS[research_group],), chunks[0].supported_metrics
                )

    def test_valuation_is_context_only_and_has_no_fake_analysis(self) -> None:
        window = build_research_window("CL", "2026-06-30", as_of_date="2026-08-15")
        artifact = build_research_artifact(
            ticker="CL",
            research_group="valuation",
            window=window,
            findings=(finding("pe", period="2026-08-13"),),
            documents=(),
            evidence=(),
        )
        self.assertTrue(artifact.context_only)
        self.assertEqual("llm_not_run", artifact.analysis.research_status)
        self.assertEqual((), artifact.analysis.drivers)
        self.assertTrue(artifact.as_dict()["context_only"])
        self.assertEqual("llm_not_run", artifact.as_dict()["research_status"])

    def test_empty_groups_are_suppressed(self) -> None:
        routed = route_findings((finding("revenue_growth"),))
        self.assertEqual(("growth",), tuple(routed))

    def test_market_date_is_not_used_as_reporting_quarter(self) -> None:
        findings = (
            finding("pe", period="2026-08-13"),
            finding("revenue_growth", period="2026-06-30"),
        )
        self.assertEqual("2026-06-30", latest_reporting_quarter(findings))


if __name__ == "__main__":
    unittest.main()
