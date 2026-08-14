import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ai_equity_analysis.interest_reconciliation import (
    INTEREST_DISCLOSURES,
    TraceableInterestComponent,
    derive_interest_expense_for_coverage,
    reconcile_year,
)


def company_facts_fixture(missing_year=None):
    tags = {
        "InterestExpenseDebt": [],
        "InterestCostsCapitalizedAdjustment": [],
        "InterestExpenseNonoperating": [],
        "InterestIncomeOther": [],
        "InvestmentIncomeInterest": [],
        "InterestPaidNet": [],
        "UnrecognizedTaxBenefitsInterestOnIncomeTaxesExpense": [],
    }
    for item in INTEREST_DISCLOSURES:
        if item.year == missing_year:
            continue
        common = {
            "form": "10-K", "fp": "FY", "start": f"{item.year}-01-01",
            "end": f"{item.year}-12-31",
        }
        if item.incurred_accession:
            tags["InterestExpenseDebt"].append({
                **common, "accn": item.incurred_accession,
                "val": item.interest_incurred * 1_000_000,
            })
            tags["InterestCostsCapitalizedAdjustment"].append({
                **common, "accn": item.incurred_accession,
                "val": item.interest_capitalized * 1_000_000,
            })
        if item.direct_expense_accession:
            tags["InterestExpenseNonoperating"].append({
                **common, "accn": item.direct_expense_accession,
                "val": item.interest_expense_gross * 1_000_000,
            })
        income_tag = "InterestIncomeOther" if item.year == 2021 else "InvestmentIncomeInterest"
        tags[income_tag].append({
            **common, "accn": item.income_accession,
            "val": item.interest_income * 1_000_000,
        })
        tags["InterestPaidNet"].append({
            **common, "accn": item.statement_accession,
            "val": item.interest_paid * 1_000_000,
        })
        tags["UnrecognizedTaxBenefitsInterestOnIncomeTaxesExpense"].append({
            **common, "accn": item.statement_accession,
            "val": item.tax_interest_expense * 1_000_000,
        })
    return {
        "facts": {"us-gaap": {
            tag: {"units": {"USD": observations}}
            for tag, observations in tags.items()
        }}
    }


def component(name, value, tag="us-gaap:Example"):
    return TraceableInterestComponent(name, value, tag, "accession", "location")


class InterestReconciliationTests(unittest.TestCase):
    def test_overlapping_tags_are_not_added(self):
        with self.assertRaisesRegex(ValueError, "overlapping interest tags"):
            derive_interest_expense_for_coverage((
                component("interest_expense_gross", 167, "tag:A"),
                component("interest_expense_gross", 172, "tag:B"),
            ))

    def test_similar_economic_concepts_are_not_mixed(self):
        with self.assertRaisesRegex(ValueError, "unsupported interest economic concept"):
            derive_interest_expense_for_coverage((
                component("interest_incurred", 172),
                component("interest_income", 14),
            ))

    def test_missing_data_remains_unresolved(self):
        mapping = derive_interest_expense_for_coverage((
            component("interest_incurred", 172),
            TraceableInterestComponent(
                "interest_capitalized", None, "tag:Capitalized", "accession", "location"
            ),
        ))
        self.assertIsNone(mapping)

    def test_derived_value_retains_lineage(self):
        components = (
            component("interest_incurred", 120, "tag:Incurred"),
            component("interest_capitalized", 3, "tag:Capitalized"),
        )
        mapping = derive_interest_expense_for_coverage(components)
        self.assertEqual(mapping.value, 117)
        self.assertEqual(mapping.mapping_method, "derived_validated")
        self.assertEqual(mapping.components, components)

    def test_actual_2021_2025_relationships(self):
        rows = [
            reconcile_year(company_facts_fixture(), item)
            for item in INTEREST_DISCLOSURES
        ]
        self.assertEqual(
            [row["interest_expense_gross"] for row in rows],
            [117, 167, 287, 292, 267],
        )
        self.assertEqual(
            [row["interest_income"] for row in rows], [17, 14, 55, 67, 75]
        )
        self.assertTrue(all(row["difference"] == 0 for row in rows))
        self.assertEqual(
            [row["validation_status"] for row in rows],
            ["derived_validated", "direct_validated", "direct_validated", "direct_validated", "direct_validated"],
        )

    def test_missing_company_fact_is_unresolved(self):
        row = reconcile_year(company_facts_fixture(missing_year=2023), INTEREST_DISCLOSURES[2])
        self.assertEqual(row["validation_status"], "unresolved")
        self.assertIsNone(row["interest_expense_gross"])


if __name__ == "__main__":
    unittest.main()
