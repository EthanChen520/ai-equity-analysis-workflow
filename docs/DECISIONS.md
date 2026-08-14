# Decision Log

## 当前生效的数据架构决策

### D020 — Structured-data architecture pivot

V1 使用 standardized providers + analysis engine。SimFin 是 primary structured data source，覆盖 PL / BS / CF、Debt、Shares 和 CL/SPY prices。

### D021 — Limited fallback

Alpha Vantage 只作为有限 fallback：CapEx 支持 annual + quarterly；gross Interest Expense 只支持 annual。不得从该范围推断或扩展到其他字段。

### D022 — Quarterly Interest boundary

V1 不实现 quarterly gross Interest Expense 或 quarterly Interest Coverage。不得用 net Interest Expense、近似值或不稳定的 standardized mapping 猜测 gross denominator。

### D023 — SEC separation

SEC fundamentals reconstruction / Company Facts / XBRL normalization 不再属于正式 V1 structured-data pipeline，也不作为自动 fallback。SEC/company filings 后续可作为独立 AI Research / Evidence source，与 structured financial data 分离。

### D024 — Missing and anomalous data

Structured provider 数据缺失、异常或口径不可靠时，系统标记 `unavailable` / warning，由 Human 决定是否进一步调查；V1 不自动回 SEC 重建 accounting data。

### D025 — Pragmatic provider edge-case rules

V1 允许两个显式、deterministic 例外：当同一 fiscal year 的 annual FY 与 standalone Q1/Q2/Q3 均完整、Q4 standalone 缺失时，对批准的 additive PL / CF flow fields 使用 `Q4 = FY - Q1 - Q2 - Q3`，记录为 `source = derived_from_provider`、`status = derived`；不得用于 Balance Sheet instant fields、EPS 或 weighted shares。CHD quarterly `short_term_debt` 缺失且该季度确有 provider observation 时按 company-specific assumption 记为 0，`status = assumed_zero`；不得推广至其他 ticker、field 或 annual period。

### D026 — Final V1 quantitative peer group

CL 的最终 quantitative Core Peers 为 PG、CHD、KVUE；Reference Peers 为 CLX、KMB。KVUE 在 Oral Care、consumer health、skin/personal care 与全球 branded retail channels 上比 KMB 更接近 CL，且 SimFin standalone quarterly data 可构造 latest TTM。KMB 偏 tissue、baby/adult/feminine care，正处于重大 portfolio transaction，当前 SimFin PL 又缺少构造 TTM 所需的 FY2025 Q4 / annual 与 2026 Q2 periods，因此不进入 quantitative median。CLX 因 1/19 coverage 保留为 Reference。Reference Peers 本阶段只记录，不进入 quantitative comparison。

## 仍然生效的产品与分析决策

### D001 — Market

V1 使用 US listed companies；首期 provider 验证与 analysis workflow 均限定在该市场。

### D002 — Company type

V1 排除金融机构。

### D003 — First company

首个实现与验证公司为 Colgate-Palmolive (`CL`)。

### D006 — Data priority

Completeness 和 consistency 优先于 recency。

### D007 — System split

Code 负责确定性工作，AI 负责语义调查与假设建议，Human 控制假设和最终判断。

### D008 — DCF

V1 使用 Gordon Growth terminal value 的完整 5-year FCFF DCF。

### D009 — DCF control

AI 可以建议假设，但不能改变 valuation methodology 或确定性公式。

### D010 — Peer selection

V1 peers 由人工确认，不采用完全自动选择。

### D011 — Core metrics

ROE 和 Debt / Equity 不作为通用 core metrics，因为大量 buybacks 可能严重扭曲 book equity。

### D012 — AI evidence

AI 解释必须可追溯到提供的 source evidence。

### D013 — Scope discipline

V1 不强制加入 macro engine、transcripts、public deployment 或 company-specific KPI framework。

### D014 — Context efficiency

Agent 使用当前任务所需的最小上下文和 task-specific specs，不重复读取全部项目历史；`docs/archive/` 默认不读取。

### D016 — Shares by use case

`valuation_shares = current_shares_outstanding`。`diluted_weighted_average_shares` 仅用于 EPS 类分析，不用于 valuation per-share denominator。

### D017 — Debt and leases for valuation

`total_debt_for_valuation` 采用 structured provider 的 interest-bearing Debt 口径；Finance Lease 如已包含在 provider total 中不得重复加总。Operating Lease 在 V1 不计入该字段。Provider 无法可靠拆分时保持 unavailable / warning，不进行 SEC reconstruction。

### D018 — Interest Coverage concepts

Interest Coverage 不使用未经拆分的简单 net interest line。Annual gross Interest Expense 可使用已验证的 Alpha Vantage fallback；quarterly Interest Coverage 按 D022 不实现。

## 已被 architecture pivot 取代的历史决策

### D004 — Fundamentals source（superseded by D020–D024）

原决定以 SEC 作为 fundamentals、filings 和 events 主源。Structured fundamentals 部分已被 D020–D024 取代；filings 仅保留为未来独立 Evidence source。

### D005 — Market source（superseded by D020）

原决定以 Tiingo 作为 V1 runtime market-price source。当前改为 SimFin 提供 CL/SPY prices；受许可限制的 raw market data 仍不得提交。

### D015 — Canonical economic mapping（deprecated SEC prototype）

原 SEC prototype 的 company-specific / year-aware XBRL mapping 不再属于正式 V1 pipeline。其经验保留在 archive、Git history 和 `FINANCIAL_DATA_CASES.md`。

### D019 — SEC mapping traceability（deprecated SEC prototype）

原 SEC-to-canonical mapping lineage 与 reconciliation status 要求不再约束正式 structured-data pipeline。当前 provider records 仍须保留 source、period、unit、retrieval time 与 availability/warning 状态。
