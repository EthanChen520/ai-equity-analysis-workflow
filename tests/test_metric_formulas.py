from __future__ import annotations

import sys
import unittest
from pathlib import Path


SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_equity_analysis.metric_formulas import (
    CORE_METRICS,
    effective_tax_rate,
    growth,
    period_metrics,
    valuation_metrics,
)


def current_values():
    return {
        "revenue": 1000,
        "gross_profit": 400,
        "operating_income": 200,
        "pretax_income": 180,
        "income_tax": -36,
        "net_income": 150,
        "diluted_eps": 2.0,
        "cash": 100,
        "current_assets": 500,
        "current_liabilities": 250,
        "total_assets": 1500,
        "short_term_debt": 50,
        "long_term_debt": 350,
        "cfo": 180,
        "depreciation_and_amortization": 50,
        "capex": 80,
        "interest_expense": 20,
    }


def prior_values():
    return {
        "revenue": 800,
        "gross_profit": 320,
        "operating_income": 160,
        "pretax_income": 144,
        "income_tax": -28.8,
        "net_income": 120,
        "diluted_eps": 1.6,
        "cash": 80,
        "current_assets": 440,
        "current_liabilities": 220,
        "total_assets": 1300,
        "short_term_debt": 40,
        "long_term_debt": 320,
        "cfo": 140,
        "depreciation_and_amortization": 40,
        "capex": 60,
        "interest_expense": 16,
    }


class MetricFormulaTests(unittest.TestCase):
    def test_all_19_metric_formulas(self):
        period = period_metrics(
            current_values(),
            growth_base=prior_values(),
            average_base=prior_values(),
            interest_allowed=True,
        )
        valuation = valuation_metrics(
            current_values(), current_price=25, shares_outstanding=100
        )
        actual_names = set(period) | {
            name for name in valuation if name not in {"market_cap", "enterprise_value"}
        }
        self.assertEqual(set(CORE_METRICS), actual_names)
        expected = {
            "revenue_growth": 0.25,
            "operating_income_growth": 0.25,
            "diluted_eps_growth": 0.25,
            "fcf_growth": 0.25,
            "gross_margin": 0.4,
            "operating_margin": 0.2,
            "net_margin": 0.15,
            "roic": 160 / 1120,
            "cfo_margin": 0.18,
            "fcf_margin": 0.1,
            "cfo_to_net_income": 1.2,
            "net_debt_to_ebitda": 1.2,
            "interest_coverage": 10.0,
            "current_ratio": 2.0,
            "asset_turnover": 1000 / 1400,
            "pe": 12.5,
            "ev_to_ebitda": 11.2,
            "ev_to_sales": 2.8,
            "fcf_yield": 0.04,
        }
        combined = {**period, **valuation}
        for name, expected_value in expected.items():
            with self.subTest(metric=name):
                self.assertEqual("available", combined[name].status)
                self.assertAlmostEqual(expected_value, combined[name].value)

    def test_growth_nm_for_nonpositive_base_and_sign_change(self):
        nonpositive = growth(5, 0)
        sign_change = growth(-5, 10)
        self.assertEqual("not_meaningful", nonpositive.status)
        self.assertEqual(5, nonpositive.absolute_change)
        self.assertEqual("not_meaningful", sign_change.status)
        self.assertEqual(-15, sign_change.absolute_change)

    def test_tax_sign_and_invalid_tax_cases(self):
        valid = effective_tax_rate({"pretax_income": 100, "income_tax": -21})
        loss = effective_tax_rate({"pretax_income": -10, "income_tax": 2})
        benefit = effective_tax_rate({"pretax_income": 100, "income_tax": 5})
        unreasonable = effective_tax_rate({"pretax_income": 100, "income_tax": -120})
        self.assertAlmostEqual(0.21, valid.value)
        self.assertEqual("unavailable", loss.status)
        self.assertEqual("warning", benefit.status)
        self.assertEqual("warning", unreasonable.status)

    def test_quarterly_interest_is_unavailable_even_if_value_exists(self):
        metrics = period_metrics(
            current_values(),
            growth_base=prior_values(),
            average_base=prior_values(),
            interest_allowed=False,
        )
        self.assertEqual("unavailable", metrics["interest_coverage"].status)
        self.assertIsNone(metrics["interest_coverage"].value)

    def test_missing_inputs_are_not_guessed(self):
        incomplete = current_values()
        incomplete["long_term_debt"] = None
        incomplete["depreciation_and_amortization"] = None
        metrics = period_metrics(
            incomplete,
            growth_base=prior_values(),
            average_base=prior_values(),
            interest_allowed=True,
        )
        self.assertEqual("unavailable", metrics["net_debt_to_ebitda"].status)
        valuation = valuation_metrics(
            incomplete, current_price=25, shares_outstanding=100
        )
        self.assertEqual("unavailable", valuation["enterprise_value"].status)
        self.assertEqual("unavailable", valuation["ev_to_ebitda"].status)


if __name__ == "__main__":
    unittest.main()

