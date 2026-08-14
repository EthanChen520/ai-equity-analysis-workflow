"""Alpha Vantage limited fallback client。"""

from __future__ import annotations

import os
import time
from typing import Any, Callable, Mapping
from urllib.parse import urlencode

from .http_client import ConfigurationError, JsonHttpClient, ProviderError
from .records import normalize_ticker


ALPHA_VANTAGE_URL = "https://www.alphavantage.co/query"


class AlphaVantageClient:
    """只读取 CapEx 与 annual gross Interest Expense 所需 endpoints。"""

    def __init__(
        self,
        api_key: str,
        *,
        http_client: JsonHttpClient | Any | None = None,
        base_url: str = ALPHA_VANTAGE_URL,
        min_interval_seconds: float = 1.1,
        max_attempts: int = 3,
        clock: Callable[[], float] = time.monotonic,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        if not api_key:
            raise ConfigurationError("ALPHAVANTAGE_API_KEY is required")
        if max_attempts < 1:
            raise ValueError("max_attempts must be positive")
        self._api_key = api_key
        self._http = http_client or JsonHttpClient()
        self._base_url = base_url
        self._min_interval_seconds = max(0.0, min_interval_seconds)
        self._max_attempts = max_attempts
        self._clock = clock
        self._sleeper = sleeper
        self._last_request_at: float | None = None

    @classmethod
    def from_env(
        cls,
        *,
        environ: Mapping[str, str] | None = None,
        http_client: JsonHttpClient | Any | None = None,
    ) -> "AlphaVantageClient":
        environment = os.environ if environ is None else environ
        return cls(environment.get("ALPHAVANTAGE_API_KEY", ""), http_client=http_client)

    def _wait_for_rate_limit(self) -> None:
        if self._last_request_at is None:
            return
        remaining = self._min_interval_seconds - (self._clock() - self._last_request_at)
        if remaining > 0:
            self._sleeper(remaining)

    def _request(self, function: str, ticker: str) -> dict[str, Any]:
        normalized = normalize_ticker(ticker)
        url = f"{self._base_url}?{urlencode({'function': function, 'symbol': normalized, 'apikey': self._api_key})}"
        for attempt in range(self._max_attempts):
            self._wait_for_rate_limit()
            payload = self._http.get_json(url, headers={"Accept": "application/json"})
            self._last_request_at = self._clock()
            if not isinstance(payload, dict):
                raise ProviderError("Alpha Vantage response must be an object")
            message = payload.get("Information") or payload.get("Note")
            if message is None:
                if payload.get("Error Message"):
                    raise ProviderError("Alpha Vantage rejected the request")
                return payload
            if attempt + 1 < self._max_attempts:
                self._sleeper(max(2.0, self._min_interval_seconds))
        raise ProviderError("Alpha Vantage rate limit prevented data retrieval")

    def fetch_cash_flow(self, ticker: str) -> dict[str, Any]:
        return self._request("CASH_FLOW", ticker)

    def fetch_income_statement(self, ticker: str) -> dict[str, Any]:
        return self._request("INCOME_STATEMENT", ticker)

