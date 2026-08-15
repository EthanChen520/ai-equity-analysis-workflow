"""AI Research Layer V1 deterministic tests。"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_equity_analysis.finding_candidates import FindingCandidate
from ai_equity_analysis.research_layer import (
    Evidence,
    EvidenceAnalysisEngine,
    LLMConfig,
    OfficialDocument,
    OfficialDocumentRetriever,
    RelevantTextRetriever,
    ResearchAnalysis,
    ResearchArtifact,
    ResearchWindow,
    build_research_window,
    filter_official_documents,
    write_research_json,
)


def finding(metric: str = "net_margin") -> FindingCandidate:
    return FindingCandidate(
        metric=metric,
        signal_type="peer_deviation",
        current_value=0.10,
        reference_value=0.12,
        absolute_difference=-0.02,
        relative_difference=-1 / 6,
        severity="medium",
        peer_count=3,
        period="2026-06-30",
        peer_reference_value=0.12,
        peer_absolute_difference=-0.02,
        peer_relative_difference=-1 / 6,
        threshold_multiple=1.0,
    )


def evidence(evidence_id: str = "ev_known") -> Evidence:
    return Evidence(
        evidence_id=evidence_id,
        research_group="earnings_profitability",
        source_type="earnings_release",
        source_date="2026-07-24",
        document_title="Quarterly Results",
        document_url="https://www.sec.gov/example.htm",
        section="Financial Highlights",
        evidence_text="Net income decreased because of restructuring charges.",
        evidence_summary="Net income decreased because of restructuring charges.",
        supported_metrics=("net_margin",),
    )


class FixtureTransport:
    def __init__(self) -> None:
        self.text: dict[str, str] = {}
        self.json_payload = {
            "filings": {
                "recent": {
                    "accessionNumber": [
                        "0000021665-26-000030",
                        "0000021665-26-000029",
                        "0000021665-26-000010",
                    ],
                    "filingDate": ["2026-07-24", "2026-07-24", "2026-05-01"],
                    "reportDate": ["2026-06-30", "2026-06-30", "2026-03-31"],
                    "form": ["8-K", "8-K", "10-Q"],
                    "primaryDocument": ["results8k.htm", "unrelated8k.htm", "q1.htm"],
                    "primaryDocDescription": ["Results 8-K", "Other 8-K", "Quarterly Report"],
                    "items": ["2.02,9.01", "5.02", ""],
                }
            }
        }

    def get_json(self, url: str):
        return self.json_payload

    def get_text(self, url: str) -> str:
        if url.endswith("-index.html"):
            return (
                "<table><tr><td>1</td><td>Earnings Release</td>"
                "<td><a href='release.htm'>release.htm</a></td>"
                "<td>EX-99</td></tr></table>"
            )
        return self.text.get(url, "<html></html>")


class StubLLM:
    def __init__(self, response):
        self.response = response
        self.payload = None

    def analyze(self, payload):
        self.payload = payload
        return self.response


class ResearchLayerTests(unittest.TestCase):
    def test_five_quarter_research_window_is_dynamic(self) -> None:
        window = build_research_window("CL", "2026-06-30", as_of_date="2026-08-15")
        self.assertEqual(
            (
                "2025-06-30",
                "2025-09-30",
                "2025-12-31",
                "2026-03-31",
                "2026-06-30",
            ),
            window.reporting_quarters,
        )
        self.assertEqual("2025-06-30", window.document_start)
        self.assertEqual("2026-08-15", window.document_end)

    def test_document_retrieval_filters_forms_and_prioritizes_release(self) -> None:
        transport = FixtureTransport()
        window = build_research_window("CL", "2026-06-30", as_of_date="2026-08-15")
        documents = OfficialDocumentRetriever(transport).retrieve("CL", window)
        self.assertEqual(
            ("earnings_release", "10-q", "8-k"),
            tuple(document.source_type for document in documents),
        )
        self.assertTrue(documents[0].document_url.endswith("release.htm"))
        self.assertFalse(any("unrelated8k" in document.document_url for document in documents))

    def test_official_source_filter_rejects_unapproved_host(self) -> None:
        approved = OfficialDocument(
            "10-q", "2026-05-01", "10-Q", "https://www.sec.gov/q.htm", "a", 2
        )
        rejected = OfficialDocument(
            "10-q", "2026-05-01", "Copy", "https://example.com/q.htm", "b", 2
        )
        self.assertEqual((approved,), filter_official_documents((rejected, approved)))

    def test_keyword_section_retrieval_preserves_evidence_metadata(self) -> None:
        transport = FixtureTransport()
        document = OfficialDocument(
            "earnings_release",
            "2026-07-24",
            "Quarterly Results",
            "https://www.sec.gov/release.htm",
            "a:EX-99.1",
            1,
        )
        transport.text[document.document_url] = (
            "<h2>Financial Highlights</h2>"
            "<p>Gross margin declined as restructuring charges and foreign exchange "
            "offset productivity.</p><p>Unrelated corporate history.</p>"
        )
        chunks = RelevantTextRetriever(transport).retrieve(
            (document,), supported_metrics=("gross_margin", "net_margin")
        )
        self.assertEqual(1, len(chunks))
        chunk = chunks[0]
        self.assertEqual("earnings_profitability", chunk.research_group)
        self.assertEqual("Financial Highlights", chunk.section)
        self.assertEqual(document.document_url, chunk.document_url)
        self.assertEqual(("gross_margin",), chunk.supported_metrics)
        self.assertTrue(chunk.evidence_id.startswith("ev_"))

    def test_driver_must_reference_known_evidence_id(self) -> None:
        client = StubLLM(
            {
                "research_group": "earnings_profitability",
                "finding_summary": "Summary",
                "drivers": [
                    {
                        "driver": "Restructuring charges",
                        "evidence_ids": ["ev_unknown"],
                        "confidence": "high",
                    }
                ],
                "limitations": [],
                "research_status": "supported_explanation",
            }
        )
        with self.assertRaisesRegex(ValueError, "known evidence_ids"):
            EvidenceAnalysisEngine().analyze((finding(),), (evidence(),), client)

    def test_supported_driver_and_confidence_are_validated(self) -> None:
        response = {
            "research_group": "earnings_profitability",
            "finding_summary": "Summary",
            "drivers": [
                {
                    "driver": "Restructuring charges",
                    "evidence_ids": ["ev_known"],
                    "confidence": "high",
                }
            ],
            "limitations": ["Company quantified only part of the effect."],
            "research_status": "supported_explanation",
        }
        analysis = EvidenceAnalysisEngine().analyze(
            (finding(),), (evidence(),), StubLLM(response)
        )
        self.assertEqual("high", analysis.drivers[0].confidence)

        response["drivers"][0]["confidence"] = "certain"
        with self.assertRaisesRegex(ValueError, "confidence"):
            EvidenceAnalysisEngine().analyze(
                (finding(),), (evidence(),), StubLLM(response)
            )

    def test_no_evidence_returns_no_supported_explanation(self) -> None:
        analysis = EvidenceAnalysisEngine().analyze((finding(),), (), None)
        self.assertEqual("no_supported_explanation", analysis.research_status)
        self.assertEqual((), analysis.drivers)

    def test_llm_credential_is_not_persisted(self) -> None:
        placeholder = "not-a-live-credential"
        config = LLMConfig.from_env(
            {
                "AI_RESEARCH_LLM_API_KEY": placeholder,
                "AI_RESEARCH_LLM_MODEL": "fixture-model",
            }
        )
        self.assertIsNotNone(config)
        self.assertNotIn(placeholder, repr(config))
        artifact = ResearchArtifact(
            ticker="CL",
            research_group="earnings_profitability",
            research_window=ResearchWindow(
                "CL",
                "2026-06-30",
                ("2025-06-30", "2025-09-30", "2025-12-31", "2026-03-31", "2026-06-30"),
                "2025-06-30",
                "2026-08-15",
            ),
            findings=(finding(),),
            documents=(),
            evidence=(),
            analysis=ResearchAnalysis(
                "earnings_profitability", "Summary", (), (), "llm_not_run"
            ),
        )
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "research.json"
            write_research_json(artifact, output)
            self.assertNotIn(placeholder, output.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
