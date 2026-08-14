"""验证 CL canonical fields 在 SEC Company Facts 中的可得性。

本模块只报告 tag 可得性，不推导、插值或合并可能具有不同经济口径的 tag。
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
    validation_status: str = "candidate"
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
        validation_status="validated",
        note=(
            "两个 tag 在 2022–2023 年重叠但不是同一 concept：InterestExpenseDebt 是"
            " Interest incurred，InterestExpenseNonoperating 是扣除 Capitalized Interest 后的"
            " gross Interest expense。CL-specific year-aware mapping 详见"
            " CL_INTEREST_RECONCILIATION.md。"
        ),
    ),
    "pretax_income": FieldSpec((
        "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
        "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
    )),
    "income_tax": FieldSpec(("us-gaap:IncomeTaxExpenseBenefit",)),
    "net_income": FieldSpec(("us-gaap:NetIncomeLoss",)),
    "diluted_eps": FieldSpec(("us-gaap:EarningsPerShareDiluted",)),
    "diluted_weighted_average_shares": FieldSpec(
        ("us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding",),
        validation_status="direct_validated",
        note="EPS duration denominator；不得用于 valuation_shares。",
    ),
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
        (
            "us-gaap:ShortTermBankLoansAndNotesPayable",
            "us-gaap:NotesAndLoansPayableCurrent",
            "us-gaap:LongTermDebtCurrent",
        ),
        kind="instant",
        validation_status="validated",
        note=(
            "使用 year-aware mapping：2021–2023 分别保存 notes/loans 与 current portion；"
            "2024–2025 的 aggregate current-debt tag 另用细粒度组成项核验。"
        ),
    ),
    "long_term_debt": FieldSpec(
        ("us-gaap:LongTermDebtNoncurrent", "us-gaap:LongTermDebt"),
        kind="instant",
        validation_status="validated",
    ),
    "total_debt": FieldSpec(
        (
            "us-gaap:LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities",
            "us-gaap:ShortTermBankLoansAndNotesPayable",
            "us-gaap:NotesAndLoansPayableCurrent",
        ),
        kind="instant",
        validation_status="derived_validated",
        note=(
            "采用互斥 year-aware formula；Finance Lease 已包含在 long-term aggregate 中，"
            "不再次相加。详见 CL_DEBT_RECONCILIATION.md。"
        ),
    ),
    "current_shares_outstanding": FieldSpec(
        ("dei:EntityCommonStockSharesOutstanding",),
        kind="fiscal_year_instant",
        validation_status="direct_validated",
        note=(
            "近期 10-K/10-Q Company Facts 已与 cover page 核对；保留真实 observation_date，"
            "且不得与 diluted_weighted_average_shares 混用。详见 CL_SHARES_RECONCILIATION.md。"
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
            "PaymentsToAcquireProductiveAssets 提供连续的近期序列；"
            "property/plant/equipment tag 在 2022 年后停止。"
        ),
    ),
    "depreciation_and_amortization": FieldSpec(
        (
            "us-gaap:DepreciationDepletionAndAmortization",
            "us-gaap:Depreciation",
            "us-gaap:DepreciationAndAmortization",
            "us-gaap:AmortizationOfIntangibleAssets",
            "us-gaap:SegmentReportingInformationDepreciationDepletionAndAmortizationExpense",
        ),
        validation_status="direct_validated",
        note=(
            "仅 DepreciationDepletionAndAmortization 是经过 Cash Flow Statement reconciliation 的"
            "consolidated D&A；Amortization 是 component，segment fact 不作为 consolidated mapping。"
            "详见 CL_DA_RECONCILIATION.md。"
        ),
    ),
    "dividends_paid": FieldSpec(("us-gaap:PaymentsOfOrdinaryDividends",)),
    "share_repurchases": FieldSpec(
        ("us-gaap:PaymentsForRepurchaseOfCommonStock",)
    ),
    "raw_close": FieldSpec((), kind="market", validation_status="not_applicable", note="Tiingo field，不属于 SEC Company Facts。"),
    "adjusted_close": FieldSpec((), kind="market", validation_status="not_applicable", note="Tiingo field，不属于 SEC Company Facts。"),
    "volume": FieldSpec((), kind="market", validation_status="not_applicable", note="Tiingo field，不属于 SEC Company Facts。"),
    "benchmark_adjusted_close": FieldSpec(
        (), kind="market", validation_status="not_applicable", note="Tiingo benchmark field，不属于 SEC Company Facts。"
    ),
}


CAPEX_DISCLOSURES = (
    (2021, 567, "0000021665-22-000003"),
    (2022, 696, "0000021665-23-000007"),
    (2023, 705, "0000021665-24-000003"),
    (2024, 561, "0000021665-25-000008"),
    (2025, 564, "0000021665-26-000006"),
)


def _fact(company_facts: dict[str, Any], qualified_tag: str) -> dict[str, Any] | None:
    namespace, tag = qualified_tag.split(":", 1)
    return company_facts.get("facts", {}).get(namespace, {}).get(tag)


def covered_years(
    company_facts: dict[str, Any], candidate: str, spec: FieldSpec
) -> tuple[int, ...]:
    """返回某一候选 tag 在目标财年内具有年度 10-K fact 的年份。"""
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


def annual_value_for_accession(
    company_facts: dict[str, Any],
    candidate: str,
    year: int,
    accession: str,
) -> float | None:
    """按 accession 读取指定财年的年度 USD fact；缺失时返回 None。"""
    fact = _fact(company_facts, candidate)
    if fact is None:
        return None
    for item in fact.get("units", {}).get("USD", []):
        if (
            item.get("form") == "10-K"
            and item.get("fp") == "FY"
            and item.get("accn") == accession
            and item.get("start") == f"{year}-01-01"
            and item.get("end") == f"{year}-12-31"
        ):
            return item.get("val")
    return None


def build_report(company_facts: dict[str, Any]) -> str:
    entity = company_facts.get("entityName", "Unknown entity")
    cik = company_facts.get("cik", "unknown")
    capex_rows: list[tuple[int, str, int, str, str]] = []
    capex_all_match = True
    for year, disclosed_value, accession in CAPEX_DISCLOSURES:
        raw_value = annual_value_for_accession(
            company_facts,
            "us-gaap:PaymentsToAcquireProductiveAssets",
            year,
            accession,
        )
        company_facts_value = raw_value / 1_000_000 if raw_value is not None else None
        if company_facts_value is None:
            displayed_value = "缺失"
            result = "unresolved"
            capex_all_match = False
        else:
            displayed_value = f"{company_facts_value:g}"
            result = "一致" if company_facts_value == disclosed_value else "不一致"
            if result != "一致":
                capex_all_match = False
        capex_rows.append((year, displayed_value, disclosed_value, accession, result))

    lines = [
        "# CL SEC Company Facts canonical field 可得性",
        "",
        f"Entity: {entity} (CIK {cik})",
        "",
        "数据源：SEC Company Facts API；检查财年为 2021–2025。",
        "仅统计 10-K/FY 年度 observations；duration facts 必须在同一目标日历年内开始和结束。",
        "不推导、不插值，也不因 tag 名称相似而自动合并。",
        "",
        "| Canonical field | 候选 SEC XBRL tag 与覆盖年份 | Validation status | 缺失或口径问题 |",
        "|---|---|---|---|",
    ]

    for field, spec in FIELD_SPECS.items():
        validation_status = spec.validation_status
        if field == "capex":
            validation_status = "validated" if capex_all_match else "unresolved"
        if not spec.candidates:
            candidates = "N/A"
            issue = spec.note
        else:
            parts = []
            all_covered: set[int] = set()
            for candidate in spec.candidates:
                years = covered_years(company_facts, candidate, spec)
                all_covered.update(years)
                coverage = ", ".join(map(str, years)) if years else "无"
                parts.append(f"`{candidate}`: {coverage}")
            candidates = "<br>".join(parts)
            missing = sorted(set(TARGET_YEARS) - all_covered)
            missing_text = (
                "所有候选 tag 合计仍缺失：" + ", ".join(map(str, missing))
                if missing
                else "候选 tag 合计覆盖五个财年。"
            )
            issue = f"{missing_text} {spec.note}".strip()
        lines.append(
            f"| `{field}` | {candidates} | `{validation_status}` | {issue} |"
        )

    lines.extend([
        "",
        "## CapEx reconciliation",
        "",
        "单位：USD million。Company Facts 使用 `us-gaap:PaymentsToAcquireProductiveAssets`；正式披露值来自对应 10-K 的 Cash Flow 说明和报表行项目。",
        "",
        "| 财年 | Company Facts value | 正式披露 Capital expenditures | 10-K accession | Reconciliation result |",
        "|---|---:|---:|---|---|",
    ])
    for year, displayed_value, disclosed_value, accession, result in capex_rows:
        lines.append(
            f"| {year} | {displayed_value} | {disclosed_value} | `{accession}` | {result} |"
        )

    capex_conclusion = (
        "结论：2021–2025 五个财年逐年一致，因此该公司、该期间的 `capex` mapping 标记为 `validated`。该结论不自动推广至其他公司或其他年份。"
        if capex_all_match
        else "结论：至少一个财年缺失或不一致，`capex` mapping 保持 `unresolved`。"
    )
    lines.extend([
        "",
        capex_conclusion,
        "",
        "## 解释边界",
        "",
        "- Coverage 只表示候选 tag 存在年度 Company Facts observation，不证明不同 tag 具有相同经济含义。",
        "- 不同口径的候选 tag 分开展示，不自动合并。",
        "- Market fields 由 `docs/specs/DATA_SPEC.md` 指定给 Tiingo，不属于本次 SEC validation。",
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
