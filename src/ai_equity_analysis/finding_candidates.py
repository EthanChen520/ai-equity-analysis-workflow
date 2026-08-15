"""V1 deterministic Anomaly Detection / Finding Candidate Engine。"""

from __future__ import annotations

import argparse
import csv
import math
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Mapping, Sequence

from .ingestion import FinancialDataIngestion
from .metric_engine import FinancialMetricEngine, MetricResult
from .peer_comparison import (
    CORE_PEER_GROUP,
    PEER_TICKERS,
    CorePeerComparisonEngine,
    PeerComparisonReport,
)
from .records import normalize_ticker


@dataclass(frozen=True, slots=True)
class ThresholdRule:
    """一个集中配置的 business-materiality threshold。"""

    comparison: str
    medium: float
    high: float


HISTORICAL_THRESHOLDS: Mapping[str, ThresholdRule] = {
    "revenue_growth": ThresholdRule("absolute", 0.05, 0.10),
    "operating_income_growth": ThresholdRule("absolute", 0.05, 0.10),
    "diluted_eps_growth": ThresholdRule("absolute", 0.05, 0.10),
    "fcf_growth": ThresholdRule("absolute", 0.15, 0.30),
    "gross_margin": ThresholdRule("absolute", 0.02, 0.05),
    "operating_margin": ThresholdRule("absolute", 0.02, 0.05),
    "net_margin": ThresholdRule("absolute", 0.02, 0.05),
    "roic": ThresholdRule("absolute", 0.05, 0.10),
    "cfo_margin": ThresholdRule("absolute", 0.02, 0.05),
    "fcf_margin": ThresholdRule("absolute", 0.02, 0.05),
    "cfo_to_net_income": ThresholdRule("relative", 0.25, 0.50),
    "net_debt_to_ebitda": ThresholdRule("absolute", 0.50, 1.00),
    "current_ratio": ThresholdRule("relative", 0.15, 0.30),
    "asset_turnover": ThresholdRule("relative", 0.10, 0.20),
}

PEER_PERCENTAGE_POINT_METRICS = frozenset(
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
    }
)
PEER_RATIO_METRICS = frozenset(
    {
        "cfo_to_net_income",
        "net_debt_to_ebitda",
        "current_ratio",
        "asset_turnover",
        "pe",
        "ev_to_ebitda",
        "ev_to_sales",
        "fcf_yield",
        "latest_fy_interest_coverage",
    }
)
PEER_THRESHOLDS: Mapping[str, ThresholdRule] = {
    **{
        name: ThresholdRule("absolute", 0.02, 0.05)
        for name in PEER_PERCENTAGE_POINT_METRICS
    },
    **{
        name: ThresholdRule("relative", 0.15, 0.30)
        for name in PEER_RATIO_METRICS
    },
}

FINDING_CSV_COLUMNS = (
    "metric",
    "signal_type",
    "current_value",
    "reference_value",
    "absolute_difference",
    "relative_difference",
    "severity",
    "peer_count",
    "period",
    "status",
    "historical_reference_value",
    "peer_reference_value",
    "historical_absolute_difference",
    "historical_relative_difference",
    "peer_absolute_difference",
    "peer_relative_difference",
    "threshold_multiple",
)


@dataclass(frozen=True, slots=True)
class Signal:
    metric: str
    signal_type: str
    current_value: float
    reference_value: float
    absolute_difference: float
    relative_difference: float | None
    severity: str
    peer_count: int | None
    period: str | None
    threshold_multiple: float


@dataclass(frozen=True, slots=True)
class FindingCandidate:
    """只描述 WHAT 的 deterministic finding candidate。"""

    metric: str
    signal_type: str
    current_value: float
    reference_value: float
    absolute_difference: float
    relative_difference: float | None
    severity: str
    peer_count: int | None
    period: str | None
    status: str = "available"
    historical_reference_value: float | None = None
    peer_reference_value: float | None = None
    historical_absolute_difference: float | None = None
    historical_relative_difference: float | None = None
    peer_absolute_difference: float | None = None
    peer_relative_difference: float | None = None
    threshold_multiple: float = 0.0

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class FindingReport:
    ticker: str
    findings: tuple[FindingCandidate, ...]
    evaluated_metrics: tuple[str, ...]


def _severity(measure: float, rule: ThresholdRule) -> str | None:
    magnitude = abs(measure)
    if magnitude > rule.high or math.isclose(magnitude, rule.high, abs_tol=1e-12):
        return "high"
    if magnitude > rule.medium or math.isclose(magnitude, rule.medium, abs_tol=1e-12):
        return "medium"
    return None


def _signal(
    *,
    metric: str,
    signal_type: str,
    current_value: float,
    reference_value: float,
    rule: ThresholdRule,
    peer_count: int | None,
    period: str | None,
) -> Signal | None:
    absolute_difference = current_value - reference_value
    relative_difference = (
        current_value / reference_value - 1.0 if reference_value != 0 else None
    )
    if rule.comparison == "relative":
        if relative_difference is None:
            return None
        measure = relative_difference
    else:
        measure = absolute_difference
    severity = _severity(measure, rule)
    if severity is None:
        return None
    return Signal(
        metric=metric,
        signal_type=signal_type,
        current_value=current_value,
        reference_value=reference_value,
        absolute_difference=absolute_difference,
        relative_difference=relative_difference,
        severity=severity,
        peer_count=peer_count,
        period=period,
        threshold_multiple=abs(measure) / rule.medium,
    )


class FindingCandidateEngine:
    """从同比 TTM metrics 与 current peer comparison 筛选 candidates。"""

    def calculate(
        self,
        *,
        ticker: str,
        ttm_history: Sequence[MetricResult],
        peer_comparison: PeerComparisonReport,
    ) -> FindingReport:
        normalized_ticker = normalize_ticker(ticker)
        historical = self._historical_signals(ttm_history, normalized_ticker)
        peer = self._peer_signals(peer_comparison, normalized_ticker)
        metrics = tuple(sorted(set(HISTORICAL_THRESHOLDS) | set(PEER_THRESHOLDS)))
        findings: list[FindingCandidate] = []
        for metric in metrics:
            historical_signal = historical.get(metric)
            peer_signal = peer.get(metric)
            if historical_signal and peer_signal:
                findings.append(self._combined(historical_signal, peer_signal))
            elif historical_signal:
                findings.append(self._single(historical_signal))
            elif peer_signal:
                findings.append(self._single(peer_signal))
        findings.sort(key=self._sort_key)
        return FindingReport(normalized_ticker, tuple(findings), metrics)

    @staticmethod
    def _historical_signals(
        results: Sequence[MetricResult], ticker: str
    ) -> dict[str, Signal]:
        signals: dict[str, Signal] = {}
        periods = sorted(
            {
                result.period
                for result in results
                if result.ticker == ticker
                and result.frequency == "ttm"
                and result.period is not None
            },
            reverse=True,
        )
        if len(periods) < 2:
            return signals
        latest_period, prior_year_period = periods[:2]
        day_gap = (
            date.fromisoformat(latest_period) - date.fromisoformat(prior_year_period)
        ).days
        if not 330 <= day_gap <= 400:
            return signals
        for metric, rule in HISTORICAL_THRESHOLDS.items():
            indexed = {
                result.period: result
                for result in results
                if result.ticker == ticker
                and result.name == metric
                and result.frequency == "ttm"
                and result.period in {latest_period, prior_year_period}
            }
            latest = indexed.get(latest_period)
            prior_year = indexed.get(prior_year_period)
            if (
                latest is None
                or prior_year is None
                or latest.status != "available"
                or prior_year.status != "available"
                or latest.value is None
                or prior_year.value is None
            ):
                continue
            signal = _signal(
                metric=metric,
                signal_type="historical_change",
                current_value=float(latest.value),
                reference_value=float(prior_year.value),
                rule=rule,
                peer_count=None,
                period=latest.period,
            )
            if signal:
                signals[metric] = signal
        return signals

    @staticmethod
    def _peer_signals(
        report: PeerComparisonReport, ticker: str
    ) -> dict[str, Signal]:
        signals: dict[str, Signal] = {}
        for row in report.rows:
            if (
                row.ticker != ticker
                or row.metric not in PEER_THRESHOLDS
                or row.status != "available"
                or row.value is None
                or row.peer_median is None
                or row.peer_count < 2
            ):
                continue
            signal = _signal(
                metric=row.metric,
                signal_type="peer_deviation",
                current_value=float(row.value),
                reference_value=float(row.peer_median),
                rule=PEER_THRESHOLDS[row.metric],
                peer_count=row.peer_count,
                period=row.metric_period,
            )
            if signal:
                signals[row.metric] = signal
        return signals

    @staticmethod
    def _single(signal: Signal) -> FindingCandidate:
        historical = signal.signal_type == "historical_change"
        return FindingCandidate(
            metric=signal.metric,
            signal_type=signal.signal_type,
            current_value=signal.current_value,
            reference_value=signal.reference_value,
            absolute_difference=signal.absolute_difference,
            relative_difference=signal.relative_difference,
            severity=signal.severity,
            peer_count=signal.peer_count,
            period=signal.period,
            historical_reference_value=signal.reference_value if historical else None,
            peer_reference_value=signal.reference_value if not historical else None,
            historical_absolute_difference=(signal.absolute_difference if historical else None),
            historical_relative_difference=(signal.relative_difference if historical else None),
            peer_absolute_difference=(signal.absolute_difference if not historical else None),
            peer_relative_difference=(signal.relative_difference if not historical else None),
            threshold_multiple=signal.threshold_multiple,
        )

    @staticmethod
    def _combined(historical: Signal, peer: Signal) -> FindingCandidate:
        severity = "high" if "high" in {historical.severity, peer.severity} else "medium"
        primary = max(
            (historical, peer),
            key=lambda signal: (signal.severity == "high", signal.threshold_multiple),
        )
        return FindingCandidate(
            metric=historical.metric,
            signal_type="combined",
            current_value=historical.current_value,
            reference_value=primary.reference_value,
            absolute_difference=primary.absolute_difference,
            relative_difference=primary.relative_difference,
            severity=severity,
            peer_count=peer.peer_count,
            period=historical.period,
            historical_reference_value=historical.reference_value,
            peer_reference_value=peer.reference_value,
            historical_absolute_difference=historical.absolute_difference,
            historical_relative_difference=historical.relative_difference,
            peer_absolute_difference=peer.absolute_difference,
            peer_relative_difference=peer.relative_difference,
            threshold_multiple=max(historical.threshold_multiple, peer.threshold_multiple),
        )

    @staticmethod
    def _sort_key(finding: FindingCandidate) -> tuple:
        return (
            0 if finding.signal_type == "combined" else 1,
            0 if finding.severity == "high" else 1,
            -finding.threshold_multiple,
            finding.metric,
        )


def write_findings_csv(report: FindingReport, output_path: Path) -> None:
    """写出 deterministic Finding Candidates sample。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FINDING_CSV_COLUMNS)
        writer.writeheader()
        for finding in report.findings:
            writer.writerow(finding.as_dict())


def _parser() -> argparse.ArgumentParser:
    today = date.today()
    parser = argparse.ArgumentParser(description="Generate V1 deterministic finding candidates")
    parser.add_argument("--ticker", default="CL")
    parser.add_argument("--market-date", default=today.isoformat())
    parser.add_argument("--price-lookback-days", type=int, default=45)
    parser.add_argument("--output", type=Path)
    return parser


def main() -> None:
    args = _parser().parse_args()
    ticker = normalize_ticker(args.ticker)
    if ticker != CORE_PEER_GROUP[0]:
        raise ValueError("V1 finding sample is configured for the locked CL Core Peer Group")
    market_date = date.fromisoformat(args.market_date)
    records = FinancialDataIngestion.from_env().fetch_many(
        CORE_PEER_GROUP,
        start_year=market_date.year - 4,
        end_year=market_date.year,
        price_start=(market_date - timedelta(days=args.price_lookback_days)).isoformat(),
        price_end=market_date.isoformat(),
    )
    metric_engine = FinancialMetricEngine()
    reports = metric_engine.calculate_many(
        records,
        tickers=CORE_PEER_GROUP,
        annual_start_year=market_date.year - 2,
        annual_end_year=market_date.year - 1,
        target_market_date=market_date.isoformat(),
    )
    peer_comparison = CorePeerComparisonEngine().calculate(
        reports,
        target_market_date=market_date.isoformat(),
        subject_ticker=ticker,
        peer_tickers=PEER_TICKERS,
    )
    ttm_history = metric_engine.calculate_ttm_history(records, ticker=ticker)
    finding_report = FindingCandidateEngine().calculate(
        ticker=ticker,
        ttm_history=ttm_history,
        peer_comparison=peer_comparison,
    )
    if args.output:
        write_findings_csv(finding_report, args.output)
    counts: dict[str, int] = {}
    for finding in finding_report.findings:
        for key in (finding.signal_type, finding.severity):
            counts[key] = counts.get(key, 0) + 1
    print(f"findings={len(finding_report.findings)}")
    for key in sorted(counts):
        print(f"{key}={counts[key]}")


if __name__ == "__main__":
    main()
