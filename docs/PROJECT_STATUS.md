# Project Status

## 当前阶段

V1 architecture pivot 与 repository cleanup 已完成。正式 structured financial-data architecture 已从 SEC-first fundamentals reconstruction 转为 standardized providers + analysis engine。当前尚未开发新的 SimFin / Alpha Vantage ingestion，也未开始 Metrics、Peers、DCF、Dashboard 或 AI Research。

## 当前正式架构

- SimFin 是 primary structured data source：PL / BS / CF、Debt、Shares、CL/SPY prices。
- Alpha Vantage 是 limited fallback：CapEx 支持 annual + quarterly；gross Interest Expense 只支持 annual。
- Quarterly gross Interest Expense / Interest Coverage 在 V1 不实现；不使用 net Interest Expense 猜测或替代。
- SEC Company Facts / XBRL normalization 不再属于正式 V1 pipeline，也不作为自动 fallback。
- Structured data 缺失或异常时标记 `unavailable` / warning，由人工决定是否进一步调查。
- SEC/company filings 后续可作为独立 AI Research / Evidence source，与 structured financial-data pipeline 分离。

## 已完成

- 完成 CL SimFin free API PoC，确认其主要 statements、Debt、Shares 与 CL/SPY prices 的可用性及已知字段限制。
- 完成 CL Alpha Vantage free API PoC，确认 CapEx annual/quarterly 可用，gross Interest Expense 仅 annual 可靠。
- 将旧 SEC fundamentals availability / reconciliation 文档移入 `docs/archive/sec_data_prototype/`。
- 删除仅服务于 deprecated SEC Company Facts、XBRL normalization、reconciliation 和 canonical pipeline 的正式代码与测试。
- 保留 `docs/cases/FINANCIAL_DATA_CASES.md`，用于展示已发现的财务数据工程案例，而非当前生产 pipeline specification。
- 保留 Git history，旧实现无需在 production tree 中继续维护。

## 当前边界

- 本阶段不开发 SimFin ingestion 或 Alpha Vantage ingestion。
- 本阶段不开发 Metrics、Peers、DCF、Dashboard 或 AI Research。
- 不自动回 SEC 重建 accounting data。
- 不引入新的 data provider。

## 下一步

等待明确任务后再进入 standardized provider ingestion；在此之前不继续下一阶段功能开发。

## 待后续确认

- market-data licensing 与 cache/retention 边界
- exact peer set
- DCF risk-free rate / ERP source、normalized tax-rate rule 与 NWC definition
- AI Research / Evidence source 的独立接口与证据保存方式
