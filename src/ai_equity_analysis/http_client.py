"""Provider HTTP JSON transport。"""

from __future__ import annotations

import json
from typing import Any, Mapping
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ConfigurationError(RuntimeError):
    """运行所需配置缺失或无效。"""


class ProviderError(RuntimeError):
    """Provider request 或 response 无法安全使用。"""


class JsonHttpClient:
    """使用标准库读取 JSON，异常信息不回显包含 credentials 的 URL。"""

    def __init__(self, timeout_seconds: float = 30.0) -> None:
        self.timeout_seconds = timeout_seconds

    def get_json(self, url: str, headers: Mapping[str, str] | None = None) -> Any:
        request = Request(url, headers=dict(headers or {}), method="GET")
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                return json.load(response)
        except HTTPError as exc:
            raise ProviderError(f"Provider HTTP request failed with status {exc.code}") from None
        except URLError:
            raise ProviderError("Provider network request failed") from None
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise ProviderError("Provider returned invalid JSON") from None

