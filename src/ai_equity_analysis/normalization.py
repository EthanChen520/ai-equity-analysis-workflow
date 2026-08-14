"""将 approved provider responses 转换为统一 records。"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from .records import FinancialRecord, PERIODIC_FIELDS, normalize_ticker, sort_records


SIMFIN_FIELD_MAP: dict[str, tuple[str, str]] = {
    "revenue": ("PL", "Revenue"),
    "gross_profit": ("PL", "Gross Profit"),
    "operating_income": ("PL", "Operating Income (Loss)"),
    "pretax_income": ("PL", "Pretax Income (Loss)"),
    "net_income": ("PL", "Net Income"),
    "income_tax": ("PL", "Income Tax (Expense) Benefit, net"),
    "diluted_eps": ("DERIVED", "Earnings Per Share, Diluted"),
    "cash": ("BS", "Cash & Cash Equivalents"),
    "current_assets": ("BS", "Total Current Assets"),
    "current_liabilities": ("BS", "Total Current Liabilities"),
    "total_assets": ("BS", "Total Assets"),
    "inventory": ("BS", "Inventories"),
    "short_term_debt": ("BS", "Short Term Debt"),
    "long_term_debt": ("BS", "Long Term Debt"),
    "cfo": ("CF", "Cash from Operating Activities"),
    "depreciation_and_amortization": ("CF", "Depreciation & Amortization"),
}
ADDITIVE_FLOW_FIELDS = frozenset(
    {
        "revenue",
        "gross_profit",
        "operating_income",
        "pretax_income",
        "net_income",
        "income_tax",
        "cfo",
        "depreciation_and_amortization",
        "capex",
    }
)


def _number(value: Any) -> int | float | None:
    if value is None or value == "" or value == "None" or value == "null":
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value
    text = str(value).strip().replace(",", "")
    try:
        if any(character in text.lower() for character in (".", "e")):
            return float(text)
        return int(text)
    except ValueError:
        return None


def _rows_by_statement(company: Mapping[str, Any]) -> dict[str, dict[tuple[int, str], dict[str, Any]]]:
    indexed: dict[str, dict[tuple[int, str], dict[str, Any]]] = {}
    statements = company.get("statements", [])
    if not isinstance(statements, list):
        return indexed
    for statement in statements:
        if not isinstance(statement, dict):
            continue
        name = str(statement.get("statement", ""))
        columns = statement.get("columns", [])
        data = statement.get("data", [])
        if not name or not isinstance(columns, list) or not isinstance(data, list):
            continue
        rows: dict[tuple[int, str], dict[str, Any]] = {}
        for raw_row in data:
            if not isinstance(raw_row, list):
                continue
            row = dict(zip(columns, raw_row))
            year = _number(row.get("Fiscal Year"))
            period = str(row.get("Fiscal Period", ""))
            if isinstance(year, int) and period:
                rows[(year, period)] = row
        indexed[name] = rows
    return indexed


def _alpha_by_date(payload: Mapping[str, Any], key: str) -> dict[str, dict[str, Any]]:
    reports = payload.get(key, [])
    if not isinstance(reports, list):
        return {}
    return {
        str(report["fiscalDateEnding"]): report
        for report in reports
        if isinstance(report, dict) and report.get("fiscalDateEnding")
    }


def _record(
    *,
    ticker: str,
    field: str,
    value: Any,
    period: str | None,
    fiscal_year: int | None,
    fiscal_quarter: str | None,
    frequency: str,
    source: str,
    force_unavailable: bool = False,
    status: str | None = None,
) -> FinancialRecord:
    parsed = None if force_unavailable else _number(value)
    return FinancialRecord(
        ticker=ticker,
        field=field,
        value=parsed,
        period=period,
        fiscal_year=fiscal_year,
        fiscal_quarter=fiscal_quarter,
        frequency=frequency,
        source=source,
        status=status or ("available" if parsed is not None else "unavailable"),
    )


class FinancialDataNormalizer:
    """执行 provider field mapping 与已批准的 fallback policy。"""

    def normalize(
        self,
        *,
        ticker: str,
        fiscal_years: Iterable[int],
        simfin_statements: Mapping[str, Any],
        simfin_weighted_shares: Sequence[Mapping[str, Any]],
        simfin_common_shares: Sequence[Mapping[str, Any]],
        alpha_cash_flow: Mapping[str, Any],
        alpha_income_statement: Mapping[str, Any],
        prices_by_ticker: Mapping[str, Mapping[str, Any]] | None = None,
    ) -> list[FinancialRecord]:
        normalized_ticker = normalize_ticker(ticker)
        years = sorted(set(int(year) for year in fiscal_years))
        statement_rows = _rows_by_statement(simfin_statements)
        weighted_index = {
            (int(item["fyear"]), str(item["period"])): item
            for item in simfin_weighted_shares
            if _number(item.get("fyear")) is not None and item.get("period")
        }
        alpha_annual_cash = _alpha_by_date(alpha_cash_flow, "annualReports")
        alpha_quarter_cash = _alpha_by_date(alpha_cash_flow, "quarterlyReports")
        alpha_annual_income = _alpha_by_date(alpha_income_statement, "annualReports")
        records: list[FinancialRecord] = []

        for year in years:
            records.extend(
                self._period_records(
                    ticker=normalized_ticker,
                    year=year,
                    quarter=None,
                    statement_rows=statement_rows,
                    weighted_index=weighted_index,
                    alpha_cash=alpha_annual_cash,
                    alpha_income=alpha_annual_income,
                )
            )
            for quarter in ("Q1", "Q2", "Q3", "Q4"):
                records.extend(
                    self._period_records(
                        ticker=normalized_ticker,
                        year=year,
                        quarter=quarter,
                        statement_rows=statement_rows,
                        weighted_index=weighted_index,
                        alpha_cash=alpha_quarter_cash,
                        alpha_income={},
                    )
                )

        records = self._apply_pragmatic_rules(records, normalized_ticker, years)

        valid_common_shares = [
            item
            for item in simfin_common_shares
            if str(item.get("endDate", ""))[:4].isdigit()
        ]
        selected_common_shares = [
            item
            for item in valid_common_shares
            if int(str(item["endDate"])[:4]) in years
        ]
        if valid_common_shares:
            latest_common_shares = max(valid_common_shares, key=lambda item: str(item["endDate"]))
            if latest_common_shares not in selected_common_shares:
                selected_common_shares.append(latest_common_shares)
        common_records = [
            _record(
                ticker=normalized_ticker,
                field="shares_outstanding",
                value=item.get("value"),
                period=str(item.get("endDate")) if item.get("endDate") else None,
                fiscal_year=None,
                fiscal_quarter=None,
                frequency="instant",
                source="simfin",
            )
            for item in selected_common_shares
        ]
        if common_records:
            records.extend(common_records)
        else:
            records.append(
                _record(
                    ticker=normalized_ticker,
                    field="shares_outstanding",
                    value=None,
                    period=None,
                    fiscal_year=None,
                    fiscal_quarter=None,
                    frequency="instant",
                    source="simfin",
                )
            )

        for price_ticker, payload in (prices_by_ticker or {}).items():
            records.extend(self._price_records(normalize_ticker(price_ticker), payload))
        return sort_records(records)

    @staticmethod
    def _apply_pragmatic_rules(
        records: list[FinancialRecord], ticker: str, years: Sequence[int]
    ) -> list[FinancialRecord]:
        """应用已批准的 Q4 derivation 与 CHD debt assumption。"""
        indexed = {
            (record.fiscal_year, record.fiscal_quarter, record.frequency, record.field): index
            for index, record in enumerate(records)
        }
        for year in years:
            for field in ADDITIVE_FLOW_FIELDS:
                annual_index = indexed.get((year, None, "annual", field))
                q4_index = indexed.get((year, "Q4", "quarterly", field))
                quarter_indexes = [
                    indexed.get((year, quarter, "quarterly", field))
                    for quarter in ("Q1", "Q2", "Q3")
                ]
                if annual_index is None or q4_index is None or any(
                    index is None for index in quarter_indexes
                ):
                    continue
                annual = records[annual_index]
                q4 = records[q4_index]
                quarters = [records[index] for index in quarter_indexes if index is not None]
                if (
                    annual.status != "available"
                    or annual.value is None
                    or q4.status != "unavailable"
                    or not all(
                        quarter.status == "available" and quarter.value is not None
                        for quarter in quarters
                    )
                ):
                    continue
                derived_value = float(annual.value) - sum(
                    float(quarter.value) for quarter in quarters if quarter.value is not None
                )
                records[q4_index] = _record(
                    ticker=ticker,
                    field=field,
                    value=derived_value,
                    period=q4.period or annual.period,
                    fiscal_year=year,
                    fiscal_quarter="Q4",
                    frequency="quarterly",
                    source="derived_from_provider",
                    status="derived",
                )

        if ticker == "CHD":
            for index, record in enumerate(records):
                if (
                    record.frequency == "quarterly"
                    and record.field == "short_term_debt"
                    and record.status == "unavailable"
                    and record.period is not None
                ):
                    records[index] = _record(
                        ticker=ticker,
                        field="short_term_debt",
                        value=0,
                        period=record.period,
                        fiscal_year=record.fiscal_year,
                        fiscal_quarter=record.fiscal_quarter,
                        frequency="quarterly",
                        source="simfin",
                        status="assumed_zero",
                    )
        return records

    def _period_records(
        self,
        *,
        ticker: str,
        year: int,
        quarter: str | None,
        statement_rows: Mapping[str, Mapping[tuple[int, str], Mapping[str, Any]]],
        weighted_index: Mapping[tuple[int, str], Mapping[str, Any]],
        alpha_cash: Mapping[str, Mapping[str, Any]],
        alpha_income: Mapping[str, Mapping[str, Any]],
    ) -> list[FinancialRecord]:
        frequency = "annual" if quarter is None else "quarterly"
        simfin_period = "FY" if quarter is None else quarter
        balance_period = "Q4" if quarter is None else quarter
        rows = {
            "PL": statement_rows.get("PL", {}).get((year, simfin_period), {}),
            "BS": statement_rows.get("BS", {}).get((year, balance_period), {}),
            "CF": statement_rows.get("CF", {}).get((year, simfin_period), {}),
            "DERIVED": statement_rows.get("DERIVED", {}).get((year, simfin_period), {}),
        }
        weighted = weighted_index.get((year, simfin_period), {})
        period = next(
            (
                str(candidate.get("Report Date"))
                for candidate in (rows["PL"], rows["CF"], rows["BS"])
                if candidate.get("Report Date")
            ),
            str(weighted.get("endDate")) if weighted.get("endDate") else None,
        )
        alpha_cash_report = alpha_cash.get(period or "", {})
        alpha_income_report = alpha_income.get(period or "", {})
        output: list[FinancialRecord] = []
        for field in PERIODIC_FIELDS:
            if field in SIMFIN_FIELD_MAP:
                statement_name, column = SIMFIN_FIELD_MAP[field]
                output.append(
                    _record(
                        ticker=ticker,
                        field=field,
                        value=rows[statement_name].get(column),
                        period=period,
                        fiscal_year=year,
                        fiscal_quarter=quarter,
                        frequency=frequency,
                        source="simfin",
                    )
                )
            elif field == "capex":
                output.append(
                    _record(
                        ticker=ticker,
                        field=field,
                        value=alpha_cash_report.get("capitalExpenditures"),
                        period=period,
                        fiscal_year=year,
                        fiscal_quarter=quarter,
                        frequency=frequency,
                        source="alpha_vantage",
                    )
                )
            elif field == "interest_expense":
                output.append(
                    _record(
                        ticker=ticker,
                        field=field,
                        value=alpha_income_report.get("interestExpense"),
                        period=period,
                        fiscal_year=year,
                        fiscal_quarter=quarter,
                        frequency=frequency,
                        source="alpha_vantage",
                        force_unavailable=quarter is not None,
                    )
                )
            elif field == "basic_shares":
                output.append(
                    _record(
                        ticker=ticker,
                        field=field,
                        value=weighted.get("basic"),
                        period=period,
                        fiscal_year=year,
                        fiscal_quarter=quarter,
                        frequency=frequency,
                        source="simfin",
                    )
                )
            elif field == "diluted_shares":
                output.append(
                    _record(
                        ticker=ticker,
                        field=field,
                        value=weighted.get("diluted"),
                        period=period,
                        fiscal_year=year,
                        fiscal_quarter=quarter,
                        frequency=frequency,
                        source="simfin",
                    )
                )
        return output

    @staticmethod
    def _price_records(ticker: str, company: Mapping[str, Any]) -> list[FinancialRecord]:
        columns = company.get("columns", [])
        data = company.get("data", [])
        if not isinstance(columns, list) or not isinstance(data, list):
            data = []
        output: list[FinancialRecord] = []
        for raw_row in data:
            if not isinstance(raw_row, list):
                continue
            row = dict(zip(columns, raw_row))
            period = str(row.get("Date")) if row.get("Date") else None
            output.append(
                _record(
                    ticker=ticker,
                    field="close",
                    value=row.get("Last Closing Price"),
                    period=period,
                    fiscal_year=None,
                    fiscal_quarter=None,
                    frequency="daily",
                    source="simfin",
                )
            )
            output.append(
                _record(
                    ticker=ticker,
                    field="adjusted_close",
                    value=row.get("Adjusted Closing Price"),
                    period=period,
                    fiscal_year=None,
                    fiscal_quarter=None,
                    frequency="daily",
                    source="simfin",
                )
            )
        if not output:
            for field in ("close", "adjusted_close"):
                output.append(
                    _record(
                        ticker=ticker,
                        field=field,
                        value=None,
                        period=None,
                        fiscal_year=None,
                        fiscal_quarter=None,
                        frequency="daily",
                        source="simfin",
                    )
                )
        return output
