"""将 Finding Candidates 归入轻量 deterministic Research Groups。"""

from __future__ import annotations

import argparse
import csv
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Mapping, Sequence

from .finding_candidates import FindingCandidate


RESEARCH_GROUP_METRICS: Mapping[str, tuple[str, ...]] = {
    "earnings_profitability": (
        "diluted_eps_growth",
        "operating_income_growth",
        "gross_margin",
        "operating_margin",
        "net_margin",
    ),
    "cash_conversion": (
        "cfo_to_net_income",
        "cfo_margin",
        "fcf_margin",
        "fcf_growth",
    ),
    "growth": ("revenue_growth",),
    "returns_efficiency": ("roic", "asset_turnover"),
    "leverage_liquidity": (
        "net_debt_to_ebitda",
        "current_ratio",
        "latest_fy_interest_coverage",
    ),
    "valuation": ("pe", "ev_to_ebitda", "ev_to_sales", "fcf_yield"),
}
METRIC_TO_RESEARCH_GROUP = {
    metric: group
    for group, metrics in RESEARCH_GROUP_METRICS.items()
    for metric in metrics
}
RESEARCH_GROUP_CSV_COLUMNS = (
    "research_group",
    "included_metrics",
    "max_severity",
    "finding_count",
    "period",
    "research_status",
)


@dataclass(frozen=True, slots=True)
class FindingResearchGroupMapping:
    """保留一个 finding 到 primary research group 的映射。"""

    metric: str
    signal_type: str
    research_group: str


@dataclass(frozen=True, slots=True)
class ResearchGroup:
    research_group: str
    included_metrics: tuple[str, ...]
    max_severity: str
    finding_count: int
    period: str | None
    research_status: str = "pending"

    def as_dict(self) -> dict:
        row = asdict(self)
        row["included_metrics"] = "|".join(self.included_metrics)
        return row


@dataclass(frozen=True, slots=True)
class ResearchGroupReport:
    groups: tuple[ResearchGroup, ...]
    finding_mappings: tuple[FindingResearchGroupMapping, ...]


def _finding_priority(finding: FindingCandidate) -> tuple:
    return (
        0 if finding.severity == "high" else 1,
        0 if finding.signal_type == "combined" else 1,
        -finding.threshold_multiple,
        finding.metric,
    )


class ResearchGroupEngine:
    """按固定经济主题合并 findings，不推断原因。"""

    def calculate(
        self, findings: Sequence[FindingCandidate]
    ) -> ResearchGroupReport:
        grouped: dict[str, list[FindingCandidate]] = {}
        for finding in findings:
            try:
                group = METRIC_TO_RESEARCH_GROUP[finding.metric]
            except KeyError as error:
                raise ValueError(
                    f"No research group configured for metric: {finding.metric}"
                ) from error
            grouped.setdefault(group, []).append(finding)

        ranked_groups: list[tuple[tuple, ResearchGroup, tuple[FindingResearchGroupMapping, ...]]] = []
        for group_name, group_findings in grouped.items():
            ordered = tuple(sorted(group_findings, key=_finding_priority))
            max_severity = "high" if any(
                finding.severity == "high" for finding in ordered
            ) else "medium"
            periods = [finding.period for finding in ordered if finding.period]
            group = ResearchGroup(
                research_group=group_name,
                included_metrics=tuple(finding.metric for finding in ordered),
                max_severity=max_severity,
                finding_count=len(ordered),
                period=max(periods) if periods else None,
            )
            mappings = tuple(
                FindingResearchGroupMapping(
                    metric=finding.metric,
                    signal_type=finding.signal_type,
                    research_group=group_name,
                )
                for finding in ordered
            )
            group_priority = (
                0 if max_severity == "high" else 1,
                0 if any(finding.signal_type == "combined" for finding in ordered) else 1,
                min(_finding_priority(finding) for finding in ordered),
                group_name,
            )
            ranked_groups.append((group_priority, group, mappings))

        ranked_groups.sort(key=lambda item: item[0])
        return ResearchGroupReport(
            groups=tuple(item[1] for item in ranked_groups),
            finding_mappings=tuple(
                mapping
                for _, _, mappings in ranked_groups
                for mapping in mappings
            ),
        )


def write_research_groups_csv(
    report: ResearchGroupReport, output_path: Path
) -> None:
    """写出非空 Research Groups。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=RESEARCH_GROUP_CSV_COLUMNS)
        writer.writeheader()
        for group in report.groups:
            writer.writerow(group.as_dict())


def _optional_float(value: str) -> float | None:
    return float(value) if value else None


def _optional_int(value: str) -> int | None:
    return int(value) if value else None


def read_findings_csv(path: Path) -> tuple[FindingCandidate, ...]:
    """读取 Finding Candidate sample，供 Research Group stage 使用。"""
    findings: list[FindingCandidate] = []
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            combined = row["signal_type"] == "combined"
            findings.append(
                FindingCandidate(
                    metric=row["metric"],
                    signal_type=row["signal_type"],
                    current_value=float(row["current_value"]),
                    reference_value=(
                        None if combined else _optional_float(row["reference_value"])
                    ),
                    absolute_difference=(
                        None if combined else _optional_float(row["absolute_difference"])
                    ),
                    relative_difference=(
                        None if combined else _optional_float(row["relative_difference"])
                    ),
                    severity=row["severity"],
                    peer_count=_optional_int(row["peer_count"]),
                    period=row["period"] or None,
                    status=row["status"],
                    historical_reference_value=_optional_float(
                        row["historical_reference_value"]
                    ),
                    peer_reference_value=_optional_float(row["peer_reference_value"]),
                    historical_absolute_difference=_optional_float(
                        row["historical_absolute_difference"]
                    ),
                    historical_relative_difference=_optional_float(
                        row["historical_relative_difference"]
                    ),
                    peer_absolute_difference=_optional_float(
                        row["peer_absolute_difference"]
                    ),
                    peer_relative_difference=_optional_float(
                        row["peer_relative_difference"]
                    ),
                    threshold_multiple=float(row["threshold_multiple"]),
                )
            )
    return tuple(findings)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate V1 deterministic research groups")
    parser.add_argument("findings", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    return parser


def main() -> None:
    args = _parser().parse_args()
    report = ResearchGroupEngine().calculate(read_findings_csv(args.findings))
    write_research_groups_csv(report, args.output)
    print(f"research_groups={len(report.groups)}")
    print(f"finding_mappings={len(report.finding_mappings)}")


if __name__ == "__main__":
    main()
