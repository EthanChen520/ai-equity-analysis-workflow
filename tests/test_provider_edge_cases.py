"""V1 provider-data pragmatic edge-case tests。"""

from __future__ import annotations

import unittest

from ai_equity_analysis.metric_engine import FinancialMetricEngine
from ai_equity_analysis.normalization import FinancialDataNormalizer


def provider_fixture() -> dict:
    """构造 FY 与 Q1-Q3 完整、Q4 flow 缺失的 provider fixture。"""
    return {
        "statements": [
            {
                "statement": "PL",
                "columns": [
                    "Fiscal Year",
                    "Fiscal Period",
                    "Report Date",
                    "Revenue",
                    "Gross Profit",
                    "Operating Income (Loss)",
                    "Pretax Income (Loss)",
                    "Net Income",
                    "Income Tax (Expense) Benefit, net",
                ],
                "data": [
                    [2025, "FY", "2025-12-31", 100, 60, 20, 18, 14, -4],
                    [2025, "Q1", "2025-03-31", 20, 10, 3, 3, 2, -1],
                    [2025, "Q2", "2025-06-30", 25, 15, 5, 4, 3, -1],
                    [2025, "Q3", "2025-09-30", 30, 20, 7, 6, 5, -1],
                ],
            },
            {
                "statement": "BS",
                "columns": [
                    "Fiscal Year",
                    "Fiscal Period",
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
                    [2025, "Q1", "2025-03-31", 10, 30, 20, 100, None, None, 40],
                    [2025, "Q2", "2025-06-30", 11, 31, 20, 101, None, None, 40],
                    [2025, "Q3", "2025-09-30", 12, 32, 21, 102, None, None, 40],
                    [2025, "Q4", "2025-12-31", 13, None, 22, 103, None, None, 40],
                ],
            },
            {
                "statement": "CF",
                "columns": [
                    "Fiscal Year",
                    "Fiscal Period",
                    "Report Date",
                    "Cash from Operating Activities",
                    "Depreciation & Amortization",
                ],
                "data": [
                    [2025, "FY", "2025-12-31", 40, 8],
                    [2025, "Q1", "2025-03-31", 5, 1],
                    [2025, "Q2", "2025-06-30", 10, 2],
                    [2025, "Q3", "2025-09-30", 15, 3],
                ],
            },
            {
                "statement": "DERIVED",
                "columns": [
                    "Fiscal Year",
                    "Fiscal Period",
                    "Earnings Per Share, Diluted",
                ],
                "data": [
                    [2025, "FY", 4.0],
                    [2025, "Q1", 0.8],
                    [2025, "Q2", 1.0],
                    [2025, "Q3", 1.2],
                ],
            },
        ]
    }


def normalize(ticker: str):
    return FinancialDataNormalizer().normalize(
        ticker=ticker,
        fiscal_years=[2025],
        simfin_statements=provider_fixture(),
        simfin_weighted_shares=[],
        simfin_common_shares=[],
        alpha_cash_flow={
            "annualReports": [
                {"fiscalDateEnding": "2025-12-31", "capitalExpenditures": "20"}
            ],
            "quarterlyReports": [
                {"fiscalDateEnding": "2025-03-31", "capitalExpenditures": "4"},
                {"fiscalDateEnding": "2025-06-30", "capitalExpenditures": "5"},
                {"fiscalDateEnding": "2025-09-30", "capitalExpenditures": "6"},
            ],
        },
        alpha_income_statement={
            "annualReports": [
                {"fiscalDateEnding": "2025-12-31", "interestExpense": "2"}
            ]
        },
    )


def find(records, ticker: str, field: str, frequency: str, quarter: str | None = None):
    return next(
        record
        for record in records
        if record.ticker == ticker
        and record.field == field
        and record.frequency == frequency
        and record.fiscal_quarter == quarter
    )


class ProviderEdgeCaseTests(unittest.TestCase):
    def test_fy_to_q4_derives_only_complete_additive_flows(self) -> None:
        records = normalize("CLX")
        expected = {"revenue": 25.0, "cfo": 10.0, "capex": 5.0}
        for field, value in expected.items():
            with self.subTest(field=field):
                record = find(records, "CLX", field, "quarterly", "Q4")
                self.assertEqual(value, record.value)
                self.assertEqual("derived_from_provider", record.source)
                self.assertEqual("derived", record.status)

    def test_q4_derivation_does_not_apply_to_instant_or_nonadditive_fields(self) -> None:
        records = normalize("CLX")
        current_assets = find(records, "CLX", "current_assets", "quarterly", "Q4")
        diluted_eps = find(records, "CLX", "diluted_eps", "quarterly", "Q4")
        self.assertEqual("unavailable", current_assets.status)
        self.assertEqual("simfin", current_assets.source)
        self.assertEqual("unavailable", diluted_eps.status)
        self.assertEqual("simfin", diluted_eps.source)

    def test_chd_quarterly_short_term_debt_is_assumed_zero(self) -> None:
        records = normalize("CHD")
        q1 = find(records, "CHD", "short_term_debt", "quarterly", "Q1")
        annual = find(records, "CHD", "short_term_debt", "annual")
        self.assertEqual(0, q1.value)
        self.assertEqual("assumed_zero", q1.status)
        self.assertEqual("simfin", q1.source)
        self.assertEqual("unavailable", annual.status)

    def test_assumption_does_not_affect_other_ticker_or_field(self) -> None:
        clx_records = normalize("CLX")
        chd_records = normalize("CHD")
        self.assertEqual(
            "unavailable",
            find(clx_records, "CLX", "short_term_debt", "quarterly", "Q1").status,
        )
        self.assertEqual(
            "unavailable",
            find(chd_records, "CHD", "inventory", "quarterly", "Q1").status,
        )

    def test_ttm_uses_derived_q4(self) -> None:
        report = FinancialMetricEngine().calculate(
            normalize("CLX"),
            ticker="CLX",
            annual_start_year=2025,
            annual_end_year=2025,
        )
        gross_margin = next(
            result
            for result in report.results
            if result.frequency == "ttm" and result.name == "gross_margin"
        )
        fcf = next(
            result
            for result in report.results
            if result.frequency == "ttm"
            and result.result_type == "derived"
            and result.name == "fcf"
        )
        self.assertEqual("2025-12-31", gross_margin.period)
        self.assertAlmostEqual(0.6, gross_margin.value)
        self.assertEqual(20.0, fcf.value)


if __name__ == "__main__":
    unittest.main()
