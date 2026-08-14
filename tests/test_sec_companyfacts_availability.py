import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ai_equity_analysis.sec_companyfacts_availability import (
    FIELD_SPECS,
    TARGET_YEARS,
    FieldSpec,
    annual_value_for_accession,
    build_report,
    covered_years,
)


def fixture(observations, namespace="us-gaap", tag="ExampleTag"):
    return {
        "cik": 21665,
        "entityName": "COLGATE-PALMOLIVE CO",
        "facts": {namespace: {tag: {"units": {"USD": observations}}}},
    }


class CoveredYearsTests(unittest.TestCase):
    def test_duration_requires_annual_10k_fy_context(self):
        data = fixture([
            {"form": "10-K", "fp": "FY", "start": "2024-01-01", "end": "2024-12-31"},
            {"form": "10-Q", "fp": "Q3", "start": "2025-01-01", "end": "2025-09-30"},
            {"form": "10-K", "fp": "FY", "start": "2024-01-01", "end": "2025-12-31"},
        ])
        self.assertEqual(
            covered_years(data, "us-gaap:ExampleTag", FieldSpec(("us-gaap:ExampleTag",))),
            (2024,),
        )

    def test_cover_page_shares_use_fiscal_year_not_observation_date(self):
        data = fixture(
            [{"form": "10-K", "fp": "FY", "fy": 2025, "end": "2026-01-31"}],
            namespace="dei",
            tag="EntityCommonStockSharesOutstanding",
        )
        spec = FieldSpec(("dei:EntityCommonStockSharesOutstanding",), "fiscal_year_instant")
        self.assertEqual(
            covered_years(data, "dei:EntityCommonStockSharesOutstanding", spec),
            (2025,),
        )

    def test_missing_tag_remains_missing(self):
        self.assertEqual(
            covered_years(fixture([]), "us-gaap:Absent", FieldSpec(("us-gaap:Absent",))),
            (),
        )

    def test_annual_value_is_selected_by_accession(self):
        data = fixture([
            {
                "form": "10-K", "fp": "FY", "start": "2024-01-01",
                "end": "2024-12-31", "accn": "wanted", "val": 561_000_000,
            },
            {
                "form": "10-K", "fp": "FY", "start": "2024-01-01",
                "end": "2024-12-31", "accn": "other", "val": 999,
            },
        ])
        self.assertEqual(
            annual_value_for_accession(data, "us-gaap:ExampleTag", 2024, "wanted"),
            561_000_000,
        )


class MappingTests(unittest.TestCase):
    def test_all_data_spec_canonical_fields_are_mapped(self):
        expected = {
            "revenue", "cost_of_revenue", "gross_profit", "operating_income",
            "interest_expense", "pretax_income", "income_tax", "net_income",
            "diluted_eps", "diluted_weighted_average_shares",
            "cash_and_equivalents", "accounts_receivable",
            "inventory", "current_assets", "total_assets", "current_liabilities",
            "short_term_debt", "long_term_debt", "total_debt", "current_shares_outstanding",
            "cash_from_operations", "capex", "depreciation_and_amortization",
            "dividends_paid", "share_repurchases", "raw_close", "adjusted_close",
            "volume", "benchmark_adjusted_close",
        }
        self.assertEqual(set(FIELD_SPECS), expected)
        self.assertEqual(TARGET_YEARS, (2021, 2022, 2023, 2024, 2025))

    def test_report_does_not_claim_market_fields_are_sec_facts(self):
        report = build_report(fixture([]))
        self.assertIn("Tiingo field，不属于 SEC Company Facts", report)

    def test_report_keeps_missing_capex_reconciliation_unresolved(self):
        report = build_report(fixture([]))
        self.assertIn("| 2021 | 缺失 | 567 |", report)
        self.assertIn("| 2025 | 缺失 | 564 |", report)
        self.assertIn("unresolved", report)


if __name__ == "__main__":
    unittest.main()
