# AI-Assisted Equity Analysis Workflow

An AI-assisted equity research workflow that combines Python automation, evidence-grounded AI research, FCFF valuation, and human review.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-91%20executed-2F6F4E)
![Human in the loop](https://img.shields.io/badge/Control-Human--in--the--loop-17365D)

这个项目重新设计传统上市公司分析流程：

**prepared financial data → metrics → peer comparison → finding detection → official disclosure evidence retrieval → AI-assisted reasoning → human review → FCFF valuation → dashboard**

它展示的是如何用 Python 减少机械计算、同行比较、异常筛选、官方披露搜索与证据整理工作，并让 Human 保留 assumptions、accounting exceptions、valuation 与 final conclusions 的控制权。它不是 production financial-data platform、automatic stock recommendation system、analyst replacement 或 fully autonomous investment agent。

<img src="docs/assets/dashboard_overview1.png" alt="CL dashboard executive snapshot" width="900">

## Why I Built This

我过去有真实的上市公司分析工作经验。传统的 financial analysis、research 和 report writing 通常需要约一个完整工作日；加入 valuation / modeling 后，完整流程可能达到约两个工作日。

> 这是 **approximate historical manual baseline**，不是 controlled benchmark，也不用于宣称未经实测的效率提升百分比。

项目目标不是替代 analyst，而是把低价值、可机械确定的步骤交给 Code / AI，让 Human 集中于：

- assumptions 与 scenario design；
- official evidence review；
- accounting exceptions 与 normalization；
- valuation judgment；
- final conclusions。

我在项目中完成了 workflow design、provider evaluation、financial-data ingestion、deterministic Metric/Peer/Finding engines、evidence retrieval、validation contracts、FCFF DCF、tests 和 Streamlit presentation layer。GPT / Codex 用于工程开发、workflow iteration 与 blind AI validation；当前公开 demo 不伪装成已经上线的 autonomous LLM agent。

## Workflow Architecture

```mermaid
flowchart LR
    A[Prepared Structured Data] --> B[Metric Engine]
    B --> C[Peer Comparison]
    C --> D[Finding Candidate Engine]
    D --> E[Research Grouping]
    E --> F[Official Evidence Retrieval]
    F --> G[AI Research]
    G --> H[Human Review]
    H --> I[5-Year FCFF DCF]
    I --> J[Dashboard]

    classDef code fill:#eef3f8,stroke:#386a9f,color:#17202a
    classDef ai fill:#f2eff8,stroke:#7656a8,color:#17202a
    classDef human fill:#fff4df,stroke:#a26716,color:#17202a
    class A,B,C,D,E,F,I,J code
    class G ai
    class H human
```

| Layer | Responsibility |
|---|---|
| **Code** | facts, calculations, comparisons, deterministic rules |
| **AI** | evidence-based reasoning and synthesis from approved official sources |
| **Human** | assumptions, exceptions, overrides, normalization and final judgment |

当前 structured-data policy：SimFin 提供 primary financial statements、debt、shares 与 prices；Alpha Vantage 仅作为 CapEx 和 annual gross Interest Expense 的 limited fallback。SEC/company filings 只作为独立 Research / Evidence source，不作为自动 accounting reconstruction fallback。

## Demo Results — Colgate-Palmolive

首个 V1 demo company 为 Colgate-Palmolive (`CL`)。Metric Engine 覆盖 **19 core metrics**，Latest TTM period 为 **2026-06-30**；下表只展示招聘方可快速浏览的代表性结果。

| Metric | Latest result |
|---|---:|
| Revenue Growth | **5.2%** |
| Operating Margin | **21.2%** |
| ROIC | **32.2%** |
| Free Cash Flow | **$3.86bn** |
| Net Debt / EBITDA | **1.27x** |
| P/E | **36.76x** |

Finding Candidate Engine 自动筛选出：

- **11** Finding Candidates；
- **7** High severity findings；
- **6** deterministic Research Groups。

Core quantitative peers 为 **PG / CHD / KVUE**。CLX / KMB 保留为 Reference Peers，但不参与当前 quantitative peer median。

## AI Research Examples

AI Research 的任务不是自由生成 WHY，而是从批准的 official filings / earnings releases 中寻找能够支持 Finding 的证据。所有 driver 必须能回溯到 evidence ID；证据不足时必须升级给 Human。

### 1. Earnings / Profitability — supported

**Finding**

- Diluted EPS Growth 显著下降；
- Net Margin 下降。

**Evidence-backed drivers**

- FY2025 goodwill / intangible impairment 显著压低 reported earnings；
- 2026 Strategic Growth & Productivity Program charges 继续压低 reported Operating Profit 和 Net Income。

这些 drivers 来自自动检索和筛选的 official disclosure evidence，而不是让 AI 自由猜测原因。CL-only evidence 可以解释 company-specific change，但不能自动解释相对 PG / CHD / KVUE 的 peer gap。

### 2. Growth — supported

**Finding**

- Latest TTM Revenue Growth 为 **5.2%**，较历史明显加速。

**2026 H1 official evidence**

| Driver | Reported contribution |
|---|---:|
| Volume | +1.0% |
| Pricing | +1.9% |
| Foreign Exchange | +3.8% |
| Organic Sales | +2.6% |

**AI-assisted conclusion:** reported sales acceleration 得到 FX turnaround、pricing 和 volume improvement 的共同支持。

### 3. Cash Conversion — intentionally unresolved

> **Insufficient direct evidence → Human Review Required**

系统不会为了覆盖全部异常而强迫 AI 生成解释。Evidence 不足时保留 unresolved finding，是 hallucination control 的核心设计之一。

> **Validation boundary:** The current public demo uses human-reviewed blind AI validation results. The evidence pipeline itself remains deterministic; the repository does not pretend that an API-generated LLM result exists where it has not been run.

详细 validation：[CL Earnings Profitability Blind Validation](docs/validation/CL_EARNINGS_PROFITABILITY_AI_VALIDATION.md)。

## 5-Year FCFF DCF V1.1

DCF 采用单一 deterministic methodology：

**Revenue → EBIT → NOPAT → D&A − CapEx − ΔOperating NWC → FCFF**

| Scenario | Implied value / share |
|---|---:|
| Bear | **$81.85** |
| Base | **$114.22** |
| Bull | **$169.47** |
| Current Price | **$91.95** |

- WACC：**5.41%**；
- Valuation Beta：5-year weekly CL/SPY adjusted-close beta = **0.294**；
- assumptions 明确标记为 `SAMPLE / USER-SUPPLIED`；
- 输出 WACC × Terminal Growth sensitivity table；
- 保留 terminal-value concentration、beta diagnostic、lease scope 与 anchor lag warnings；
- 不进行 price-target tuning；
- **not an investment recommendation**。

人工审核样本在本地生成后位于 `outputs/CL_DCF_SAMPLE.md`。该目录受 `.gitignore` 管理，不创建无法在公开仓库访问的链接。

## Human-in-the-Loop Controls

Human Review 不只是免责声明，而是 workflow 中的正式 escalation layer：

- peer-relative explanation lacks peer evidence；
- cash-conversion explanation insufficient；
- one-time accounting items 是否 normalization；
- beta / WACC assumptions 是否合理；
- Finance Lease / Operating Lease treatment；
- final valuation 与 investment judgment。

**AI does not replace analyst judgment.** Code 负责可确定计算，AI 负责有证据约束的研究，Human 对关键输入和最终结论负责。

## Company Analysis Dashboard

Streamlit Dashboard 是 read-only presentation layer，不重新计算 production analysis，也不调用 unrestricted LLM。

<img src="docs/assets/dashboard_overview2.png" alt="CL research evidence and DCF dashboard" width="900">

1. Executive Snapshot
2. Historical Performance
3. Peer Comparison
4. Finding Candidates
5. AI Research Evidence
6. 5-Year FCFF DCF V1.1
7. Human Review

它从 generated artifacts 加载数据；artifact 缺失或损坏时显示明确错误，不 silent failure 或推断缺失值。

## Validation

- **91 tests executed**；
- **84 passed**；
- **7 opt-in live provider tests skipped**；
- Streamlit AppTest：**0 exceptions**。

Research blind validation：

| Research Group | Result | Validation focus |
|---|---|---|
| `earnings_profitability` | **PASS** | impairment / program charges 有 official evidence 支持 |
| `growth` | **PASS** | FX / pricing / volume 与 finding 时间及方向一致 |
| `cash_conversion` | **PARTIAL** | direct evidence 不足，升级 Human Review |

Validation 重点检查 evidence support、unsupported claims、hallucination control 和 Human Review escalation，而不是追求每个 Finding 都有自动解释。

运行全部 offline tests：

```powershell
python -m unittest discover -v
```

## Project Scope and Limitations

**V1 scope**

- US equities；
- first demo company：CL；
- non-financial companies；
- standardized third-party financial data；
- official filings / releases for Research Evidence。

**Explicitly out of scope**

- production financial-data normalization infrastructure；
- real-time trading；
- portfolio management；
- automatic stock recommendation；
- fully autonomous peer selection；
- unrestricted web research；
- automatic investment decisions；
- production deployment。

早期 SEC fundamentals reconstruction / XBRL normalization prototype 已归档，不属于 active V1 architecture。当前缺失 structured data 会标记 unavailable / warning，不自动回 SEC 重建 accounting data。

## Tech Stack

| Area | Technology |
|---|---|
| Core workflow | Python 3.11 |
| Data handling / presentation | Pandas, NumPy |
| Dashboard | Streamlit |
| Structured financial data | SimFin; Alpha Vantage limited fallback |
| Research evidence | SEC official filings and company earnings releases |
| Testing | Python `unittest` suite; pytest-compatible test layout |
| AI-assisted development | GPT / Codex for workflow design, development and validation |
| AI Research demo | Human-reviewed blind validation, not a fabricated live API agent |

## Run Locally

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Dashboard 依赖本地 generated artifacts，例如 Metric、Peer、Finding、Research Evidence 和 DCF samples。由于 provider licensing、market-data retention 和 repository hygiene，raw provider data 与 `outputs/` 默认通过 `.gitignore` 排除；因此公开 clone **不承诺零配置重现全部 provider data**。

API credentials 只从环境变量读取：

- `SIMFIN_API_KEY`
- `ALPHAVANTAGE_API_KEY`
- Research Layer 如需 live retrieval / model execution，还需要其明确配置的 environment variables。

不要将 API keys 写入代码、Markdown、logs、tests 或 Git。

## Repository Structure

```text
src/        # ingestion, metrics, peers, findings, evidence and DCF engines
tests/      # deterministic unit tests and opt-in provider smoke tests
docs/       # current specs, decisions, validation and archived prototype notes
app.py      # Streamlit Company Analysis Dashboard
```

## Documentation

- [Project Status](docs/PROJECT_STATUS.md)
- [Architecture Decisions](docs/DECISIONS.md)
- [Data Specification](docs/specs/DATA_SPEC.md)
- [Metric Specification](docs/specs/METRIC_SPEC.md)
- [DCF Specification](docs/specs/DCF_SPEC.md)
- [Alpha Vantage CL PoC](docs/validation/ALPHAVANTAGE_CL_POC.md)
- [SimFin CL PoC](docs/validation/SIMFIN_CL_POC.md)
