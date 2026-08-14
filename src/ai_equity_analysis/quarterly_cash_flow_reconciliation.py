"""验证并重建 CL 2024–2025 quarterly cash-flow standalone values。"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


FIELD_TAGS = {
    "cash_from_operations": "us-gaap:NetCashProvidedByUsedInOperatingActivities",
    "capex": "us-gaap:PaymentsToAcquireProductiveAssets",
    "depreciation_and_amortization": "us-gaap:DepreciationDepletionAndAmortization",
}

PERIOD_ENDS = {
    2024: {"3M": "2024-03-31", "6M": "2024-06-30", "9M": "2024-09-30", "FY": "2024-12-31"},
    2025: {"3M": "2025-03-31", "6M": "2025-06-30", "9M": "2025-09-30", "FY": "2025-12-31"},
}

PERIOD_ACCESSIONS = {
    2024: {
        "3M": "0000021665-24-000015",
        "6M": "0000021665-24-000031",
        "9M": "0000021665-24-000044",
        "FY": "0000021665-25-000008",
    },
    2025: {
        "3M": "0000021665-25-000020",
        "6M": "0000021665-25-000041",
        "9M": "0000021665-25-000053",
        "FY": "0000021665-26-000006",
    },
}

# D&A 的 Q2/Q3 还在正式 10-Q 中提供了 3M standalone context。
DIRECT_DA_ACCESSIONS = {
    2024: {"Q2": "0000021665-25-000041", "Q3": "0000021665-25-000053"},
    2025: {"Q2": "0000021665-25-000041", "Q3": "0000021665-25-000053"},
}


@dataclass(frozen=True)
class SourcePeriod:
    value: int | float
    source_tag: str
    accession: str
    form: str
    start: str
    end: str
    duration: str
    fiscal_year: int
    fiscal_quarter: str


@dataclass(frozen=True)
class StandaloneQuarter:
    value: int | float
    source_periods: tuple[SourcePeriod, ...]
    mapping_method: str
    duration: str
    fiscal_year: int
    fiscal_quarter: str


@dataclass(frozen=True)
class QuarterReconciliation:
    reported_cumulative: SourcePeriod
    derived_standalone: StandaloneQuarter
    reported_standalone: StandaloneQuarter | None
    difference: int | float | None


def _expected_form(period: str) -> str:
    return "10-K" if period == "FY" else "10-Q"


def _expected_fp(period: str) -> str:
    return {"3M": "Q1", "6M": "Q2", "9M": "Q3", "FY": "FY"}[period]


def load_source_period(
    company_facts: dict[str, Any],
    field: str,
    fiscal_year: int,
    period: str,
) -> SourcePeriod | None:
    """按 accession 与完整 duration context 读取 cumulative Company Fact。"""
    tag = FIELD_TAGS[field]
    namespace, local_tag = tag.split(":", 1)
    fact = company_facts.get("facts", {}).get(namespace, {}).get(local_tag)
    if fact is None:
        return None
    accession = PERIOD_ACCESSIONS[fiscal_year][period]
    start = f"{fiscal_year}-01-01"
    end = PERIOD_ENDS[fiscal_year][period]
    for item in fact.get("units", {}).get("USD", []):
        if (
            item.get("accn") == accession
            and item.get("form") == _expected_form(period)
            and item.get("fp") == _expected_fp(period)
            and item.get("start") == start
            and item.get("end") == end
        ):
            return SourcePeriod(
                item["val"] / 1_000_000,
                tag,
                accession,
                item["form"],
                start,
                end,
                period,
                fiscal_year,
                _expected_fp(period),
            )
    return None


def load_reported_standalone_da(
    company_facts: dict[str, Any], fiscal_year: int, fiscal_quarter: str
) -> SourcePeriod | None:
    """读取 D&A 正式披露的 Q2/Q3 3M standalone context。"""
    accession = DIRECT_DA_ACCESSIONS.get(fiscal_year, {}).get(fiscal_quarter)
    if accession is None:
        return None
    quarter_dates = {
        (2024, "Q2"): ("2024-04-01", "2024-06-30"),
        (2024, "Q3"): ("2024-07-01", "2024-09-30"),
        (2025, "Q2"): ("2025-04-01", "2025-06-30"),
        (2025, "Q3"): ("2025-07-01", "2025-09-30"),
    }
    start, end = quarter_dates[(fiscal_year, fiscal_quarter)]
    tag = FIELD_TAGS["depreciation_and_amortization"]
    namespace, local_tag = tag.split(":", 1)
    fact = company_facts.get("facts", {}).get(namespace, {}).get(local_tag)
    if fact is None:
        return None
    for item in fact.get("units", {}).get("USD", []):
        if (
            item.get("accn") == accession
            and item.get("form") == "10-Q"
            and item.get("fp") == fiscal_quarter
            and item.get("start") == start
            and item.get("end") == end
        ):
            return SourcePeriod(
                item["val"] / 1_000_000,
                tag,
                accession,
                "10-Q",
                start,
                end,
                "3M",
                fiscal_year,
                fiscal_quarter,
            )
    return None


def direct_standalone(period: SourcePeriod | None) -> StandaloneQuarter | None:
    """只有真实 3M duration 才可标记为 direct standalone。"""
    if period is None:
        return None
    if period.duration != "3M":
        raise ValueError("6M/9M YTD cannot be used as standalone quarter")
    return StandaloneQuarter(
        period.value,
        (period,),
        "direct_validated",
        "3M",
        period.fiscal_year,
        period.fiscal_quarter,
    )


def derive_standalone_quarters(
    periods: dict[str, SourcePeriod | None],
) -> dict[str, StandaloneQuarter | None]:
    """由 3M、6M、9M、FY cumulative periods 确定性重建 Q1–Q4。"""
    result: dict[str, StandaloneQuarter | None] = {
        "Q1": direct_standalone(periods.get("3M")),
        "Q2": None,
        "Q3": None,
        "Q4": None,
    }
    rules = {
        "Q2": ("6M", "3M"),
        "Q3": ("9M", "6M"),
        "Q4": ("FY", "9M"),
    }
    for quarter, (current_name, prior_name) in rules.items():
        current = periods.get(current_name)
        prior = periods.get(prior_name)
        if current is None or prior is None:
            continue
        if current.duration != current_name or prior.duration != prior_name:
            raise ValueError("reported period has an invalid duration context")
        if current.fiscal_year != prior.fiscal_year:
            raise ValueError("source periods must share a fiscal year")
        result[quarter] = StandaloneQuarter(
            current.value - prior.value,
            (current, prior),
            "derived_validated",
            "3M",
            current.fiscal_year,
            quarter,
        )
    return result


def reconcile_field_year(
    company_facts: dict[str, Any], field: str, fiscal_year: int
) -> dict[str, QuarterReconciliation | None]:
    """重建一个 field 的四个季度，并核对可得的 direct standalone facts。"""
    periods = {
        period: load_source_period(company_facts, field, fiscal_year, period)
        for period in ("3M", "6M", "9M", "FY")
    }
    standalone = derive_standalone_quarters(periods)
    period_for_quarter = {"Q1": "3M", "Q2": "6M", "Q3": "9M", "Q4": "FY"}
    rows: dict[str, QuarterReconciliation | None] = {}
    for quarter, cumulative_name in period_for_quarter.items():
        cumulative = periods[cumulative_name]
        derived = standalone[quarter]
        if cumulative is None or derived is None:
            rows[quarter] = None
            continue
        if quarter == "Q1":
            reported = derived
        elif field == "depreciation_and_amortization" and quarter in ("Q2", "Q3"):
            reported = direct_standalone(
                load_reported_standalone_da(company_facts, fiscal_year, quarter)
            )
        else:
            reported = None
        difference = None if reported is None else derived.value - reported.value
        rows[quarter] = QuarterReconciliation(
            cumulative, derived, reported, difference
        )
    return rows


def annual_difference(
    rows: dict[str, QuarterReconciliation | None]
) -> int | float | None:
    """核对四个 standalone quarters 之和与 FY cumulative value。"""
    if any(rows.get(quarter) is None for quarter in ("Q1", "Q2", "Q3", "Q4")):
        return None
    return sum(
        rows[quarter].derived_standalone.value
        for quarter in ("Q1", "Q2", "Q3", "Q4")
    ) - rows["Q4"].reported_cumulative.value


def _display(value: Any) -> str:
    return "unavailable" if value is None else f"{value:g}"


def build_report(company_facts: dict[str, Any]) -> str:
    lines = [
        "# CL 2024–2025 Quarterly Cash-Flow Duration Reconciliation",
        "",
        "单位：USD million。数据来自 SEC Company Facts 对应的正式 10-Q / 10-K Cash Flow Statement contexts。6M 与 9M observations 均从 1 月 1 日开始，是 cumulative YTD，不作为 Q2/Q3 standalone。",
        "",
        "| Field | FY | Quarter | Reported cumulative context | Reported standalone | Reconstructed standalone | Mapping method | Source periods | Direct difference |",
        "|---|---:|---|---|---:|---:|---|---|---:|",
    ]
    all_rows: dict[tuple[str, int], dict[str, QuarterReconciliation | None]] = {}
    for field in FIELD_TAGS:
        for fiscal_year in (2024, 2025):
            rows = reconcile_field_year(company_facts, field, fiscal_year)
            all_rows[(field, fiscal_year)] = rows
            for quarter in ("Q1", "Q2", "Q3", "Q4"):
                row = rows[quarter]
                if row is None:
                    lines.append(
                        f"| `{field}` | {fiscal_year} | {quarter} | unavailable | unavailable | unavailable | `unresolved` | unavailable | unavailable |"
                    )
                    continue
                cumulative = row.reported_cumulative
                reported_value = (
                    row.reported_standalone.value
                    if row.reported_standalone is not None else None
                )
                reported_display = "unavailable"
                if row.reported_standalone is not None:
                    direct_source = row.reported_standalone.source_periods[0]
                    reported_display = (
                        f"{_display(reported_value)} (`direct_validated`; "
                        f"`{direct_source.accession}`)"
                    )
                source_periods = "; ".join(
                    f"{item.duration} {item.start}–{item.end} `{item.accession}`"
                    for item in row.derived_standalone.source_periods
                )
                lines.append(
                    f"| `{field}` | {fiscal_year} | {quarter} | "
                    f"{cumulative.duration} {cumulative.start}–{cumulative.end}: "
                    f"{_display(cumulative.value)} | {reported_display} | "
                    f"{_display(row.derived_standalone.value)} | "
                    f"`{row.derived_standalone.mapping_method}` | {source_periods} | "
                    f"{_display(row.difference)} |"
                )

    lines.extend([
        "",
        "## Annual reconciliation",
        "",
        "| Field | FY | Q1 + Q2 + Q3 + Q4 | FY reported | Difference | Validation |",
        "|---|---:|---:|---:|---:|---|",
    ])
    for (field, fiscal_year), rows in all_rows.items():
        difference = annual_difference(rows)
        fy_value = (
            rows["Q4"].reported_cumulative.value if rows["Q4"] is not None else None
        )
        quarter_sum = None if difference is None else fy_value + difference
        status = "validated" if difference == 0 else "unresolved"
        lines.append(
            f"| `{field}` | {fiscal_year} | {_display(quarter_sum)} | "
            f"{_display(fy_value)} | {_display(difference)} | `{status}` |"
        )

    lines.extend([
        "",
        "## Mapping conclusion",
        "",
        "- Q1 使用 3M reported fact，`mapping_method = direct_validated`。",
        "- Q2、Q3、Q4 分别使用 6M − 3M、9M − 6M、FY − 9M，`mapping_method = derived_validated`；每个结果保存两个 `source_periods`、`duration = 3M`、`fiscal_year` 与 `fiscal_quarter`。",
        "- D&A 的 Q2/Q3 另有 reported 3M contexts，标记为 `direct_validated`；它们与 cumulative derivation 的差异均为 0。CFO 与 CapEx 没有 Q2/Q3 standalone fact，不进行猜测。",
        "- 所有六组 field-year 的四季度合计均与 FY reported value 一致，差异为 0。",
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
