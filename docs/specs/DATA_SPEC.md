# Data Specification — V1

## 目标架构

V1 structured financial-data layer 使用 **standardized providers + analysis engine**。项目不建设 financial-data-vendor infrastructure，也不在 runtime 自动执行 SEC fundamentals reconstruction 或 XBRL normalization。

## 数据源 policy

| Source | Role | Approved scope |
|---|---|---|
| SimFin | Primary structured data source | PL / BS / CF、Debt、Shares、CL/SPY prices |
| Alpha Vantage | Limited fallback | CapEx annual + quarterly；gross Interest Expense annual only |
| SEC/company filings | Separate future Evidence source | AI Research / evidence retrieval；不进入 structured financial-data fallback chain |

不得未经 decision 更新扩大 Alpha Vantage fallback 字段，也不得增加新的 data provider。

## Primary structured data — SimFin

SimFin 提供 V1 的标准化 annual / quarterly financial statements 与市场数据：

### Income Statement

- revenue
- cost_of_revenue
- gross_profit
- operating_income
- pretax_income
- income_tax
- net_income
- diluted_eps
- diluted_weighted_average_shares

SimFin 的 net Interest Expense 不得作为 gross Interest Expense 或 Interest Coverage denominator。

### Balance Sheet / Debt / Shares

- cash_and_equivalents
- accounts_receivable
- inventory
- current_assets
- total_assets
- current_liabilities
- short_term_debt
- long_term_debt
- total_debt_for_valuation
- current_shares_outstanding

`valuation_shares = current_shares_outstanding`。`diluted_weighted_average_shares` 只用于 EPS 类分析。Shares 必须保留 provider observation/end date；不得把 weighted-average shares 当作 point-in-time shares。

Debt 使用 SimFin standardized Debt 输出。若 provider total 已包含 Finance Lease，不得再次叠加；无法可靠取得或拆分的 lease components 标记 `unavailable` / warning，不执行 SEC reconstruction。Operating Lease 在 V1 不计入 `total_debt_for_valuation`。

### Cash Flow

- cash_from_operations
- depreciation_and_amortization
- dividends_paid
- share_repurchases

SimFin CL quarterly Cash Flow 已在 PoC 中验证为 standalone quarter。V1 使用 provider 返回的 standalone values，不自行从 SEC cumulative/YTD facts 重建季度。

### Market

- CL raw / adjusted price
- SPY raw / adjusted benchmark price
- volume（如 provider 返回且后续需要）

SimFin 是 V1 runtime price source。不得提交 API keys 或受许可限制的 raw market-data files/caches。

## Limited fallback — Alpha Vantage

只有以下两个 fallback 获批准：

### CapEx

- Alpha Vantage field：`capitalExpenditures`
- Annual：允许
- Quarterly：允许
- CL PoC：FY2021–FY2025 annual 与 validated benchmark 5/5 一致；季度为 standalone，年度加总差异为 0

当 SimFin 缺少可靠独立 CapEx 时，使用 Alpha Vantage CapEx。不得使用 SimFin `Change in Fixed Assets & Intangibles` 代替严格 CapEx。

### Gross Interest Expense

- Alpha Vantage field：`interestExpense`
- Annual：允许
- Quarterly：不允许
- CL PoC：FY2021–FY2025 annual 与 validated gross benchmark 5/5 一致；quarterly mapping 跨年度不稳定

Annual `interest_expense_for_coverage` 可使用 Alpha Vantage gross `interestExpense`。不得使用 SimFin net Interest Expense 或 Alpha Vantage quarterly `interestExpense` 猜测 quarterly gross denominator。

## Quarterly Interest boundary

V1 不实现：

- quarterly gross Interest Expense
- quarterly Interest Coverage
- net-to-gross Interest derivation
- 基于年度值的季度分摊或插值

相关输出必须标记 `unavailable`，并可附 warning 说明 provider limitation。

## Coverage 与 period semantics

- 目标为至少 5 个 annual periods，并在 provider 数据可靠时取得至少 8–12 个 quarterly periods。
- Unified output 使用 long format。每条 observation 包含 `field`、`value`，以及仅以下必要 metadata：`ticker`、`period`、`fiscal_year`、`fiscal_quarter`、`frequency`、`source`、`status`。
- Annual 与 quarterly observations 不得混用。
- Provider 已返回 standalone quarter 时直接保留；不得再次进行 YTD subtraction。
- 若 annual FY 与 standalone Q1/Q2/Q3 完整而 Q4 standalone 缺失，批准的 additive flow fields 可按 `Q4 = FY - Q1 - Q2 - Q3` 机械推导。当前范围为 `revenue`、`gross_profit`、`operating_income`、`pretax_income`、`net_income`、`income_tax`、`cfo`、`depreciation_and_amortization` 与 `capex`；结果使用 `source = derived_from_provider`、`status = derived`。
- FY→Q4 derivation 不适用于 Balance Sheet instant fields、`diluted_eps`、`basic_shares` 或 `diluted_shares`。
- CHD quarterly `short_term_debt` 缺失且季度 observation 已存在时，V1 company-specific assumption 为 0，`status = assumed_zero`。该规则不得用于其他 ticker、其他 field、annual period 或尚未报告的季度。
- 若 quarterly period semantics 无法确定，标记 `unavailable` / warning，不做推断。
- `shares_outstanding` 使用真实 observation date，`frequency = instant`，不伪装成 annual/quarterly observation；请求期间内 observations 之外额外保留 provider 最新 observation。
- `close` 与 `adjusted_close` 使用 `frequency = daily`，不填充 fiscal metadata。

## Availability 与 warning

Structured data 必须区分：

- `available`：字段存在，period / unit / economic meaning 足以支持批准用途
- `unavailable`：字段缺失或批准的 provider/fallback 不覆盖该用途
- `warning`：字段存在，但存在 freshness、coverage、period 或口径风险，必须向 Human 暴露
- `derived`：由同一 provider 的 FY 与 standalone Q1/Q2/Q3 通过批准公式机械推导
- `assumed_zero`：仅用于明确记录的 company-specific zero assumption

缺失或异常数据不得由 LLM 编造、数值插补或从 net/gross 等不同经济口径推断。Human 可决定是否进行独立调查，但该调查不是 automated structured-data pipeline 的一部分。

## Deterministic validation

Code 负责：

- unit 与 sign normalization
- annual / quarterly period checks
- duplicate 与 missing detection
- approved provider fallback selection
- annual-to-quarterly reconciliation checks（仅作 warning/validation，不生成缺失值）
- source metadata 与 warning propagation

LLM 不执行确定性财务计算，也不选择未经批准的 fallback。

## Evidence source separation

SEC 10-K、10-Q、8-K、exhibits 和 company filings 后续可进入独立 AI Research / Evidence layer，用于解释、引用和人工调查。该 layer：

- 不覆盖 structured provider value
- 不自动重建缺失 accounting facts
- 不把 filing/XBRL extraction 重新引入 V1 structured-data pipeline
- 必须保留可追溯 source evidence

## PoC evidence

- `docs/validation/SIMFIN_CL_POC.md`
- `docs/validation/ALPHAVANTAGE_CL_POC.md`

旧 SEC fundamentals prototype 文档已归档至 `docs/archive/sec_data_prototype/`，默认不作为当前开发上下文读取。
