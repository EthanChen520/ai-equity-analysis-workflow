"""V1 Financial Metric Engine 的纯确定性公式。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


HISTORICAL_METRICS = (
    "revenue_growth",
    "operating_income_growth",
    "diluted_eps_growth",
    "fcf_growth",
    "gross_margin",
    "operating_margin",
    "net_margin",
    "roic",
    "cfo_margin",
    "fcf_margin",
    "cfo_to_net_income",
    "net_debt_to_ebitda",
    "interest_coverage",
    "current_ratio",
    "asset_turnover",
)
VALUATION_METRICS = ("pe", "ev_to_ebitda", "ev_to_sales", "fcf_yield")
CORE_METRICS = (*HISTORICAL_METRICS, *VALUATION_METRICS)
DERIVED_FUNDAMENTALS = ("total_debt", "net_debt", "ebitda", "fcf")


@dataclass(frozen=True, slots=True)
class Calculation:
    """一个公式计算结果及其可用性。"""

    value: float | None
    status: str
    absolute_change: float | None = None
    note: str | None = None


def _available(value: float) -> Calculation:
    return Calculation(float(value), "available")


def _unavailable(note: str) -> Calculation:
    return Calculation(None, "unavailable", note=note)


def _not_meaningful(note: str, absolute_change: float | None = None) -> Calculation:
    return Calculation(None, "not_meaningful", absolute_change=absolute_change, note=note)


def _value(values: Mapping[str, float | int | None], name: str) -> float | None:
    value = values.get(name)
    if value is None:
        return None
    return float(value)


def ratio(
    numerator: float | int | None,
    denominator: float | int | None,
    *,
    denominator_must_be_positive: bool = False,
) -> Calculation:
    """执行 ratio，缺失或不合法 denominator 不进行猜测。"""
    if numerator is None or denominator is None:
        return _unavailable("required input unavailable")
    denominator_value = float(denominator)
    if denominator_value == 0:
        return _unavailable("denominator is zero")
    if denominator_must_be_positive and denominator_value < 0:
        return _unavailable("denominator must be positive")
    return _available(float(numerator) / denominator_value)


def growth(current: float | int | None, base: float | int | None) -> Calculation:
    """按 METRIC_SPEC 处理 growth 与 N/M。"""
    if current is None or base is None:
        return _unavailable("current or base period unavailable")
    current_value = float(current)
    base_value = float(base)
    absolute_change = current_value - base_value
    if base_value <= 0 or (base_value > 0 and current_value < 0):
        return _not_meaningful(
            "N/M: base <= 0 or sign changed",
            absolute_change=absolute_change,
        )
    return Calculation(
        current_value / base_value - 1.0,
        "available",
        absolute_change=absolute_change,
    )


def effective_tax_rate(values: Mapping[str, float | int | None]) -> Calculation:
    """解释 SimFin income_tax 的 expense-negative sign。"""
    pretax_income = _value(values, "pretax_income")
    income_tax = _value(values, "income_tax")
    if pretax_income is None or income_tax is None:
        return _unavailable("pretax_income or income_tax unavailable")
    if pretax_income <= 0:
        return _unavailable("pretax_income must be positive")
    if income_tax > 0:
        return Calculation(None, "warning", note="income_tax is a tax benefit")
    tax_rate = -income_tax / pretax_income
    if tax_rate < 0 or tax_rate > 1:
        return Calculation(None, "warning", note="effective tax rate outside 0%-100%")
    return _available(tax_rate)


def derived_fundamentals(
    values: Mapping[str, float | int | None],
) -> dict[str, Calculation]:
    """计算 V1 指定的四个 derived fundamentals。"""
    short_term_debt = _value(values, "short_term_debt")
    long_term_debt = _value(values, "long_term_debt")
    cash = _value(values, "cash")
    operating_income = _value(values, "operating_income")
    da = _value(values, "depreciation_and_amortization")
    cfo = _value(values, "cfo")
    capex = _value(values, "capex")

    total_debt = (
        _available(short_term_debt + long_term_debt)
        if short_term_debt is not None and long_term_debt is not None
        else _unavailable("short_term_debt or long_term_debt unavailable")
    )
    net_debt = (
        _available(total_debt.value - cash)
        if total_debt.value is not None and cash is not None
        else _unavailable("total_debt or cash unavailable")
    )
    ebitda = (
        _available(operating_income + da)
        if operating_income is not None and da is not None
        else _unavailable("operating_income or D&A unavailable")
    )
    fcf = (
        _available(cfo - capex)
        if cfo is not None and capex is not None
        else _unavailable("CFO or CapEx unavailable")
    )
    return {
        "total_debt": total_debt,
        "net_debt": net_debt,
        "ebitda": ebitda,
        "fcf": fcf,
    }


def _invested_capital(values: Mapping[str, float | int | None]) -> Calculation:
    total_assets = _value(values, "total_assets")
    cash = _value(values, "cash")
    current_liabilities = _value(values, "current_liabilities")
    short_term_debt = _value(values, "short_term_debt")
    if None in (total_assets, cash, current_liabilities, short_term_debt):
        return _unavailable("invested capital inputs unavailable")
    non_interest_current_liabilities = current_liabilities - short_term_debt
    if non_interest_current_liabilities < 0:
        return Calculation(None, "warning", note="non-interest current liabilities are negative")
    invested_capital = total_assets - cash - non_interest_current_liabilities
    if invested_capital <= 0:
        return Calculation(None, "warning", note="invested capital is not positive")
    return _available(invested_capital)


def period_metrics(
    current: Mapping[str, float | int | None],
    *,
    growth_base: Mapping[str, float | int | None] | None,
    average_base: Mapping[str, float | int | None] | None,
    interest_allowed: bool,
) -> dict[str, Calculation]:
    """计算 annual 或 TTM 的 15 个非 valuation core metrics。"""
    current_derived = derived_fundamentals(current)
    base_derived = derived_fundamentals(growth_base or {})
    revenue = _value(current, "revenue")
    operating_income = _value(current, "operating_income")

    results: dict[str, Calculation] = {
        "revenue_growth": growth(revenue, _value(growth_base or {}, "revenue")),
        "operating_income_growth": growth(
            operating_income, _value(growth_base or {}, "operating_income")
        ),
        "diluted_eps_growth": growth(
            _value(current, "diluted_eps"),
            _value(growth_base or {}, "diluted_eps"),
        ),
        "fcf_growth": growth(current_derived["fcf"].value, base_derived["fcf"].value),
        "gross_margin": ratio(
            _value(current, "gross_profit"), revenue, denominator_must_be_positive=True
        ),
        "operating_margin": ratio(
            operating_income, revenue, denominator_must_be_positive=True
        ),
        "net_margin": ratio(
            _value(current, "net_income"), revenue, denominator_must_be_positive=True
        ),
        "cfo_margin": ratio(
            _value(current, "cfo"), revenue, denominator_must_be_positive=True
        ),
        "fcf_margin": ratio(
            current_derived["fcf"].value, revenue, denominator_must_be_positive=True
        ),
        "cfo_to_net_income": ratio(
            _value(current, "cfo"), _value(current, "net_income")
        ),
        "net_debt_to_ebitda": ratio(
            current_derived["net_debt"].value,
            current_derived["ebitda"].value,
            denominator_must_be_positive=True,
        ),
        "current_ratio": ratio(
            _value(current, "current_assets"),
            _value(current, "current_liabilities"),
            denominator_must_be_positive=True,
        ),
    }

    if interest_allowed:
        results["interest_coverage"] = ratio(
            operating_income,
            _value(current, "interest_expense"),
            denominator_must_be_positive=True,
        )
    else:
        results["interest_coverage"] = _unavailable(
            "quarterly gross Interest Expense is unavailable"
        )

    tax_rate = effective_tax_rate(current)
    current_invested_capital = _invested_capital(current)
    base_invested_capital = _invested_capital(average_base or {})
    if tax_rate.value is None:
        results["roic"] = Calculation(None, tax_rate.status, note=tax_rate.note)
    elif current_invested_capital.value is None or base_invested_capital.value is None:
        status = (
            "warning"
            if "warning" in {current_invested_capital.status, base_invested_capital.status}
            else "unavailable"
        )
        results["roic"] = Calculation(None, status, note="average invested capital unavailable")
    else:
        nopat = operating_income * (1.0 - tax_rate.value) if operating_income is not None else None
        average_invested_capital = (
            current_invested_capital.value + base_invested_capital.value
        ) / 2.0
        results["roic"] = ratio(
            nopat, average_invested_capital, denominator_must_be_positive=True
        )

    current_assets = _value(current, "total_assets")
    base_assets = _value(average_base or {}, "total_assets")
    average_assets = (
        (current_assets + base_assets) / 2.0
        if current_assets is not None and base_assets is not None
        else None
    )
    results["asset_turnover"] = ratio(
        revenue, average_assets, denominator_must_be_positive=True
    )
    return {name: results[name] for name in HISTORICAL_METRICS}


def valuation_metrics(
    ttm: Mapping[str, float | int | None],
    *,
    current_price: float | int | None,
    shares_outstanding: float | int | None,
) -> dict[str, Calculation]:
    """计算 current valuation snapshot，不生成 historical multiple series。"""
    derived = derived_fundamentals(ttm)
    if current_price is None or shares_outstanding is None:
        market_cap = _unavailable("current price or shares outstanding unavailable")
    elif float(current_price) <= 0 or float(shares_outstanding) <= 0:
        market_cap = _unavailable("current price and shares outstanding must be positive")
    else:
        market_cap = _available(float(current_price) * float(shares_outstanding))

    enterprise_value = (
        _available(market_cap.value + derived["net_debt"].value)
        if market_cap.value is not None and derived["net_debt"].value is not None
        else _unavailable("market_cap or net_debt unavailable")
    )

    diluted_eps = _value(ttm, "diluted_eps")
    if current_price is None or diluted_eps is None:
        pe = _unavailable("current price or diluted EPS TTM unavailable")
    elif diluted_eps <= 0:
        pe = _not_meaningful("N/M: diluted EPS TTM is not positive")
    else:
        pe = _available(float(current_price) / diluted_eps)

    ebitda = derived["ebitda"].value
    if enterprise_value.value is None or ebitda is None:
        ev_to_ebitda = _unavailable("enterprise value or EBITDA TTM unavailable")
    elif ebitda <= 0:
        ev_to_ebitda = _not_meaningful("N/M: EBITDA TTM is not positive")
    else:
        ev_to_ebitda = _available(enterprise_value.value / ebitda)

    revenue = _value(ttm, "revenue")
    ev_to_sales = ratio(
        enterprise_value.value, revenue, denominator_must_be_positive=True
    )
    fcf_yield = ratio(
        derived["fcf"].value, market_cap.value, denominator_must_be_positive=True
    )
    return {
        "market_cap": market_cap,
        "enterprise_value": enterprise_value,
        "pe": pe,
        "ev_to_ebitda": ev_to_ebitda,
        "ev_to_sales": ev_to_sales,
        "fcf_yield": fcf_yield,
    }
