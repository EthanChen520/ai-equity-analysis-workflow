from __future__ import annotations

import sys
import unittest
from pathlib import Path


SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_equity_analysis.normalization import FinancialDataNormalizer
from ai_equity_analysis.records import PERIODIC_FIELDS


def statement_payload():
    return {
        "ticker": "CL",
        "statements": [
            {
                "statement": "PL",
                "columns": [
                    "Fiscal Period",
                    "Fiscal Year",
                    "Report Date",
                    "Revenue",
                    "Gross Profit",
                    "Operating Income (Loss)",
                    "Pretax Income (Loss)",
                    "Net Income",
                    "Income Tax (Expense) Benefit, net",
                ],
                "data": [
                    ["FY", 2025, "2025-12-31", 1000, 600, 300, 250, 200, -50],
                    ["Q1", 2025, "2025-03-31", 240, 140, 70, 55, 45, -10],
                ],
            },
            {
                "statement": "DERIVED",
                "columns": [
                    "Fiscal Period",
                    "Fiscal Year",
                    "Report Date",
                    "Earnings Per Share, Diluted",
                ],
                "data": [
                    ["FY", 2025, "2025-12-31", 2.5],
                    ["Q1", 2025, "2025-03-31", 0.55],
                ],
            },
            {
                "statement": "BS",
                "columns": [
                    "Fiscal Period",
                    "Fiscal Year",
                    "Report Date",
                    "Cash & Cash Equivalents",
                    "Total Current Assets",
                    "Total Current Liabilities",
                    "Total Assets",
                    "Inventories",
                    "Short Term Debt",
                    "Long Term Debt",
                ],
                "data": [
                    ["Q1", 2025, "2025-03-31", 90, 500, 350, 2000, 180, 20, 700],
                    ["Q4", 2025, "2025-12-31", 100, 550, 360, 2100, 190, 25, 680],
                ],
            },
            {
                "statement": "CF",
                "columns": [
                    "Fiscal Period",
                    "Fiscal Year",
                    "Report Date",
                    "Cash from Operating Activities",
                    "Depreciation & Amortization",
                ],
                "data": [
                    ["FY", 2025, "2025-12-31", 400, 60],
                    ["Q1", 2025, "2025-03-31", 90, 14],
                ],
            },
        ],
    }


def alpha_cash_flow():
    return {
        "annualReports": [
            {"fiscalDateEnding": "2025-12-31", "capitalExpenditures": "70"}
        ],
        "quarterlyReports": [
            {"fiscalDateEnding": "2025-03-31", "capitalExpenditures": "15"}
        ],
    }


def alpha_income_statement():
    return {
        "annualReports": [
            {"fiscalDateEnding": "2025-12-31", "interestExpense": "30"}
        ],
        "quarterlyReports": [
            {"fiscalDateEnding": "2025-03-31", "interestExpense": "8"}
        ],
    }


class NormalizationTests(unittest.TestCase):
    def setUp(self):
        self.records = FinancialDataNormalizer().normalize(
            ticker="cl",
            fiscal_years=[2025],
            simfin_statements=statement_payload(),
            simfin_weighted_shares=[
                {
                    "fyear": 2025,
                    "period": "FY",
                    "endDate": "2025-12-31",
                    "basic": 80,
                    "diluted": 82,
                },
                {
                    "fyear": 2025,
                    "period": "Q1",
                    "endDate": "2025-03-31",
                    "basic": 81,
                    "diluted": 83,
                },
            ],
            simfin_common_shares=[
                {"endDate": "2025-03-31", "value": 79},
                {"endDate": "2026-06-30", "value": 77},
            ],
            alpha_cash_flow=alpha_cash_flow(),
            alpha_income_statement=alpha_income_statement(),
            prices_by_ticker={
                "CL": {
                    "columns": ["Date", "Last Closing Price", "Adjusted Closing Price"],
                    "data": [["2025-12-31", 80.0, 79.5]],
                },
                "SPY": {
                    "columns": ["Date", "Last Closing Price", "Adjusted Closing Price"],
                    "data": [["2025-12-31", 600.0, 599.0]],
                },
            },
        )

    def find(self, field, frequency, quarter=None, ticker="CL"):
        return next(
            record
            for record in self.records
            if record.ticker == ticker
            and record.field == field
            and record.frequency == frequency
            and record.fiscal_quarter == quarter
        )

    def test_emits_every_periodic_field_for_annual_and_four_quarters(self):
        periodic = [
            record
            for record in self.records
            if record.frequency in {"annual", "quarterly"}
        ]
        self.assertEqual(len(PERIODIC_FIELDS) * 5, len(periodic))

    def test_annual_balance_sheet_uses_q4(self):
        cash = self.find("cash", "annual")
        self.assertEqual(100, cash.value)
        self.assertEqual("2025-12-31", cash.period)
        self.assertEqual("simfin", cash.source)

    def test_pretax_income_and_diluted_eps_from_simfin(self):
        pretax = self.find("pretax_income", "annual")
        diluted_eps = self.find("diluted_eps", "annual")
        quarterly_eps = self.find("diluted_eps", "quarterly", "Q1")
        self.assertEqual(
            (250, "simfin", "available"),
            (pretax.value, pretax.source, pretax.status),
        )
        self.assertEqual(
            (2.5, "simfin", "available"),
            (diluted_eps.value, diluted_eps.source, diluted_eps.status),
        )
        self.assertEqual(0.55, quarterly_eps.value)

    def test_approved_alpha_vantage_fallbacks(self):
        annual_capex = self.find("capex", "annual")
        quarterly_capex = self.find("capex", "quarterly", "Q1")
        annual_interest = self.find("interest_expense", "annual")
        quarterly_interest = self.find("interest_expense", "quarterly", "Q1")
        self.assertEqual((70, "available"), (annual_capex.value, annual_capex.status))
        self.assertEqual((15, "available"), (quarterly_capex.value, quarterly_capex.status))
        self.assertEqual((30, "available"), (annual_interest.value, annual_interest.status))
        self.assertEqual((None, "unavailable"), (quarterly_interest.value, quarterly_interest.status))
        self.assertEqual("alpha_vantage", quarterly_interest.source)

    def test_missing_provider_values_are_unavailable(self):
        q2_revenue = self.find("revenue", "quarterly", "Q2")
        self.assertIsNone(q2_revenue.value)
        self.assertEqual("unavailable", q2_revenue.status)
        self.assertIsNone(q2_revenue.period)

    def test_shares_outstanding_preserves_instant_date(self):
        shares = [
            record
            for record in self.records
            if record.field == "shares_outstanding" and record.frequency == "instant"
        ]
        self.assertEqual(
            [("2025-03-31", 79), ("2026-06-30", 77)],
            [(record.period, record.value) for record in shares],
        )
        self.assertTrue(all(record.fiscal_year is None for record in shares))

    def test_market_records_use_simfin_for_company_and_spy(self):
        self.assertEqual(80.0, self.find("close", "daily").value)
        self.assertEqual(599.0, self.find("adjusted_close", "daily", ticker="SPY").value)


if __name__ == "__main__":
    unittest.main()
