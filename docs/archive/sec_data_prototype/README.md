# SEC Data Prototype Archive

本目录保留原 SEC-first fundamentals prototype 的 availability 与 reconciliation 文档，不属于当前 V1 production pipeline，默认不作为开发上下文读取。

该 prototype 暴露了若干典型 financial-data engineering 问题：CapEx mapping、Debt / Finance Lease double counting、gross / net Interest、cumulative YTD 与 standalone quarter、Shares observation date。

项目放弃继续建设 SEC fundamentals reconstruction / XBRL normalization，原因是项目目标是 equity analysis workflow，而不是 financial-data-vendor infrastructure。当前方案改为 **standardized providers + analysis engine**：SimFin 为 primary structured data source，Alpha Vantage 为有限 fallback，SEC/company filings 后续与 structured pipeline 分离，作为独立 AI Research / Evidence source。

Git history 保留完整旧实现；无需在正式 `src/` 与 `tests/` 中继续维护 deprecated code。
