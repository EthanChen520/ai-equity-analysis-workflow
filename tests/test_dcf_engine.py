"""V1 deterministic FCFF DCF Engine tests。"""

from __future__ import annotations

import sys
import unittest
from dataclasses import replace
from pathlib import Path


SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_equity_analysis.dcf_engine import (
    DCFEngine,
    DCFValidationError,
    BetaEstimate,
    ForecastAssumptions,
    ForecastYearAssumption,
    HistoricalAnchors,
    RateInput,
    SensitivityConfig,
    WACCInputs,
    calculate_beta,
    calculate_fcff,
    calculate_nopat,
    calculate_operating_nwc,
    calculate_terminal_value,
    calculate_valuation_beta,
    calculate_wacc,
)
from ai_equity_analysis.records import FinancialRecord


def anchors(**overrides) -> HistoricalAnchors:
    values = dict(
        ticker="CL",
        period="2025-12-31",
        revenue=1000.0,
        ebit=200.0,
        operating_margin=0.20,
        depreciation_and_amortization=30.0,
        capex=25.0,
        current_assets=400.0,
        current_liabilities=300.0,
        cash=50.0,
        short_term_debt=50.0,
        operating_nwc=100.0,
        operating_nwc_as_pct_revenue=0.10,
        effective_tax_rate_reference=0.25,
        effective_tax_rate_reference_years=(2023, 2024, 2025),
        total_debt_for_valuation=200.0,
        debt_observation_date="2025-12-31",
        latest_fy_gross_interest_expense=10.0,
        average_debt=200.0,
        cost_of_debt=0.05,
        valuation_shares=100.0,
        shares_observation_date="2026-01-15",
        current_price=10.0,
        price_observation_date="2026-01-15",
        debt_scope="fixture debt",
        finance_lease_inclusion_verified=True,
    )
    values.update(overrides)
    return HistoricalAnchors(**values)


def assumptions(**overrides) -> ForecastAssumptions:
    years = tuple(
        ForecastYearAssumption(
            year=year,
            revenue_growth=0.05,
            operating_margin=0.20,
            tax_rate=0.25,
            depreciation_and_amortization_as_pct_revenue=0.03,
            capex_as_pct_revenue=0.025,
            operating_nwc_as_pct_revenue=0.10,
        )
        for year in range(1, 6)
    )
    values = dict(
        years=years,
        terminal_growth=0.025,
        assumption_source="SAMPLE_USER_SUPPLIED",
        assumption_as_of_date="2026-01-15",
    )
    values.update(overrides)
    return ForecastAssumptions(**values)


def wacc_inputs(**overrides) -> WACCInputs:
    values = dict(
        risk_free_rate=RateInput(0.04, "fixture", "2026-01-15"),
        beta=BetaEstimate(1.0, 250, "2025-01-15", "2026-01-15", "CL", "SPY", "adjusted_close"),
        equity_risk_premium=RateInput(0.05, "fixture", "2026-01-15"),
        cost_of_debt=0.05,
        tax_rate=0.25,
        market_cap=1000.0,
        total_debt=200.0,
    )
    values.update(overrides)
    return WACCInputs(**values)


class DCFEngineTests(unittest.TestCase):
    def test_nopat_and_fcff_calculation(self) -> None:
        nopat = calculate_nopat(200.0, 0.25)
        self.assertEqual(150.0, nopat)
        self.assertEqual(
            145.0,
            calculate_fcff(
                nopat=nopat,
                depreciation_and_amortization=30.0,
                capex=25.0,
                change_in_operating_nwc=10.0,
            ),
        )

    def test_wacc_calculation(self) -> None:
        result = calculate_wacc(wacc_inputs())
        self.assertAlmostEqual(0.09, result.cost_of_equity)
        self.assertAlmostEqual(0.0375, result.after_tax_cost_of_debt)
        self.assertAlmostEqual(0.08125, result.wacc)

    def test_terminal_value(self) -> None:
        expected = 100.0 * 1.025 / (0.08 - 0.025)
        self.assertAlmostEqual(expected, calculate_terminal_value(100.0, 0.08, 0.025))

    def test_forecast_ev_equity_bridge_and_per_share(self) -> None:
        report = DCFEngine().calculate(
            anchors=anchors(), assumptions=assumptions(), wacc_inputs=wacc_inputs()
        )
        base = next(item for item in report.scenarios if item.scenario == "base")
        first = base.forecast[0]
        self.assertAlmostEqual(157.5, first.nopat)
        self.assertAlmostEqual(157.75, first.fcff)
        self.assertAlmostEqual(
            base.enterprise_value - 200.0 + 50.0, base.equity_value
        )
        self.assertAlmostEqual(base.equity_value / 100.0, base.implied_value_per_share)
        self.assertAlmostEqual(base.implied_value_per_share / 10.0 - 1, base.upside_downside)

    def test_scenario_adjustments_are_deterministic(self) -> None:
        report = DCFEngine().calculate(
            anchors=anchors(), assumptions=assumptions(), wacc_inputs=wacc_inputs()
        )
        indexed = {item.scenario: item for item in report.scenarios}
        self.assertAlmostEqual(0.04, indexed["bear"].forecast[0].assumptions.revenue_growth)
        self.assertAlmostEqual(0.05, indexed["base"].forecast[0].assumptions.revenue_growth)
        self.assertAlmostEqual(0.06, indexed["bull"].forecast[0].assumptions.revenue_growth)
        self.assertAlmostEqual(indexed["base"].wacc + 0.005, indexed["bear"].wacc)
        self.assertAlmostEqual(indexed["base"].terminal_growth + 0.005, indexed["bull"].terminal_growth)

    def test_configurable_sensitivity_and_invalid_cell(self) -> None:
        config = SensitivityConfig((0.02, 0.08), (0.03, 0.04))
        report = DCFEngine().calculate(
            anchors=anchors(),
            assumptions=assumptions(),
            wacc_inputs=wacc_inputs(),
            sensitivity_config=config,
        )
        self.assertEqual(4, len(report.sensitivity))
        self.assertEqual("invalid", report.sensitivity[0].status)
        self.assertIsNone(report.sensitivity[0].implied_value_per_share)
        self.assertEqual("available", report.sensitivity[-1].status)

    def test_wacc_not_above_terminal_growth_fails(self) -> None:
        with self.assertRaisesRegex(DCFValidationError, "greater than terminal_growth"):
            DCFEngine().calculate(
                anchors=anchors(),
                assumptions=assumptions(terminal_growth=0.09),
                wacc_inputs=wacc_inputs(),
            )

    def test_missing_assumption_fails_without_silent_guess(self) -> None:
        broken_year = replace(assumptions().years[0], revenue_growth=None)  # type: ignore[arg-type]
        broken = assumptions(years=(broken_year, *assumptions().years[1:]))
        with self.assertRaisesRegex(DCFValidationError, "Missing assumption"):
            DCFEngine().calculate(
                anchors=anchors(), assumptions=broken, wacc_inputs=wacc_inputs()
            )

    def test_nonpositive_shares_fail(self) -> None:
        with self.assertRaisesRegex(DCFValidationError, "valuation_shares"):
            DCFEngine().calculate(
                anchors=anchors(valuation_shares=0.0),
                assumptions=assumptions(),
                wacc_inputs=wacc_inputs(),
            )

    def test_warning_rules(self) -> None:
        extreme_years = tuple(
            replace(
                item,
                revenue_growth=0.30,
                operating_margin=0.0,
                capex_as_pct_revenue=0.50,
                operating_nwc_as_pct_revenue=0.20,
            )
            for item in assumptions().years
        )
        negative_beta = replace(
            wacc_inputs().beta,
            value=-0.10,
        )
        report = DCFEngine().calculate(
            anchors=anchors(finance_lease_inclusion_verified=False),
            assumptions=assumptions(years=extreme_years),
            wacc_inputs=wacc_inputs(beta=negative_beta),
        )
        codes = {warning.code for warning in report.warnings}
        self.assertIn("extreme_forecast_jump", codes)
        self.assertIn("extreme_margin_jump", codes)
        self.assertIn("abnormal_or_negative_fcff", codes)
        self.assertIn("extreme_nwc_jump", codes)
        self.assertIn("negative_or_extreme_beta", codes)
        self.assertIn("finance_lease_scope_unverified", codes)

    def test_invalid_tax_and_invalid_wacc_fail(self) -> None:
        bad_tax_years = tuple(replace(item, tax_rate=1.2) for item in assumptions().years)
        with self.assertRaisesRegex(DCFValidationError, "tax_rate"):
            DCFEngine().calculate(
                anchors=anchors(),
                assumptions=assumptions(years=bad_tax_years),
                wacc_inputs=wacc_inputs(),
            )
        with self.assertRaisesRegex(DCFValidationError, "Calculated WACC"):
            calculate_wacc(
                wacc_inputs(
                    risk_free_rate=RateInput(-2.0, "fixture", "2026-01-15")
                )
            )

    def test_beta_calculation(self) -> None:
        benchmark_returns = (0.01, -0.02, 0.03, 0.01)
        benchmark_prices = [100.0]
        company_prices = [50.0]
        for value in benchmark_returns:
            benchmark_prices.append(benchmark_prices[-1] * (1 + value))
            company_prices.append(company_prices[-1] * (1 + 2 * value))
        dates = tuple(f"2026-01-{day:02d}" for day in range(1, 6))
        records = []
        for ticker, prices in (("CL", company_prices), ("SPY", benchmark_prices)):
            records.extend(
                FinancialRecord(
                    ticker=ticker,
                    field="adjusted_close",
                    value=value,
                    period=period,
                    fiscal_year=None,
                    fiscal_quarter=None,
                    frequency="daily",
                    source="simfin",
                    status="available",
                )
                for period, value in zip(dates, prices)
            )
        estimate = calculate_beta(
            records,
            company_ticker="CL",
            benchmark_ticker="SPY",
            minimum_observations=4,
        )
        self.assertAlmostEqual(2.0, estimate.value)
        self.assertEqual(4, estimate.observation_count)

    def test_five_year_weekly_beta_uses_aligned_adjusted_close(self) -> None:
        benchmark_returns = (0.01, -0.02, 0.03, 0.01, -0.01)
        benchmark_prices = [100.0]
        company_prices = [50.0]
        for value in benchmark_returns:
            benchmark_prices.append(benchmark_prices[-1] * (1 + value))
            company_prices.append(company_prices[-1] * (1 + 1.5 * value))
        dates = (
            "2026-01-02",
            "2026-01-09",
            "2026-01-16",
            "2026-01-23",
            "2026-01-30",
            "2026-02-06",
        )
        records = []
        for ticker, prices in (("CL", company_prices), ("SPY", benchmark_prices)):
            records.extend(
                FinancialRecord(
                    ticker=ticker,
                    field="adjusted_close",
                    value=value,
                    period=period,
                    fiscal_year=None,
                    fiscal_quarter=None,
                    frequency="daily",
                    source="simfin",
                    status="available",
                )
                for period, value in zip(dates, prices)
            )
        records.append(
            FinancialRecord(
                ticker="CL",
                field="adjusted_close",
                value=999.0,
                period="2026-02-10",
                fiscal_year=None,
                fiscal_quarter=None,
                frequency="daily",
                source="simfin",
                status="available",
            )
        )
        estimate = calculate_valuation_beta(
            records,
            company_ticker="CL",
            end_date="2026-02-06",
            minimum_observations=5,
        )
        self.assertAlmostEqual(1.5, estimate.value)
        self.assertEqual("weekly", estimate.frequency)
        self.assertEqual("adjusted_close", estimate.price_field)
        self.assertEqual(5, estimate.observation_count)
        self.assertEqual("SPY", estimate.benchmark_ticker)

    def test_operating_nwc_and_forecast_change(self) -> None:
        self.assertEqual(
            100.0,
            calculate_operating_nwc(
                current_assets=400.0,
                cash=50.0,
                current_liabilities=300.0,
                short_term_debt=50.0,
            ),
        )
        report = DCFEngine().calculate(
            anchors=anchors(operating_nwc=80.0),
            assumptions=assumptions(),
            wacc_inputs=wacc_inputs(),
        )
        base = next(item for item in report.scenarios if item.scenario == "base")
        self.assertAlmostEqual(25.0, base.forecast[0].change_in_operating_nwc)

    def test_operating_nwc_missing_cash_or_short_term_debt_fails(self) -> None:
        for missing in ("cash", "short_term_debt"):
            values = dict(
                current_assets=400.0,
                cash=50.0,
                current_liabilities=300.0,
                short_term_debt=50.0,
            )
            values[missing] = None
            with self.subTest(missing=missing), self.assertRaisesRegex(
                DCFValidationError, f"Missing Operating NWC input: {missing}"
            ):
                calculate_operating_nwc(**values)

    def test_human_beta_override_is_explicit_and_preserves_metadata(self) -> None:
        reference = replace(wacc_inputs().beta, value=-0.2, frequency="weekly")
        override = RateInput(1.1, "human_override", "2026-01-15")
        inputs = wacc_inputs(
            beta=reference,
            raw_beta=replace(reference, value=-0.1, frequency="daily"),
            valuation_beta_source="five_year_weekly_adjusted_close",
            human_beta_override=override,
        )
        report = DCFEngine().calculate(
            anchors=anchors(), assumptions=assumptions(), wacc_inputs=inputs
        )
        self.assertEqual(1.1, report.valuation_beta)
        self.assertEqual("human_override", report.valuation_beta_source)
        self.assertEqual(override, report.beta_override)
        self.assertAlmostEqual(0.095, report.wacc.cost_of_equity)
        self.assertNotIn(
            "negative_or_extreme_beta",
            {warning.code for warning in report.warnings},
        )


if __name__ == "__main__":
    unittest.main()
