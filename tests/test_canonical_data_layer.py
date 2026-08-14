"""SEC canonical financial data layer 测试。"""

from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_equity_analysis.canonical_schema import CanonicalFact
from ai_equity_analysis.mapping_registry import (
    CL_ANNUAL_ACCESSIONS,
    CL_CIK,
    CL_VALIDATED_TAGS,
    MappingRegistry,
    MappingRule,
    build_cl_v1_registry,
)
from ai_equity_analysis.normalizer import normalize_annual_facts, write_canonical_csv
from ai_equity_analysis.validators import (
    CL_VALIDATED_VALUES_USD,
    regression_differences,
    validate_canonical_fact,
)


def build_company_facts(*, omit: tuple[str, int] | None = None, include_noise: bool = False) -> dict:
    facts: dict = {"us-gaap": {}}
    for canonical_field, qualified_tag in CL_VALIDATED_TAGS.items():
        _, tag = qualified_tag.split(":", 1)
        items = []
        for fiscal_year, value in CL_VALIDATED_VALUES_USD[canonical_field].items():
            if omit == (canonical_field, fiscal_year):
                continue
            items.append(
                {
                    "val": value,
                    "unit": "USD",
                    "start": f"{fiscal_year}-01-01",
                    "end": f"{fiscal_year}-12-31",
                    "accn": CL_ANNUAL_ACCESSIONS[fiscal_year],
                    "filed": f"{fiscal_year + 1}-02-15",
                    "form": "10-K",
                    "fy": fiscal_year,
                    "fp": "FY",
                }
            )
        facts["us-gaap"][tag] = {"units": {"USD": items}}
    if include_noise:
        facts["us-gaap"]["Revenues"] = {
            "units": {
                "USD": [
                    {
                        "val": 999,
                        "start": "2021-01-01",
                        "end": "2021-12-31",
                        "accn": CL_ANNUAL_ACCESSIONS[2021],
                        "form": "10-K",
                        "fp": "FY",
                    }
                ]
            }
        }
    return {"cik": CL_CIK, "entityName": "Colgate-Palmolive Company", "facts": facts}


class CanonicalSchemaTests(unittest.TestCase):
    def test_required_schema_columns_are_present(self) -> None:
        required = {
            "canonical_field",
            "value",
            "unit",
            "fiscal_year",
            "fiscal_quarter",
            "period_start",
            "period_end",
            "duration",
            "source_tag",
            "source_form",
            "accession",
            "mapping_method",
            "validation_status",
        }
        self.assertTrue(required.issubset(CanonicalFact.column_names()))

    def test_available_fact_requires_lineage(self) -> None:
        fact = CanonicalFact("revenue", 1, "USD", 2025, "FY", "", "", "12M", "", "10-K", "", "direct_validated", "direct_validated")
        errors = validate_canonical_fact(fact)
        self.assertIn("period_start is required for available values", errors)
        self.assertIn("source_tag is required for available values", errors)
        self.assertIn("mapping_rule_id is required for available values", errors)


class MappingRegistryTests(unittest.TestCase):
    def test_registry_supports_standard_company_year_and_derived_rules(self) -> None:
        standard = MappingRule("std", "x", "standard", ("us-gaap:X",), "direct_validated", "validated")
        company = replace(standard, rule_id="company", mapping_type="company_specific", company_cik=CL_CIK)
        annual = replace(company, rule_id="annual", mapping_type="year_aware", fiscal_year=2025)
        derived = MappingRule(
            "derived", "y", "derived", (), "derived_validated", "derived_validated",
            company_cik=CL_CIK, derived_from=("a", "b"), operation="sum",
        )
        registry = MappingRegistry((standard, company, annual, derived))
        self.assertEqual("annual", registry.resolve("x", CL_CIK, 2025).rule_id)
        self.assertEqual("company", registry.resolve("x", CL_CIK, 2024).rule_id)
        self.assertEqual(3, derived.derive({"a": 1, "b": 2}))
        self.assertIsNone(derived.derive({"a": 1, "b": None}))


class NormalizerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fields = tuple(CL_VALIDATED_TAGS)
        self.years = tuple(range(2021, 2026))
        self.registry = build_cl_v1_registry()

    def test_cl_values_and_lineage_match_validated_data(self) -> None:
        facts = normalize_annual_facts(build_company_facts(), self.registry, CL_CIK, self.fields, self.years)
        self.assertEqual(15, len(facts))
        self.assertEqual([], regression_differences(facts))
        self.assertTrue(all(not validate_canonical_fact(fact) for fact in facts))
        revenue_2025 = next(fact for fact in facts if fact.canonical_field == "revenue" and fact.fiscal_year == 2025)
        self.assertEqual(20_382_000_000, revenue_2025.value)
        self.assertEqual("us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax", revenue_2025.source_tag)
        self.assertEqual(CL_ANNUAL_ACCESSIONS[2025], revenue_2025.accession)
        self.assertEqual("direct_validated", revenue_2025.mapping_method)

    def test_missing_value_remains_unavailable(self) -> None:
        facts = normalize_annual_facts(
            build_company_facts(omit=("capex", 2023)), self.registry, CL_CIK, self.fields, self.years
        )
        fact = next(item for item in facts if item.canonical_field == "capex" and item.fiscal_year == 2023)
        self.assertIsNone(fact.value)
        self.assertEqual("unavailable", fact.validation_status)
        self.assertEqual(CL_ANNUAL_ACCESSIONS[2023], fact.accession)

    def test_non_target_similar_tag_is_not_accepted(self) -> None:
        facts = normalize_annual_facts(
            build_company_facts(omit=("revenue", 2021), include_noise=True),
            self.registry,
            CL_CIK,
            ("revenue",),
            (2021,),
        )
        self.assertIsNone(facts[0].value)
        self.assertEqual("unavailable", facts[0].validation_status)

    def test_csv_contains_validated_output(self) -> None:
        facts = normalize_annual_facts(build_company_facts(), self.registry, CL_CIK, self.fields, self.years)
        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "cl_canonical_financials.csv"
            write_canonical_csv(facts, output_path)
            with output_path.open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
        self.assertEqual(15, len(rows))
        self.assertEqual(set(self.fields), {row["canonical_field"] for row in rows})
        for row in rows:
            expected = CL_VALIDATED_VALUES_USD[row["canonical_field"]][int(row["fiscal_year"])]
            self.assertEqual(expected, int(row["value"]))
            self.assertEqual("direct_validated", row["validation_status"])
            self.assertTrue(row["mapping_rule_id"])


if __name__ == "__main__":
    unittest.main()
