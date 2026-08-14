# AI-Native Equity Analysis Workflow

## 项目目标
使用 Python、AI 和人工复核，重新设计传统上市公司分析工作流。

项目用于验证 equity analysis 中哪些环节可以安全自动化、哪些需要 AI reasoning，以及哪些应由人工控制。

## V1 范围
- 市场：US equities
- 首家公司：Colgate-Palmolive (CL)
- 不包含金融机构
- 核心输出：公司分析 dashboard、财务趋势与异常检测、peer comparison、带证据的 AI 解释、5-year FCFF DCF，以及人工复核和 override 层

## 核心设计原则
**Code 计算事实，AI 调查和解释，Human 控制假设与最终判断。**

## 主要数据源
- Fundamentals、filings 和 events：SEC EDGAR + XBRL
- Market prices：运行时使用 Tiingo
- 公共仓库不得包含 API keys 或受许可限制的 raw market datasets

## 当前阶段
Specification 和 CL 首轮 SEC 数据验证已完成，下一步是 data-ingestion prototype；本次目录整理不包含下一阶段功能开发。

相关文档：
- [`docs/CONTEXT.md`](docs/CONTEXT.md)
- [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md)
- [`docs/specs/DATA_SPEC.md`](docs/specs/DATA_SPEC.md)
- [`AGENTS.md`](AGENTS.md)
