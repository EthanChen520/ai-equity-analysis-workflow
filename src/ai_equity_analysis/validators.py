"""Canonical facts 的 schema 与 regression validation。"""

from __future__ import annotations

from collections.abc import Iterable

from .canonical_schema import CanonicalFact
from .da_reconciliation import DA_DISCLOSURES
from .sec_companyfacts_availability import CAPEX_DISCLOSURES


CL_REVENUE_VALUES_USD = {
    2021: 17_421_000_000,
    2022: 17_967_000_000,
    2023: 19_457_000_000,
    2024: 20_101_000_000,
    2025: 20_382_000_000,
}
CL_VALIDATED_VALUES_USD = {
    "revenue": CL_REVENUE_VALUES_USD,
    "capex": {year: value_millions * 1_000_000 for year, value_millions, _ in CAPEX_DISCLOSURES},
    "depreciation_and_amortization": {
        disclosure.year: disclosure.reported_da * 1_000_000 for disclosure in DA_DISCLOSURES
    },
}


def validate_canonical_fact(fact: CanonicalFact) -> tuple[str, ...]:
    """返回单条 fact 的 schema/lineage 问题。"""

    errors: list[str] = []
    if not fact.canonical_field:
        errors.append("canonical_field is required")
    if fact.value is None:
        if fact.validation_status not in {"unavailable", "unresolved"}:
            errors.append("missing value must remain unavailable or unresolved")
        return tuple(errors)
    if fact.validation_status in {"unavailable", "unresolved"}:
        errors.append("available value cannot have an unavailable status")
    for field_name in (
        "unit",
        "fiscal_quarter",
        "period_start",
        "period_end",
        "duration",
        "source_tag",
        "source_form",
        "accession",
        "mapping_method",
        "mapping_rule_id",
    ):
        if not getattr(fact, field_name):
            errors.append(f"{field_name} is required for available values")
    return tuple(errors)


def regression_differences(facts: Iterable[CanonicalFact]) -> list[str]:
    """对比 CL 既有 Revenue/CapEx/D&A validation 基准。"""

    indexed = {(fact.canonical_field, fact.fiscal_year): fact for fact in facts}
    differences: list[str] = []
    for canonical_field, annual_values in CL_VALIDATED_VALUES_USD.items():
        for fiscal_year, expected_value in annual_values.items():
            fact = indexed.get((canonical_field, fiscal_year))
            if fact is None:
                differences.append(f"Missing {canonical_field} FY{fiscal_year}")
            elif fact.value != expected_value:
                differences.append(
                    f"{canonical_field} FY{fiscal_year}: expected {expected_value}, got {fact.value}"
                )
    return differences
