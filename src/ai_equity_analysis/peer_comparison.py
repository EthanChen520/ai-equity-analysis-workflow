"""V1 Core Peer Comparison Engine 与 sample CLI。"""

from __future__ import annotations

import argparse
import csv
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path
from statistics import median
from typing import Sequence

from .ingestion import FinancialDataIngestion
from .metric_engine import FinancialMetricEngine, MetricReport, MetricResult
from .metric_formulas import HISTORICAL_METRICS, VALUATION_METRICS
from .records import normalize_ticker


CORE_PEER_GROUP = ("CL", "PG", "CHD", "KVUE")
SUBJECT_TICKER = "CL"
PEER_TICKERS = ("PG", "CHD", "KVUE")
TTM_COMPARISON_METRICS = tuple(
    name for name in HISTORICAL_METRICS if name != "interest_coverage"
) + VALUATION_METRICS
LATEST_FY_INTEREST_METRIC = "latest_fy_interest_coverage"
COMPARISON_METRICS = (*TTM_COMPARISON_METRICS, LATEST_FY_INTEREST_METRIC)
PEER_CSV_COLUMNS = (
    "ticker",
    "metric",
    "value",
    "status",
    "metric_period",
    "frequency",
    "target_market_date",
    "actual_market_date",
    "peer_median",
    "peer_count",
    "cl_vs_peer_median",
    "rank",
    "percentile",
    "note",
)


@dataclass(frozen=True, slots=True)
class PeerComparisonRow:
    """一家公司在一个 peer metric 上的 deterministic comparison。"""

    ticker: str
    metric: str
    value: float | None
    status: str
    metric_period: str | None
    frequency: str
    target_market_date: str
    actual_market_date: str | None
    peer_median: float | None
    peer_count: int
    cl_vs_peer_median: float | None
    rank: float | None
    percentile: float | None
    note: str | None = None

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class PeerComparisonReport:
    subject_ticker: str
    peer_tickers: tuple[str, ...]
    target_market_date: str
    rows: tuple[PeerComparisonRow, ...]


def _latest_result(
    report: MetricReport,
    *,
    name: str,
    frequency: str,
    available_only: bool = False,
) -> MetricResult | None:
    candidates = [
        result
        for result in report.results
        if result.name == name
        and result.frequency == frequency
        and (not available_only or result.status == "available")
    ]
    return max(candidates, key=lambda result: result.period or "") if candidates else None


def _average_rank_descending(value: float, values: Sequence[float]) -> float:
    """按数值降序计算 tie-aware average rank；该 rank 不表达 good/bad。"""
    greater = sum(candidate > value for candidate in values)
    equal = sum(candidate == value for candidate in values)
    return greater + (equal + 1) / 2.0


class CorePeerComparisonEngine:
    """比较 subject 与已确定 core peers 的 latest TTM/current metrics。"""

    def calculate(
        self,
        reports: Sequence[MetricReport],
        *,
        target_market_date: str,
        subject_ticker: str = SUBJECT_TICKER,
        peer_tickers: Sequence[str] = PEER_TICKERS,
    ) -> PeerComparisonReport:
        date.fromisoformat(target_market_date)
        subject = normalize_ticker(subject_ticker)
        peers = tuple(dict.fromkeys(normalize_ticker(ticker) for ticker in peer_tickers))
        if subject in peers:
            raise ValueError("Subject ticker cannot be included in peer median")
        indexed = {report.ticker: report for report in reports}
        tickers = (subject, *peers)
        observations: dict[str, dict[str, MetricResult | None]] = {}
        market_dates: dict[str, str | None] = {}

        for ticker in tickers:
            report = indexed.get(ticker, MetricReport(ticker, ()))
            observations[ticker] = {
                name: _latest_result(
                    report,
                    name=name,
                    frequency="current" if name in VALUATION_METRICS else "ttm",
                )
                for name in TTM_COMPARISON_METRICS
            }
            latest_fy_interest = _latest_result(
                report,
                name="interest_coverage",
                frequency="annual",
                available_only=True,
            )
            if latest_fy_interest is None:
                latest_fy_interest = _latest_result(
                    report, name="interest_coverage", frequency="annual"
                )
            observations[ticker][LATEST_FY_INTEREST_METRIC] = latest_fy_interest
            market_result = next(
                (
                    observations[ticker][name]
                    for name in VALUATION_METRICS
                    if observations[ticker][name] is not None
                ),
                None,
            )
            market_dates[ticker] = market_result.period if market_result else None

        rows: list[PeerComparisonRow] = []
        for metric in COMPARISON_METRICS:
            peer_values = [
                float(result.value)
                for ticker in peers
                if (result := observations[ticker][metric]) is not None
                and result.status == "available"
                and result.value is not None
            ]
            peer_median = float(median(peer_values)) if peer_values else None
            all_values = [
                float(result.value)
                for ticker in tickers
                if (result := observations[ticker][metric]) is not None
                and result.status == "available"
                and result.value is not None
            ]
            subject_result = observations[subject][metric]
            subject_value = (
                float(subject_result.value)
                if subject_result is not None
                and subject_result.status == "available"
                and subject_result.value is not None
                else None
            )
            cl_delta = (
                subject_value - peer_median
                if subject_value is not None and peer_median is not None
                else None
            )
            for ticker in tickers:
                result = observations[ticker][metric]
                value = (
                    float(result.value)
                    if result is not None
                    and result.status == "available"
                    and result.value is not None
                    else None
                )
                rank = (
                    _average_rank_descending(value, all_values)
                    if value is not None and all_values
                    else None
                )
                percentile = (
                    100.0
                    if rank is not None and len(all_values) == 1
                    else (
                        (len(all_values) - rank) / (len(all_values) - 1) * 100.0
                        if rank is not None and len(all_values) > 1
                        else None
                    )
                )
                rows.append(
                    PeerComparisonRow(
                        ticker=ticker,
                        metric=metric,
                        value=value,
                        status=result.status if result is not None else "unavailable",
                        metric_period=result.period if result is not None else None,
                        frequency=(
                            "latest_fy"
                            if metric == LATEST_FY_INTEREST_METRIC
                            else ("current" if metric in VALUATION_METRICS else "ttm")
                        ),
                        target_market_date=target_market_date,
                        actual_market_date=market_dates[ticker],
                        peer_median=peer_median,
                        peer_count=len(peer_values),
                        cl_vs_peer_median=cl_delta if ticker == subject else None,
                        rank=rank,
                        percentile=percentile,
                        note=result.note if result is not None else "metric unavailable",
                    )
                )
        return PeerComparisonReport(subject, peers, target_market_date, tuple(rows))


def write_peer_comparison_csv(report: PeerComparisonReport, output_path: Path) -> None:
    """写出便于人工审核的 Core Peer Comparison sample。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=PEER_CSV_COLUMNS)
        writer.writeheader()
        for row in report.rows:
            writer.writerow(row.as_dict())


def _parser() -> argparse.ArgumentParser:
    today = date.today()
    parser = argparse.ArgumentParser(description="Calculate V1 core peer comparison")
    parser.add_argument("--tickers", nargs="+", default=list(CORE_PEER_GROUP))
    parser.add_argument("--subject", default=SUBJECT_TICKER)
    parser.add_argument("--start-year", type=int, default=today.year - 2)
    parser.add_argument("--end-year", type=int, default=today.year - 1)
    parser.add_argument("--market-date", default=today.isoformat())
    parser.add_argument("--price-lookback-days", type=int, default=45)
    parser.add_argument("--output", type=Path)
    return parser


def main() -> None:
    args = _parser().parse_args()
    tickers = tuple(dict.fromkeys(normalize_ticker(ticker) for ticker in args.tickers))
    subject = normalize_ticker(args.subject)
    peers = tuple(ticker for ticker in tickers if ticker != subject)
    market_date = date.fromisoformat(args.market_date)
    ingestion_end_year = max(args.end_year, market_date.year)
    records = FinancialDataIngestion.from_env().fetch_many(
        tickers,
        start_year=args.start_year - 1,
        end_year=ingestion_end_year,
        price_start=(market_date - timedelta(days=args.price_lookback_days)).isoformat(),
        price_end=market_date.isoformat(),
    )
    metric_reports = FinancialMetricEngine().calculate_many(
        records,
        tickers=tickers,
        annual_start_year=args.start_year,
        annual_end_year=args.end_year,
        target_market_date=market_date.isoformat(),
    )
    comparison = CorePeerComparisonEngine().calculate(
        metric_reports,
        target_market_date=market_date.isoformat(),
        subject_ticker=subject,
        peer_tickers=peers,
    )
    if args.output:
        write_peer_comparison_csv(comparison, args.output)
    counts: dict[str, int] = {}
    for row in comparison.rows:
        key = f"{row.ticker}:{row.status}"
        counts[key] = counts.get(key, 0) + 1
    print(f"tickers={len(tickers)}")
    print(f"metrics={len(COMPARISON_METRICS)}")
    print(f"rows={len(comparison.rows)}")
    for key in sorted(counts):
        print(f"{key}={counts[key]}")


if __name__ == "__main__":
    main()
