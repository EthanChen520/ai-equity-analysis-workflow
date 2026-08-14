from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path


SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_equity_analysis.ingestion import (
    CSV_COLUMNS,
    FinancialDataIngestion,
    coverage_summary,
    write_records_csv,
)
from tests.test_normalization import alpha_cash_flow, alpha_income_statement, statement_payload


class FakeSimFinClient:
    def __init__(self):
        self.price_tickers = []

    def fetch_statements(self, ticker, years):
        return statement_payload()

    def fetch_weighted_shares(self, ticker):
        return []

    def fetch_common_shares(self, ticker):
        return []

    def fetch_prices(self, ticker, *, start, end):
        self.price_tickers.append(ticker)
        return {
            "columns": ["Date", "Last Closing Price", "Adjusted Closing Price"],
            "data": [[start, 1.0, 1.0]],
        }


class FakeAlphaVantageClient:
    def fetch_cash_flow(self, ticker):
        return alpha_cash_flow()

    def fetch_income_statement(self, ticker):
        return alpha_income_statement()


class IngestionTests(unittest.TestCase):
    def test_fetches_company_and_spy_prices(self):
        simfin = FakeSimFinClient()
        ingestion = FinancialDataIngestion(simfin, FakeAlphaVantageClient())

        records = ingestion.fetch(
            "cl",
            start_year=2025,
            end_year=2025,
            price_start="2025-12-01",
            price_end="2025-12-31",
        )

        self.assertEqual(["CL", "SPY"], simfin.price_tickers)
        self.assertTrue(any(record.ticker == "SPY" for record in records))
        self.assertGreater(coverage_summary(records)["annual:available"], 0)

    def test_csv_has_only_unified_columns(self):
        ingestion = FinancialDataIngestion(FakeSimFinClient(), FakeAlphaVantageClient())
        records = ingestion.fetch("CL", start_year=2025, end_year=2025)

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.csv"
            write_records_csv(records, path)
            with path.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))

        self.assertEqual(list(CSV_COLUMNS), list(rows[0]))
        self.assertNotIn("api_key", rows[0])

    def test_rejects_partial_or_inverted_ranges(self):
        ingestion = FinancialDataIngestion(FakeSimFinClient(), FakeAlphaVantageClient())
        with self.assertRaises(ValueError):
            ingestion.fetch("CL", start_year=2025, end_year=2024)
        with self.assertRaises(ValueError):
            ingestion.fetch(
                "CL", start_year=2025, end_year=2025, price_start="2025-01-01"
            )


if __name__ == "__main__":
    unittest.main()
