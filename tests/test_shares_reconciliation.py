import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ai_equity_analysis.shares_reconciliation import (
    DILUTED_SHARES_TAG,
    CURRENT_SHARES_TAG,
    FILINGS,
    canonicalize_shares,
    reconcile_filing,
)


def company_facts_fixture():
    current = []
    diluted = []
    for item in FILINGS:
        current.append({
            "accn": item.accession,
            "form": item.form,
            "fp": item.fiscal_period,
            "end": item.observation_date,
            "val": item.cover_page_value,
        })
        diluted.append({
            "accn": item.accession,
            "form": item.form,
            "fp": item.fiscal_period,
            "start": item.diluted_period_start,
            "end": item.diluted_period_end,
            "val": item.diluted_weighted_average_shares,
        })
    return {"facts": {
        "dei": {CURRENT_SHARES_TAG.split(":", 1)[1]: {"units": {"shares": current}}},
        "us-gaap": {DILUTED_SHARES_TAG.split(":", 1)[1]: {"units": {"shares": diluted}}},
    }}


def make_record(current=800, diluted=900, observation=date(2025, 1, 31), as_of=date(2025, 2, 1)):
    return canonicalize_shares(
        current_shares_outstanding=current,
        observation_date=observation,
        diluted_weighted_average_shares=diluted,
        as_of_date=as_of,
        fiscal_year=2024,
        fiscal_period="FY",
        form="10-K",
        accession="accession",
        diluted_period_start=date(2024, 1, 1),
        diluted_period_end=date(2024, 12, 31),
    )


class SharesReconciliationTests(unittest.TestCase):
    def test_valuation_shares_uses_current_not_diluted(self):
        record = make_record(current=800, diluted=900)
        self.assertEqual(record.valuation_shares, 800)
        self.assertNotEqual(record.valuation_shares, record.diluted_weighted_average_shares)

    def test_missing_current_shares_does_not_fallback_to_diluted(self):
        self.assertIsNone(make_record(current=None, diluted=900))

    def test_fiscal_year_end_mismatch_retains_real_observation_date(self):
        record = make_record(observation=date(2025, 1, 31))
        self.assertEqual(record.observation_date, date(2025, 1, 31))
        self.assertNotEqual(record.observation_date, date(2024, 12, 31))

    def test_stale_value_warns_without_estimation(self):
        record = make_record(
            current=800,
            observation=date(2025, 1, 1),
            as_of=date(2025, 4, 2),
        )
        self.assertEqual(record.staleness_days, 91)
        self.assertEqual(record.valuation_shares, 800)
        self.assertTrue(record.warnings)

    def test_ninety_days_is_not_stale(self):
        record = make_record(
            observation=date(2025, 1, 1),
            as_of=date(2025, 4, 1),
        )
        self.assertEqual(record.staleness_days, 90)
        self.assertEqual(record.warnings, ())

    def test_actual_company_facts_match_ten_cover_pages(self):
        data = company_facts_fixture()
        rows = [reconcile_filing(data, item) for item in FILINGS]
        self.assertEqual(len(rows), 10)
        self.assertTrue(all(row["value_difference"] == 0 for row in rows))
        self.assertTrue(all(row["validation_status"] == "direct_validated" for row in rows))
        self.assertEqual(
            [row["observation_date_difference_days"] for row in rows if row["expectation"].form == "10-K"],
            [31, 31],
        )

    def test_q2_q3_diluted_shares_use_standalone_duration(self):
        for item in FILINGS:
            if item.fiscal_period == "Q2":
                self.assertIn("-04-01", item.diluted_period_start)
            if item.fiscal_period == "Q3":
                self.assertIn("-07-01", item.diluted_period_start)


if __name__ == "__main__":
    unittest.main()
