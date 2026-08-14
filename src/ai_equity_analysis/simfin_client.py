"""SimFin V3 production client。"""

from __future__ import annotations

import os
from typing import Any, Iterable, Mapping
from urllib.parse import urlencode

from .http_client import ConfigurationError, JsonHttpClient, ProviderError
from .records import normalize_ticker


SIMFIN_BASE_URL = "https://prod.simfin.com/api/v3"


class SimFinClient:
    """读取 SimFin standardized statements、shares 与 prices。"""

    def __init__(
        self,
        api_key: str,
        *,
        http_client: JsonHttpClient | Any | None = None,
        base_url: str = SIMFIN_BASE_URL,
    ) -> None:
        if not api_key:
            raise ConfigurationError("SIMFIN_API_KEY is required")
        self._api_key = api_key
        self._http = http_client or JsonHttpClient()
        self._base_url = base_url.rstrip("/")

    @classmethod
    def from_env(
        cls,
        *,
        environ: Mapping[str, str] | None = None,
        http_client: JsonHttpClient | Any | None = None,
    ) -> "SimFinClient":
        environment = os.environ if environ is None else environ
        return cls(environment.get("SIMFIN_API_KEY", ""), http_client=http_client)

    def _get(self, path: str, params: Mapping[str, str]) -> Any:
        url = f"{self._base_url}/{path.lstrip('/')}?{urlencode(params)}"
        return self._http.get_json(
            url,
            headers={"Authorization": self._api_key, "Accept": "application/json"},
        )

    @staticmethod
    def _company_object(payload: Any, ticker: str) -> dict[str, Any]:
        if not isinstance(payload, list):
            raise ProviderError("SimFin response must be a list")
        for item in payload:
            if isinstance(item, dict) and str(item.get("ticker", "")).upper() == ticker:
                return item
        return {}

    def fetch_statements(
        self,
        ticker: str,
        fiscal_years: Iterable[int],
        periods: Iterable[str] = ("FY", "Q1", "Q2", "Q3", "Q4"),
    ) -> dict[str, Any]:
        normalized = normalize_ticker(ticker)
        years = sorted(set(int(year) for year in fiscal_years))
        requested_periods = tuple(dict.fromkeys(periods))
        if not years:
            raise ValueError("At least one fiscal year is required")
        if any(period not in {"FY", "Q1", "Q2", "Q3", "Q4"} for period in requested_periods):
            raise ValueError("Unsupported SimFin fiscal period")
        payload = self._get(
            "companies/statements/compact",
            {
                "ticker": normalized,
                "statements": "PL,BS,CF,DERIVED",
                "fyear": ",".join(str(year) for year in years),
                "period": ",".join(requested_periods),
            },
        )
        return self._company_object(payload, normalized)

    def fetch_weighted_shares(self, ticker: str) -> list[dict[str, Any]]:
        normalized = normalize_ticker(ticker)
        payload = self._get("companies/weighted-shares-outstanding", {"ticker": normalized})
        if not isinstance(payload, list):
            raise ProviderError("SimFin weighted shares response must be a list")
        return [item for item in payload if isinstance(item, dict)]

    def fetch_common_shares(self, ticker: str) -> list[dict[str, Any]]:
        normalized = normalize_ticker(ticker)
        payload = self._get("companies/common-shares-outstanding", {"ticker": normalized})
        if not isinstance(payload, list):
            raise ProviderError("SimFin common shares response must be a list")
        return [item for item in payload if isinstance(item, dict)]

    def fetch_prices(
        self,
        ticker: str,
        *,
        start: str,
        end: str,
    ) -> dict[str, Any]:
        normalized = normalize_ticker(ticker)
        payload = self._get(
            "companies/prices/compact",
            {"ticker": normalized, "start": start, "end": end},
        )
        return self._company_object(payload, normalized)
