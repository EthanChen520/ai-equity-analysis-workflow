import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ai_equity_analysis.quarterly_cash_flow_reconciliation import (
    SourcePeriod,
    annual_difference,
    derive_standalone_quarters,
    direct_standalone,
    reconcile_field_year,
)


ACTUAL_VALUES = {
    "cash_from_operations": {
        2024: ([681, 1671, 2838, 4107], [681, 990, 1167, 1269]),
        2025: ([600, 1484, 2745, 4198], [600, 884, 1261, 1453]),
    },
    "capex": {
        2024: ([126, 243, 377, 561], [126, 117, 134, 184]),
        2025: ([124, 232, 387, 564], [124, 108, 155, 177]),
    },
    "depreciation_and_amortization": {
        2024: ([150, 307, 457, 605], [150, 157, 150, 148]),
        2025: ([148, 299, 457, 630], [148, 151, 158, 173]),
    },
}


def source(value, duration, year=2024, quarter=None):
    ends = {"3M": "03-31", "6M": "06-30", "9M": "09-30", "FY": "12-31"}
    fps = {"3M": "Q1", "6M": "Q2", "9M": "Q3", "FY": "FY"}
    return SourcePeriod(
        value,
        "us-gaap:Example",
        f"accession-{duration}",
        "10-K" if duration == "FY" else "10-Q",
        f"{year}-01-01",
        f"{year}-{ends[duration]}",
        duration,
        year,
        quarter or fps[duration],
    )


def company_facts_fixture():
    tags = {
        "NetCashProvidedByUsedInOperatingActivities": [],
        "PaymentsToAcquireProductiveAssets": [],
        "DepreciationDepletionAndAmortization": [],
    }
    accessions = {
        2024: ["0000021665-24-000015", "0000021665-24-000031", "0000021665-24-000044", "0000021665-25-000008"],
        2025: ["0000021665-25-000020", "0000021665-25-000041", "0000021665-25-000053", "0000021665-26-000006"],
    }
    periods = ["Q1", "Q2", "Q3", "FY"]
    ends = ["03-31", "06-30", "09-30", "12-31"]
    for field, tag in (
        ("cash_from_operations", "NetCashProvidedByUsedInOperatingActivities"),
        ("capex", "PaymentsToAcquireProductiveAssets"),
        ("depreciation_and_amortization", "DepreciationDepletionAndAmortization"),
    ):
        for year in (2024, 2025):
            cumulative, standalone = ACTUAL_VALUES[field][year]
            for index, value in enumerate(cumulative):
                tags[tag].append({
                    "form": "10-K" if index == 3 else "10-Q",
                    "fp": periods[index],
                    "start": f"{year}-01-01",
                    "end": f"{year}-{ends[index]}",
                    "accn": accessions[year][index],
                    "val": value * 1_000_000,
                })
            if field == "depreciation_and_amortization":
                for quarter, index, start, accession in (
                    ("Q2", 1, "04-01", "0000021665-25-000041"),
                    ("Q3", 2, "07-01", "0000021665-25-000053"),
                ):
                    tags[tag].append({
                        "form": "10-Q", "fp": quarter,
                        "start": f"{year}-{start}", "end": f"{year}-{ends[index]}",
                        "accn": accession, "val": standalone[index] * 1_000_000,
                    })
    return {"facts": {"us-gaap": {
        tag: {"units": {"USD": values}} for tag, values in tags.items()
    }}}


class QuarterlyCashFlowTests(unittest.TestCase):
    def test_ytd_period_cannot_be_direct_standalone(self):
        with self.assertRaisesRegex(ValueError, "YTD cannot be used"):
            direct_standalone(source(243, "6M"))
        with self.assertRaisesRegex(ValueError, "YTD cannot be used"):
            direct_standalone(source(377, "9M"))

    def test_quarters_sum_to_fy(self):
        periods = dict(zip(
            ("3M", "6M", "9M", "FY"),
            (source(126, "3M"), source(243, "6M"), source(377, "9M"), source(561, "FY")),
        ))
        quarters = derive_standalone_quarters(periods)
        self.assertEqual([quarters[q].value for q in ("Q1", "Q2", "Q3", "Q4")], [126, 117, 134, 184])
        self.assertEqual(sum(item.value for item in quarters.values()), 561)

    def test_missing_required_cumulative_period_is_unresolved(self):
        quarters = derive_standalone_quarters({
            "3M": source(100, "3M"), "6M": None,
            "9M": source(250, "9M"), "FY": source(400, "FY"),
        })
        self.assertIsNone(quarters["Q2"])
        self.assertIsNone(quarters["Q3"])
        self.assertEqual(quarters["Q4"].value, 150)

    def test_negative_standalone_value_is_allowed(self):
        quarters = derive_standalone_quarters({
            "3M": source(100, "3M"), "6M": source(80, "6M"),
            "9M": source(120, "9M"), "FY": source(150, "FY"),
        })
        self.assertEqual(quarters["Q2"].value, -20)
        self.assertEqual(quarters["Q2"].mapping_method, "derived_validated")

    def test_derived_lineage_is_complete(self):
        q2 = derive_standalone_quarters({
            "3M": source(126, "3M"), "6M": source(243, "6M"),
            "9M": source(377, "9M"), "FY": source(561, "FY"),
        })["Q2"]
        self.assertEqual([item.duration for item in q2.source_periods], ["6M", "3M"])
        self.assertEqual(q2.mapping_method, "derived_validated")
        self.assertEqual(q2.duration, "3M")
        self.assertEqual(q2.fiscal_year, 2024)
        self.assertEqual(q2.fiscal_quarter, "Q2")
        self.assertTrue(all(item.accession for item in q2.source_periods))

    def test_actual_2024_2025_values_and_direct_da_reconciliation(self):
        data = company_facts_fixture()
        for field, years in ACTUAL_VALUES.items():
            for year, (_, expected_standalone) in years.items():
                rows = reconcile_field_year(data, field, year)
                self.assertEqual(
                    [rows[q].derived_standalone.value for q in ("Q1", "Q2", "Q3", "Q4")],
                    expected_standalone,
                )
                self.assertEqual(annual_difference(rows), 0)
                if field == "depreciation_and_amortization":
                    self.assertEqual(rows["Q2"].reported_standalone.mapping_method, "direct_validated")
                    self.assertEqual(rows["Q3"].difference, 0)


if __name__ == "__main__":
    unittest.main()
