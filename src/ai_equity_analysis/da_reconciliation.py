"""验证 CL 2021–2025 `depreciation_and_amortization` canonical mapping。"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class DADisclosure:
    year: int
    accession: str
    filing_url: str
    reported_da: int
    reported_amortization: int
    reported_impairment: int
    reported_stock_based_compensation: int
    reported_restructuring_non_cash_adjustment: int
    intangible_note: str


@dataclass(frozen=True)
class TraceableDAComponent:
    name: str
    value: int | float | None
    source_tag: str | None
    source_location: str | None


@dataclass(frozen=True)
class DerivedDAMapping:
    value: int | float
    mapping_method: str
    components: tuple[TraceableDAComponent, ...]


DA_DISCLOSURES = (
    DADisclosure(2021, "0000021665-22-000003", "https://www.sec.gov/Archives/edgar/data/21665/000002166522000003/cl-20211231.htm", 556, 89, 571, 135, -21, "Note 5 — Goodwill and Other Intangible Assets"),
    DADisclosure(2022, "0000021665-23-000007", "https://www.sec.gov/Archives/edgar/data/21665/000002166523000007/cl-20221231.htm", 545, 80, 721, 125, 49, "Note 5 — Goodwill and Other Intangible Assets"),
    DADisclosure(2023, "0000021665-24-000003", "https://www.sec.gov/Archives/edgar/data/21665/000002166524000003/cl-20231231.htm", 567, 72, 0, 122, -23, "Note 5 — Goodwill and Other Intangible Assets"),
    DADisclosure(2024, "0000021665-25-000008", "https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm", 605, 75, 0, 135, 51, "Note 4 — Goodwill and Other Intangible Assets"),
    DADisclosure(2025, "0000021665-26-000006", "https://www.sec.gov/Archives/edgar/data/21665/000002166526000006/cl-20251231.htm", 630, 78, 919, 155, -7, "Note 5 — Goodwill and Other Intangible Assets"),
)


def annual_fact_value(
    company_facts: dict[str, Any],
    candidate: str,
    year: int,
    accession: str,
) -> int | float | None:
    """按 accession 读取完整财年的 USD fact；缺失时返回 None。"""
    namespace, tag = candidate.split(":", 1)
    fact = company_facts.get("facts", {}).get(namespace, {}).get(tag)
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


def derive_da_from_components(
    components: tuple[TraceableDAComponent, ...],
) -> DerivedDAMapping | None:
    """仅由可追溯的 Depreciation 与 Amortization 组成项推导 D&A。"""
    by_name = {component.name: component for component in components}
    if set(by_name) != {"depreciation", "amortization"}:
        raise ValueError("D&A components must contain only depreciation and amortization")
    if any(
        component.value is None
        or not component.source_tag
        or not component.source_location
        for component in components
    ):
        return None
    return DerivedDAMapping(
        value=sum(component.value for component in components if component.value is not None),
        mapping_method="derived_validated",
        components=components,
    )


def _millions(value: int | float | None) -> int | float | None:
    return None if value is None else value / 1_000_000


def _difference(left: int | float | None, right: int | float | None) -> int | float | None:
    if left is None or right is None:
        return None
    return left - right


def reconcile_year(
    company_facts: dict[str, Any], disclosure: DADisclosure
) -> dict[str, Any]:
    """将单个财年的 D&A Company Facts 与 10-K 披露进行 reconciliation。"""
    get = lambda tag: _millions(
        annual_fact_value(company_facts, tag, disclosure.year, disclosure.accession)
    )
    company_facts_da = get("us-gaap:DepreciationDepletionAndAmortization")
    company_facts_amortization = get("us-gaap:AmortizationOfIntangibleAssets")
    da_difference = _difference(company_facts_da, disclosure.reported_da)
    amortization_difference = _difference(
        company_facts_amortization, disclosure.reported_amortization
    )
    validation_result = (
        "direct_validated"
        if da_difference == 0 and amortization_difference == 0
        else "unresolved"
    )
    return {
        "year": disclosure.year,
        "accession": disclosure.accession,
        "filing_url": disclosure.filing_url,
        "intangible_note": disclosure.intangible_note,
        "company_facts_da": company_facts_da,
        "reported_da": disclosure.reported_da,
        "da_difference": da_difference,
        "company_facts_amortization": company_facts_amortization,
        "reported_amortization": disclosure.reported_amortization,
        "amortization_difference": amortization_difference,
        "implied_depreciation": (
            None
            if company_facts_da is None or company_facts_amortization is None
            else company_facts_da - company_facts_amortization
        ),
        "impairment_excluded": disclosure.reported_impairment,
        "stock_based_compensation_excluded": disclosure.reported_stock_based_compensation,
        "restructuring_excluded": disclosure.reported_restructuring_non_cash_adjustment,
        "validation_result": validation_result,
    }


def _display(value: Any) -> str:
    if value is None:
        return "unavailable"
    if isinstance(value, float):
        return f"{value:g}"
    return str(value)


def build_da_report(company_facts: dict[str, Any]) -> str:
    """生成 CL 2021–2025 D&A reconciliation Markdown 报告。"""
    rows = [reconcile_year(company_facts, item) for item in DA_DISCLOSURES]
    all_validated = all(row["validation_result"] == "direct_validated" for row in rows)
    lines = [
        "# CL D&A Reconciliation — 2021–2025",
        "",
        "单位：USD million。Company Facts facts 均限定为对应 accession 的完整年度 10-K/FY duration context。",
        "",
        "## Candidate assessment",
        "",
        "| Candidate concept / tag | Assessment |",
        "|---|---|",
        "| `us-gaap:DepreciationDepletionAndAmortization` | Cash Flow Statement 的 `Depreciation and amortization` 合计行；完成五年 reconciliation 后可直接使用。 |",
        "| `us-gaap:AmortizationOfIntangibleAssets` | Intangible Assets footnote 的 Amortization component，不是完整 D&A。 |",
        "| `Depreciation` / `DepreciationAndAmortization` | CL Company Facts 中不存在对应独立 tag。 |",
        "| `us-gaap:SegmentReportingInformationDepreciationDepletionAndAmortizationExpense` | Segment context，不作为 consolidated D&A。 |",
        "| `us-gaap:AccumulatedDepreciationDepletionAndAmortizationPropertyPlantAndEquipment` | Balance Sheet accumulated amount，不是 period expense，拒绝用于 D&A add-back。 |",
        "",
        "## Reconciliation",
        "",
        "| FY | Reported D&A | Company Facts candidate | XBRL tag | Difference | Footnote amortization | Amortization difference | Implied depreciation | Validation result |",
        "|---|---:|---:|---|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row['year']} | {row['reported_da']} | {_display(row['company_facts_da'])} | `us-gaap:DepreciationDepletionAndAmortization` | {_display(row['da_difference'])} | {row['reported_amortization']} | {_display(row['amortization_difference'])} | {_display(row['implied_depreciation'])} | `{row['validation_result']}` |"
        )

    lines.extend([
        "",
        "## Source lineage",
        "",
        "| FY | Cash Flow Statement | Relevant footnote | 10-K accession |",
        "|---|---|---|---|",
    ])
    for row in rows:
        lines.append(
            f"| {row['year']} | [Consolidated Statements of Cash Flows]({row['filing_url']}) | [{row['intangible_note']}]({row['filing_url']}) | `{row['accession']}` |"
        )

    lines.extend([
        "",
        "## Excluded non-cash items",
        "",
        "Cash Flow Statement 将 impairment、Stock-based compensation 和 restructuring adjustments 与 D&A 分列；这些正式披露值不进入 `depreciation_and_amortization`。2021 impairment 使用 CL custom extension，进一步说明不能仅依赖统一 tag 名称。",
        "",
        "| FY | Impairment excluded | SBC excluded | Restructuring excluded |",
        "|---|---:|---:|---:|",
    ])
    for row in rows:
        lines.append(
            f"| {row['year']} | {_display(row['impairment_excluded'])} | {_display(row['stock_based_compensation_excluded'])} | {_display(row['restructuring_excluded'])} |"
        )

    conclusion = (
        "2021–2025 的 `us-gaap:DepreciationDepletionAndAmortization` 与正式 Cash Flow Statement D&A 逐年一致，且 impairment、SBC、restructuring 均为独立行。因此 canonical `depreciation_and_amortization` 使用该合计 tag，`mapping_method = direct_validated`。"
        if all_validated
        else "至少一个年度缺失或不一致，canonical `depreciation_and_amortization` 保持 `unresolved`。"
    )
    lines.extend(["", "## 结论", "", conclusion, ""])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("company_facts", type=Path, help="Downloaded SEC Company Facts JSON")
    parser.add_argument("--output", type=Path, help="Write Markdown report to this path")
    args = parser.parse_args()
    data = json.loads(args.company_facts.read_text(encoding="utf-8-sig"))
    report = build_da_report(data)
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report)


if __name__ == "__main__":
    main()
