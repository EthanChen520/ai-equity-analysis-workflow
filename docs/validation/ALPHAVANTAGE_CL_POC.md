# Alpha Vantage Free API — CL 数据可用性 PoC

> Architecture status（2026-08-14）：本文的字段可用性结论仍有效；后续 V1 architecture pivot 已正式采用 Alpha Vantage 作为 limited fallback。当前 source policy 以 `docs/DECISIONS.md` 与 `docs/specs/DATA_SPEC.md` 为准。

## 结论

审计日期：2026-08-14；公司：Colgate-Palmolive (`CL`)；币种：USD。

Alpha Vantage free API 对 CL 返回独立的 annual / quarterly Income Statement 和 Cash Flow。就本次两个目标字段而言：

- `capitalExpenditures` **可可靠补 SimFin 的 CapEx 缺口**。FY2021–FY2025 annual 值与现有 validated benchmark 5/5 完全一致；20 个季度均有值，并且每年四个季度之和与 annual 值完全一致，证明 API 返回的是 standalone quarter，而不是 cumulative/YTD。
- `interestExpense` 的 **annual 数据可用且表现为 gross Interest Expense**。FY2021–FY2025 与 CL validated coverage denominator 5/5 完全一致，且 Alpha Vantage 将 `netInterestIncome` 作为另一个字段返回。
- 但 `interestExpense` 的 **quarterly standardized mapping 不可靠**。虽然 2021 Q1–2025 Q4 的 20 个季度均非空，但季度合计只有 FY2025 近似 annual gross（相差 USD 1 million，可能是 rounding），FY2021–FY2024 分别相差 +58 / -14 / -53 / -50 million；部分年份更接近 net interest presentation。

因此，若“fallback”要求 annual 与 quarterly 均能稳定使用，**只有 CapEx 能补**。Alpha Vantage 适合作为 SimFin 的窄范围 CapEx fallback，也可作为 CL annual gross Interest Expense 的辅助来源；不适合作为同时覆盖 CapEx 与 gross Interest Expense、且跨 annual / quarterly 粒度统一的通用 fallback。

## 方法与证据范围

- 从环境变量 `ALPHAVANTAGE_API_KEY` 读取密钥；密钥未写入代码、日志、测试、Markdown 或 Git。
- 仅调用 Alpha Vantage 官方 `CASH_FLOW` 和 `INCOME_STATEMENT` endpoint，`symbol=CL`。
- 首次连续请求时，Income Statement 返回 free API 节流提示；间隔 3 秒重试后正常返回。这表明 free tier 使用时需要 rate limiting，但不影响本次字段结论。
- Cash Flow 与 Income Statement 均返回 20 个 annual reports 和 81 个 quarterly reports。
- 本报告只保存字段级汇总和确定性计算结果；API raw response 只用于本地临时分析，未加入 repository。
- Alpha Vantage [API documentation](https://www.alphavantage.co/documentation/) 将这两个 endpoint 描述为 normalized annual / quarterly statements。其 [US GAAP field mapping](https://documentation.alphavantage.co/FundamentalDataDocs/gaap_documentation.html) 将 `capitalExpenditures` 映射到 `PaymentsToAcquireProductiveAssets`，将 `interestExpense` 映射到 `InterestExpense`，并将后者定义为 borrowed funds 的 total interest cost。
- 本任务没有重新研究 SEC，也没有重建 accounting reconciliation；比较基准完全采用任务给定值及现有 validated project context。

单位：下文金额均为 USD million；`capitalExpenditures` 按现金流出绝对值展示。

## CapEx

### 字段与 annual benchmark

Alpha Vantage Cash Flow 存在独立字段 `capitalExpenditures`。官方 mapping 对应 `PaymentsToAcquireProductiveAssets`，与当前 CL validated CapEx 所采用的经济口径一致。

| FY | Alpha Vantage `capitalExpenditures` | Validated benchmark | Difference | Result |
|---|---:|---:|---:|---|
| 2021 | 567 | 567 | 0 | match |
| 2022 | 696 | 696 | 0 | match |
| 2023 | 705 | 705 | 0 | match |
| 2024 | 561 | 561 | 0 | match |
| 2025 | 564 | 564 | 0 | match |

结果为 5/5 精确一致。特别是 Alpha Vantage FY2022 返回 696，避免了 SimFin 宽口径 proxy 返回 649 的 USD 47 million 缺口。

### Annual 与 quarterly coverage

| Granularity | Response coverage | Non-null `capitalExpenditures` | FY2021–FY2025 target coverage |
|---|---|---:|---:|
| Annual | FY2006–FY2025，20 observations | 20/20 | 5/5 |
| Quarterly | 2006-06-30–2026-06-30，81 observations | 81/81 | 20/20 |

### Quarterly 是 standalone，不是 cumulative/YTD

| FY | Q1 | Q2 | Q3 | Q4 | Quarterly sum | Annual | Difference |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2021 | 107 | 130 | 137 | 193 | 567 | 567 | 0 |
| 2022 | 122 | 178 | 175 | 221 | 696 | 696 | 0 |
| 2023 | 163 | 184 | 161 | 197 | 705 | 705 | 0 |
| 2024 | 126 | 117 | 134 | 184 | 561 | 561 | 0 |
| 2025 | 124 | 108 | 155 | 177 | 564 | 564 | 0 |

五个 fiscal years 的 Q1+Q2+Q3+Q4 均精确等于 annual，且 Q2/Q3 数值不是递增的 YTD sequence，因此 Alpha Vantage 返回的是 standardized standalone quarter。API 没有提供从原始 cumulative filing facts 到 standalone quarter 的 derivation lineage；当前 V1 接受 provider standardized output，本结论只判断现成数据是否够用。

### CapEx 判断

对 CL 的 tested period，`capitalExpenditures` 字段独立、annual 精确、quarterly 完整且 standalone，**足以作为 SimFin CapEx 的小型 fallback**。

## Interest Expense

### 字段与 annual benchmark

Alpha Vantage Income Statement 存在 `interestExpense`。官方 US GAAP mapping 将其定义为 `InterestExpense`，即 borrowed funds 的 total interest cost；API 另有 `netInterestIncome`，因此两个字段在 schema 上是 gross 与 net 的不同概念。

| FY | Alpha Vantage `interestExpense` | Validated gross benchmark | Difference | `netInterestIncome` | Result |
|---|---:|---:|---:|---:|---|
| 2021 | 117 | 117 | 0 | -175 | annual gross match |
| 2022 | 167 | 167 | 0 | -153 | annual gross match |
| 2023 | 287 | 287 | 0 | -232 | annual gross match |
| 2024 | 292 | 292 | 0 | -225 | annual gross match |
| 2025 | 267 | 267 | 0 | -192 | annual gross match |

FY2021–FY2025 的 `interestExpense` 与 validated coverage denominator 5/5 精确一致；同时它与 `netInterestIncome` 明显分离。基于字段定义、独立 net 字段和五年 benchmark 三项证据，annual 返回值可判断为 gross Interest Expense，而不是 net interest expense。

`interestAndDebtExpense` 在本次 CL response 中为 `None`，不影响 `interestExpense` 的 annual 可用性。

### Annual 与 quarterly coverage

| Granularity | Response coverage | Non-null `interestExpense` | FY2021–FY2025 target coverage |
|---|---|---:|---:|
| Annual | FY2006–FY2025，20 observations | 20/20 | 5/5 |
| Quarterly | 2006-06-30–2026-06-30，81 observations | 81/81 | 20/20 |

字段“有值”的 coverage 很完整，但 non-null 不等于经济口径可靠。Quarterly 必须单独检查。

### Quarterly 口径检查

| FY | Q1 | Q2 | Q3 | Q4 | Quarterly sum | Annual gross | Difference |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2021 | 29 | 25 | 98 | 23 | 175 | 117 | +58 |
| 2022 | 27 | 31 | 40 | 55 | 153 | 167 | -14 |
| 2023 | 54 | 58 | 60 | 62 | 234 | 287 | -53 |
| 2024 | 58 | 62 | 56 | 66 | 242 | 292 | -50 |
| 2025 | 66 | 71 | 67 | 64 | 268 | 267 | +1 |

季度 observations 的形态是 standalone quarter，不是 cumulative/YTD；但是它们没有稳定映射到 annual gross `interestExpense`：

- FY2021 quarterly sum 175，等于 annual `netInterestIncome` 的绝对值，而不是 annual gross 117。
- FY2022 quarterly sum 153，也等于 annual `netInterestIncome` 的绝对值，而不是 annual gross 167。
- FY2023–FY2024 既不等于 annual gross，也不精确等于 annual net。
- FY2025 quarterly sum 268 与 annual gross 267 只差 1，单年近似一致不足以证明稳定 mapping。

Alpha Vantage 的 `interestIncome` / `netInterestIncome` quarterly fields 也有不规则缺失或数值关系，不能据此在本 PoC 内可靠重建 gross quarterly Interest Expense。按任务边界，不进一步研究 SEC 或做 accounting reconciliation。

### Interest 判断

- **Annual：可用。** 对 CL FY2021–FY2025，`interestExpense` 可可靠补充 SimFin 缺失的 annual gross Interest Expense。
- **Quarterly：不可可靠使用。** 尽管 coverage 为 20/20，跨年度 economic meaning 不稳定，不能用于 quarterly Interest Coverage denominator。
- 若“可靠 fallback”要求 annual / quarterly 一致，则 Alpha Vantage **不能可靠补 gross Interest Expense 整体口径**。

## 其他标准字段（仅记录，不扩展验证）

Cash Flow response 还包含 `operatingCashflow`、`depreciationDepletionAndAmortization`、`cashflowFromInvestment`、`cashflowFromFinancing`、`stockBasedCompensation` 和 `netIncome`；Income Statement 还包含 Revenue、Gross Profit、Operating Income、Income Tax、EBIT、EBITDA 和 Net Income 等 standardized fields。本 PoC 不对这些字段作额外 accounting validation，也不据此扩展 fallback 范围。

## 最终回答

1. **Alpha Vantage 能可靠补 SimFin 的 CapEx。** CL FY2021–FY2025 annual 5/5 命中 benchmark，quarterly 20/20 完整且全部可与 annual 零差异加总。
2. **Alpha Vantage 只能可靠补 annual gross Interest Expense，不能可靠补 quarterly gross Interest Expense。** Annual 5/5 命中 benchmark；quarterly standardized mapping 明显不稳定。
3. **若要求 annual 与 quarterly 都可靠，只有 CapEx 能补。**
4. **适合作为受限的 SimFin fallback：用于 CL CapEx，及辅助获取 annual gross Interest Expense；不适合作为两个字段、两个粒度的通用 fallback。** 当前 V1 不自动回 SEC reconstruction。
5. “两者都不能补”不适用。本次明确可补的是 CapEx；Interest 的具体限制是 quarterly values 虽无缺失，却不能稳定 reconcile 到 annual gross，且辅助 interest fields 不能可靠消除歧义。
