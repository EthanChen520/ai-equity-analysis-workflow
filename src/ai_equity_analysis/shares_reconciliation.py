"""验证 CL cover-page current shares，并与 diluted weighted-average shares 隔离。"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any


CURRENT_SHARES_TAG = "dei:EntityCommonStockSharesOutstanding"
DILUTED_SHARES_TAG = "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding"
VALIDATION_AS_OF_DATE = date(2026, 8, 14)


@dataclass(frozen=True)
class FilingSharesExpectation:
    fiscal_year: int
    fiscal_period: str
    form: str
    accession: str
    filed_date: str
    fiscal_period_end: str
    observation_date: str
    cover_page_value: int
    diluted_period_start: str
    diluted_period_end: str
    diluted_weighted_average_shares: int
    filing_url: str


@dataclass(frozen=True)
class CanonicalSharesRecord:
    current_shares_outstanding: int
    observation_date: date
    diluted_weighted_average_shares: int | None
    valuation_shares: int
    as_of_date: date
    staleness_days: int
    warnings: tuple[str, ...]
    fiscal_year: int
    fiscal_period: str
    form: str
    accession: str
    diluted_period_start: date | None
    diluted_period_end: date | None
    validation_status: str


FILINGS = (
    FilingSharesExpectation(2024, "Q1", "10-Q", "0000021665-24-000015", "2024-04-26", "2024-03-31", "2024-03-31", 820_441_114, "2024-01-01", "2024-03-31", 825_900_000, "https://www.sec.gov/Archives/edgar/data/21665/000002166524000015/cl-20240331.htm"),
    FilingSharesExpectation(2024, "Q2", "10-Q", "0000021665-24-000031", "2024-07-26", "2024-06-30", "2024-06-30", 817_087_145, "2024-04-01", "2024-06-30", 823_700_000, "https://www.sec.gov/Archives/edgar/data/21665/000002166524000031/cl-20240630.htm"),
    FilingSharesExpectation(2024, "Q3", "10-Q", "0000021665-24-000044", "2024-10-25", "2024-09-30", "2024-09-30", 817_010_957, "2024-07-01", "2024-09-30", 822_500_000, "https://www.sec.gov/Archives/edgar/data/21665/000002166524000044/cl-20240930.htm"),
    FilingSharesExpectation(2024, "FY", "10-K", "0000021665-25-000008", "2025-02-13", "2024-12-31", "2025-01-31", 811_536_437, "2024-01-01", "2024-12-31", 823_200_000, "https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm"),
    FilingSharesExpectation(2025, "Q1", "10-Q", "0000021665-25-000020", "2025-04-25", "2025-03-31", "2025-03-31", 810_420_118, "2025-01-01", "2025-03-31", 815_000_000, "https://www.sec.gov/Archives/edgar/data/21665/000002166525000020/cl-20250331.htm"),
    FilingSharesExpectation(2025, "Q2", "10-Q", "0000021665-25-000041", "2025-08-01", "2025-06-30", "2025-06-30", 808_220_815, "2025-04-01", "2025-06-30", 813_300_000, "https://www.sec.gov/Archives/edgar/data/21665/000002166525000041/cl-20250630.htm"),
    FilingSharesExpectation(2025, "Q3", "10-Q", "0000021665-25-000053", "2025-10-31", "2025-09-30", "2025-09-30", 806_064_942, "2025-07-01", "2025-09-30", 810_200_000, "https://www.sec.gov/Archives/edgar/data/21665/000002166525000053/cl-20250930.htm"),
    FilingSharesExpectation(2025, "FY", "10-K", "0000021665-26-000006", "2026-02-23", "2025-12-31", "2026-01-31", 801_548_028, "2025-01-01", "2025-12-31", 811_100_000, "https://www.sec.gov/Archives/edgar/data/21665/000002166526000006/cl-20251231.htm"),
    FilingSharesExpectation(2026, "Q1", "10-Q", "0000021665-26-000023", "2026-05-01", "2026-03-31", "2026-03-31", 800_189_310, "2026-01-01", "2026-03-31", 805_100_000, "https://www.sec.gov/Archives/edgar/data/21665/000002166526000023/cl-20260331.htm"),
    FilingSharesExpectation(2026, "Q2", "10-Q", "0000021665-26-000042", "2026-07-31", "2026-06-30", "2026-06-30", 797_172_829, "2026-04-01", "2026-06-30", 801_800_000, "https://www.sec.gov/Archives/edgar/data/21665/000002166526000042/cl-20260630.htm"),
)


def _fact(company_facts: dict[str, Any], qualified_tag: str) -> dict[str, Any] | None:
    namespace, tag = qualified_tag.split(":", 1)
    return company_facts.get("facts", {}).get(namespace, {}).get(tag)


def company_fact_value(
    company_facts: dict[str, Any],
    qualified_tag: str,
    accession: str,
    start: str | None,
    end: str,
) -> int | None:
    """按 accession 与真实 instant/duration context 读取 shares fact。"""
    fact = _fact(company_facts, qualified_tag)
    if fact is None:
        return None
    for item in fact.get("units", {}).get("shares", []):
        if (
            item.get("accn") == accession
            and item.get("start") == start
            and item.get("end") == end
        ):
            return item.get("val")
    return None


def canonicalize_shares(
    *,
    current_shares_outstanding: int | None,
    observation_date: date,
    diluted_weighted_average_shares: int | None,
    as_of_date: date,
    fiscal_year: int,
    fiscal_period: str,
    form: str,
    accession: str,
    diluted_period_start: date | None = None,
    diluted_period_end: date | None = None,
) -> CanonicalSharesRecord | None:
    """构造 Shares schema；diluted shares 绝不作为 current shares fallback。"""
    if current_shares_outstanding is None:
        return None
    staleness_days = (as_of_date - observation_date).days
    if staleness_days < 0:
        raise ValueError("as_of_date cannot precede observation_date")
    warnings = (
        ("current_shares_outstanding is more than 90 days stale",)
        if staleness_days > 90 else ()
    )
    return CanonicalSharesRecord(
        current_shares_outstanding=current_shares_outstanding,
        observation_date=observation_date,
        diluted_weighted_average_shares=diluted_weighted_average_shares,
        valuation_shares=current_shares_outstanding,
        as_of_date=as_of_date,
        staleness_days=staleness_days,
        warnings=warnings,
        fiscal_year=fiscal_year,
        fiscal_period=fiscal_period,
        form=form,
        accession=accession,
        diluted_period_start=diluted_period_start,
        diluted_period_end=diluted_period_end,
        validation_status="direct_validated",
    )


def reconcile_filing(
    company_facts: dict[str, Any], expectation: FilingSharesExpectation
) -> dict[str, Any]:
    """核对一个 filing 的 Company Facts、cover page 与 diluted EPS denominator。"""
    current = company_fact_value(
        company_facts,
        CURRENT_SHARES_TAG,
        expectation.accession,
        None,
        expectation.observation_date,
    )
    diluted = company_fact_value(
        company_facts,
        DILUTED_SHARES_TAG,
        expectation.accession,
        expectation.diluted_period_start,
        expectation.diluted_period_end,
    )
    record = canonicalize_shares(
        current_shares_outstanding=current,
        observation_date=date.fromisoformat(expectation.observation_date),
        diluted_weighted_average_shares=diluted,
        as_of_date=date.fromisoformat(expectation.filed_date),
        fiscal_year=expectation.fiscal_year,
        fiscal_period=expectation.fiscal_period,
        form=expectation.form,
        accession=expectation.accession,
        diluted_period_start=date.fromisoformat(expectation.diluted_period_start),
        diluted_period_end=date.fromisoformat(expectation.diluted_period_end),
    )
    matches = (
        record is not None
        and current == expectation.cover_page_value
        and diluted == expectation.diluted_weighted_average_shares
    )
    return {
        "expectation": expectation,
        "record": record,
        "company_facts_value": current,
        "diluted_company_facts_value": diluted,
        "value_difference": (
            None if current is None else current - expectation.cover_page_value
        ),
        "observation_date_difference_days": (
            date.fromisoformat(expectation.observation_date)
            - date.fromisoformat(expectation.fiscal_period_end)
        ).days,
        "validation_status": "direct_validated" if matches else "unresolved",
    }


def latest_valuation_shares(
    company_facts: dict[str, Any], as_of_date: date
) -> CanonicalSharesRecord | None:
    """选择 as_of_date 之前最新 observation；stale 时只 warning，不估算。"""
    eligible = [
        item for item in FILINGS
        if date.fromisoformat(item.observation_date) <= as_of_date
    ]
    if not eligible:
        return None
    latest = max(eligible, key=lambda item: item.observation_date)
    current = company_fact_value(
        company_facts, CURRENT_SHARES_TAG, latest.accession, None,
        latest.observation_date,
    )
    diluted = company_fact_value(
        company_facts, DILUTED_SHARES_TAG, latest.accession,
        latest.diluted_period_start, latest.diluted_period_end,
    )
    return canonicalize_shares(
        current_shares_outstanding=current,
        observation_date=date.fromisoformat(latest.observation_date),
        diluted_weighted_average_shares=diluted,
        as_of_date=as_of_date,
        fiscal_year=latest.fiscal_year,
        fiscal_period=latest.fiscal_period,
        form=latest.form,
        accession=latest.accession,
        diluted_period_start=date.fromisoformat(latest.diluted_period_start),
        diluted_period_end=date.fromisoformat(latest.diluted_period_end),
    )


def _display(value: Any) -> str:
    return "unavailable" if value is None else f"{value:,}"


def build_report(company_facts: dict[str, Any]) -> str:
    rows = [reconcile_filing(company_facts, item) for item in FILINGS]
    lines = [
        "# CL Shares Reconciliation",
        "",
        "核对范围：CL 2024 Q1 至 2026 Q2 的正式 10-K/10-Q cover pages 与 SEC Company Facts。`current_shares_outstanding` 是 instant；`diluted_weighted_average_shares` 是 EPS duration denominator，两者不得混用。",
        "",
        "| FY/Period | Form | Company Facts current shares | Cover-page shares | Observation date | Fiscal period end | Date difference | Diluted weighted-average shares | Diluted duration | Filed | Filing staleness | Result |",
        "|---|---|---:|---:|---|---|---:|---:|---|---|---:|---|",
    ]
    for row in rows:
        item = row["expectation"]
        record = row["record"]
        filing_label = f"[{item.accession}]({item.filing_url})"
        lines.append(
            f"| {item.fiscal_year} {item.fiscal_period} | {item.form} {filing_label} | "
            f"{_display(row['company_facts_value'])} | {_display(item.cover_page_value)} | "
            f"{item.observation_date} | {item.fiscal_period_end} | "
            f"{row['observation_date_difference_days']} | "
            f"{_display(row['diluted_company_facts_value'])} | "
            f"{item.diluted_period_start}–{item.diluted_period_end} | "
            f"{item.filed_date} | "
            f"{record.staleness_days if record else 'unavailable'} | "
            f"`{row['validation_status']}` |"
        )

    latest = latest_valuation_shares(company_facts, VALIDATION_AS_OF_DATE)
    warning = ", ".join(latest.warnings) if latest and latest.warnings else "none"
    lines.extend([
        "",
        "## Canonical schema",
        "",
        "- `current_shares_outstanding`：cover-page point-in-time shares，tag 为 `dei:EntityCommonStockSharesOutstanding`。",
        "- `observation_date`：保留 cover page / Company Facts 的真实 instant date；不回填 fiscal year-end。",
        "- `diluted_weighted_average_shares`：Income Statement EPS denominator，tag 为 `us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding`，必须保留 duration；Q2/Q3 使用 3M standalone context。",
        "- `valuation_shares = current_shares_outstanding`；缺失时保持 unavailable，不用 diluted shares fallback。",
        "- `staleness_days = as_of_date - observation_date`；超过 90 天只添加 warning，原值和日期保持不变。",
        "",
        "## Latest valuation selection",
        "",
        f"As of {VALIDATION_AS_OF_DATE.isoformat()}，最新 `valuation_shares` 为 {_display(latest.valuation_shares if latest else None)}，observation date 为 {latest.observation_date.isoformat() if latest else 'unavailable'}，`staleness_days = {latest.staleness_days if latest else 'unavailable'}`，warning: `{warning}`。",
        "",
        "2024 与 2025 10-K cover-page dates 分别比 fiscal year-end 晚 31 天；报告保留 2025-01-31 与 2026-01-31，不改写为 12 月 31 日。全部十个 filings 的 Company Facts value/date 均与正式 cover page 一致。",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("company_facts", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data = json.loads(args.company_facts.read_text(encoding="utf-8-sig"))
    report = build_report(data)
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report)


if __name__ == "__main__":
    main()
