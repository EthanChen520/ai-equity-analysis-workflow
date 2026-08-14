import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ai_equity_analysis.da_reconciliation import (
    DA_DISCLOSURES,
    TraceableDAComponent,
    derive_da_from_components,
    reconcile_year,
)


def company_facts_fixture(missing_da_year=None):
    facts = {
        "DepreciationDepletionAndAmortization": [],
        "AmortizationOfIntangibleAssets": [],
        "GoodwillAndIntangibleAssetImpairment": [],
        "ShareBasedCompensation": [],
    }
    impairment = {2021: 571, 2022: 721, 2023: 0, 2024: 0, 2025: 919}
    sbc = {2021: 135, 2022: 125, 2023: 122, 2024: 135, 2025: 155}
    for disclosure in DA_DISCLOSURES:
        common = {
            "form": "10-K", "fp": "FY", "accn": disclosure.accession,
            "start": f"{disclosure.year}-01-01", "end": f"{disclosure.year}-12-31",
        }
        if disclosure.year != missing_da_year:
            facts["DepreciationDepletionAndAmortization"].append(
                {**common, "val": disclosure.reported_da * 1_000_000}
            )
        facts["AmortizationOfIntangibleAssets"].append(
            {**common, "val": disclosure.reported_amortization * 1_000_000}
        )
        facts["GoodwillAndIntangibleAssetImpairment"].append(
            {**common, "val": impairment[disclosure.year] * 1_000_000}
        )
        facts["ShareBasedCompensation"].append(
            {**common, "val": sbc[disclosure.year] * 1_000_000}
        )
    return {
        "facts": {
            "us-gaap": {
                tag: {"units": {"USD": observations}}
                for tag, observations in facts.items()
            }
        }
    }


class DAReconciliationTests(unittest.TestCase):
    def test_all_five_years_reconcile(self):
        data = company_facts_fixture()
        rows = [reconcile_year(data, disclosure) for disclosure in DA_DISCLOSURES]
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(row["da_difference"] == 0 for row in rows))
        self.assertTrue(
            all(row["validation_result"] == "direct_validated" for row in rows)
        )

    def test_missing_da_remains_unresolved(self):
        data = company_facts_fixture(missing_da_year=2023)
        row = reconcile_year(data, DA_DISCLOSURES[2])
        self.assertIsNone(row["company_facts_da"])
        self.assertEqual(row["validation_result"], "unresolved")

    def test_impairment_and_sbc_cannot_be_da_components(self):
        components = (
            TraceableDAComponent("depreciation", 467, "tag:Depreciation", "Cash Flow"),
            TraceableDAComponent("amortization", 89, "tag:Amortization", "Footnote"),
            TraceableDAComponent("impairment", 571, "tag:Impairment", "Cash Flow"),
        )
        with self.assertRaisesRegex(ValueError, "only depreciation and amortization"):
            derive_da_from_components(components)

    def test_derived_components_retain_lineage(self):
        components = (
            TraceableDAComponent("depreciation", 467, "tag:Depreciation", "Cash Flow"),
            TraceableDAComponent("amortization", 89, "tag:Amortization", "Footnote"),
        )
        mapping = derive_da_from_components(components)
        self.assertIsNotNone(mapping)
        self.assertEqual(mapping.value, 556)
        self.assertEqual(mapping.mapping_method, "derived_validated")
        self.assertEqual(mapping.components, components)

    def test_derived_mapping_requires_complete_lineage(self):
        components = (
            TraceableDAComponent("depreciation", 467, None, "Cash Flow"),
            TraceableDAComponent("amortization", 89, "tag:Amortization", "Footnote"),
        )
        self.assertIsNone(derive_da_from_components(components))


if __name__ == "__main__":
    unittest.main()
