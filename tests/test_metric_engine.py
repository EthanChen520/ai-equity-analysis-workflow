from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path


SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_equity_analysis.metric_engine import (
    METRIC_CSV_COLUMNS,
    FinancialMetricEngine,
    write_metric_csv,
)
from ai_equity_analysis.records import FinancialRecord, PERIODIC_FIELDS


def record(
    field,
    value,
    *,
    period,
    year=None,
    quarter=None,
    frequency="annual",
    status="available",
):
    source = "alpha_vantage" if field in {"capex", "interest_expense"} else "simfin"
    return FinancialRecord(
        ticker="CL",
        field=field,
        value=value,
        period=period,
        fiscal_year=year,
        fiscal_quarter=quarter,
        frequency=frequency,
        source=source,
        status=status,
    )


def values(multiplier=1.0):
    return {
        "revenue": 1000 * multiplier,
        "gross_profit": 400 * multiplier,
        "operating_income": 200 * multiplier,
        "pretax_income": 180 * multiplier,
        "net_income": 150 * multiplier,
        "income_tax": -36 * multiplier,
        "diluted_eps": 2 * multiplier,
        "cash": 100 * multiplier,
        "current_assets": 500 * multiplier,
        "current_liabilities": 250 * multiplier,
        "total_assets": 1500 * multiplier,
        "inventory": 200 * multiplier,
        "short_term_debt": 50 * multiplier,
        "long_term_debt": 350 * multiplier,
        "cfo": 180 * multiplier,
        "depreciation_and_amortization": 50 * multiplier,
        "capex": 80 * multiplier,
        "interest_expense": 20 * multiplier,
        "basic_shares": 100,
        "diluted_shares": 102,
    }


def annual_records(year, multiplier):
    period = f"{year}-12-31"
    current = values(multiplier)
    return [
        record(field, current[field], period=period, year=year)
        for field in PERIODIC_FIELDS
    ]


def quarterly_records(year, quarter, multiplier):
    month_day = {"Q1": "03-31", "Q2": "06-30", "Q3": "09-30", "Q4": "12-31"}[quarter]
    period = f"{year}-{month_day}"
    current = values(multiplier)
    flow_fields = {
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
    output = []
    for field in PERIODIC_FIELDS:
        if field == "interest_expense":
            output.append(
                record(
                    field,
                    None,
                    period=period,
                    year=year,
                    quarter=quarter,
                    frequency="quarterly",
                    status="unavailable",
                )
            )
            continue
        value = current[field]
        if field in flow_fields:
            value /= 4
        output.append(
            record(
                field,
                value,
                period=period,
                year=year,
                quarter=quarter,
                frequency="quarterly",
            )
        )
    return output


def fixture_records():
    output = annual_records(2024, 0.8) + annual_records(2025, 1.0)
    quarter_keys = [
        (2024, "Q1"),
        (2024, "Q2"),
        (2024, "Q3"),
        (2024, "Q4"),
        (2025, "Q1"),
        (2025, "Q2"),
        (2025, "Q3"),
        (2025, "Q4"),
    ]
    for index, (year, quarter) in enumerate(quarter_keys):
        multiplier = 0.8 if index < 4 else 1.0
        output.extend(quarterly_records(year, quarter, multiplier))
    output.append(
        record(
            "shares_outstanding",
            100,
            period="2026-01-31",
            frequency="instant",
        )
    )
    output.append(record("close", 25, period="2026-02-02", frequency="daily"))
    return output


class MetricEngineTests(unittest.TestCase):
    def setUp(self):
        self.report = FinancialMetricEngine().calculate(
            fixture_records(),
            ticker="CL",
            annual_start_year=2025,
            annual_end_year=2025,
        )

    def find(self, name, frequency, result_type=None):
        return next(
            result
            for result in self.report.results
            if result.name == name
            and result.frequency == frequency
            and (result_type is None or result.result_type == result_type)
        )

    def test_ttm_construction_and_growth(self):
        revenue = self.find("revenue_growth", "ttm")
        fcf = self.find("fcf", "ttm", "derived")
        interest = self.find("interest_coverage", "ttm")
        self.assertEqual("2025-12-31", revenue.period)
        self.assertAlmostEqual(0.25, revenue.value)
        self.assertAlmostEqual(100, fcf.value)
        self.assertEqual("unavailable", interest.status)

    def test_current_valuation_uses_latest_price_shares_and_ttm(self):
        market_cap = self.find("market_cap", "current")
        enterprise_value = self.find("enterprise_value", "current")
        pe = self.find("pe", "current")
        self.assertAlmostEqual(2500, market_cap.value)
        self.assertAlmostEqual(2800, enterprise_value.value)
        self.assertAlmostEqual(12.5, pe.value)
        self.assertEqual("2026-02-02", pe.period)

    def test_annual_results_and_derived_fundamentals(self):
        annual_metrics = [
            result
            for result in self.report.results
            if result.frequency == "annual" and result.result_type == "metric"
        ]
        self.assertEqual(15, len(annual_metrics))
        self.assertAlmostEqual(400, self.find("total_debt", "annual", "derived").value)
        self.assertAlmostEqual(300, self.find("net_debt", "annual", "derived").value)
        self.assertAlmostEqual(250, self.find("ebitda", "annual", "derived").value)
        self.assertAlmostEqual(100, self.find("fcf", "annual", "derived").value)

    def test_metric_sample_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "metrics.csv"
            write_metric_csv(self.report, path)
            with path.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
        self.assertEqual(list(METRIC_CSV_COLUMNS), list(rows[0]))
        self.assertTrue(any(row["frequency"] == "ttm" for row in rows))
        self.assertTrue(any(row["frequency"] == "current" for row in rows))


if __name__ == "__main__":
    unittest.main()

