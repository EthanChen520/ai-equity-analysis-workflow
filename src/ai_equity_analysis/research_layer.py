"""CL 全部 V1 Research Groups 的 deterministic Evidence Pipeline。"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Mapping, Protocol, Sequence
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from .finding_candidates import FindingCandidate
from .research_groups import RESEARCH_GROUP_METRICS, read_findings_csv


SUPPORTED_RESEARCH_GROUP = "earnings_profitability"
SUPPORTED_RESEARCH_GROUPS = tuple(RESEARCH_GROUP_METRICS)
SUPPORTED_TICKERS: Mapping[str, str] = {"CL": "0000021665"}
OFFICIAL_HOSTS = frozenset({"www.sec.gov", "sec.gov"})
ALLOWED_SOURCE_TYPES = frozenset({"earnings_release", "10-q", "10-k", "8-k"})
RESULTS_8K_ITEM = "2.02"
KEYWORDS = (
    "gross margin",
    "operating margin",
    "operating profit",
    "net income",
    "earnings",
    "eps",
    "impairment",
    "restructuring",
    "charges",
    "pricing",
    "volume",
    "productivity",
    "cost",
    "foreign exchange",
    "tax",
)
GROUP_KEYWORDS: Mapping[str, tuple[str, ...]] = {
    "earnings_profitability": KEYWORDS,
    "cash_conversion": (
        "cash flow",
        "operating cash flow",
        "working capital",
        "receivables",
        "inventory",
        "payables",
        "capital expenditures",
        "free cash flow",
    ),
    "growth": (
        "net sales",
        "organic sales",
        "volume",
        "pricing",
        "foreign exchange",
        "market share",
        "acquisition",
        "divestiture",
    ),
    "returns_efficiency": (
        "assets",
        "working capital",
        "asset utilization",
        "investment",
        "capital expenditure",
        "inventory",
        "goodwill",
        "acquisition",
    ),
    "leverage_liquidity": (
        "debt",
        "borrowings",
        "liquidity",
        "cash",
        "credit facility",
        "commercial paper",
        "interest",
        "maturity",
    ),
    "valuation": (
        "earnings",
        "eps",
        "impairment",
        "restructuring",
        "one-time charges",
        "growth",
        "margin",
        "guidance",
    ),
}
DRIVER_KEYWORDS = (
    "impairment",
    "restructuring",
    "charges",
    "pricing",
    "volume",
    "productivity",
    "cost",
    "foreign exchange",
    "tax",
)
PREFERRED_SECTION_TERMS = (
    "management's discussion",
    "management discussion",
    "results of operations",
    "results discussion",
    "financial highlights",
    "quarterly results",
    "operating results",
)
METRIC_TERMS: Mapping[str, tuple[str, ...]] = {
    "diluted_eps_growth": ("eps", "earnings per share", "diluted earnings"),
    "operating_income_growth": ("operating income", "operating profit"),
    "gross_margin": ("gross margin", "gross profit"),
    "operating_margin": ("operating margin", "operating profit", "operating income"),
    "net_margin": ("net income", "net earnings", "earnings"),
}
CONTEXT_ONLY_GROUPS = frozenset({"valuation"})
CONFIDENCE_LEVELS = frozenset({"high", "medium", "low"})
RESEARCH_STATUSES = frozenset(
    {"supported_explanation", "no_supported_explanation", "llm_not_run"}
)
MAX_DOCUMENTS = 15
MAX_CHUNKS_PER_DOCUMENT = 3
MAX_EVIDENCE_CHARS = 900
MAX_PROMPT_EVIDENCE = 30


@dataclass(frozen=True, slots=True)
class ResearchWindow:
    ticker: str
    latest_ttm_period: str
    reporting_quarters: tuple[str, ...]
    document_start: str
    document_end: str


def build_research_window(
    ticker: str,
    latest_ttm_period: str,
    *,
    as_of_date: str | None = None,
) -> ResearchWindow:
    """从 latest TTM period 动态生成最近五个 reporting quarters。"""
    latest = date.fromisoformat(latest_ttm_period)
    quarter_months = (3, 6, 9, 12)
    if latest.month not in quarter_months:
        raise ValueError("latest_ttm_period must be a calendar quarter end")
    expected_day = {3: 31, 6: 30, 9: 30, 12: 31}[latest.month]
    if latest.day != expected_day:
        raise ValueError("latest_ttm_period must be a calendar quarter end")
    quarter_index = latest.year * 4 + quarter_months.index(latest.month)
    periods: list[str] = []
    for offset in range(4, -1, -1):
        index = quarter_index - offset
        year, within_year = divmod(index, 4)
        month = quarter_months[within_year]
        day = {3: 31, 6: 30, 9: 30, 12: 31}[month]
        periods.append(date(year, month, day).isoformat())
    as_of = date.fromisoformat(as_of_date) if as_of_date else date.today()
    document_end = min(as_of, latest + timedelta(days=75))
    return ResearchWindow(
        ticker=ticker.upper(),
        latest_ttm_period=latest.isoformat(),
        reporting_quarters=tuple(periods),
        document_start=periods[0],
        document_end=document_end.isoformat(),
    )


@dataclass(frozen=True, slots=True)
class OfficialDocument:
    source_type: str
    source_date: str
    document_title: str
    document_url: str
    identifier: str
    priority: int

    def as_dict(self) -> dict[str, Any]:
        row = asdict(self)
        row.pop("priority")
        return row


@dataclass(frozen=True, slots=True)
class Evidence:
    evidence_id: str
    research_group: str
    source_type: str
    source_date: str
    document_title: str
    document_url: str
    section: str
    evidence_text: str
    evidence_summary: str
    supported_metrics: tuple[str, ...]

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ResearchDriver:
    driver: str
    evidence_ids: tuple[str, ...]
    confidence: str


@dataclass(frozen=True, slots=True)
class ResearchAnalysis:
    research_group: str
    finding_summary: str
    drivers: tuple[ResearchDriver, ...]
    limitations: tuple[str, ...]
    research_status: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ResearchArtifact:
    ticker: str
    research_group: str
    research_window: ResearchWindow
    findings: tuple[FindingCandidate, ...]
    documents: tuple[OfficialDocument, ...]
    evidence: tuple[Evidence, ...]
    analysis: ResearchAnalysis
    context_only: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "ticker": self.ticker,
            "research_group": self.research_group,
            "context_only": self.context_only,
            "research_status": self.analysis.research_status,
            "research_window": asdict(self.research_window),
            "findings": [finding.as_dict() for finding in self.findings],
            "documents": [document.as_dict() for document in self.documents],
            "evidence": [item.as_dict() for item in self.evidence],
            "analysis": self.analysis.as_dict(),
        }


class ResearchHttpClient:
    """只访问显式 URL 的小型 HTTP client。"""

    def __init__(self, *, user_agent: str | None = None, timeout: float = 30.0) -> None:
        self._user_agent = user_agent or os.environ.get("SEC_USER_AGENT", "")
        if not self._user_agent:
            raise ValueError("SEC_USER_AGENT is required for official document retrieval")
        self._timeout = timeout
        self._json_cache: dict[str, Any] = {}
        self._text_cache: dict[str, str] = {}

    def _request(self, url: str) -> bytes:
        request = Request(
            url,
            headers={"User-Agent": self._user_agent, "Accept-Encoding": "identity"},
        )
        try:
            with urlopen(request, timeout=self._timeout) as response:
                return response.read()
        except (HTTPError, URLError, TimeoutError) as error:
            raise RuntimeError("Official document request failed") from error

    def get_json(self, url: str) -> Any:
        if url not in self._json_cache:
            self._json_cache[url] = json.loads(self._request(url).decode("utf-8"))
        return self._json_cache[url]

    def get_text(self, url: str) -> str:
        if url not in self._text_cache:
            payload = self._request(url)
            self._text_cache[url] = payload.decode("utf-8", errors="replace")
        return self._text_cache[url]


class HttpTransport(Protocol):
    def get_json(self, url: str) -> Any: ...

    def get_text(self, url: str) -> str: ...


class _FilingIndexParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.rows: list[tuple[str, str, str]] = []
        self._in_row = False
        self._cells: list[str] = []
        self._cell_parts: list[str] | None = None
        self._href = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "tr":
            self._in_row = True
            self._cells = []
            self._href = ""
        elif self._in_row and tag in {"td", "th"}:
            self._cell_parts = []
        elif self._in_row and tag == "a":
            self._href = dict(attrs).get("href") or self._href

    def handle_data(self, data: str) -> None:
        if self._cell_parts is not None:
            self._cell_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"td", "th"} and self._cell_parts is not None:
            self._cells.append(" ".join("".join(self._cell_parts).split()))
            self._cell_parts = None
        elif tag == "tr" and self._in_row:
            row_text = " ".join(self._cells)
            self.rows.append((row_text, self._href, self._cells[1] if len(self._cells) > 1 else ""))
            self._in_row = False


class OfficialDocumentRetriever:
    """仅发现窗口内 CL official SEC/company documents。"""

    def __init__(self, transport: HttpTransport | None = None) -> None:
        self._transport = transport or ResearchHttpClient()

    def retrieve(self, ticker: str, window: ResearchWindow) -> tuple[OfficialDocument, ...]:
        normalized = ticker.upper()
        if normalized not in SUPPORTED_TICKERS:
            raise ValueError("V1 Research Layer only supports CL")
        cik = SUPPORTED_TICKERS[normalized]
        payload = self._transport.get_json(
            f"https://data.sec.gov/submissions/CIK{cik}.json"
        )
        recent = payload.get("filings", {}).get("recent", {})
        keys = (
            "accessionNumber",
            "filingDate",
            "reportDate",
            "form",
            "primaryDocument",
            "primaryDocDescription",
            "items",
        )
        row_count = len(recent.get("accessionNumber", []))
        documents: list[OfficialDocument] = []
        for index in range(row_count):
            row = {
                key: (recent.get(key, [""] * row_count)[index] or "")
                for key in keys
            }
            source_date = str(row["filingDate"])
            if not window.document_start <= source_date <= window.document_end:
                continue
            form = str(row["form"]).upper()
            if form not in {"10-Q", "10-K", "8-K"}:
                continue
            accession = str(row["accessionNumber"])
            accession_path = accession.replace("-", "")
            cik_path = str(int(cik))
            base = f"https://www.sec.gov/Archives/edgar/data/{cik_path}/{accession_path}/"
            primary_url = urljoin(base, str(row["primaryDocument"]))
            title = str(row["primaryDocDescription"]) or f"{normalized} {form}"
            if form in {"10-Q", "10-K"}:
                documents.append(
                    OfficialDocument(
                        form.lower(), source_date, title, primary_url, accession, 2
                    )
                )
                continue
            items = {item.strip() for item in str(row["items"]).split(",")}
            if RESULTS_8K_ITEM not in items:
                continue
            index_url = f"{base}{accession}-index.html"
            index_html = self._transport.get_text(index_url)
            exhibit = self._earnings_exhibit(index_html, base)
            if exhibit:
                exhibit_url, exhibit_title = exhibit
                if not exhibit_title or exhibit_title.upper().startswith("EX-99"):
                    exhibit_title = f"{normalized} Earnings Release"
                documents.append(
                    OfficialDocument(
                        "earnings_release",
                        source_date,
                        exhibit_title or f"{normalized} Earnings Release",
                        exhibit_url,
                        f"{accession}:EX-99.1",
                        1,
                    )
                )
            documents.append(
                OfficialDocument("8-k", source_date, title, primary_url, accession, 3)
            )
        return filter_official_documents(documents)[:MAX_DOCUMENTS]

    @staticmethod
    def _earnings_exhibit(index_html: str, base_url: str) -> tuple[str, str] | None:
        parser = _FilingIndexParser()
        parser.feed(index_html)
        for row_text, href, description in parser.rows:
            normalized = row_text.upper().replace(" ", "")
            if href and any(
                exhibit_type in normalized
                for exhibit_type in ("EX-99.1", "EX99.1", "EX-99", "EX99")
            ):
                return urljoin(base_url, href), description
        return None


def filter_official_documents(
    documents: Sequence[OfficialDocument],
) -> tuple[OfficialDocument, ...]:
    """拒绝非允许 source type 或 host，并稳定去重排序。"""
    indexed: dict[tuple[str, str], OfficialDocument] = {}
    for document in documents:
        host = (urlparse(document.document_url).hostname or "").lower()
        if document.source_type not in ALLOWED_SOURCE_TYPES or host not in OFFICIAL_HOSTS:
            continue
        indexed[(document.source_type, document.document_url)] = document
    return tuple(
        sorted(
            indexed.values(),
            key=lambda item: (item.priority, item.source_date, item.document_url),
        )
    )


class _BlockTextParser(HTMLParser):
    BLOCK_TAGS = frozenset(
        {"div", "p", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6"}
    )

    def __init__(self) -> None:
        super().__init__()
        self.blocks: list[tuple[str, str]] = []
        self._tag = "div"
        self._parts: list[str] = []
        self._suppressed = 0

    def _flush(self) -> None:
        text = " ".join("".join(self._parts).split())
        if text:
            self.blocks.append((self._tag, text))
        self._parts = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style"}:
            self._suppressed += 1
        elif not self._suppressed and tag in self.BLOCK_TAGS:
            self._flush()
            self._tag = tag

    def handle_data(self, data: str) -> None:
        if not self._suppressed and self._tag is not None:
            self._parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"} and self._suppressed:
            self._suppressed -= 1
        elif tag in self.BLOCK_TAGS:
            self._flush()
            self._tag = "div"


class RelevantTextRetriever:
    """按 Research Group keywords 与 sections 提取短 evidence。"""

    def __init__(self, transport: HttpTransport | None = None) -> None:
        self._transport = transport or ResearchHttpClient()

    def retrieve(
        self,
        documents: Sequence[OfficialDocument],
        *,
        supported_metrics: Sequence[str],
        research_group: str = SUPPORTED_RESEARCH_GROUP,
    ) -> tuple[Evidence, ...]:
        if research_group not in SUPPORTED_RESEARCH_GROUPS:
            raise ValueError("Unsupported research group")
        allowed_metrics = tuple(
            metric
            for metric in supported_metrics
            if metric in RESEARCH_GROUP_METRICS[research_group]
        )
        evidence: list[Evidence] = []
        seen_text: set[str] = set()
        for document in documents:
            html = self._transport.get_text(document.document_url)
            relevant_candidates = []
            for score, section, text in self._candidate_blocks(
                html, research_group=research_group
            ):
                metrics = self._supported_metrics(
                    text, allowed_metrics, research_group=research_group
                )
                if metrics:
                    relevant_candidates.append((score, section, text, metrics))
            selected = sorted(
                relevant_candidates, key=lambda item: (-item[0], item[1], item[2])
            )[:MAX_CHUNKS_PER_DOCUMENT]
            for _, section, text, metrics in selected:
                normalized_text = text[:MAX_EVIDENCE_CHARS].strip()
                dedupe_key = " ".join(normalized_text.lower().split())
                if not normalized_text or dedupe_key in seen_text:
                    continue
                seen_text.add(dedupe_key)
                digest = hashlib.sha256(
                    f"{research_group}|{document.document_url}|{section}|{normalized_text}".encode(
                        "utf-8"
                    )
                ).hexdigest()[:12]
                evidence.append(
                    Evidence(
                        evidence_id=f"ev_{digest}",
                        research_group=research_group,
                        source_type=document.source_type,
                        source_date=document.source_date,
                        document_title=document.document_title,
                        document_url=document.document_url,
                        section=section,
                        evidence_text=normalized_text,
                        evidence_summary=self._summary(
                            normalized_text, research_group=research_group
                        ),
                        supported_metrics=metrics,
                    )
                )
        return tuple(evidence[:MAX_PROMPT_EVIDENCE])

    @staticmethod
    def _candidate_blocks(
        html: str, *, research_group: str = SUPPORTED_RESEARCH_GROUP
    ) -> list[tuple[int, str, str]]:
        parser = _BlockTextParser()
        parser.feed(html)
        section = "Relevant results discussion"
        candidates: list[tuple[int, str, str]] = []
        for tag, text in parser.blocks:
            lowered = text.lower()
            if tag.startswith("h") or (
                len(text) <= 140
                and any(term in lowered for term in PREFERRED_SECTION_TERMS)
            ):
                section = text[:160]
                continue
            if (
                "forward-looking statement" in lowered
                or "key indicators to monitor business health" in lowered
                or "are disclosed on both an as reported" in lowered
                or "are discussed in this quarterly report" in lowered
                or "http://" in lowered
                or "https://" in lowered
                or (lowered.startswith("gross profit, gross profit margin,") and text.count(",") > 8)
            ):
                continue
            keywords = GROUP_KEYWORDS[research_group]
            matches = sum(keyword in lowered for keyword in keywords)
            if not matches:
                continue
            if tag == "tr" and not re.search(r"[.!?]", text):
                continue
            preferred = any(term in section.lower() for term in PREFERRED_SECTION_TERMS)
            driver_matches = sum(
                keyword in lowered
                for keyword in (
                    DRIVER_KEYWORDS
                    if research_group == SUPPORTED_RESEARCH_GROUP
                    else keywords
                )
            )
            score = matches * 5 + driver_matches * 20 + (5 if preferred else 0)
            candidates.append((score, section, text))
        return candidates

    @staticmethod
    def _supported_metrics(
        text: str,
        allowed_metrics: Sequence[str],
        *,
        research_group: str = SUPPORTED_RESEARCH_GROUP,
    ) -> tuple[str, ...]:
        lowered = text.lower()
        if research_group != SUPPORTED_RESEARCH_GROUP:
            if any(keyword in lowered for keyword in GROUP_KEYWORDS[research_group]):
                return tuple(allowed_metrics)
            return ()
        return tuple(
            metric
            for metric in allowed_metrics
            if any(term in lowered for term in METRIC_TERMS[metric])
        )

    @staticmethod
    def _summary(
        text: str, *, research_group: str = SUPPORTED_RESEARCH_GROUP
    ) -> str:
        sentences = re.split(r"(?<=[.!?])\s+", text)
        summary_keywords = (
            DRIVER_KEYWORDS
            if research_group == SUPPORTED_RESEARCH_GROUP
            else GROUP_KEYWORDS[research_group]
        )
        for sentence in sentences:
            lowered = sentence.lower()
            if any(keyword in lowered for keyword in summary_keywords):
                return sentence[:420]
        return sentences[0][:280]


@dataclass(frozen=True, slots=True)
class LLMConfig:
    provider: str
    model: str
    base_url: str
    api_key: str = field(repr=False)

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> LLMConfig | None:
        environment = os.environ if environ is None else environ
        api_key = environment.get("AI_RESEARCH_LLM_API_KEY", "")
        model = environment.get("AI_RESEARCH_LLM_MODEL", "")
        if not api_key or not model:
            return None
        provider = environment.get("AI_RESEARCH_LLM_PROVIDER", "openai_compatible")
        base_url = environment.get(
            "AI_RESEARCH_LLM_BASE_URL", "https://api.openai.com/v1"
        ).rstrip("/")
        return cls(provider, model, base_url, api_key)


class LLMClient(Protocol):
    def analyze(self, payload: Mapping[str, Any]) -> Mapping[str, Any]: ...


class OpenAICompatibleResearchClient:
    """由环境配置的最小 OpenAI-compatible JSON client。"""

    def __init__(self, config: LLMConfig, *, timeout: float = 60.0) -> None:
        if config.provider != "openai_compatible":
            raise ValueError("Unsupported AI Research LLM provider")
        self._config = config
        self._timeout = timeout

    def analyze(self, payload: Mapping[str, Any]) -> Mapping[str, Any]:
        system_prompt = (
            "Analyze only earnings_profitability using the supplied company evidence. "
            "Every driver must cite supplied evidence_ids. Do not infer unsupported causes, "
            "recommend securities, or use valuation sentiment. Return JSON only with keys "
            "research_group, finding_summary, drivers, limitations, research_status."
        )
        body = json.dumps(
            {
                "model": self._config.model,
                "temperature": 0,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
                ],
            }
        ).encode("utf-8")
        request = Request(
            f"{self._config.base_url}/chat/completions",
            data=body,
            headers={
                "Authorization": f"Bearer {self._config.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self._timeout) as response:
                raw = json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
            raise RuntimeError("AI Research LLM request failed") from error
        content = raw["choices"][0]["message"]["content"]
        return json.loads(content)


class EvidenceAnalysisEngine:
    """构造最小 LLM context，并拒绝无 evidence 支持的输出。"""

    def analyze(
        self,
        findings: Sequence[FindingCandidate],
        evidence: Sequence[Evidence],
        client: LLMClient | None,
    ) -> ResearchAnalysis:
        if not evidence:
            return ResearchAnalysis(
                SUPPORTED_RESEARCH_GROUP,
                self._finding_summary(findings),
                (),
                ("No relevant official-document evidence chunks were retrieved.",),
                "no_supported_explanation",
            )
        if client is None:
            return ResearchAnalysis(
                SUPPORTED_RESEARCH_GROUP,
                self._finding_summary(findings),
                (),
                ("LLM credentials were unavailable; evidence analysis was not run.",),
                "llm_not_run",
            )
        payload = {
            "research_group": SUPPORTED_RESEARCH_GROUP,
            "question": (
                "Which factors disclosed by the company explain the detected earnings "
                "and profitability findings?"
            ),
            "findings": [finding.as_dict() for finding in findings],
            "evidence": [item.as_dict() for item in evidence[:MAX_PROMPT_EVIDENCE]],
            "confidence_rules": {
                "high": "Company explicitly links the factor to the result or quantifies it.",
                "medium": "Company discloses the factor and timing/direction align.",
                "low": "Only a reasonable link exists without direct company attribution.",
            },
        }
        return self._validate(client.analyze(payload), evidence)

    @staticmethod
    def _finding_summary(findings: Sequence[FindingCandidate]) -> str:
        metrics = ", ".join(finding.metric for finding in findings)
        return f"Detected earnings/profitability findings: {metrics}."

    @staticmethod
    def _validate(
        response: Mapping[str, Any], evidence: Sequence[Evidence]
    ) -> ResearchAnalysis:
        if response.get("research_group") != SUPPORTED_RESEARCH_GROUP:
            raise ValueError("LLM response used an unsupported research group")
        status = str(response.get("research_status", ""))
        if status not in RESEARCH_STATUSES - {"llm_not_run"}:
            raise ValueError("Invalid research_status")
        known_ids = {item.evidence_id for item in evidence}
        drivers: list[ResearchDriver] = []
        raw_drivers = response.get("drivers", [])
        if not isinstance(raw_drivers, list):
            raise ValueError("drivers must be a list")
        for raw in raw_drivers:
            if not isinstance(raw, Mapping) or not str(raw.get("driver", "")).strip():
                raise ValueError("Each driver must contain text")
            evidence_ids = tuple(str(item) for item in raw.get("evidence_ids", []))
            if not evidence_ids or any(item not in known_ids for item in evidence_ids):
                raise ValueError("Every driver must cite known evidence_ids")
            confidence = str(raw.get("confidence", ""))
            if confidence not in CONFIDENCE_LEVELS:
                raise ValueError("Invalid driver confidence")
            drivers.append(
                ResearchDriver(str(raw["driver"]).strip(), evidence_ids, confidence)
            )
        if status == "no_supported_explanation" and drivers:
            raise ValueError("no_supported_explanation cannot contain drivers")
        if status == "supported_explanation" and not drivers:
            raise ValueError("supported_explanation requires at least one driver")
        limitations = response.get("limitations", [])
        if not isinstance(limitations, list):
            raise ValueError("limitations must be a list")
        return ResearchAnalysis(
            SUPPORTED_RESEARCH_GROUP,
            str(response.get("finding_summary", "")).strip(),
            tuple(drivers),
            tuple(str(item) for item in limitations),
            status,
        )


def select_earnings_profitability_findings(
    findings: Sequence[FindingCandidate],
) -> tuple[FindingCandidate, ...]:
    allowed = set(RESEARCH_GROUP_METRICS[SUPPORTED_RESEARCH_GROUP])
    selected = tuple(finding for finding in findings if finding.metric in allowed)
    if not selected:
        raise ValueError("No earnings_profitability findings were provided")
    return selected


def route_findings(
    findings: Sequence[FindingCandidate],
) -> dict[str, tuple[FindingCandidate, ...]]:
    """只返回有 Finding Candidates 的 V1 Research Groups。"""
    routed: dict[str, tuple[FindingCandidate, ...]] = {}
    for research_group in SUPPORTED_RESEARCH_GROUPS:
        allowed = set(RESEARCH_GROUP_METRICS[research_group])
        selected = tuple(finding for finding in findings if finding.metric in allowed)
        if selected:
            routed[research_group] = selected
    return routed


def latest_reporting_quarter(findings: Sequence[FindingCandidate]) -> str:
    """排除 valuation market date，只选择 calendar quarter-end finding period。"""
    quarter_ends: list[str] = []
    expected_days = {3: 31, 6: 30, 9: 30, 12: 31}
    for finding in findings:
        if not finding.period:
            continue
        period = date.fromisoformat(finding.period)
        if expected_days.get(period.month) == period.day:
            quarter_ends.append(finding.period)
    if not quarter_ends:
        raise ValueError("Research findings require a latest TTM quarter-end period")
    return max(quarter_ends)


def _llm_not_run_analysis(
    research_group: str,
    findings: Sequence[FindingCandidate],
    evidence: Sequence[Evidence],
) -> ResearchAnalysis:
    metrics = ", ".join(finding.metric for finding in findings)
    limitations = ["LLM execution is disabled for this evidence-pipeline stage."]
    if not evidence:
        limitations.append("No relevant official-document evidence chunks were retrieved.")
    if research_group == "valuation":
        limitations.append(
            "Valuation evidence is context only and does not explain or judge the multiple."
        )
    return ResearchAnalysis(
        research_group=research_group,
        finding_summary=f"Detected {research_group} findings: {metrics}.",
        drivers=(),
        limitations=tuple(limitations),
        research_status="llm_not_run",
    )


def build_research_artifact(
    *,
    ticker: str,
    research_group: str,
    window: ResearchWindow,
    findings: Sequence[FindingCandidate],
    documents: Sequence[OfficialDocument],
    evidence: Sequence[Evidence],
) -> ResearchArtifact:
    """建立不含伪造 explanation 的 group evidence package。"""
    return ResearchArtifact(
        ticker=ticker.upper(),
        research_group=research_group,
        context_only=research_group in CONTEXT_ONLY_GROUPS,
        research_window=window,
        findings=tuple(findings),
        documents=tuple(documents),
        evidence=tuple(evidence),
        analysis=_llm_not_run_analysis(research_group, findings, evidence),
    )


def write_research_json(artifact: ResearchArtifact, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(artifact.as_dict(), handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def run_research(
    *,
    ticker: str,
    findings: Sequence[FindingCandidate],
    as_of_date: str | None = None,
    transport: HttpTransport | None = None,
    llm_client: LLMClient | None = None,
    research_group: str = SUPPORTED_RESEARCH_GROUP,
) -> ResearchArtifact:
    routed = route_findings(findings)
    if research_group not in routed:
        raise ValueError(f"No {research_group} findings were provided")
    selected = routed[research_group]
    window = build_research_window(
        ticker, latest_reporting_quarter(findings), as_of_date=as_of_date
    )
    resolved_transport = transport or ResearchHttpClient()
    documents = OfficialDocumentRetriever(resolved_transport).retrieve(ticker, window)
    evidence = RelevantTextRetriever(resolved_transport).retrieve(
        documents,
        supported_metrics=tuple(finding.metric for finding in selected),
        research_group=research_group,
    )
    if llm_client is not None and research_group == SUPPORTED_RESEARCH_GROUP:
        analysis = EvidenceAnalysisEngine().analyze(selected, evidence, llm_client)
        return ResearchArtifact(
            ticker=ticker.upper(),
            research_group=research_group,
            context_only=False,
            research_window=window,
            findings=selected,
            documents=documents,
            evidence=evidence,
            analysis=analysis,
        )
    return build_research_artifact(
        ticker=ticker,
        research_group=research_group,
        window=window,
        findings=selected,
        documents=documents,
        evidence=evidence,
    )


def run_all_research_groups(
    *,
    ticker: str,
    findings: Sequence[FindingCandidate],
    as_of_date: str | None = None,
    transport: HttpTransport | None = None,
) -> tuple[ResearchArtifact, ...]:
    """共享 official documents，为全部非空 V1 groups 生成 evidence packages。"""
    routed = route_findings(findings)
    if not routed:
        return ()
    window = build_research_window(
        ticker, latest_reporting_quarter(findings), as_of_date=as_of_date
    )
    resolved_transport = transport or ResearchHttpClient()
    documents = OfficialDocumentRetriever(resolved_transport).retrieve(ticker, window)
    retriever = RelevantTextRetriever(resolved_transport)
    artifacts: list[ResearchArtifact] = []
    for research_group in SUPPORTED_RESEARCH_GROUPS:
        selected = routed.get(research_group)
        if not selected:
            continue
        evidence = retriever.retrieve(
            documents,
            supported_metrics=tuple(finding.metric for finding in selected),
            research_group=research_group,
        )
        artifacts.append(
            build_research_artifact(
                ticker=ticker,
                research_group=research_group,
                window=window,
                findings=selected,
                documents=documents,
                evidence=evidence,
            )
        )
    return tuple(artifacts)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate CL V1 research evidence packages")
    parser.add_argument("--ticker", default="CL")
    parser.add_argument("--findings", type=Path, required=True)
    parser.add_argument("--as-of-date")
    parser.add_argument("--output-dir", type=Path, required=True)
    return parser


def main() -> None:
    args = _parser().parse_args()
    artifacts = run_all_research_groups(
        ticker=args.ticker,
        findings=read_findings_csv(args.findings),
        as_of_date=args.as_of_date,
    )
    for artifact in artifacts:
        filename = (
            f"{artifact.ticker}_{artifact.research_group.upper()}_RESEARCH.json"
        )
        write_research_json(artifact, args.output_dir / filename)
        print(
            f"{artifact.research_group}:documents={len(artifact.documents)}:"
            f"evidence_chunks={len(artifact.evidence)}:"
            f"research_status={artifact.analysis.research_status}"
        )


if __name__ == "__main__":
    main()
