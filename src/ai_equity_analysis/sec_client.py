"""不含财务业务逻辑的 SEC Company Facts API client。"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class SECClient:
    """提供合规请求、限速、重试和本地 cache。"""

    BASE_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"

    def __init__(
        self,
        user_agent: str,
        cache_dir: Path = Path("data/raw/sec"),
        min_interval_seconds: float = 0.125,
        max_retries: int = 3,
        timeout_seconds: float = 30.0,
        opener: Callable[..., Any] = urlopen,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if "@" not in user_agent or len(user_agent.strip()) < 8:
            raise ValueError("SEC User-Agent must identify the application and include a contact email")
        self.user_agent = user_agent
        self.cache_dir = Path(cache_dir)
        self.min_interval_seconds = min_interval_seconds
        self.max_retries = max_retries
        self.timeout_seconds = timeout_seconds
        self._opener = opener
        self._sleep = sleep
        self._clock = clock
        self._last_request_at: float | None = None

    def _cache_path(self, cik: int) -> Path:
        return self.cache_dir / f"companyfacts_CIK{cik:010d}.json"

    def _rate_limit(self) -> None:
        now = self._clock()
        if self._last_request_at is not None:
            wait_seconds = self.min_interval_seconds - (now - self._last_request_at)
            if wait_seconds > 0:
                self._sleep(wait_seconds)
        self._last_request_at = self._clock()

    def get_company_facts(self, cik: int, force_refresh: bool = False) -> dict[str, Any]:
        """读取 cache，或从 SEC 获取并原子更新 cache。"""

        cache_path = self._cache_path(cik)
        if cache_path.exists() and not force_refresh:
            return json.loads(cache_path.read_text(encoding="utf-8"))

        url = self.BASE_URL.format(cik=cik)
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            self._rate_limit()
            request = Request(url, headers={"User-Agent": self.user_agent, "Accept": "application/json"})
            try:
                with self._opener(request, timeout=self.timeout_seconds) as response:
                    payload = response.read()
                company_facts = json.loads(payload.decode("utf-8"))
                cache_path.parent.mkdir(parents=True, exist_ok=True)
                temporary_path = cache_path.with_suffix(".tmp")
                temporary_path.write_text(json.dumps(company_facts), encoding="utf-8")
                temporary_path.replace(cache_path)
                return company_facts
            except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
                last_error = error
                retryable = not isinstance(error, HTTPError) or error.code == 429 or error.code >= 500
                if not retryable or attempt == self.max_retries:
                    break
                self._sleep(2**attempt)
        raise RuntimeError(f"SEC Company Facts request failed for CIK {cik:010d}") from last_error
