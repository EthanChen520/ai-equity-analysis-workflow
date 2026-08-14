"""V1 production financial-data ingestion facade 与 CLI。"""

from __future__ import annotations

import argparse
import csv
from datetime import date
from pathlib import Path
from typing import Iterable, Sequence

from .alpha_vantage_client import AlphaVantageClient
from .normalization import FinancialDataNormalizer
from .records import FinancialRecord, normalize_ticker, sort_records
from .simfin_client import SimFinClient


CSV_COLUMNS = (
    "ticker",
    "field",
    "value",
    "period",
    "fiscal_year",
    "fiscal_quarter",
    "frequency",
    "source",
    "status",
)


class FinancialDataIngestion:
    """协调 approved providers 并输出统一 records。"""

    def __init__(
        self,
        simfin_client: SimFinClient,
        alpha_vantage_client: AlphaVantageClient,
        *,
        normalizer: FinancialDataNormalizer | None = None,
    ) -> None:
        self._simfin = simfin_client
        self._alpha_vantage = alpha_vantage_client
        self._normalizer = normalizer or FinancialDataNormalizer()

    @classmethod
    def from_env(cls) -> "FinancialDataIngestion":
        return cls(SimFinClient.from_env(), AlphaVantageClient.from_env())

    def fetch(
        self,
        ticker: str,
        *,
        start_year: int,
        end_year: int,
        price_start: str | None = None,
        price_end: str | None = None,
        benchmark_ticker: str | None = "SPY",
    ) -> list[FinancialRecord]:
        normalized_ticker = normalize_ticker(ticker)
        normalized_benchmark = (
            normalize_ticker(benchmark_ticker) if benchmark_ticker is not None else None
        )
        if start_year > end_year:
            raise ValueError("start_year cannot be after end_year")
        if (price_start is None) != (price_end is None):
            raise ValueError("price_start and price_end must be provided together")
        if price_start is not None and price_end is not None:
            parsed_price_start = date.fromisoformat(price_start)
            parsed_price_end = date.fromisoformat(price_end)
            if parsed_price_start > parsed_price_end:
                raise ValueError("price_start cannot be after price_end")
        years = tuple(range(start_year, end_year + 1))
        statements = self._simfin.fetch_statements(normalized_ticker, years)
        weighted_shares = self._simfin.fetch_weighted_shares(normalized_ticker)
        common_shares = self._simfin.fetch_common_shares(normalized_ticker)
        alpha_cash_flow = self._alpha_vantage.fetch_cash_flow(normalized_ticker)
        alpha_income = self._alpha_vantage.fetch_income_statement(normalized_ticker)
        prices: dict[str, dict] = {}
        if price_start is not None and price_end is not None:
            prices[normalized_ticker] = self._simfin.fetch_prices(
                normalized_ticker, start=price_start, end=price_end
            )
            if normalized_benchmark is not None and normalized_benchmark != normalized_ticker:
                prices[normalized_benchmark] = self._simfin.fetch_prices(
                    normalized_benchmark, start=price_start, end=price_end
                )
        return self._normalizer.normalize(
            ticker=normalized_ticker,
            fiscal_years=years,
            simfin_statements=statements,
            simfin_weighted_shares=weighted_shares,
            simfin_common_shares=common_shares,
            alpha_cash_flow=alpha_cash_flow,
            alpha_income_statement=alpha_income,
            prices_by_ticker=prices,
        )

    def fetch_many(
        self,
        tickers: Sequence[str],
        *,
        start_year: int,
        end_year: int,
        price_start: str | None = None,
        price_end: str | None = None,
        benchmark_ticker: str | None = None,
    ) -> list[FinancialRecord]:
        """批量执行相同 ingestion contract，并避免重复抓取 benchmark。"""
        normalized_tickers = tuple(dict.fromkeys(normalize_ticker(ticker) for ticker in tickers))
        if not normalized_tickers:
            raise ValueError("At least one ticker is required")
        records: list[FinancialRecord] = []
        for index, ticker in enumerate(normalized_tickers):
            records.extend(
                self.fetch(
                    ticker,
                    start_year=start_year,
                    end_year=end_year,
                    price_start=price_start,
                    price_end=price_end,
                    benchmark_ticker=benchmark_ticker if index == 0 else None,
                )
            )
        return sort_records(records)


def write_records_csv(records: Sequence[FinancialRecord], output_path: Path) -> None:
    """将 unified records 写为便于人工检查的 CSV。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for record in records:
            writer.writerow(record.as_dict())


def coverage_summary(records: Iterable[FinancialRecord]) -> dict[str, int]:
    """生成 smoke test 所需的 deterministic coverage summary。"""
    summary: dict[str, int] = {}
    for record in records:
        key = f"{record.frequency}:{record.status}"
        summary[key] = summary.get(key, 0) + 1
    return dict(sorted(summary.items()))


def _parser() -> argparse.ArgumentParser:
    current_year = date.today().year
    parser = argparse.ArgumentParser(description="Fetch V1 unified financial data")
    parser.add_argument("ticker")
    parser.add_argument("--start-year", type=int, default=current_year - 5)
    parser.add_argument("--end-year", type=int, default=current_year - 1)
    parser.add_argument("--price-start")
    parser.add_argument("--price-end")
    parser.add_argument("--benchmark", default="SPY")
    parser.add_argument("--output", type=Path)
    return parser


def main() -> None:
    args = _parser().parse_args()
    records = FinancialDataIngestion.from_env().fetch(
        args.ticker,
        start_year=args.start_year,
        end_year=args.end_year,
        price_start=args.price_start,
        price_end=args.price_end,
        benchmark_ticker=args.benchmark,
    )
    if args.output:
        write_records_csv(records, args.output)
    print(f"records={len(records)}")
    for key, value in coverage_summary(records).items():
        print(f"{key}={value}")


if __name__ == "__main__":
    main()
