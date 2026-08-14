"""统一 financial-data observation schema。"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
import re
from typing import Any, Iterable


CORE_FINANCIAL_FIELDS = (
    "revenue",
    "gross_profit",
    "operating_income",
    "pretax_income",
    "net_income",
    "income_tax",
    "diluted_eps",
    "cash",
    "current_assets",
    "current_liabilities",
    "total_assets",
    "inventory",
    "short_term_debt",
    "long_term_debt",
    "cfo",
    "depreciation_and_amortization",
    "capex",
    "interest_expense",
    "basic_shares",
    "diluted_shares",
    "shares_outstanding",
)
MARKET_FIELDS = ("close", "adjusted_close")
ALL_FIELDS = frozenset((*CORE_FINANCIAL_FIELDS, *MARKET_FIELDS))
PERIODIC_FIELDS = tuple(field for field in CORE_FINANCIAL_FIELDS if field != "shares_outstanding")
ALLOWED_FREQUENCIES = frozenset({"annual", "quarterly", "instant", "daily"})
ALLOWED_SOURCES = frozenset({"simfin", "alpha_vantage", "derived_from_provider"})
ALLOWED_STATUSES = frozenset(
    {"available", "unavailable", "warning", "derived", "assumed_zero"}
)
_TICKER_PATTERN = re.compile(r"^[A-Z0-9.-]+$")


def normalize_ticker(ticker: str) -> str:
    """标准化并验证 ticker，避免把任意文本写入 provider query。"""
    normalized = ticker.strip().upper()
    if not normalized or not _TICKER_PATTERN.fullmatch(normalized):
        raise ValueError("Ticker must contain only letters, numbers, dots, or hyphens")
    return normalized


@dataclass(frozen=True, slots=True)
class FinancialRecord:
    """一条 unified financial or market observation。"""

    ticker: str
    field: str
    value: int | float | None
    period: str | None
    fiscal_year: int | None
    fiscal_quarter: str | None
    frequency: str
    source: str
    status: str

    def __post_init__(self) -> None:
        normalized_ticker = normalize_ticker(self.ticker)
        object.__setattr__(self, "ticker", normalized_ticker)
        if self.field not in ALL_FIELDS:
            raise ValueError(f"Unsupported field: {self.field}")
        if self.frequency not in ALLOWED_FREQUENCIES:
            raise ValueError(f"Unsupported frequency: {self.frequency}")
        if self.source not in ALLOWED_SOURCES:
            raise ValueError(f"Unsupported source: {self.source}")
        if self.status not in ALLOWED_STATUSES:
            raise ValueError(f"Unsupported status: {self.status}")
        if self.period is not None:
            date.fromisoformat(self.period)
        if self.fiscal_quarter not in {None, "Q1", "Q2", "Q3", "Q4"}:
            raise ValueError("fiscal_quarter must be Q1-Q4 or None")
        if self.frequency == "annual" and self.fiscal_quarter is not None:
            raise ValueError("Annual records cannot have fiscal_quarter")
        if self.frequency == "quarterly" and self.fiscal_quarter is None:
            raise ValueError("Quarterly records require fiscal_quarter")
        if self.frequency in {"instant", "daily"} and (
            self.fiscal_year is not None or self.fiscal_quarter is not None
        ):
            raise ValueError("Instant and daily records cannot have fiscal metadata")
        if self.status == "available" and self.value is None:
            raise ValueError("Available records require a value")
        if self.status == "unavailable" and self.value is not None:
            raise ValueError("Unavailable records cannot have a value")
        if self.status == "derived" and (
            self.source != "derived_from_provider" or self.value is None
        ):
            raise ValueError("Derived records require derived_from_provider and a value")
        if self.status == "assumed_zero" and self.value != 0:
            raise ValueError("Assumed-zero records require a zero value")

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def sort_records(records: Iterable[FinancialRecord]) -> list[FinancialRecord]:
    """按 ticker、frequency、period 和 field 生成稳定输出。"""
    frequency_order = {"annual": 0, "quarterly": 1, "instant": 2, "daily": 3}
    field_order = {field: index for index, field in enumerate((*CORE_FINANCIAL_FIELDS, *MARKET_FIELDS))}
    return sorted(
        records,
        key=lambda item: (
            item.ticker,
            frequency_order[item.frequency],
            item.period or "",
            item.fiscal_quarter or "",
            field_order[item.field],
        ),
    )
