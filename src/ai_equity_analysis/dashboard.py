"""Dashboard artifact adapters；不执行 production financial calculations。"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence


PERCENT_METRICS = frozenset(
    {
        "revenue_growth",
        "operating_income_growth",
        "diluted_eps_growth",
        "fcf_growth",
        "gross_margin",
        "operating_margin",
        "net_margin",
        "roic",
        "cfo_margin",
        "fcf_margin",
        "fcf_yield",
    }
)
MULTIPLE_METRICS = frozenset(
    {
        "net_debt_to_ebitda",
        "cfo_to_net_income",
        "current_ratio",
        "asset_turnover",
        "pe",
        "ev_to_ebitda",
        "ev_to_sales",
        "latest_fy_interest_coverage",
    }
)
CURRENCY_METRICS = frozenset({"revenue", "fcf", "market_cap", "enterprise_value"})
METRIC_LABELS = {
    "revenue": "Revenue",
    "revenue_growth": "Revenue Growth",
    "operating_income_growth": "Operating Income Growth",
    "diluted_eps_growth": "Diluted EPS Growth",
    "fcf_growth": "FCF Growth",
    "gross_margin": "Gross Margin",
    "operating_margin": "Operating Margin",
    "net_margin": "Net Margin",
    "roic": "ROIC",
    "fcf": "Free Cash Flow",
    "cfo_to_net_income": "CFO / Net Income",
    "net_debt_to_ebitda": "Net Debt / EBITDA",
    "current_ratio": "Current Ratio",
    "asset_turnover": "Asset Turnover",
    "pe": "P/E",
    "ev_to_ebitda": "EV / EBITDA",
    "ev_to_sales": "EV / Sales",
    "fcf_yield": "FCF Yield",
}

HUMAN_REVIEW_ITEMS = (
    "Peer-relative explanation lacks peer evidence",
    "Cash conversion has insufficient direct evidence",
    "Beta and WACC assumptions require analyst review",
    "DCF lease treatment remains incomplete",
    "One-time items require normalization judgment",
    "Final valuation and investment judgment remains human-owned",
)

RESEARCH_VALIDATION_CONFIG: Mapping[str, Mapping[str, Any]] = {
    "earnings_profitability": {
        "label": "Earnings & Profitability",
        "status": "AI VALIDATION RESULT / HUMAN-REVIEWED",
        "drivers": (
            {
                "driver": "FY2025 goodwill and intangible impairment charges reduced reported earnings.",
                "confidence": "high",
                "keywords": ("impairment charges",),
            },
            {
                "driver": "Strategic Growth and Productivity Program charges reduced reported operating profit and net income.",
                "confidence": "high",
                "keywords": ("strategic growth and productivity program",),
            },
            {
                "driver": "Raw and packaging material pressure was partly offset by productivity, pricing and mix.",
                "confidence": "medium",
                "keywords": ("raw and packaging", "raw material"),
            },
        ),
    },
    "growth": {
        "label": "Growth",
        "status": "AI VALIDATION RESULT / HUMAN-REVIEWED",
        "drivers": (
            {
                "driver": "Foreign exchange shifted from a headwind toward a tailwind in the latest reporting quarters.",
                "confidence": "medium",
                "keywords": ("positive foreign exchange",),
            },
            {
                "driver": "Net selling price increases contributed to reported sales growth.",
                "confidence": "medium",
                "keywords": ("net selling price increases",),
            },
            {
                "driver": "Worldwide volume growth improved sequentially and supported the latest growth finding.",
                "confidence": "medium",
                "keywords": ("volume growth improving sequentially",),
            },
        ),
    },
    "cash_conversion": {
        "label": "Cash Conversion",
        "status": "HUMAN REVIEW REQUIRED",
        "drivers": (),
        "limitation": "Insufficient direct evidence — Human Review required",
    },
}


@dataclass(slots=True)
class DashboardArtifacts:
    """Dashboard 所需 artifacts 与显式 loading issues。"""

    financial_rows: list[dict[str, str]] = field(default_factory=list)
    metric_rows: list[dict[str, str]] = field(default_factory=list)
    peer_rows: list[dict[str, str]] = field(default_factory=list)
    finding_rows: list[dict[str, str]] = field(default_factory=list)
    research_packages: dict[str, dict[str, Any]] = field(default_factory=dict)
    dcf: dict[str, Any] | None = None
    issues: list[str] = field(default_factory=list)


def _read_csv(path: Path, label: str, issues: list[str]) -> list[dict[str, str]]:
    if not path.exists():
        issues.append(f"Missing {label} artifact: {path}")
        return []
    try:
        with path.open(newline="", encoding="utf-8") as handle:
            return list(csv.DictReader(handle))
    except (OSError, csv.Error, UnicodeError) as exc:
        issues.append(f"Cannot load {label} artifact: {path} ({exc})")
        return []


def _read_json(path: Path, label: str, issues: list[str]) -> dict[str, Any] | None:
    if not path.exists():
        issues.append(f"Missing {label} artifact: {path}")
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        issues.append(f"Cannot load {label} artifact: {path} ({exc})")
        return None
    if not isinstance(payload, dict):
        issues.append(f"Invalid {label} artifact root: {path}")
        return None
    return payload


def load_dashboard_artifacts(output_dir: Path) -> DashboardArtifacts:
    """只读取既有 artifacts；缺失时返回可展示的明确 issue。"""
    artifacts = DashboardArtifacts()
    if not output_dir.exists():
        artifacts.issues.append(f"Artifact directory does not exist: {output_dir}")
        return artifacts
    artifacts.financial_rows = _read_csv(
        output_dir / "CL_FINANCIAL_DATA_SAMPLE.csv", "financial data", artifacts.issues
    )
    artifacts.metric_rows = _read_csv(
        output_dir / "CL_METRIC_SAMPLE.csv", "metric", artifacts.issues
    )
    artifacts.peer_rows = _read_csv(
        output_dir / "CL_PEER_COMPARISON_SAMPLE.csv", "peer comparison", artifacts.issues
    )
    artifacts.finding_rows = _read_csv(
        output_dir / "CL_FINDING_CANDIDATES_SAMPLE.csv", "finding", artifacts.issues
    )
    artifacts.dcf = _read_json(
        output_dir / "CL_DCF_SAMPLE.json", "DCF", artifacts.issues
    )
    for group in RESEARCH_VALIDATION_CONFIG:
        filename = f"CL_{group.upper()}_RESEARCH.json"
        payload = _read_json(
            output_dir / "research" / filename,
            f"{group} research",
            artifacts.issues,
        )
        if payload is not None:
            artifacts.research_packages[group] = payload
    return artifacts


def optional_float(value: Any) -> float | None:
    if value in {None, ""}:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def metric_label(metric: str) -> str:
    return METRIC_LABELS.get(metric, metric.replace("_", " ").title())


def format_metric(metric: str, value: Any, status: str = "available") -> str:
    """统一展示格式；不改变 underlying value。"""
    parsed = optional_float(value)
    if status not in {"available", "derived", "assumed_zero"} or parsed is None:
        return "Unavailable"
    if metric in PERCENT_METRICS:
        return f"{parsed:.1%}"
    if metric in MULTIPLE_METRICS:
        return f"{parsed:.2f}x"
    if metric in CURRENCY_METRICS:
        magnitude = abs(parsed)
        if magnitude >= 1_000_000_000:
            return f"${parsed / 1_000_000_000:.2f}bn"
        if magnitude >= 1_000_000:
            return f"${parsed / 1_000_000:.1f}m"
        return f"${parsed:,.0f}"
    return f"{parsed:,.2f}"


def latest_metric(
    rows: Sequence[Mapping[str, str]], metric: str
) -> Mapping[str, str] | None:
    candidates = [
        row
        for row in rows
        if row.get("name") == metric and row.get("status") == "available"
    ]
    if not candidates:
        return None
    frequency_order = {"annual": 0, "ttm": 1, "current": 2}
    return max(
        candidates,
        key=lambda row: (
            frequency_order.get(row.get("frequency", ""), -1),
            row.get("period", ""),
        ),
    )


def historical_metric_rows(
    rows: Sequence[Mapping[str, str]], metrics: Sequence[str]
) -> list[dict[str, Any]]:
    """生成 chart/table view rows，不重算 metric。"""
    output: list[dict[str, Any]] = []
    allowed = set(metrics)
    for row in rows:
        if (
            row.get("name") in allowed
            and row.get("status") == "available"
            and row.get("frequency") in {"annual", "ttm"}
        ):
            value = optional_float(row.get("value"))
            if value is not None:
                output.append(
                    {
                        "period": row.get("period", ""),
                        "frequency": row.get("frequency", ""),
                        "metric": row.get("name", ""),
                        "label": metric_label(row.get("name", "")),
                        "value": value,
                    }
                )
    return sorted(output, key=lambda item: (item["period"], item["metric"]))


def financial_series(
    rows: Sequence[Mapping[str, str]], field_name: str
) -> list[dict[str, Any]]:
    output = []
    for row in rows:
        if (
            row.get("ticker") == "CL"
            and row.get("field") == field_name
            and row.get("frequency") == "annual"
            and row.get("status") in {"available", "derived"}
        ):
            value = optional_float(row.get("value"))
            if value is not None:
                output.append(
                    {
                        "period": row.get("period", ""),
                        "metric": metric_label(field_name),
                        "value": value,
                    }
                )
    return sorted(output, key=lambda item: item["period"])


def transform_finding_cards(
    rows: Sequence[Mapping[str, str]],
) -> list[dict[str, Any]]:
    signal_order = {"combined": 0, "historical_change": 1, "peer_deviation": 1}
    severity_order = {"high": 0, "medium": 1}
    cards: list[dict[str, Any]] = []
    for row in rows:
        metric = row.get("metric", "")
        status = row.get("status", "")
        historical_reference = optional_float(row.get("historical_reference_value"))
        peer_reference = optional_float(row.get("peer_reference_value"))
        generic_reference = optional_float(row.get("reference_value"))
        cards.append(
            {
                "metric": metric,
                "label": metric_label(metric),
                "signal_type": row.get("signal_type", ""),
                "severity": row.get("severity", ""),
                "period": row.get("period", ""),
                "current_value": format_metric(metric, row.get("current_value"), status),
                "historical_reference": (
                    format_metric(metric, historical_reference)
                    if historical_reference is not None
                    else None
                ),
                "peer_reference": (
                    format_metric(metric, peer_reference)
                    if peer_reference is not None
                    else None
                ),
                "reference_value": (
                    format_metric(metric, generic_reference)
                    if generic_reference is not None
                    else None
                ),
                "historical_difference": optional_float(
                    row.get("historical_absolute_difference")
                ),
                "peer_difference": optional_float(row.get("peer_absolute_difference")),
                "absolute_difference": optional_float(row.get("absolute_difference")),
                "peer_count": int(float(row.get("peer_count") or 0)),
                "status": status,
            }
        )
    return sorted(
        cards,
        key=lambda card: (
            signal_order.get(card["signal_type"], 2),
            severity_order.get(card["severity"], 2),
            card["metric"],
        ),
    )


def _matching_evidence(
    evidence: Sequence[Mapping[str, Any]], keywords: Sequence[str]
) -> Mapping[str, Any] | None:
    matches = []
    for item in evidence:
        text = f"{item.get('evidence_summary', '')} {item.get('evidence_text', '')}".lower()
        if any(keyword.lower() in text for keyword in keywords):
            matches.append(item)
    return max(
        matches,
        key=lambda item: (str(item.get("source_date", "")), str(item.get("evidence_id", ""))),
        default=None,
    )


def build_research_validation(
    packages: Mapping[str, Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """映射 human-reviewed validation content，不伪造 live LLM output。"""
    results: list[dict[str, Any]] = []
    for group, config in RESEARCH_VALIDATION_CONFIG.items():
        package = packages.get(group, {})
        evidence = package.get("evidence", [])
        findings = package.get("findings", [])
        drivers = []
        for item in config.get("drivers", ()):
            matched = _matching_evidence(evidence, item["keywords"])
            drivers.append(
                {
                    "driver": item["driver"],
                    "confidence": item["confidence"],
                    "evidence": matched,
                }
            )
        results.append(
            {
                "research_group": group,
                "label": config["label"],
                "validation_label": config["status"],
                "package_status": package.get("research_status", "artifact_missing"),
                "findings": findings,
                "drivers": drivers,
                "limitation": config.get("limitation"),
                "evidence_count": len(evidence),
            }
        )
    return results


def dcf_scenario_view(dcf: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    if not dcf:
        return []
    output = []
    for item in dcf.get("scenarios", []):
        output.append(
            {
                "scenario": str(item.get("scenario", "")).title(),
                "implied_value": optional_float(item.get("implied_value_per_share")),
                "implied_value_label": (
                    f"${float(item['implied_value_per_share']):.2f}"
                    if optional_float(item.get("implied_value_per_share")) is not None
                    else "Unavailable"
                ),
                "upside_downside": optional_float(item.get("upside_downside")),
                "upside_downside_label": (
                    f"{float(item['upside_downside']):+.1%}"
                    if optional_float(item.get("upside_downside")) is not None
                    else "Unavailable"
                ),
                "terminal_value_concentration": optional_float(
                    item.get("terminal_value_concentration")
                ),
            }
        )
    return output

