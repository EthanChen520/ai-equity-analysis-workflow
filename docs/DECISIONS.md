# Decision Log

## D001 — Market
V1 使用 US listed companies，因为 SEC EDGAR / XBRL 提供较强的公开 filing infrastructure。

## D002 — Company type
V1 排除金融机构。

## D003 — First company
首个实现与验证公司为 Colgate-Palmolive (CL)。

## D004 — Fundamentals source
SEC 是 fundamentals、filings 和 events 的主要数据源。

## D005 — Market source
Tiingo 是 V1 运行时 market-price source；仓库不发布受许可限制的 raw market data。

## D006 — Data priority
Completeness 和 consistency 优先于 recency。

## D007 — System split
Code 负责确定性工作，AI 负责语义调查与假设建议，Human 控制假设和最终判断。

## D008 — DCF
V1 使用 Gordon Growth terminal value 的完整 5-year FCFF DCF。

## D009 — DCF control
AI 可以建议假设，但不能改变 valuation methodology 或确定性公式。

## D010 — Peer selection
V1 peers 由人工确认，不采用完全自动选择。

## D011 — Core metrics
ROE 和 Debt / Equity 不作为通用 core metrics，因为大量 buybacks 可能严重扭曲 book equity。

## D012 — AI evidence
AI 解释必须可追溯到提供的 source evidence。

## D013 — Scope discipline
V1 不强制加入 macro engine、transcripts、public deployment 或 company-specific KPI framework。

## D014 — Context efficiency
Agent 使用当前任务所需的最小上下文和 task-specific specs，不重复读取全部项目历史。

## D015 — Canonical economic meaning
Canonical mapping 统一经济含义而不是科目名称。允许 company-specific mapping 与 year-aware mapping；必须通过 period/context、unit、历史连续性和正式报表 reconciliation 验证。

## D016 — Shares by use case
`valuation_shares = current_shares_outstanding`。`diluted_weighted_average_shares` 仅用于 EPS 类分析，不用于 valuation per-share denominator。

## D017 — Debt and leases for valuation
`total_debt_for_valuation` 包含 interest-bearing debt 和 Finance Lease。Operating Lease 在 V1 采用路线 A，不计入该字段。Operating Lease-heavy 行业保留未来实施 lease-adjusted valuation 的风险提示。

## D018 — Interest Coverage concepts
Interest Coverage 不使用未经拆分的简单 net interest line。相关 interest economic concepts 必须分别保留并验证后再确定计算口径。

## D019 — Mapping traceability
每条 canonical mapping 必须具有 data lineage、mapping rule 和 `validation_status`；可得性不等于完成语义验证。
