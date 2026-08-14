# Data Specification — V1

## 数据源层级

### Fundamentals、filings 与 events
主要数据源：SEC EDGAR / XBRL。

优先访问路径：
1. SEC Company Facts / submissions API
2. Filing-level Inline XBRL fallback
3. Canonical field mapping
4. 缺失或含义不明确的值保持缺失，直至完成核验

### Market data
运行时数据源：Tiingo，用于公司与 peers 的 daily prices、SPY benchmark prices，以及必要时的 volume。

不得提交 API keys 或受许可限制的 raw market-data caches。

## 完整性要求
目标为至少 5 个年度期间，并在可行时取得至少 8–12 个季度。数据质量优先级为 Completeness、Consistency、Programmability、Reliability / officialness、Recency。

## Canonical mapping 原则

Canonical mapping 统一的是**经济含义**，不是报表科目名称。不同公司或不同年份可能对同一经济项目使用不同的财报科目名称、XBRL tags 或 company-specific extensions。

字段映射必须综合判断：
- economic definition
- financial statement location
- XBRL concept
- period/context
- unit
- historical continuity
- reconciliation with the reported financial statement

允许 company-specific mapping 和 year-aware mapping。禁止仅因科目名称或 tag 名相似，就自动认定其经济含义相同。不同 tag 的重叠期间数值不一致时，必须保留差异并继续核验，不得静默拼接。

## Data lineage 与 validation status

每条 canonical mapping 必须保留 company / CIK、filing form、accession、filed date、source URL 或 SEC filing locator、原始 namespace / XBRL tag / company-specific extension、period/context、unit、原始值、mapping rule 及版本、reconciliation evidence 和 `validation_status`。

允许的 `validation_status`：
- `candidate`：完成可得性检查，但尚未完成经济含义 reconciliation
- `validated`：已与正式报表披露完成核对
- `direct_validated`：公司直接披露值已确认符合 canonical economic definition
- `derived_validated`：互斥组成项经确定性计算并与正式披露 reconciliation 通过
- `unavailable`：所需字段未单独披露或无法可靠取得
- `unresolved`：存在缺失、冲突或口径问题
- `rejected`：已确认不符合 canonical economic definition
- `not_applicable`：该字段不属于当前数据源或公司场景

## Canonical raw fields

### Income statement
- revenue
- cost_of_revenue
- gross_profit
- operating_income
- interest_expense
- pretax_income
- income_tax
- net_income
- diluted_eps
- diluted_weighted_average_shares

### Balance sheet
- cash_and_equivalents
- accounts_receivable
- inventory
- current_assets
- total_assets
- current_liabilities
- short_term_debt
- long_term_debt
- total_debt
- current_shares_outstanding

### Cash flow
- cash_from_operations
- capex
- depreciation_and_amortization
- dividends_paid
- share_repurchases

### CL 2021–2025 validated D&A mapping

- `depreciation_and_amortization` 表示用于 `EBITDA = Operating Income + D&A` 和 FCFF add-back 的 period D&A expense。
- CL 使用 `us-gaap:DepreciationDepletionAndAmortization` 标记 Consolidated Statements of Cash Flows 的 `Depreciation and amortization` 合计行。
- 2021–2025 Company Facts 与正式 Cash Flow Statement 逐年差异为 0，`mapping_method = direct_validated`。
- `us-gaap:AmortizationOfIntangibleAssets` 仅是 Amortization component；可用于 footnote reconciliation，不能单独代替完整 D&A。
- Impairment、Stock-based compensation、restructuring 和其他 non-cash items 不属于该 canonical field，不得加入 D&A。
- 若其他公司只能取得独立 Depreciation 与 Amortization，只有两个组成项均具有 data lineage 且完成 reconciliation 时，才允许 `derived_validated`；缺失时保持 `unresolved`。

证据见 `docs/validation/CL_DA_RECONCILIATION.md`。

### Market
- raw_close
- adjusted_close
- volume
- benchmark_adjusted_close

## Shares 使用口径

- `valuation_shares = current_shares_outstanding`。
- `current_shares_outstanding` 必须保留 observation date；不得把 10-K cover-page date 静默改写为 fiscal year-end。
- `diluted_weighted_average_shares` 仅用于 EPS 类分析，不用于 valuation per-share denominator。
- Canonical schema 至少包含 `current_shares_outstanding`、`observation_date`、`diluted_weighted_average_shares`、其 duration、`as_of_date`、`staleness_days`、source accession 与 `validation_status`。
- `staleness_days = as_of_date - observation_date`。超过 90 天只产生 warning；不得自动估算、外推或用 diluted shares 替代。

### CL recent-filings validated Shares mapping

- 已逐项核对 2024 Q1 至 2026 Q2 共十个 10-K/10-Q：`dei:EntityCommonStockSharesOutstanding` 的 Company Facts value 与 observation date 均和正式 cover page 一致，标记为 `direct_validated`。
- CL 的 10-Q cover-page observation date 在核对期间等于 quarter-end；2024 与 2025 10-K observation date 分别为 2025-01-31 与 2026-01-31，均比 fiscal year-end 晚 31 天，保留真实日期，不回填 12 月 31 日。
- `us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding` 为 period-average EPS denominator；Q2/Q3 使用当季 3M context，不使用 6M/9M YTD average。
- 截至 2026-08-14，最新 `valuation_shares` 为 797,172,829，observation date 为 2026-06-30，`staleness_days = 45`，不触发 warning。

证据见 `docs/validation/CL_SHARES_RECONCILIATION.md`。

## Debt 与 lease 使用口径

- `total_debt_for_valuation` 包含 interest-bearing debt 和 Finance Lease。
- Operating Lease 在 V1 采用路线 A：不计入 `total_debt_for_valuation`。
- 对 Operating Lease-heavy 行业，V1 口径可能造成 Enterprise Value 和可比指标失真；未来需要评估 lease-adjusted valuation，当前不静默调整。
- `short_term_debt`、`long_term_debt`、Finance Lease 与最终 `total_debt_for_valuation` 必须完成报表 reconciliation，不能仅凭一个聚合 tag 直接认定通过。

### CL 2021–2025 validated Debt mapping

- `notes_and_loans_payable`：2021–2023 使用 `us-gaap:ShortTermBankLoansAndNotesPayable`；2024–2025 使用更细粒度的 `us-gaap:NotesAndLoansPayableCurrent`。
- `current_portion_of_long_term_debt`：`us-gaap:LongTermDebtCurrent`。
- `long_term_debt`：`us-gaap:LongTermDebtNoncurrent`。
- `long_term_debt_including_current`：`us-gaap:LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities`。
- `finance_lease_liabilities_total` 在 Debt footnote 单独保存；其 current/noncurrent split 未单独披露，保持 `unavailable`。
- `operating_lease_liabilities_current` 与 `operating_lease_liabilities_noncurrent` 单独保存，但不进入 V1 `total_debt_for_valuation`。

CL 的 `long_term_debt_including_current` 已包含 Finance Lease，因此：

`total_debt_for_valuation = notes_and_loans_payable + long_term_debt_including_current`

不得再次加 `finance_lease_liabilities_total`。该 year-aware formula 在 2021–2025 与 company-reported Total Debt 逐年差异为 0，标记为 `derived_validated`；company-reported Total Debt 标记为 `direct_validated`。证据见 `docs/validation/CL_DEBT_RECONCILIATION.md`。

## Interest economic concepts

Interest Coverage 不使用简单的 net interest line。系统必须保留并区分 gross interest expense、interest income、capitalized interest、Finance Lease interest 和 filing 中实际使用的其他 interest economic concepts。具体 numerator 和 denominator 在计算前必须具有已验证的定义和 data lineage。

### CL 2021–2025 validated Interest mapping

- 用于 Income Statement 展示的 raw `interest_expense` 必须同时保留 `reported_line_basis`：2021–2023 是 net reported line 175、153、232；2024–2025 是 gross expense line 292、267。该 presentation-aware field 不直接用于跨年 Interest Coverage。
- `interest_incurred`：2021–2023 使用 `us-gaap:InterestExpenseDebt`；表示资本化前当期发生的 borrowing interest。2024–2025 未单独披露，保持 `unavailable`。
- `interest_capitalized`：2021–2023 使用 `us-gaap:InterestCostsCapitalizedAdjustment`；2024–2025 保持 `unavailable`。
- `interest_expense_gross`：表示计入当期损益、未与 Interest income 抵销的 financing Interest expense。2021 使用 `interest_incurred - interest_capitalized`，为 `derived_validated`；2022–2025 使用 `us-gaap:InterestExpenseNonoperating`，为 `direct_validated`。
- `interest_income`：2021 使用 `us-gaap:InterestIncomeOther`；2022–2025 使用 `us-gaap:InvestmentIncomeInterest`，均单独保存。
- `interest_expense_net_reported`：2021–2023 为 Income Statement 的 `Interest (income) expense, net`，使用 company extension `cl:InterestExpenseNet`；2024–2025 改为 expense 与 income 分列，因此 net reported field 保持 `unavailable`，不得把计算值冒充 reported value。
- 2021 使用 2023 10-K 的重分类比较列：Interest incurred 120、Capitalized Interest 3、Interest income 17、early-extinguishment loss 75，reconcile 到 reported net 175。不得使用原 2021 10-K 的 Interest incurred 195 作为可比 financing interest，因为其中包含后来单列的 75 debt-extinguishment loss。
- tax interest、pension interest cost 与 early-extinguishment loss 不属于 financing Interest expense；Finance Lease interest 未单独披露，保持 `unavailable`，不得估算或另行叠加。

CL-specific `interest_expense_for_coverage = interest_expense_gross`。该规则对 CL 2021–2025 已验证，但 universal mapping 仍为 `unresolved`。证据见 `docs/validation/CL_INTEREST_RECONCILIATION.md`。

## Evidence pool

优先级为 10-K、10-Q、8-K、filing exhibits（尤其是 earnings releases）。重点证据区域包括 MD&A、Results of Operations、Risk Factors、segment discussion、guidance、restructuring、acquisitions / divestitures、impairments、financing events 和 management changes。

## Quarterly cash-flow 规则

SEC cash-flow statements 可能采用 cumulative YTD。系统必须先识别 duration context，再将数值解释为 standalone quarter：
- Q1 = three-month filing
- Q2 standalone = H1 YTD - Q1
- Q3 standalone = 9M YTD - H1 YTD
- Q4 standalone = FY - 9M YTD

未完成 duration 和 comparative-column 核验时保持 `unresolved`。

### CL 2024–2025 validated quarterly cash-flow mapping

- `cash_from_operations`、`capex` 与 `depreciation_and_amortization` 的 10-Q Q2/Q3 cumulative facts 均从 1 月 1 日开始；6M/9M YTD 不得直接作为 standalone quarter。
- Q1 的 3M reported fact 为 `direct_validated`；Q2、Q3、Q4 分别使用 `6M - 3M`、`9M - 6M`、`FY - 9M`，为 `derived_validated`。
- 每个 derived value 必须保留完整 `source_periods`、`duration = 3M`、`fiscal_year`、`fiscal_quarter` 与 `mapping_method`；必要累计期缺失时保持 `unresolved`，允许确定性减法产生负值。
- CL 的 D&A 在 Q2/Q3 还提供 3M standalone contexts；这些 reported facts 为 `direct_validated`，且 2024–2025 均与 cumulative derivation 一致。
- 三个 fields 在 2024–2025 的四季度重建合计均与 FY reported value 一致，差异为 0。

证据见 `docs/validation/CL_QUARTERLY_CASH_FLOW_RECONCILIATION.md`。

## 缺失数据规则

除非存在确定性且已记录的 derivation rule，不得使用 LLM 编造或数值插补缺失 filing fact。

## Industry 与 peers

- SEC SIC 可作为基础分类参考。
- V1 peer group 由人工确认。
- 不得仅依赖 SIC 判断 comparable companies。
