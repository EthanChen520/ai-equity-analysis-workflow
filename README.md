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

V1 architecture pivot 与 deprecated SEC fundamentals prototype cleanup 已完成。SimFin / Alpha Vantage ingestion、Metrics、Peers、DCF、Dashboard 和 AI Research 尚未在本阶段开发。

相关文档：

- [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md)
- [`docs/DECISIONS.md`](docs/DECISIONS.md)
- [`docs/specs/DATA_SPEC.md`](docs/specs/DATA_SPEC.md)
- [`AGENTS.md`](AGENTS.md)
