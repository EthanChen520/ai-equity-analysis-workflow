"""V1 deterministic 5-year FCFF DCF Engine。"""

from __future__ import annotations

import argparse
import csv
import json
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path
from statistics import median
from typing import Any, Mapping, Sequence

from .ingestion import FinancialDataIngestion
from .metric_engine import FinancialMetricEngine, USABLE_RECORD_STATUSES
from .records import FinancialRecord, normalize_ticker


FORECAST_YEARS = 5
SCENARIO_ADJUSTMENTS: Mapping[str, Mapping[str, float]] = {
    "bear": {
        "revenue_growth": -0.01,
        "operating_margin": -0.01,
        "wacc": 0.005,
        "terminal_growth": -0.005,
    },
    "base": {
        "revenue_growth": 0.0,
        "operating_margin": 0.0,
        "wacc": 0.0,
        "terminal_growth": 0.0,
    },
    "bull": {
        "revenue_growth": 0.01,
        "operating_margin": 0.01,
        "wacc": -0.005,
        "terminal_growth": 0.005,
    },
}
TERMINAL_CONCENTRATION_WARNING = 0.75
EXTREME_REVENUE_GROWTH = 0.20
EXTREME_MARGIN_CHANGE = 0.05


class DCFValidationError(ValueError):
    """区分 hard validation error 与可继续计算的 warning。"""

    def __init__(self, errors: Sequence[str]) -> None:
        self.errors = tuple(errors)
        super().__init__("; ".join(self.errors))


@dataclass(frozen=True, slots=True)
class RateInput:
    value: float
    source: str
    as_of_date: str


@dataclass(frozen=True, slots=True)
class BetaEstimate:
    value: float
    observation_count: int
    start_date: str
    end_date: str
    company_ticker: str
    benchmark_ticker: str
    price_field: str
    frequency: str = "daily"


@dataclass(frozen=True, slots=True)
class HistoricalAnchors:
    ticker: str
    period: str
    revenue: float
    ebit: float
    operating_margin: float
    depreciation_and_amortization: float
    capex: float
    current_assets: float
    current_liabilities: float
    cash: float
    short_term_debt: float
    operating_nwc: float
    operating_nwc_as_pct_revenue: float
    effective_tax_rate_reference: float | None
    effective_tax_rate_reference_years: tuple[int, ...]
    total_debt_for_valuation: float
    debt_observation_date: str
    latest_fy_gross_interest_expense: float
    average_debt: float
    cost_of_debt: float
    valuation_shares: float
    shares_observation_date: str
    current_price: float
    price_observation_date: str
    debt_scope: str
    finance_lease_inclusion_verified: bool


@dataclass(frozen=True, slots=True)
class ForecastYearAssumption:
    year: int
    revenue_growth: float
    operating_margin: float
    tax_rate: float
    depreciation_and_amortization_as_pct_revenue: float
    capex_as_pct_revenue: float
    operating_nwc_as_pct_revenue: float


@dataclass(frozen=True, slots=True)
class ForecastAssumptions:
    years: tuple[ForecastYearAssumption, ...]
    terminal_growth: float
    assumption_source: str
    assumption_as_of_date: str


@dataclass(frozen=True, slots=True)
class WACCInputs:
    risk_free_rate: RateInput
    beta: BetaEstimate
    equity_risk_premium: RateInput
    cost_of_debt: float
    tax_rate: float
    market_cap: float
    total_debt: float
    raw_beta: BetaEstimate | None = None
    valuation_beta_source: str = "provided_beta"
    human_beta_override: RateInput | None = None


@dataclass(frozen=True, slots=True)
class WACCResult:
    cost_of_equity: float
    after_tax_cost_of_debt: float
    equity_weight: float
    debt_weight: float
    wacc: float
    valuation_beta: float
    inputs: WACCInputs


@dataclass(frozen=True, slots=True)
class ForecastRow:
    year: int
    period: str
    assumptions: ForecastYearAssumption
    revenue: float
    ebit: float
    nopat: float
    depreciation_and_amortization: float
    capex: float
    operating_nwc: float
    change_in_operating_nwc: float
    fcff: float
    discount_factor: float
    discounted_fcff: float


@dataclass(frozen=True, slots=True)
class ValidationWarning:
    code: str
    message: str
    scenario: str | None = None


@dataclass(frozen=True, slots=True)
class ScenarioResult:
    scenario: str
    wacc: float
    terminal_growth: float
    forecast: tuple[ForecastRow, ...]
    terminal_value: float
    discounted_terminal_value: float
    enterprise_value: float
    total_debt: float
    cash: float
    equity_value: float
    valuation_shares: float
    implied_value_per_share: float
    current_price: float
    upside_downside: float
    terminal_value_concentration: float | None
    warnings: tuple[ValidationWarning, ...]


@dataclass(frozen=True, slots=True)
class SensitivityConfig:
    wacc_values: tuple[float, ...]
    terminal_growth_values: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class SensitivityCell:
    wacc: float
    terminal_growth: float
    implied_value_per_share: float | None
    status: str


@dataclass(frozen=True, slots=True)
class DCFReport:
    ticker: str
    methodology: str
    input_label: str
    historical_anchors: HistoricalAnchors
    base_assumptions: ForecastAssumptions
    raw_beta: BetaEstimate
    valuation_beta: float
    valuation_beta_metadata: BetaEstimate
    valuation_beta_source: str
    beta_override: RateInput | None
    wacc: WACCResult
    scenarios: tuple[ScenarioResult, ...]
    sensitivity: tuple[SensitivityCell, ...]
    warnings: tuple[ValidationWarning, ...]
    validation_status: str

    def as_dict(self) -> dict[str, Any]:
        output = asdict(self)
        output["raw_beta"] = _beta_metadata(self.raw_beta)
        output["valuation_beta_metadata"] = _beta_metadata(
            self.valuation_beta_metadata
        )
        return output


def _beta_metadata(estimate: BetaEstimate) -> dict[str, Any]:
    return {
        "beta": estimate.value,
        "start_date": estimate.start_date,
        "end_date": estimate.end_date,
        "frequency": estimate.frequency,
        "observations": estimate.observation_count,
        "benchmark": estimate.benchmark_ticker,
        "company_ticker": estimate.company_ticker,
        "price_field": estimate.price_field,
    }


def calculate_nopat(ebit: float, tax_rate: float) -> float:
    if not 0 <= tax_rate <= 1:
        raise DCFValidationError(("tax_rate must be between 0 and 1",))
    return ebit * (1 - tax_rate)


def calculate_fcff(
    *,
    nopat: float,
    depreciation_and_amortization: float,
    capex: float,
    change_in_operating_nwc: float,
) -> float:
    return (
        nopat
        + depreciation_and_amortization
        - capex
        - change_in_operating_nwc
    )


def calculate_operating_nwc(
    *,
    current_assets: float | None,
    cash: float | None,
    current_liabilities: float | None,
    short_term_debt: float | None,
) -> float:
    """计算 DCF Operating NWC；组成字段缺失时不做 zero-fill。"""
    values = {
        "current_assets": current_assets,
        "cash": cash,
        "current_liabilities": current_liabilities,
        "short_term_debt": short_term_debt,
    }
    missing = [name for name, value in values.items() if value is None]
    if missing:
        raise DCFValidationError(
            tuple(f"Missing Operating NWC input: {name}" for name in missing)
        )
    return (float(current_assets) - float(cash)) - (
        float(current_liabilities) - float(short_term_debt)
    )


def calculate_terminal_value(fcff_year_5: float, wacc: float, terminal_growth: float) -> float:
    if wacc <= terminal_growth:
        raise DCFValidationError(("WACC must be greater than terminal_growth",))
    return fcff_year_5 * (1 + terminal_growth) / (wacc - terminal_growth)


def calculate_cost_of_debt(gross_interest_expense: float, average_debt: float) -> float:
    if gross_interest_expense < 0:
        raise DCFValidationError(("gross_interest_expense must be a positive magnitude",))
    if average_debt <= 0:
        raise DCFValidationError(("average_debt must be greater than zero",))
    return gross_interest_expense / average_debt


def calculate_wacc(inputs: WACCInputs) -> WACCResult:
    errors: list[str] = []
    if not 0 <= inputs.tax_rate <= 1:
        errors.append("WACC tax_rate must be between 0 and 1")
    if inputs.market_cap < 0 or inputs.total_debt < 0:
        errors.append("market_cap and total_debt cannot be negative")
    capital = inputs.market_cap + inputs.total_debt
    if capital <= 0:
        errors.append("Debt plus equity capital must be greater than zero")
    if inputs.cost_of_debt < 0:
        errors.append("cost_of_debt cannot be negative")
    if not inputs.risk_free_rate.source or not inputs.risk_free_rate.as_of_date:
        errors.append("risk_free_rate requires source/date metadata")
    if not inputs.equity_risk_premium.source or not inputs.equity_risk_premium.as_of_date:
        errors.append("equity_risk_premium requires source/date metadata")
    if not inputs.valuation_beta_source:
        errors.append("valuation_beta_source is required")
    if inputs.human_beta_override is not None and (
        inputs.human_beta_override.source != "human_override"
        or not inputs.human_beta_override.as_of_date
    ):
        errors.append("Beta override requires source=human_override and date metadata")
    if errors:
        raise DCFValidationError(errors)
    valuation_beta = (
        inputs.human_beta_override.value
        if inputs.human_beta_override is not None
        else inputs.beta.value
    )
    cost_of_equity = (
        inputs.risk_free_rate.value
        + valuation_beta * inputs.equity_risk_premium.value
    )
    after_tax_cost_of_debt = inputs.cost_of_debt * (1 - inputs.tax_rate)
    equity_weight = inputs.market_cap / capital
    debt_weight = inputs.total_debt / capital
    wacc = equity_weight * cost_of_equity + debt_weight * after_tax_cost_of_debt
    if not 0 < wacc < 1:
        raise DCFValidationError(("Calculated WACC must be between 0 and 1",))
    return WACCResult(
        cost_of_equity,
        after_tax_cost_of_debt,
        equity_weight,
        debt_weight,
        wacc,
        valuation_beta,
        inputs,
    )


def _daily_price_map(
    records: Sequence[FinancialRecord], ticker: str, field: str
) -> dict[str, float]:
    return {
        str(record.period): float(record.value)
        for record in records
        if record.ticker == ticker
        and record.field == field
        and record.frequency == "daily"
        and record.status == "available"
        and record.period is not None
        and record.value is not None
        and float(record.value) > 0
    }


def calculate_beta(
    records: Sequence[FinancialRecord],
    *,
    company_ticker: str,
    benchmark_ticker: str = "SPY",
    minimum_observations: int = 30,
    frequency: str = "daily",
    start_date: str | None = None,
    end_date: str | None = None,
    allow_close_fallback: bool = True,
) -> BetaEstimate:
    company = normalize_ticker(company_ticker)
    benchmark = normalize_ticker(benchmark_ticker)
    field = "adjusted_close"
    company_prices = _daily_price_map(records, company, field)
    benchmark_prices = _daily_price_map(records, benchmark, field)
    if allow_close_fallback and (len(company_prices) < 2 or len(benchmark_prices) < 2):
        field = "close"
        company_prices = _daily_price_map(records, company, field)
        benchmark_prices = _daily_price_map(records, benchmark, field)
    if frequency not in {"daily", "weekly"}:
        raise DCFValidationError(("Beta frequency must be daily or weekly",))
    dates = sorted(
        period
        for period in set(company_prices).intersection(benchmark_prices)
        if (start_date is None or period >= start_date)
        and (end_date is None or period <= end_date)
    )
    if frequency == "weekly":
        weekly_dates: dict[tuple[int, int], str] = {}
        for period in dates:
            iso = date.fromisoformat(period).isocalendar()
            weekly_dates[(iso.year, iso.week)] = period
        dates = sorted(weekly_dates.values())
    paired_returns: list[tuple[str, float, float]] = []
    for previous_date, current_date in zip(dates, dates[1:]):
        company_return = company_prices[current_date] / company_prices[previous_date] - 1
        benchmark_return = (
            benchmark_prices[current_date] / benchmark_prices[previous_date] - 1
        )
        paired_returns.append((current_date, company_return, benchmark_return))
    if len(paired_returns) < minimum_observations:
        raise DCFValidationError(
            (f"Beta requires at least {minimum_observations} aligned return observations",)
        )
    company_mean = sum(item[1] for item in paired_returns) / len(paired_returns)
    benchmark_mean = sum(item[2] for item in paired_returns) / len(paired_returns)
    covariance = sum(
        (item[1] - company_mean) * (item[2] - benchmark_mean)
        for item in paired_returns
    )
    benchmark_variance = sum(
        (item[2] - benchmark_mean) ** 2 for item in paired_returns
    )
    if benchmark_variance == 0:
        raise DCFValidationError(("Benchmark return variance must be non-zero",))
    return BetaEstimate(
        value=covariance / benchmark_variance,
        observation_count=len(paired_returns),
        start_date=paired_returns[0][0],
        end_date=paired_returns[-1][0],
        company_ticker=company,
        benchmark_ticker=benchmark,
        price_field=field,
        frequency=frequency,
    )


def calculate_valuation_beta(
    records: Sequence[FinancialRecord],
    *,
    company_ticker: str,
    benchmark_ticker: str = "SPY",
    end_date: str | None = None,
    minimum_observations: int = 156,
) -> BetaEstimate:
    """使用五年 aligned weekly adjusted-close returns 计算长期估值 beta。"""
    company = normalize_ticker(company_ticker)
    benchmark = normalize_ticker(benchmark_ticker)
    company_prices = _daily_price_map(records, company, "adjusted_close")
    benchmark_prices = _daily_price_map(records, benchmark, "adjusted_close")
    common_dates = sorted(set(company_prices).intersection(benchmark_prices))
    if not common_dates:
        raise DCFValidationError(
            ("Valuation beta requires aligned adjusted-close observations",)
        )
    window_end = date.fromisoformat(end_date or common_dates[-1])
    window_start = _years_before(window_end, 5)
    return calculate_beta(
        records,
        company_ticker=company,
        benchmark_ticker=benchmark,
        minimum_observations=minimum_observations,
        frequency="weekly",
        start_date=window_start.isoformat(),
        end_date=window_end.isoformat(),
        allow_close_fallback=False,
    )


def _years_before(value: date, years: int) -> date:
    """处理 leap-day，使回看窗口保持 calendar-year 口径。"""
    try:
        return value.replace(year=value.year - years)
    except ValueError:
        return value.replace(year=value.year - years, day=28)


def _latest_record(
    records: Sequence[FinancialRecord], field: str, frequency: str
) -> FinancialRecord | None:
    candidates = [
        record
        for record in records
        if record.field == field
        and record.frequency == frequency
        and record.status in USABLE_RECORD_STATUSES
        and record.value is not None
        and record.period is not None
    ]
    return max(candidates, key=lambda item: item.period or "") if candidates else None


def extract_historical_anchors(
    records: Sequence[FinancialRecord], *, ticker: str
) -> HistoricalAnchors:
    normalized = normalize_ticker(ticker)
    company_records = [record for record in records if record.ticker == normalized]
    metric_engine = FinancialMetricEngine()
    quarters = metric_engine._quarter_snapshots(company_records)
    latest_ttm, _, _ = metric_engine._ttm_snapshots(normalized, quarters)
    latest_quarter = quarters[-1] if quarters else None
    errors: list[str] = []
    required_ttm = {
        "revenue": latest_ttm.values.get("revenue"),
        "ebit": latest_ttm.values.get("operating_income"),
        "depreciation_and_amortization": latest_ttm.values.get(
            "depreciation_and_amortization"
        ),
        "capex": latest_ttm.values.get("capex"),
    }
    for name, value in required_ttm.items():
        if value is None:
            errors.append(f"Missing historical anchor: {name}")
    if latest_quarter is None:
        errors.append("Missing latest quarterly balance-sheet anchor")
    balance_values = latest_quarter.values if latest_quarter else {}
    for field in (
        "current_assets",
        "current_liabilities",
        "cash",
        "short_term_debt",
        "long_term_debt",
    ):
        if balance_values.get(field) is None:
            errors.append(f"Missing historical anchor: {field}")
    shares = _latest_record(company_records, "shares_outstanding", "instant")
    price = _latest_record(company_records, "close", "daily")
    if shares is None:
        errors.append("Missing valuation_shares")
    if price is None:
        errors.append("Missing current_price")

    annual_interest = [
        record
        for record in company_records
        if record.field == "interest_expense"
        and record.frequency == "annual"
        and record.status == "available"
        and record.value is not None
        and record.fiscal_year is not None
    ]
    latest_interest = max(annual_interest, key=lambda item: int(item.fiscal_year or 0)) if annual_interest else None
    if latest_interest is None:
        errors.append("Missing latest FY gross interest expense")
    annual_debt: dict[int, float] = {}
    for year in sorted(
        {
            int(record.fiscal_year)
            for record in company_records
            if record.frequency == "annual" and record.fiscal_year is not None
        }
    ):
        short = next(
            (
                float(record.value)
                for record in company_records
                if record.frequency == "annual"
                and record.fiscal_year == year
                and record.field == "short_term_debt"
                and record.status in USABLE_RECORD_STATUSES
                and record.value is not None
            ),
            None,
        )
        long = next(
            (
                float(record.value)
                for record in company_records
                if record.frequency == "annual"
                and record.fiscal_year == year
                and record.field == "long_term_debt"
                and record.status in USABLE_RECORD_STATUSES
                and record.value is not None
            ),
            None,
        )
        if short is not None and long is not None:
            annual_debt[year] = short + long
    average_debt: float | None = None
    if latest_interest is not None:
        interest_year = int(latest_interest.fiscal_year or 0)
        if interest_year in annual_debt and interest_year - 1 in annual_debt:
            average_debt = (annual_debt[interest_year] + annual_debt[interest_year - 1]) / 2
        elif interest_year in annual_debt:
            average_debt = annual_debt[interest_year]
    if average_debt is None or average_debt <= 0:
        errors.append("Missing positive average debt for Cost of Debt")
    if errors:
        raise DCFValidationError(errors)

    revenue = float(required_ttm["revenue"])
    ebit = float(required_ttm["ebit"])
    current_assets = float(balance_values["current_assets"])
    current_liabilities = float(balance_values["current_liabilities"])
    cash = float(balance_values["cash"])
    short_term_debt = float(balance_values["short_term_debt"])
    operating_nwc = calculate_operating_nwc(
        current_assets=current_assets,
        cash=cash,
        current_liabilities=current_liabilities,
        short_term_debt=short_term_debt,
    )
    total_debt = short_term_debt + float(
        balance_values["long_term_debt"]
    )
    annual_tax_values: dict[int, dict[str, float]] = {}
    for record in company_records:
        if (
            record.frequency == "annual"
            and record.fiscal_year is not None
            and record.field in {"pretax_income", "income_tax"}
            and record.status in USABLE_RECORD_STATUSES
            and record.value is not None
        ):
            annual_tax_values.setdefault(int(record.fiscal_year), {})[
                record.field
            ] = float(record.value)
    valid_tax_rates: list[tuple[int, float]] = []
    for year, values in annual_tax_values.items():
        pretax_income = values.get("pretax_income")
        income_tax = values.get("income_tax")
        if pretax_income is None or income_tax is None or pretax_income <= 0 or income_tax >= 0:
            continue
        rate = -income_tax / pretax_income
        if 0 <= rate <= 1:
            valid_tax_rates.append((year, rate))
    recent_tax_rates = sorted(valid_tax_rates, reverse=True)[:3]
    tax_reference = (
        median(rate for _, rate in recent_tax_rates)
        if len(recent_tax_rates) == 3
        else None
    )
    gross_interest = float(latest_interest.value)
    return HistoricalAnchors(
        ticker=normalized,
        period=str(latest_ttm.period),
        revenue=revenue,
        ebit=ebit,
        operating_margin=ebit / revenue,
        depreciation_and_amortization=float(
            required_ttm["depreciation_and_amortization"]
        ),
        capex=float(required_ttm["capex"]),
        current_assets=current_assets,
        current_liabilities=current_liabilities,
        cash=cash,
        short_term_debt=short_term_debt,
        operating_nwc=operating_nwc,
        operating_nwc_as_pct_revenue=operating_nwc / revenue,
        effective_tax_rate_reference=tax_reference,
        effective_tax_rate_reference_years=tuple(
            year for year, _ in recent_tax_rates
        ),
        total_debt_for_valuation=total_debt,
        debt_observation_date=str(latest_quarter.period),
        latest_fy_gross_interest_expense=gross_interest,
        average_debt=float(average_debt),
        cost_of_debt=calculate_cost_of_debt(gross_interest, float(average_debt)),
        valuation_shares=float(shares.value),
        shares_observation_date=str(shares.period),
        current_price=float(price.value),
        price_observation_date=str(price.period),
        debt_scope="SimFin short_term_debt + long_term_debt",
        finance_lease_inclusion_verified=False,
    )


def sample_forecast_assumptions(as_of_date: str) -> ForecastAssumptions:
    """仅用于 sample；不是 AI 或投资建议。"""
    growth = (0.04, 0.04, 0.035, 0.03, 0.03)
    margin = (0.210, 0.213, 0.216, 0.218, 0.220)
    nwc_ratio = (-0.050, -0.045, -0.040, -0.035, -0.030)
    years = tuple(
        ForecastYearAssumption(
            year=index,
            revenue_growth=growth[index - 1],
            operating_margin=margin[index - 1],
            tax_rate=0.22,
            depreciation_and_amortization_as_pct_revenue=0.030,
            capex_as_pct_revenue=0.028,
            operating_nwc_as_pct_revenue=nwc_ratio[index - 1],
        )
        for index in range(1, FORECAST_YEARS + 1)
    )
    return ForecastAssumptions(
        years=years,
        terminal_growth=0.015,
        assumption_source="SAMPLE_USER_SUPPLIED_NOT_AI_RECOMMENDATION",
        assumption_as_of_date=as_of_date,
    )


def default_sensitivity_config(base_wacc: float, terminal_growth: float) -> SensitivityConfig:
    return SensitivityConfig(
        wacc_values=tuple(base_wacc + adjustment for adjustment in (-0.01, -0.005, 0, 0.005, 0.01)),
        terminal_growth_values=tuple(
            terminal_growth + adjustment for adjustment in (-0.005, -0.0025, 0, 0.0025, 0.005)
        ),
    )


class DCFEngine:
    """执行 assumptions-driven FCFF forecast、scenarios 与 sensitivity。"""

    def calculate(
        self,
        *,
        anchors: HistoricalAnchors,
        assumptions: ForecastAssumptions,
        wacc_inputs: WACCInputs,
        sensitivity_config: SensitivityConfig | None = None,
    ) -> DCFReport:
        self._validate_inputs(anchors, assumptions)
        wacc_result = calculate_wacc(wacc_inputs)
        if wacc_result.wacc <= assumptions.terminal_growth:
            raise DCFValidationError(("WACC must be greater than terminal_growth",))
        scenario_results = tuple(
            self._scenario(
                scenario,
                anchors=anchors,
                assumptions=assumptions,
                base_wacc=wacc_result.wacc,
            )
            for scenario in ("bear", "base", "bull")
        )
        base = next(result for result in scenario_results if result.scenario == "base")
        sensitivity = self._sensitivity(
            base.forecast,
            anchors,
            sensitivity_config
            or default_sensitivity_config(wacc_result.wacc, assumptions.terminal_growth),
        )
        warnings = [warning for result in scenario_results for warning in result.warnings]
        if wacc_result.valuation_beta <= 0 or wacc_result.valuation_beta > 2:
            warnings.append(
                ValidationWarning(
                    "negative_or_extreme_beta",
                    "Valuation beta is non-positive or above 2; WACC was not silently clamped.",
                )
            )
        raw_beta = wacc_inputs.raw_beta or wacc_inputs.beta
        if raw_beta.value <= 0:
            warnings.append(
                ValidationWarning(
                    "negative_raw_beta_diagnostic",
                    "Short-window diagnostic beta is non-positive and is not used as the default valuation beta.",
                )
            )
        if wacc_result.wacc < 0.05 or wacc_result.wacc > 0.20:
            warnings.append(
                ValidationWarning(
                    "wacc_assumption_boundary",
                    "Calculated WACC is outside the V1 review range of 5% to 20%.",
                )
            )
        if not anchors.finance_lease_inclusion_verified:
            warnings.append(
                ValidationWarning(
                    "finance_lease_scope_unverified",
                    "Provider debt is used, but Finance Lease inclusion was not independently verified.",
                )
            )
        anchor_age = (
            date.fromisoformat(anchors.price_observation_date)
            - date.fromisoformat(anchors.period)
        ).days
        if anchor_age > 180:
            warnings.append(
                ValidationWarning(
                    "stale_historical_anchor",
                    f"Historical financial anchor precedes the price date by {anchor_age} days.",
                )
            )
        warnings.append(
            ValidationWarning(
                "operating_lease_scope",
                "V1 excludes Operating Lease from debt; lease-heavy exposure was not separately assessed.",
            )
        )
        if anchors.effective_tax_rate_reference is None:
            warnings.append(
                ValidationWarning(
                    "historical_tax_rate_reference_unavailable",
                    "Three complete valid FY effective tax rates were not available; forecast tax remains an explicit assumption.",
                )
            )
        return DCFReport(
            ticker=anchors.ticker,
            methodology="V1.1 5-year FCFF + WACC + Gordon Growth",
            input_label=assumptions.assumption_source,
            historical_anchors=anchors,
            base_assumptions=assumptions,
            raw_beta=raw_beta,
            valuation_beta=wacc_result.valuation_beta,
            valuation_beta_metadata=wacc_inputs.beta,
            valuation_beta_source=(
                "human_override"
                if wacc_inputs.human_beta_override is not None
                else wacc_inputs.valuation_beta_source
            ),
            beta_override=wacc_inputs.human_beta_override,
            wacc=wacc_result,
            scenarios=scenario_results,
            sensitivity=sensitivity,
            warnings=tuple(warnings),
            validation_status="valid_with_warnings" if warnings else "valid",
        )

    @staticmethod
    def _validate_inputs(
        anchors: HistoricalAnchors, assumptions: ForecastAssumptions
    ) -> None:
        errors: list[str] = []
        critical = {
            "revenue": anchors.revenue,
            "ebit": anchors.ebit,
            "operating_nwc": anchors.operating_nwc,
            "cash": anchors.cash,
            "total_debt": anchors.total_debt_for_valuation,
            "valuation_shares": anchors.valuation_shares,
            "current_price": anchors.current_price,
        }
        for name, value in critical.items():
            if value is None:
                errors.append(f"Missing critical input: {name}")
        if anchors.valuation_shares is not None and anchors.valuation_shares <= 0:
            errors.append("valuation_shares must be greater than zero")
        if anchors.current_price is not None and anchors.current_price <= 0:
            errors.append("current_price must be greater than zero")
        if len(assumptions.years) != FORECAST_YEARS:
            errors.append("Exactly five forecast-year assumptions are required")
        if not assumptions.assumption_source or not assumptions.assumption_as_of_date:
            errors.append("Forecast assumptions require source/date metadata")
        for expected_year, item in enumerate(assumptions.years, start=1):
            if item.year != expected_year:
                errors.append("Forecast assumptions must contain ordered years 1-5")
            values = asdict(item)
            for name, value in values.items():
                if name != "year" and value is None:
                    errors.append(f"Missing assumption Y{item.year}: {name}")
            if item.tax_rate is not None and not 0 <= item.tax_rate <= 1:
                errors.append(f"Invalid tax_rate in Y{item.year}")
            if item.revenue_growth is not None and item.revenue_growth <= -1:
                errors.append(f"revenue_growth must be greater than -100% in Y{item.year}")
            if item.operating_margin is not None and not -1 <= item.operating_margin <= 1:
                errors.append(f"Invalid operating_margin in Y{item.year}")
            if (
                item.depreciation_and_amortization_as_pct_revenue is not None
                and item.depreciation_and_amortization_as_pct_revenue < 0
            ):
                errors.append(f"D&A / Revenue cannot be negative in Y{item.year}")
            if item.capex_as_pct_revenue is not None and item.capex_as_pct_revenue < 0:
                errors.append(f"CapEx / Revenue cannot be negative in Y{item.year}")
        if assumptions.terminal_growth <= -1:
            errors.append("terminal_growth must be greater than -100%")
        if errors:
            raise DCFValidationError(errors)

    def _scenario(
        self,
        scenario: str,
        *,
        anchors: HistoricalAnchors,
        assumptions: ForecastAssumptions,
        base_wacc: float,
    ) -> ScenarioResult:
        adjustment = SCENARIO_ADJUSTMENTS[scenario]
        wacc = base_wacc + adjustment["wacc"]
        terminal_growth = assumptions.terminal_growth + adjustment["terminal_growth"]
        if not 0 < wacc < 1:
            raise DCFValidationError((f"Invalid {scenario} WACC",))
        if wacc <= terminal_growth:
            raise DCFValidationError((f"{scenario} WACC must exceed terminal_growth",))
        adjusted = tuple(
            ForecastYearAssumption(
                year=item.year,
                revenue_growth=item.revenue_growth + adjustment["revenue_growth"],
                operating_margin=item.operating_margin + adjustment["operating_margin"],
                tax_rate=item.tax_rate,
                depreciation_and_amortization_as_pct_revenue=item.depreciation_and_amortization_as_pct_revenue,
                capex_as_pct_revenue=item.capex_as_pct_revenue,
                operating_nwc_as_pct_revenue=item.operating_nwc_as_pct_revenue,
            )
            for item in assumptions.years
        )
        forecast = self._forecast(anchors, adjusted, wacc)
        terminal_value = calculate_terminal_value(
            forecast[-1].fcff, wacc, terminal_growth
        )
        discounted_terminal = terminal_value * forecast[-1].discount_factor
        enterprise_value = sum(item.discounted_fcff for item in forecast) + discounted_terminal
        equity_value = enterprise_value - anchors.total_debt_for_valuation + anchors.cash
        implied = equity_value / anchors.valuation_shares
        concentration = discounted_terminal / enterprise_value if enterprise_value > 0 else None
        warnings = self._warnings(
            scenario,
            anchors=anchors,
            assumptions=adjusted,
            forecast=forecast,
            concentration=concentration,
            terminal_growth=terminal_growth,
            wacc=wacc,
            implied_value_per_share=implied,
        )
        return ScenarioResult(
            scenario=scenario,
            wacc=wacc,
            terminal_growth=terminal_growth,
            forecast=forecast,
            terminal_value=terminal_value,
            discounted_terminal_value=discounted_terminal,
            enterprise_value=enterprise_value,
            total_debt=anchors.total_debt_for_valuation,
            cash=anchors.cash,
            equity_value=equity_value,
            valuation_shares=anchors.valuation_shares,
            implied_value_per_share=implied,
            current_price=anchors.current_price,
            upside_downside=implied / anchors.current_price - 1,
            terminal_value_concentration=concentration,
            warnings=warnings,
        )

    @staticmethod
    def _forecast(
        anchors: HistoricalAnchors,
        assumptions: Sequence[ForecastYearAssumption],
        wacc: float,
    ) -> tuple[ForecastRow, ...]:
        revenue = anchors.revenue
        prior_operating_nwc = anchors.operating_nwc
        anchor_date = date.fromisoformat(anchors.period)
        rows: list[ForecastRow] = []
        for item in assumptions:
            revenue *= 1 + item.revenue_growth
            ebit = revenue * item.operating_margin
            nopat = calculate_nopat(ebit, item.tax_rate)
            depreciation = revenue * item.depreciation_and_amortization_as_pct_revenue
            capex = revenue * item.capex_as_pct_revenue
            operating_nwc = revenue * item.operating_nwc_as_pct_revenue
            change_in_operating_nwc = operating_nwc - prior_operating_nwc
            fcff = calculate_fcff(
                nopat=nopat,
                depreciation_and_amortization=depreciation,
                capex=capex,
                change_in_operating_nwc=change_in_operating_nwc,
            )
            discount_factor = 1 / (1 + wacc) ** item.year
            rows.append(
                ForecastRow(
                    year=item.year,
                    period=date(
                        anchor_date.year + item.year,
                        anchor_date.month,
                        anchor_date.day,
                    ).isoformat(),
                    assumptions=item,
                    revenue=revenue,
                    ebit=ebit,
                    nopat=nopat,
                    depreciation_and_amortization=depreciation,
                    capex=capex,
                    operating_nwc=operating_nwc,
                    change_in_operating_nwc=change_in_operating_nwc,
                    fcff=fcff,
                    discount_factor=discount_factor,
                    discounted_fcff=fcff * discount_factor,
                )
            )
            prior_operating_nwc = operating_nwc
        return tuple(rows)

    @staticmethod
    def _warnings(
        scenario: str,
        *,
        anchors: HistoricalAnchors,
        assumptions: Sequence[ForecastYearAssumption],
        forecast: Sequence[ForecastRow],
        concentration: float | None,
        terminal_growth: float,
        wacc: float,
        implied_value_per_share: float,
    ) -> tuple[ValidationWarning, ...]:
        warnings: list[ValidationWarning] = []
        if any(abs(item.revenue_growth) > EXTREME_REVENUE_GROWTH for item in assumptions):
            warnings.append(
                ValidationWarning(
                    "extreme_forecast_jump",
                    "At least one Revenue growth assumption exceeds 20% in magnitude.",
                    scenario,
                )
            )
        previous_margin = anchors.operating_margin
        if any(
            abs(item.operating_margin - previous) > EXTREME_MARGIN_CHANGE
            for item, previous in zip(
                assumptions, (previous_margin, *(item.operating_margin for item in assumptions[:-1]))
            )
        ):
            warnings.append(
                ValidationWarning(
                    "extreme_margin_jump",
                    "At least one annual Operating Margin change exceeds 5 percentage points.",
                    scenario,
                )
            )
        first_nwc_ratio = forecast[0].operating_nwc / forecast[0].revenue
        anchor_nwc_ratio = anchors.operating_nwc / anchors.revenue
        if abs(first_nwc_ratio - anchor_nwc_ratio) > 0.05:
            warnings.append(
                ValidationWarning(
                    "extreme_nwc_jump",
                    "Year 1 Operating NWC / Revenue differs from the historical anchor by more than 5 percentage points.",
                    scenario,
                )
            )
        if any(item.fcff <= 0 for item in forecast):
            warnings.append(
                ValidationWarning(
                    "abnormal_or_negative_fcff",
                    "At least one forecast FCFF is zero or negative.",
                    scenario,
                )
            )
        if concentration is not None and concentration > TERMINAL_CONCENTRATION_WARNING:
            warnings.append(
                ValidationWarning(
                    "terminal_value_concentration",
                    "Discounted Terminal Value exceeds 75% of Enterprise Value.",
                    scenario,
                )
            )
        if terminal_growth > 0.04:
            warnings.append(
                ValidationWarning(
                    "assumption_boundary",
                    "Terminal growth exceeds the V1 4% warning boundary.",
                    scenario,
                )
            )
        if wacc - terminal_growth < 0.01:
            warnings.append(
                ValidationWarning(
                    "narrow_terminal_spread",
                    "WACC minus terminal growth is below 1 percentage point.",
                    scenario,
                )
            )
        if implied_value_per_share <= 0 or implied_value_per_share > anchors.current_price * 5:
            warnings.append(
                ValidationWarning(
                    "extreme_valuation_output",
                    "Implied value is non-positive or exceeds five times the current market price.",
                    scenario,
                )
            )
        return tuple(warnings)

    @staticmethod
    def _sensitivity(
        forecast: Sequence[ForecastRow],
        anchors: HistoricalAnchors,
        config: SensitivityConfig,
    ) -> tuple[SensitivityCell, ...]:
        cells: list[SensitivityCell] = []
        for wacc in config.wacc_values:
            for terminal_growth in config.terminal_growth_values:
                if not 0 < wacc < 1 or wacc <= terminal_growth:
                    cells.append(
                        SensitivityCell(wacc, terminal_growth, None, "invalid")
                    )
                    continue
                discounted_fcff = sum(
                    item.fcff / (1 + wacc) ** item.year for item in forecast
                )
                terminal = calculate_terminal_value(
                    forecast[-1].fcff, wacc, terminal_growth
                ) / (1 + wacc) ** FORECAST_YEARS
                enterprise = discounted_fcff + terminal
                equity = enterprise - anchors.total_debt_for_valuation + anchors.cash
                cells.append(
                    SensitivityCell(
                        wacc,
                        terminal_growth,
                        equity / anchors.valuation_shares,
                        "available",
                    )
                )
        return tuple(cells)


def write_dcf_json(report: DCFReport, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(report.as_dict(), handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def read_financial_records_csv(path: Path) -> tuple[FinancialRecord, ...]:
    """读取 production unified-record CSV，不推断缺失值。"""
    records: list[FinancialRecord] = []
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            raw_value = row["value"]
            value: float | int | None
            if raw_value == "":
                value = None
            else:
                parsed = float(raw_value)
                value = int(parsed) if parsed.is_integer() else parsed
            records.append(
                FinancialRecord(
                    ticker=row["ticker"],
                    field=row["field"],
                    value=value,
                    period=row["period"] or None,
                    fiscal_year=int(row["fiscal_year"]) if row["fiscal_year"] else None,
                    fiscal_quarter=row["fiscal_quarter"] or None,
                    frequency=row["frequency"],
                    source=row["source"],
                    status=row["status"],
                )
            )
    return tuple(records)


def write_dcf_markdown(report: DCFReport, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    base = next(item for item in report.scenarios if item.scenario == "base")
    lines = [
        "# CL DCF Sample",
        "",
        f"Input label: `{report.input_label}`",
        "",
        "## Historical anchors",
        "",
        "| Period | Revenue | EBIT | Operating NWC | Cash | Debt | Shares | Current price |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
        (
            f"| {report.historical_anchors.period} | {report.historical_anchors.revenue:,.0f} "
            f"| {report.historical_anchors.ebit:,.0f} | {report.historical_anchors.operating_nwc:,.0f} "
            f"| {report.historical_anchors.cash:,.0f} | "
            f"{report.historical_anchors.total_debt_for_valuation:,.0f} | "
            f"{report.historical_anchors.valuation_shares:,.0f} | "
            f"{report.historical_anchors.current_price:,.2f} |"
        ),
        "",
        (
            f"Shares observation: `{report.historical_anchors.shares_observation_date}`; "
            f"price observation: `{report.historical_anchors.price_observation_date}`."
        ),
        (
            "Three-FY effective tax-rate median reference: "
            + (
                f"`{report.historical_anchors.effective_tax_rate_reference:.2%}` "
                f"({', '.join(str(year) for year in report.historical_anchors.effective_tax_rate_reference_years)})"
                if report.historical_anchors.effective_tax_rate_reference is not None
                else "`unavailable`"
            )
            + "; forecast tax remains an explicit assumption."
        ),
        "",
        "## WACC",
        "",
        "| Risk-free | Beta | ERP | Pre-tax cost of debt | Cost of equity | After-tax cost of debt | WACC |",
        "|---:|---:|---:|---:|---:|---:|---:|",
        (
            f"| {report.wacc.inputs.risk_free_rate.value:.2%} | {report.valuation_beta:.3f} "
            f"| {report.wacc.inputs.equity_risk_premium.value:.2%} "
            f"| {report.wacc.inputs.cost_of_debt:.2%} | {report.wacc.cost_of_equity:.2%} "
            f"| {report.wacc.after_tax_cost_of_debt:.2%} | {report.wacc.wacc:.2%} |"
        ),
        "",
        (
            f"Raw diagnostic beta: `{report.raw_beta.value:.3f}` "
            f"({report.raw_beta.frequency}, {report.raw_beta.observation_count} observations, "
            f"{report.raw_beta.start_date} to {report.raw_beta.end_date}); "
            f"valuation beta source: `{report.valuation_beta_source}`."
        ),
        "",
        "## Scenarios",
        "",
        "| Scenario | WACC | Terminal growth | EV | Equity value | Implied/share | Upside/downside |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for item in report.scenarios:
        lines.append(
            f"| {item.scenario} | {item.wacc:.2%} | {item.terminal_growth:.2%} "
            f"| {item.enterprise_value:,.0f} | {item.equity_value:,.0f} "
            f"| {item.implied_value_per_share:,.2f} | {item.upside_downside:.1%} |"
        )
    lines.extend(
        [
            "",
            "## Base assumptions",
            "",
            "| Year | Revenue growth | Operating margin | Tax rate | D&A / Revenue | CapEx / Revenue | Operating NWC / Revenue |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in base.forecast:
        item = row.assumptions
        lines.append(
            f"| Y{row.year} | {item.revenue_growth:.1%} | {item.operating_margin:.1%} "
            f"| {item.tax_rate:.1%} | {item.depreciation_and_amortization_as_pct_revenue:.1%} "
            f"| {item.capex_as_pct_revenue:.1%} | {item.operating_nwc_as_pct_revenue:.1%} |"
        )
    lines.extend(
        [
            "",
            "## Base forecast",
            "",
            "| Year | Revenue | EBIT | NOPAT | D&A | CapEx | Change in Operating NWC | FCFF | Discounted FCFF |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in base.forecast:
        lines.append(
            f"| Y{row.year} | {row.revenue:,.0f} | {row.ebit:,.0f} | {row.nopat:,.0f} "
            f"| {row.depreciation_and_amortization:,.0f} | {row.capex:,.0f} "
            f"| {row.change_in_operating_nwc:,.0f} | {row.fcff:,.0f} | {row.discounted_fcff:,.0f} |"
        )
    wacc_values = tuple(dict.fromkeys(item.wacc for item in report.sensitivity))
    growth_values = tuple(
        dict.fromkeys(item.terminal_growth for item in report.sensitivity)
    )
    sensitivity = {
        (item.wacc, item.terminal_growth): item for item in report.sensitivity
    }
    lines.extend(
        [
            "",
            "## Implied value / share sensitivity",
            "",
            "| WACC \\ Terminal growth | "
            + " | ".join(f"{value:.2%}" for value in growth_values)
            + " |",
            "|---|" + "---:|" * len(growth_values),
        ]
    )
    for wacc in wacc_values:
        cells = []
        for growth in growth_values:
            cell = sensitivity[(wacc, growth)]
            cells.append(
                "invalid"
                if cell.implied_value_per_share is None
                else f"{cell.implied_value_per_share:,.2f}"
            )
        lines.append(f"| {wacc:.2%} | " + " | ".join(cells) + " |")
    lines.extend(["", "## Warnings", ""])
    lines.extend(
        f"- `{warning.code}` ({warning.scenario or 'all'}): {warning.message}"
        for warning in report.warnings
    )
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate V1.1 deterministic CL DCF sample")
    parser.add_argument("--ticker", default="CL")
    parser.add_argument("--as-of-date", default=date.today().isoformat())
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--markdown", type=Path)
    parser.add_argument("--records", type=Path)
    return parser


def main() -> None:
    args = _parser().parse_args()
    as_of = date.fromisoformat(args.as_of_date)
    records = (
        read_financial_records_csv(args.records)
        if args.records
        else FinancialDataIngestion.from_env().fetch(
            args.ticker,
            start_year=as_of.year - 3,
            end_year=as_of.year,
            price_start=_years_before(as_of, 5).isoformat(),
            price_end=as_of.isoformat(),
            benchmark_ticker="SPY",
        )
    )
    anchors = extract_historical_anchors(records, ticker=args.ticker)
    raw_beta = calculate_beta(
        records,
        company_ticker=args.ticker,
        benchmark_ticker="SPY",
        start_date=(as_of - timedelta(days=420)).isoformat(),
        end_date=as_of.isoformat(),
    )
    valuation_beta = calculate_valuation_beta(
        records,
        company_ticker=args.ticker,
        benchmark_ticker="SPY",
        end_date=as_of.isoformat(),
    )
    assumptions = sample_forecast_assumptions(args.as_of_date)
    wacc_inputs = WACCInputs(
        risk_free_rate=RateInput(
            0.0425, "SAMPLE_USER_SUPPLIED_EXTERNAL_INPUT", args.as_of_date
        ),
        beta=valuation_beta,
        equity_risk_premium=RateInput(
            0.0500, "SAMPLE_USER_SUPPLIED_EXTERNAL_INPUT", args.as_of_date
        ),
        cost_of_debt=anchors.cost_of_debt,
        tax_rate=0.22,
        market_cap=anchors.current_price * anchors.valuation_shares,
        total_debt=anchors.total_debt_for_valuation,
        raw_beta=raw_beta,
        valuation_beta_source="five_year_weekly_adjusted_close",
    )
    report = DCFEngine().calculate(
        anchors=anchors, assumptions=assumptions, wacc_inputs=wacc_inputs
    )
    write_dcf_json(report, args.output)
    if args.markdown:
        write_dcf_markdown(report, args.markdown)
    print(f"wacc={report.wacc.wacc}")
    for result in report.scenarios:
        print(
            f"{result.scenario}:implied_value_per_share={result.implied_value_per_share}:"
            f"upside_downside={result.upside_downside}"
        )
    print(f"warnings={len(report.warnings)}")


if __name__ == "__main__":
    main()
