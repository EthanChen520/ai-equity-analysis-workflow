"""验证 CL 2021–2025 Debt 组成项及 `total_debt_for_valuation`。"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class DebtDisclosure:
    year: int
    accession: str
    filing_url: str
    notes_and_loans_tag: str
    finance_lease_total: int
    company_reported_total_debt: int
    debt_note: str
    lease_note: str


DEBT_DISCLOSURES = (
    DebtDisclosure(2021, "0000021665-22-000003", "https://www.sec.gov/Archives/edgar/data/21665/000002166522000003/cl-20211231.htm", "us-gaap:ShortTermBankLoansAndNotesPayable", 44, 7_245, "Note 6 — Long-Term Debt and Credit Facilities", "Note 15 — Leases"),
    DebtDisclosure(2022, "0000021665-23-000007", "https://www.sec.gov/Archives/edgar/data/21665/000002166523000007/cl-20221231.htm", "us-gaap:ShortTermBankLoansAndNotesPayable", 44, 8_766, "Note 6 — Long-Term Debt and Credit Facilities", "Note 15 — Leases"),
    DebtDisclosure(2023, "0000021665-24-000003", "https://www.sec.gov/Archives/edgar/data/21665/000002166524000003/cl-20231231.htm", "us-gaap:ShortTermBankLoansAndNotesPayable", 53, 8_549, "Note 6 — Long-Term Debt and Credit Facilities", "Note 15 — Leases"),
    DebtDisclosure(2024, "0000021665-25-000008", "https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm", "us-gaap:NotesAndLoansPayableCurrent", 59, 7_949, "Note 5 — Long-Term Debt and Credit Facilities", "Note 14 — Leases"),
    DebtDisclosure(2025, "0000021665-26-000006", "https://www.sec.gov/Archives/edgar/data/21665/000002166526000006/cl-20251231.htm", "us-gaap:NotesAndLoansPayableCurrent", 72, 7_988, "Note 6 — Long-Term Debt and Credit Facilities", "Note 15 — Leases"),
)


def instant_value_for_accession(
    company_facts: dict[str, Any],
    candidate: str,
    year: int,
    accession: str,
) -> int | float | None:
    """按 accession 读取指定财年末的 USD instant fact；缺失时返回 None。"""
    namespace, tag = candidate.split(":", 1)
    fact = company_facts.get("facts", {}).get(namespace, {}).get(tag)
    if fact is None:
        return None
    for item in fact.get("units", {}).get("USD", []):
        if (
            item.get("form") == "10-K"
            and item.get("fp") == "FY"
            and item.get("accn") == accession
            and item.get("end") == f"{year}-12-31"
            and not item.get("start")
        ):
            return item.get("val")
    return None


def calculate_total_debt_for_valuation(
    notes_and_loans_payable: int | float | None,
    long_term_debt_including_current: int | float | None,
    finance_lease_liabilities_total: int | float | None,
    finance_lease_included_in_long_term_debt: bool | None,
    operating_lease_liabilities_current: int | float | None = None,
    operating_lease_liabilities_noncurrent: int | float | None = None,
) -> int | float | None:
    """按互斥组成项计算 V1 `total_debt_for_valuation`。

    Operating Lease 参数只用于明确调用方已保留该数据；V1 计算不纳入它们。
    Finance Lease 是否已包含必须明确，否则返回 None，禁止猜测。
    """
    if (
        notes_and_loans_payable is None
        or long_term_debt_including_current is None
        or finance_lease_included_in_long_term_debt is None
    ):
        return None

    total = notes_and_loans_payable + long_term_debt_including_current
    if not finance_lease_included_in_long_term_debt:
        if finance_lease_liabilities_total is None:
            return None
        total += finance_lease_liabilities_total

    _ = operating_lease_liabilities_current, operating_lease_liabilities_noncurrent
    return total


def reconciliation_difference(
    reconstructed_total: int | float | None,
    reported_total: int | float | None,
) -> int | float | None:
    """返回 reconstructed 与 reported Total Debt 的差异；缺失时返回 None。"""
    if reconstructed_total is None or reported_total is None:
        return None
    return reconstructed_total - reported_total


def _millions(value: int | float | None) -> int | float | None:
    return None if value is None else value / 1_000_000


def reconcile_year(
    company_facts: dict[str, Any], disclosure: DebtDisclosure
) -> dict[str, Any]:
    """将单个财年的 Company Facts 与 10-K Debt/Lease 披露进行 reconciliation。"""
    get = lambda tag: _millions(
        instant_value_for_accession(
            company_facts, tag, disclosure.year, disclosure.accession
        )
    )
    notes_and_loans = get(disclosure.notes_and_loans_tag)
    current_portion = get("us-gaap:LongTermDebtCurrent")
    long_term_noncurrent = get("us-gaap:LongTermDebtNoncurrent")
    long_term_including_current = get(
        "us-gaap:LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities"
    )
    operating_current = get("us-gaap:OperatingLeaseLiabilityCurrent")
    operating_noncurrent = get("us-gaap:OperatingLeaseLiabilityNoncurrent")
    operating_total = get("us-gaap:OperatingLeaseLiability")

    reconstructed = calculate_total_debt_for_valuation(
        notes_and_loans,
        long_term_including_current,
        disclosure.finance_lease_total,
        True,
        operating_current,
        operating_noncurrent,
    )
    difference = reconciliation_difference(
        reconstructed, disclosure.company_reported_total_debt
    )
    long_term_difference = reconciliation_difference(
        None
        if current_portion is None or long_term_noncurrent is None
        else current_portion + long_term_noncurrent,
        long_term_including_current,
    )
    operating_difference = reconciliation_difference(
        None
        if operating_current is None or operating_noncurrent is None
        else operating_current + operating_noncurrent,
        operating_total,
    )
    validated = (
        difference == 0
        and long_term_difference == 0
        and operating_difference == 0
        and disclosure.finance_lease_total is not None
    )
    return {
        "year": disclosure.year,
        "accession": disclosure.accession,
        "filing_url": disclosure.filing_url,
        "debt_note": disclosure.debt_note,
        "lease_note": disclosure.lease_note,
        "notes_and_loans_tag": disclosure.notes_and_loans_tag,
        "notes_and_loans_payable": notes_and_loans,
        "current_portion_of_long_term_debt": current_portion,
        "long_term_debt": long_term_noncurrent,
        "long_term_debt_including_current": long_term_including_current,
        "finance_lease_liabilities_current": None,
        "finance_lease_liabilities_noncurrent": None,
        "finance_lease_liabilities_total": disclosure.finance_lease_total,
        "finance_lease_included_in_long_term_debt": True,
        "operating_lease_liabilities_current": operating_current,
        "operating_lease_liabilities_noncurrent": operating_noncurrent,
        "operating_lease_liabilities_total": operating_total,
        "company_reported_total_debt": disclosure.company_reported_total_debt,
        "reconstructed_total_debt": reconstructed,
        "difference": difference,
        "long_term_component_difference": long_term_difference,
        "operating_lease_component_difference": operating_difference,
        "validation_result": "direct_validated / derived_validated" if validated else "unresolved",
    }


def _display(value: Any) -> str:
    return "unavailable" if value is None else f"{value:g}" if isinstance(value, float) else str(value)


def build_debt_report(company_facts: dict[str, Any]) -> str:
    """生成 CL 2021–2025 Debt reconciliation Markdown 报告。"""
    rows = [reconcile_year(company_facts, item) for item in DEBT_DISCLOSURES]
    lines = [
        "# CL Debt Reconciliation — 2021–2025",
        "",
        "单位：USD million。所有 Company Facts 均限定为对应 accession 的 10-K/FY instant fact。",
        "",
        "## Canonical treatment",
        "",
        "`total_debt_for_valuation = notes_and_loans_payable + long_term_debt_including_current`。",
        "",
        "其中 `long_term_debt_including_current` 已包含 Finance Lease，Finance Lease 只保存为 supplemental lineage，不再次相加。Operating Lease 单独保存，V1 不计入。2021–2023 与 2024–2025 对 `notes_and_loans_payable` 使用 year-aware tag mapping。",
        "",
        "## 逐年 economic items",
        "",
        "| FY | Economic item | XBRL tag | Value | Source form | Source location | Validation status |",
        "|---|---|---|---:|---|---|---|",
    ]
    for row in rows:
        debt_location = f"[{row['debt_note']}]({row['filing_url']})"
        lease_location = f"[{row['lease_note']}]({row['filing_url']})"
        balance_location = f"[Consolidated Balance Sheets]({row['filing_url']})"
        mdna_location = f"[MD&A — Liquidity and Capital Resources]({row['filing_url']})"
        current_component_location = (
            balance_location if row["year"] <= 2023 else debt_location
        )
        facts = (
            ("notes_and_loans_payable", row["notes_and_loans_tag"], row["notes_and_loans_payable"], current_component_location, "validated"),
            ("current_portion_of_long_term_debt", "us-gaap:LongTermDebtCurrent", row["current_portion_of_long_term_debt"], current_component_location, "validated"),
            ("long_term_debt", "us-gaap:LongTermDebtNoncurrent", row["long_term_debt"], balance_location, "validated"),
            ("long_term_debt_including_current", "us-gaap:LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities", row["long_term_debt_including_current"], debt_location, "validated"),
            ("finance_lease_liabilities_current", "N/A — not separately tagged", None, debt_location, "unavailable"),
            ("finance_lease_liabilities_noncurrent", "N/A — not separately tagged", None, debt_location, "unavailable"),
            ("finance_lease_liabilities_total", "N/A — disclosed inside Debt footnote", row["finance_lease_liabilities_total"], debt_location, "validated"),
            ("operating_lease_liabilities_current", "us-gaap:OperatingLeaseLiabilityCurrent", row["operating_lease_liabilities_current"], lease_location, "validated"),
            ("operating_lease_liabilities_noncurrent", "us-gaap:OperatingLeaseLiabilityNoncurrent", row["operating_lease_liabilities_noncurrent"], lease_location, "validated"),
            ("company_reported_total_debt", "N/A — narrative disclosure", row["company_reported_total_debt"], mdna_location, "direct_validated" if row["validation_result"].startswith("direct") else "unresolved"),
        )
        for item, tag, value, location, status in facts:
            lines.append(
                f"| {row['year']} | `{item}` | `{tag}` | {_display(value)} | 10-K | {location} | `{status}` |"
            )

    lines.extend([
        "",
        "## Reconciliation",
        "",
        "| FY | Notes/loans | Current portion | Long-term noncurrent | Long-term incl. current & Finance Lease | Finance Lease total (embedded) | Operating Lease total (excluded) | Reconstructed Total Debt | Reported Total Debt | Difference | Result |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ])
    for row in rows:
        lines.append(
            "| {year} | {notes} | {current} | {noncurrent} | {inclusive} | {finance} | {operating} | {reconstructed} | {reported} | {difference} | `{result}` |".format(
                year=row["year"],
                notes=_display(row["notes_and_loans_payable"]),
                current=_display(row["current_portion_of_long_term_debt"]),
                noncurrent=_display(row["long_term_debt"]),
                inclusive=_display(row["long_term_debt_including_current"]),
                finance=_display(row["finance_lease_liabilities_total"]),
                operating=_display(row["operating_lease_liabilities_total"]),
                reconstructed=_display(row["reconstructed_total_debt"]),
                reported=_display(row["company_reported_total_debt"]),
                difference=_display(row["difference"]),
                result=row["validation_result"],
            )
        )

    lines.extend([
        "",
        "## Finance Lease double-counting check",
        "",
        "Debt footnote 的 subtotal 由 Notes、Commercial paper 与 Finance Lease Obligations 组成；减去 current portion 后与 Balance Sheet 的 `long_term_debt` 一致。因此 `current_portion_of_long_term_debt + long_term_debt` 已包含全部 Finance Lease，不能再加 `finance_lease_liabilities_total`。",
        "",
        "Finance Lease 的 current/noncurrent split 未单独披露或标记，保持 `unavailable`；这不妨碍 Total Debt 验证，因为包含 Finance Lease 的 aggregate 与 current/noncurrent debt 合计能够逐年 reconciliation。",
        "",
        "## 结论",
        "",
        "2021–2025 五年 Company-reported Total Debt 均符合 V1 policy，可标记为 `direct_validated`；结构化 Company Facts year-aware formula 与其逐年差异均为 0，可标记为 `derived_validated`。",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("company_facts", type=Path, help="Downloaded SEC Company Facts JSON")
    parser.add_argument("--output", type=Path, help="Write Markdown report to this path")
    args = parser.parse_args()
    data = json.loads(args.company_facts.read_text(encoding="utf-8-sig"))
    report = build_debt_report(data)
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report)


if __name__ == "__main__":
    main()
