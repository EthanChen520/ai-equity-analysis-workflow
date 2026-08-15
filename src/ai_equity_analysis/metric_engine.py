"""V1 Financial Metric Engine、TTM construction 与 sample CLI。"""

from __future__ import annotations

import argparse
import csv
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Iterable, Mapping, Sequence

from .ingestion import FinancialDataIngestion
from .metric_formulas import (
    CORE_METRICS,
    DERIVED_FUNDAMENTALS,
    HISTORICAL_METRICS,
    Calculation,
    derived_fundamentals,
    period_metrics,
    valuation_metrics,
)
from .records import FinancialRecord, normalize_ticker


FLOW_FIELDS = frozenset(
    {
        "revenue",
        "gross_profit",
        "operating_income",
        "pretax_income",
        "net_income",
        "income_tax",
        "diluted_eps",
        "cfo",
        "depreciation_and_amortization",
        "capex",
    }
)
BALANCE_FIELDS = frozenset(
    {
        "cash",
        "current_assets",
        "current_liabilities",
        "total_assets",
        "inventory",
        "short_term_debt",
        "long_term_debt",
    }
)
SNAPSHOT_FIELDS = (*sorted(FLOW_FIELDS), *sorted(BALANCE_FIELDS), "interest_expense")
QUARTER_ORDER = {"Q1": 1, "Q2": 2, "Q3": 3, "Q4": 4}
USABLE_RECORD_STATUSES = frozenset({"available", "derived", "assumed_zero"})
METRIC_CSV_COLUMNS = (
    "ticker",
    "result_type",
    "name",
    "value",
    "period",
    "fiscal_year",
    "frequency",
    "status",
    "absolute_change",
    "note",
)


@dataclass(frozen=True, slots=True)
class PeriodSnapshot:
    ticker: str
    period: str | None
    fiscal_year: int | None
    fiscal_quarter: str | None
    frequency: str
    values: Mapping[str, float | int | None]


@dataclass(frozen=True, slots=True)
class MetricResult:
    ticker: str
    result_type: str
    name: str
    value: float | None
    period: str | None
    fiscal_year: int | None
    frequency: str
    status: str
    absolute_change: float | None = None
    note: str | None = None

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class MetricReport:
    ticker: str
    results: tuple[MetricResult, ...]


def _result(
    snapshot: PeriodSnapshot,
    *,
    result_type: str,
    name: str,
    calculation: Calculation,
    period: str | None = None,
    fiscal_year: int | None = None,
    frequency: str | None = None,
) -> MetricResult:
    return MetricResult(
        ticker=snapshot.ticker,
        result_type=result_type,
        name=name,
        value=calculation.value,
        period=snapshot.period if period is None else period,
        fiscal_year=snapshot.fiscal_year if fiscal_year is None else fiscal_year,
        frequency=snapshot.frequency if frequency is None else frequency,
        status=calculation.status,
        absolute_change=calculation.absolute_change,
        note=calculation.note,
    )


class FinancialMetricEngine:
    """从 unified ingestion records 计算 annual、TTM 与 current valuation。"""

    def calculate(
        self,
        records: Sequence[FinancialRecord],
        *,
        ticker: str,
        annual_start_year: int,
        annual_end_year: int,
        target_market_date: str | None = None,
    ) -> MetricReport:
        normalized_ticker = normalize_ticker(ticker)
        if target_market_date is not None:
            date.fromisoformat(target_market_date)
        company_records = [record for record in records if record.ticker == normalized_ticker]
        annual_snapshots = self._annual_snapshots(company_records)
        quarter_snapshots = self._quarter_snapshots(company_records)
        results: list[MetricResult] = []

        for year in range(annual_start_year, annual_end_year + 1):
            current = annual_snapshots.get(year, self._empty_snapshot(normalized_ticker, year, "annual"))
            base = annual_snapshots.get(year - 1)
            calculations = period_metrics(
                current.values,
                growth_base=base.values if base else None,
                average_base=base.values if base else None,
                interest_allowed=True,
            )
            results.extend(
                _result(current, result_type="metric", name=name, calculation=calculations[name])
                for name in HISTORICAL_METRICS
            )
            derived = derived_fundamentals(current.values)
            results.extend(
                _result(current, result_type="derived", name=name, calculation=derived[name])
                for name in DERIVED_FUNDAMENTALS
            )

        latest_ttm, previous_ttm, average_base = self._ttm_snapshots(
            normalized_ticker, quarter_snapshots
        )
        ttm_calculations = period_metrics(
            latest_ttm.values,
            growth_base=previous_ttm.values if previous_ttm else None,
            average_base=average_base.values if average_base else None,
            interest_allowed=False,
        )
        results.extend(
            _result(latest_ttm, result_type="metric", name=name, calculation=ttm_calculations[name])
            for name in HISTORICAL_METRICS
        )
        ttm_derived = derived_fundamentals(latest_ttm.values)
        results.extend(
            _result(latest_ttm, result_type="derived", name=name, calculation=ttm_derived[name])
            for name in DERIVED_FUNDAMENTALS
        )

        latest_price = self._latest_available(
            company_records,
            "close",
            "daily",
            on_or_before=target_market_date,
        )
        latest_shares = self._latest_available(company_records, "shares_outstanding", "instant")
        valuation = valuation_metrics(
            latest_ttm.values,
            current_price=latest_price.value if latest_price else None,
            shares_outstanding=latest_shares.value if latest_shares else None,
        )
        valuation_period = latest_price.period if latest_price else None
        valuation_note = (
            f"TTM period={latest_ttm.period}; shares period={latest_shares.period if latest_shares else None}"
        )
        for name in ("market_cap", "enterprise_value", "pe", "ev_to_ebitda", "ev_to_sales", "fcf_yield"):
            calculation = valuation[name]
            note = valuation_note if calculation.note is None else f"{calculation.note}; {valuation_note}"
            results.append(
                MetricResult(
                    ticker=normalized_ticker,
                    result_type="valuation_input" if name in {"market_cap", "enterprise_value"} else "metric",
                    name=name,
                    value=calculation.value,
                    period=valuation_period,
                    fiscal_year=None,
                    frequency="current",
                    status=calculation.status,
                    absolute_change=calculation.absolute_change,
                    note=note,
                )
            )
        return MetricReport(normalized_ticker, tuple(results))

    def calculate_many(
        self,
        records: Sequence[FinancialRecord],
        *,
        tickers: Sequence[str],
        annual_start_year: int,
        annual_end_year: int,
        target_market_date: str | None = None,
    ) -> tuple[MetricReport, ...]:
        """对多个 ticker 使用同一 calculation contract 与 market-date cutoff。"""
        normalized_tickers = tuple(dict.fromkeys(normalize_ticker(ticker) for ticker in tickers))
        if not normalized_tickers:
            raise ValueError("At least one ticker is required")
        return tuple(
            self.calculate(
                records,
                ticker=ticker,
                annual_start_year=annual_start_year,
                annual_end_year=annual_end_year,
                target_market_date=target_market_date,
            )
            for ticker in normalized_tickers
        )

    def calculate_ttm_history(
        self,
        records: Sequence[FinancialRecord],
        *,
        ticker: str,
        periods: int = 2,
    ) -> tuple[MetricResult, ...]:
        """按同比间隔输出 latest/prior-year TTM metrics，不使用重叠季度比较。"""
        normalized_ticker = normalize_ticker(ticker)
        if periods < 1:
            raise ValueError("periods must be positive")
        company_records = [record for record in records if record.ticker == normalized_ticker]
        quarters = self._quarter_snapshots(company_records)
        results: list[MetricResult] = []
        for period_offset in range(periods):
            end = len(quarters) - period_offset * 4
            start = end - 4
            if start < 0:
                break
            current_window = quarters[start:end]
            if len(current_window) != 4 or not self._consecutive(current_window):
                continue
            current = self._aggregate_ttm(normalized_ticker, current_window)

            growth_base = None
            growth_start = start - 4
            if growth_start >= 0:
                growth_window = quarters[growth_start:start]
                if len(growth_window) == 4 and self._consecutive(growth_window):
                    growth_base = self._aggregate_ttm(normalized_ticker, growth_window)
            average_base = quarters[start - 1] if start >= 1 else None
            calculations = period_metrics(
                current.values,
                growth_base=growth_base.values if growth_base else None,
                average_base=average_base.values if average_base else None,
                interest_allowed=False,
            )
            results.extend(
                _result(
                    current,
                    result_type="metric",
                    name=name,
                    calculation=calculations[name],
                )
                for name in HISTORICAL_METRICS
            )
        return tuple(results)

    @staticmethod
    def _empty_snapshot(ticker: str, year: int | None, frequency: str) -> PeriodSnapshot:
        return PeriodSnapshot(
            ticker=ticker,
            period=None,
            fiscal_year=year,
            fiscal_quarter=None,
            frequency=frequency,
            values={field: None for field in SNAPSHOT_FIELDS},
        )

    @staticmethod
    def _snapshot_from_records(
        ticker: str,
        records: Sequence[FinancialRecord],
        *,
        fiscal_year: int | None,
        fiscal_quarter: str | None,
        frequency: str,
    ) -> PeriodSnapshot:
        indexed = {record.field: record for record in records}
        period = max(
            (record.period for record in records if record.period is not None),
            default=None,
        )
        values = {
            field: (
                indexed[field].value
                if field in indexed and indexed[field].status in USABLE_RECORD_STATUSES
                else None
            )
            for field in SNAPSHOT_FIELDS
        }
        return PeriodSnapshot(ticker, period, fiscal_year, fiscal_quarter, frequency, values)

    def _annual_snapshots(
        self, records: Sequence[FinancialRecord]
    ) -> dict[int, PeriodSnapshot]:
        years = sorted(
            {
                record.fiscal_year
                for record in records
                if record.frequency == "annual" and record.fiscal_year is not None
            }
        )
        return {
            year: self._snapshot_from_records(
                records[0].ticker if records else "UNKNOWN",
                [
                    record
                    for record in records
                    if record.frequency == "annual" and record.fiscal_year == year
                ],
                fiscal_year=year,
                fiscal_quarter=None,
                frequency="annual",
            )
            for year in years
        }

    def _quarter_snapshots(self, records: Sequence[FinancialRecord]) -> list[PeriodSnapshot]:
        keys = sorted(
            {
                (record.fiscal_year, record.fiscal_quarter)
                for record in records
                if record.frequency == "quarterly"
                and record.fiscal_year is not None
                and record.fiscal_quarter in QUARTER_ORDER
            },
            key=lambda item: (item[0], QUARTER_ORDER[item[1]]),
        )
        snapshots = [
            self._snapshot_from_records(
                records[0].ticker if records else "UNKNOWN",
                [
                    record
                    for record in records
                    if record.frequency == "quarterly"
                    and record.fiscal_year == year
                    and record.fiscal_quarter == quarter
                ],
                fiscal_year=year,
                fiscal_quarter=quarter,
                frequency="quarterly",
            )
            for year, quarter in keys
        ]
        return [snapshot for snapshot in snapshots if snapshot.values.get("revenue") is not None]

    @staticmethod
    def _quarter_ordinal(snapshot: PeriodSnapshot) -> int:
        return int(snapshot.fiscal_year) * 4 + QUARTER_ORDER[str(snapshot.fiscal_quarter)]

    @classmethod
    def _consecutive(cls, snapshots: Sequence[PeriodSnapshot]) -> bool:
        return all(
            cls._quarter_ordinal(right) - cls._quarter_ordinal(left) == 1
            for left, right in zip(snapshots, snapshots[1:])
        )

    @staticmethod
    def _aggregate_ttm(ticker: str, snapshots: Sequence[PeriodSnapshot]) -> PeriodSnapshot:
        latest = snapshots[-1]
        values: dict[str, float | None] = {}
        for field in SNAPSHOT_FIELDS:
            if field in FLOW_FIELDS:
                components = [snapshot.values.get(field) for snapshot in snapshots]
                values[field] = (
                    sum(float(value) for value in components if value is not None)
                    if all(value is not None for value in components)
                    else None
                )
            elif field in BALANCE_FIELDS:
                value = latest.values.get(field)
                values[field] = float(value) if value is not None else None
            else:
                values[field] = None
        return PeriodSnapshot(ticker, latest.period, None, None, "ttm", values)

    def _ttm_snapshots(
        self, ticker: str, quarters: Sequence[PeriodSnapshot]
    ) -> tuple[PeriodSnapshot, PeriodSnapshot | None, PeriodSnapshot | None]:
        if len(quarters) < 4 or not self._consecutive(quarters[-4:]):
            return self._empty_snapshot(ticker, None, "ttm"), None, None
        latest = self._aggregate_ttm(ticker, quarters[-4:])
        previous = None
        if len(quarters) >= 8 and self._consecutive(quarters[-8:-4]):
            previous = self._aggregate_ttm(ticker, quarters[-8:-4])
        average_base = quarters[-5] if len(quarters) >= 5 else None
        return latest, previous, average_base

    @staticmethod
    def _latest_available(
        records: Sequence[FinancialRecord],
        field: str,
        frequency: str,
        *,
        on_or_before: str | None = None,
    ) -> FinancialRecord | None:
        candidates = [
            record
            for record in records
            if record.field == field
            and record.frequency == frequency
            and record.status == "available"
            and record.period is not None
            and (on_or_before is None or record.period <= on_or_before)
        ]
        return max(candidates, key=lambda record: record.period or "") if candidates else None


def write_metric_csv(report: MetricReport, output_path: Path) -> None:
    """写出便于人工审核的 metric sample。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=METRIC_CSV_COLUMNS)
        writer.writeheader()
        for result in report.results:
            writer.writerow(result.as_dict())


def _parser() -> argparse.ArgumentParser:
    current_year = date.today().year
    parser = argparse.ArgumentParser(description="Calculate V1 financial metrics")
    parser.add_argument("ticker")
    parser.add_argument("--start-year", type=int, default=current_year - 5)
    parser.add_argument("--end-year", type=int, default=current_year - 1)
    parser.add_argument("--price-lookback-days", type=int, default=45)
    parser.add_argument("--output", type=Path)
    return parser


def main() -> None:
    args = _parser().parse_args()
    today = date.today()
    price_start = today - timedelta(days=args.price_lookback_days)
    ingestion_end_year = max(args.end_year, today.year)
    records = FinancialDataIngestion.from_env().fetch(
        args.ticker,
        start_year=args.start_year - 1,
        end_year=ingestion_end_year,
        price_start=price_start.isoformat(),
        price_end=today.isoformat(),
    )
    report = FinancialMetricEngine().calculate(
        records,
        ticker=args.ticker,
        annual_start_year=args.start_year,
        annual_end_year=args.end_year,
    )
    if args.output:
        write_metric_csv(report, args.output)
    counts: dict[str, int] = {}
    for result in report.results:
        key = f"{result.frequency}:{result.status}"
        counts[key] = counts.get(key, 0) + 1
    print(f"results={len(report.results)}")
    print(f"core_metrics={len(CORE_METRICS)}")
    for key in sorted(counts):
        print(f"{key}={counts[key]}")


if __name__ == "__main__":
    main()
