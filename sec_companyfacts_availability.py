"""Validate CL canonical-field availability in an SEC Company Facts response.

This module reports tag availability only.  It deliberately does not derive,
interpolate, or merge values across tags with potentially different scopes.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


TARGET_YEARS = (2021, 2022, 2023, 2024, 2025)


@dataclass(frozen=True)
class FieldSpec:
    candidates: tuple[str, ...]
    kind: str = "duration"
    note: str = ""


FIELD_SPECS: dict[str, FieldSpec] = {
    "revenue": FieldSpec((
        "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax",
        "us-gaap:SalesRevenueNet",
        "us-gaap:Revenues",
    )),
    "cost_of_revenue": FieldSpec(("us-gaap:CostOfRevenue",)),
    "gross_profit": FieldSpec(("us-gaap:GrossProfit",)),
    "operating_income": FieldSpec(("us-gaap:OperatingIncomeLoss",)),
    "interest_expense": FieldSpec(
        ("us-gaap:InterestExpenseNonoperating", "us-gaap:InterestExpenseDebt"),
        note=(
            "Tag transition and scope inconsistency: the tags overlap in 2022-2023 "
            "but reported values differ, so they must not be combined automatically."
        ),
    ),
    "pretax_income": FieldSpec((
        "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
        "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
    )),
    "income_tax": FieldSpec(("us-gaap:IncomeTaxExpenseBenefit",)),
    "net_income": FieldSpec(("us-gaap:NetIncomeLoss",)),
    "diluted_eps": FieldSpec(("us-gaap:EarningsPerShareDiluted",)),
    "cash_and_equivalents": FieldSpec(
        ("us-gaap:CashAndCashEquivalentsAtCarryingValue",), kind="instant"
    ),
    "accounts_receivable": FieldSpec(
        ("us-gaap:AccountsReceivableNetCurrent",), kind="instant"
    ),
    "inventory": FieldSpec(("us-gaap:InventoryNet",), kind="instant"),
    "current_assets": FieldSpec(("us-gaap:AssetsCurrent",), kind="instant"),
    "total_assets": FieldSpec(("us-gaap:Assets",), kind="instant"),
    "current_liabilities": FieldSpec(
        ("us-gaap:LiabilitiesCurrent",), kind="instant"
    ),
    "short_term_debt": FieldSpec(
        ("us-gaap:ShortTermBorrowings", "us-gaap:LongTermDebtCurrent"),
        kind="instant",
        note=(
            "ShortTermBorrowings is absent. LongTermDebtCurrent covers current "
            "maturities and is not necessarily total short-term debt."
        ),
    ),
    "long_term_debt": FieldSpec(
        ("us-gaap:LongTermDebtNoncurrent", "us-gaap:LongTermDebt"),
        kind="instant",
    ),
    "total_debt": FieldSpec(
        ("us-gaap:LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities",),
        kind="instant",
        note=(
            "Candidate includes current maturities and capital-lease obligations; "
            "it needs a documented total-debt definition before use."
        ),
    ),
    "shares_outstanding": FieldSpec(
        ("dei:EntityCommonStockSharesOutstanding",),
        kind="fiscal_year_instant",
        note=(
            "The 10-K cover-page observation is dated about one month after fiscal "
            "year-end and is not weighted-average shares."
        ),
    ),
    "cash_from_operations": FieldSpec(
        ("us-gaap:NetCashProvidedByUsedInOperatingActivities",)
    ),
    "capex": FieldSpec(
        (
            "us-gaap:PaymentsToAcquireProductiveAssets",
            "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment",
        ),
        note=(
            "PaymentsToAcquireProductiveAssets supplies the continuous recent series; "
            "the property/plant/equipment tag stops after 2022."
        ),
    ),
    "depreciation_and_amortization": FieldSpec(
        ("us-gaap:DepreciationDepletionAndAmortization",),
        note="This is a combined D&A fact, not separate depreciation and amortization.",
    ),
    "dividends_paid": FieldSpec(("us-gaap:PaymentsOfOrdinaryDividends",)),
    "share_repurchases": FieldSpec(
        ("us-gaap:PaymentsForRepurchaseOfCommonStock",)
    ),
    "raw_close": FieldSpec((), kind="market", note="Tiingo field; not in SEC Company Facts."),
    "adjusted_close": FieldSpec((), kind="market", note="Tiingo field; not in SEC Company Facts."),
    "volume": FieldSpec((), kind="market", note="Tiingo field; not in SEC Company Facts."),
    "benchmark_adjusted_close": FieldSpec(
        (), kind="market", note="Tiingo benchmark field; not in SEC Company Facts."
    ),
}


def _fact(company_facts: dict[str, Any], qualified_tag: str) -> dict[str, Any] | None:
    namespace, tag = qualified_tag.split(":", 1)
    return company_facts.get("facts", {}).get(namespace, {}).get(tag)


def covered_years(
    company_facts: dict[str, Any], candidate: str, spec: FieldSpec
) -> tuple[int, ...]:
    """Return target fiscal years with an annual 10-K fact for one candidate tag."""
    fact = _fact(company_facts, candidate)
    if fact is None:
        return ()

    years: set[int] = set()
    for observations in fact.get("units", {}).values():
        for item in observations:
            if item.get("form") != "10-K" or item.get("fp") != "FY":
                continue

            if spec.kind == "fiscal_year_instant":
                year = item.get("fy")
            else:
                end = item.get("end", "")
                try:
                    year = int(end[:4])
                except (TypeError, ValueError):
                    continue

            if spec.kind == "duration":
                start = item.get("start", "")
                if not start or start[:4] != str(year):
                    continue

            if year in TARGET_YEARS:
                years.add(year)
    return tuple(sorted(years))


def build_report(company_facts: dict[str, Any]) -> str:
    entity = company_facts.get("entityName", "Unknown entity")
    cik = company_facts.get("cik", "unknown")
    lines = [
        "# CL SEC Company Facts canonical-field availability",
        "",
        f"Entity: {entity} (CIK {cik})",
        "",
        "Source: SEC Company Facts API, checked against fiscal years 2021-2025. ",
        "Only annual 10-K/FY observations are counted. Duration facts must start and ",
        "end in the same target calendar year. No values are derived or interpolated.",
        "",
        "| Canonical field | Candidate SEC XBRL tag and coverage | Missing / issue |",
        "|---|---|---|",
    ]

    for field, spec in FIELD_SPECS.items():
        if not spec.candidates:
            candidates = "N/A"
            issue = spec.note
        else:
            parts = []
            all_covered: set[int] = set()
            for candidate in spec.candidates:
                years = covered_years(company_facts, candidate, spec)
                all_covered.update(years)
                coverage = ", ".join(map(str, years)) if years else "none"
                parts.append(f"`{candidate}`: {coverage}")
            candidates = "<br>".join(parts)
            missing = sorted(set(TARGET_YEARS) - all_covered)
            missing_text = (
                "Missing years across all candidates: " + ", ".join(map(str, missing))
                if missing
                else "No year missing across candidates."
            )
            issue = f"{missing_text} {spec.note}".strip()
        lines.append(f"| `{field}` | {candidates} | {issue} |")

    lines.extend([
        "",
        "## Interpretation limits",
        "",
        "- Coverage means that a candidate tag has an annual Company Facts observation; it does not prove semantic equivalence between alternative tags.",
        "- Alternative tags with different scopes are shown separately and are not merged.",
        "- Market fields remain outside this SEC validation because DATA_SPEC.md assigns them to Tiingo.",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("company_facts", type=Path, help="Downloaded SEC Company Facts JSON")
    parser.add_argument("--output", type=Path, help="Write Markdown report to this path")
    args = parser.parse_args()
    data = json.loads(args.company_facts.read_text(encoding="utf-8-sig"))
    report = build_report(data)
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report)


if __name__ == "__main__":
    main()
