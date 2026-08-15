# AI-Native Equity Analysis Workflow

## 项目目标

使用 Python、AI 和人工复核，重新设计传统上市公司分析工作流。项目关注 equity analysis：确定性计算由 Code 完成，AI 负责调查与解释，Human 控制假设和最终判断。

## V1 范围

- 市场：US equities
- 首家公司：Colgate-Palmolive (`CL`)
- 不包含金融机构
- 计划输出：财务趋势与异常检测、peer comparison、带证据的 AI 解释、5-year FCFF DCF、人工复核与 dashboard

## V1 数据架构

- **SimFin：primary structured data source**
  - Income Statement、Balance Sheet、Cash Flow
  - Debt、Shares
  - CL 与 SPY prices
- **Alpha Vantage：limited fallback**
  - CapEx：annual + quarterly
  - Gross Interest Expense：annual only
- **Quarterly gross Interest Expense / Interest Coverage：V1 不实现**
  - 不使用 net Interest Expense 猜测或替代
- **SEC/company filings：与 structured financial-data pipeline 分离**
  - 不自动使用 SEC Company Facts / XBRL 重建缺失 accounting data
  - 后续可作为独立 AI Research / Evidence source

缺失或异常的 structured data 标记为 `unavailable` / warning，由人工决定是否进一步调查。

## 当前阶段

V1 workflow 已形成可演示闭环：structured data ingestion、Financial Metric Engine、Core Peer Comparison、deterministic Finding Candidates、official Research Evidence packages、5-year FCFF DCF V1.1，以及只读 Company Analysis Dashboard。Dashboard 不重新计算业务逻辑，不调用 LLM，也不生成投资建议。

CLI 示例（API keys 从环境变量读取）：

```powershell
$env:PYTHONPATH = (Resolve-Path .\src).Path
python -m ai_equity_analysis.ingestion CL --start-year 2021 --end-year 2025 --price-start 2025-12-01 --price-end 2025-12-31 --output .\outputs\CL_FINANCIAL_DATA_SAMPLE.csv
```

Metric Engine：

```powershell
python -m ai_equity_analysis.metric_engine CL --start-year 2021 --end-year 2025 --output .\outputs\CL_METRIC_SAMPLE.csv
```

## Company Analysis Dashboard

Dashboard 从 `outputs/` 读取已经生成的 sample artifacts，展示：

`Data → Metrics → Peer Comparison → Findings → AI Research Evidence → DCF → Human Review`

本地安装并运行：

```powershell
python -m pip install -r .\requirements.txt
python -m streamlit run .\app.py
```

若 artifact 缺失或无法解析，页面会明确显示 loading issue，不会猜测或静默补值。Research section 中的示例结论明确标记为 `AI VALIDATION RESULT / HUMAN-REVIEWED`；底层 evidence packages 仍保留 `research_status = llm_not_run`。

相关文档：

- [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md)
- [`docs/DECISIONS.md`](docs/DECISIONS.md)
- [`docs/specs/DATA_SPEC.md`](docs/specs/DATA_SPEC.md)
- [`AGENTS.md`](AGENTS.md)
