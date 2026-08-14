# SimFin Free API — CL 数据可用性 PoC

> Architecture status（2026-08-14）：本文保留 PoC 的原始数据观察；其中 SEC-first / Tiingo source recommendation 已被后续 V1 architecture pivot 取代。当前 policy 以 `docs/DECISIONS.md` 与 `docs/specs/DATA_SPEC.md` 为准。

## 结论

审计日期：2026-08-14；公司：Colgate-Palmolive (`CL`，SimFin ID `255327`)；币种：USD。

SimFin free API 对 CL 的标准化 Income Statement、Balance Sheet、Cash Flow、weighted-average Shares、actual common shares、历史价格和 SPY benchmark price 均可访问。实际 statements 覆盖 FY2019–FY2025 共 7 个年度，以及 2019 Q3–2026 Q2 共 28 个季度；2021–2025 的五个年度和 20 个季度完整。

SimFin 的主要限制是：没有可用的独立 CapEx 字段；只有较宽的 `Change in Fixed Assets & Intangibles`，且 2022 年与 CL 已验证 CapEx 相差 USD 47 million；没有可用的 gross `Interest Expense`，实际返回的是标准化 `Interest Expense, net`；Debt 虽能准确合计 Total Debt，但缺少 Finance Lease 等组成项。后续 architecture pivot 接受这些限制：CapEx 与 annual gross Interest Expense 使用批准的 Alpha Vantage fallback，其余异常或缺失标记 `unavailable` / warning。

## 方法与证据范围

- 使用当前 Web API V3 host `https://prod.simfin.com`，通过 `Authorization` header 读取环境变量 `SIMFIN_API_KEY`；密钥未写入代码、日志、测试、Markdown 或 Git。
- Fundamentals：`/api/v3/companies/statements/compact`，逐个 `fyear` 和 `period` 查询 `PL,BS,CF`。
- Shares：`/api/v3/companies/weighted-shares-outstanding` 与 `/api/v3/companies/common-shares-outstanding`。
- Market data：`/api/v3/companies/prices/compact`，分别查询 `CL` 与 `SPY`。
- API 返回的每个 statement observation 均含 SEC `Source` URL。本报告只保存汇总结论，不保存 SimFin raw data。
- 官方说明参考：[API V3 technical updates](https://www.simfin.com/en/technical-updates-to-api-v3-and-bulk-download/)、[2024 backend host update](https://www.simfin.com/en/blog/major-simfin-update/) 和 [current plan comparison](https://www.simfin.com/en/prices/)。

## Fundamentals 字段可用性

Annual count 按唯一 fiscal-year observation 计数；Balance Sheet 的 year-end observation 在 API 中标为 `Q4`。Quarterly count 包含 Q1–Q4，且已去除通过 FY 查询重复返回的 Balance Sheet Q4。除特别注明外，下表可用字段在实际覆盖期内没有 null。

| Requested field | 结论 | SimFin 原始字段名称 | Annual earliest–latest / count | Quarterly earliest–latest / count | 明显 missing values |
|---|---|---|---|---|---|
| Revenue | available | `Revenue` | FY2019–FY2025 / 7 | 2019 Q3–2026 Q2 / 28 | 无 |
| Gross Profit | available | `Gross Profit` | FY2019–FY2025 / 7 | 2019 Q3–2026 Q2 / 28 | 无 |
| Operating Income | available | `Operating Income (Loss)` | FY2019–FY2025 / 7 | 2019 Q3–2026 Q2 / 28 | 无 |
| Net Income | available | `Net Income` | FY2019–FY2025 / 7 | 2019 Q3–2026 Q2 / 28 | 无 |
| Income Tax | available | `Income Tax (Expense) Benefit, net` | FY2019–FY2025 / 7 | 2019 Q3–2026 Q2 / 28 | 无；expense 为负号 |
| Cash | available | `Cash & Cash Equivalents` | FY2019–FY2025 / 7 | 2019 Q3–2026 Q2 / 28 | 无 |
| Current Assets | available | `Total Current Assets` | FY2019–FY2025 / 7 | 2019 Q3–2026 Q2 / 28 | 无 |
| Current Liabilities | available | `Total Current Liabilities` | FY2019–FY2025 / 7 | 2019 Q3–2026 Q2 / 28 | 无 |
| Total Assets | available | `Total Assets` | FY2019–FY2025 / 7 | 2019 Q3–2026 Q2 / 28 | 无 |
| Inventory | available | `Inventories` | FY2019–FY2025 / 7 | 2019 Q3–2026 Q2 / 28 | 无 |
| Short-term Debt | available | `Short Term Debt` | FY2019–FY2025 / 7 | 2019 Q3–2026 Q2 / 28 | 无 |
| Long-term Debt | available | `Long Term Debt` | FY2019–FY2025 / 7 | 2019 Q3–2026 Q2 / 28 | 无 |
| CFO | available | `Cash from Operating Activities` | FY2019–FY2025 / 7 | 2019 Q3–2026 Q2 / 28 | 无 |
| CapEx | **unavailable（严格口径）** | `Purchase of Fixed Assets` 全部为 null；仅有代理 `Change in Fixed Assets & Intangibles` | exact 0；proxy FY2019–FY2025 / 7 | exact 0；proxy 2019 Q3–2026 Q2 / 28 | exact field 全缺失；proxy 无 null，但 2022 不等于 CapEx |
| D&A | available | `Depreciation & Amortization`（CF） | FY2019–FY2025 / 7 | 2019 Q3–2026 Q2 / 28 | 无 |
| Interest Expense | **unavailable（gross 口径）** | `Interest Expense` 全部为 null；实际有值的是 `Interest Expense, net` | gross 0；net FY2019–FY2025 / 7 | gross 0；net 2019 Q3–2026 Q2 / 28 | gross field 全缺失；net 无 null |
| Basic Shares | available | weighted endpoint `basic` | FY2018–FY2025 / 8 | 2018 Q1–2026 Q2 / 34 | 无 |
| Diluted Shares | available | weighted endpoint `diluted` | FY2018–FY2025 / 8 | 2018 Q1–2026 Q2 / 34 | 无 |

### 2021–2025 与 quarterly 覆盖

| Fiscal year | Annual PL/BS/CF | Quarterly PL/BS/CF | 说明 |
|---|---:|---:|---|
| 2021 | complete | 4/4 | 核心字段齐全，但严格 CapEx 与 gross Interest Expense 除外 |
| 2022 | complete | 4/4 | 同上；CapEx proxy 与 benchmark 不一致 |
| 2023 | complete | 4/4 | 同上 |
| 2024 | complete | 4/4 | 同上 |
| 2025 | complete | 4/4 | 同上 |
| 2026 | FY 尚未发生 | 2/4 | Q1、Q2 已可取；审计日尚无 Q3、Q4 |

更早的 statements 实际边界为 FY2019 和 2019 Q3；2018 statements 查询没有 observation。Weighted Shares endpoint 的可见历史更长，从 FY2018 / 2018 Q1 开始。

## Market data

| Instrument / field | 结论 | SimFin 原始字段 | Earliest–latest | Observation count | Missing |
|---|---|---|---|---:|---:|
| CL historical close | available | `Last Closing Price` | 2019-08-14–2026-08-13 | 1,759 | 0 |
| CL adjusted close | available | `Adjusted Closing Price` | 2019-08-14–2026-08-13 | 1,759 | 0 |
| SPY historical close | available | `Last Closing Price` | 2019-08-14–2026-08-13 | 1,759 | 0 |
| SPY adjusted close | available | `Adjusted Closing Price` | 2019-08-14–2026-08-13 | 1,759 | 0 |

因此 SPY 可以通过与 CL 相同的 SimFin prices endpoint 取得。后续 architecture pivot 已据此将 SimFin 确认为 V1 CL/SPY runtime price source；market-data licensing policy 仍需单独约束。

## CL benchmark spot check

单位：USD million；CapEx 以现金流出绝对值展示。该检查只判断是否足够用于分析，不重新执行 SEC reconciliation。

| Field | SimFin 2021–2025 | 既有 benchmark spot check | 结果 |
|---|---|---|---|
| Revenue | 17,421 / 17,967 / 19,457 / 20,101 / 20,382 | 与 canonical SEC values 五年逐年一致 | 5/5 一致 |
| CFO | 3,325 / 2,556 / 3,745 / 4,107 / 4,198 | 2024–2025 与已验证 canonical values 4,107 / 4,198 一致 | 已验证年份 2/2 一致；2021–2023 仅作 availability spot check |
| CapEx proxy | 567 / **649** / 705 / 561 / 564 | 已验证 CapEx 为 567 / **696** / 705 / 561 / 564 | 4/5 一致；2022 少 47，代理不可视为稳定 CapEx mapping |
| D&A | 556 / 545 / 567 / 605 / 630 | 与已验证 D&A 五年逐年一致 | 5/5 一致 |
| Total Debt | 7,245 / 8,766 / 8,549 / 7,949 / 7,988 | 与 company-reported Total Debt 五年逐年一致 | 5/5 一致 |

## 特别口径检查

### Debt

| FY | SimFin Short Term Debt | SimFin Long Term Debt | Sum | CL validated Total Debt | Difference |
|---|---:|---:|---:|---:|---:|
| 2021 | 51 | 7,194 | 7,245 | 7,245 | 0 |
| 2022 | 25 | 8,741 | 8,766 | 8,766 | 0 |
| 2023 | 330 | 8,219 | 8,549 | 8,549 | 0 |
| 2024 | 660 | 7,289 | 7,949 | 7,949 | 0 |
| 2025 | 1,117 | 6,871 | 7,988 | 7,988 | 0 |

对 CL，`Short Term Debt + Long Term Debt` 形成合理且精确的 Total Debt。结合既有 SEC reconciliation，可推断 SimFin 的 standardized totals 已包含相应 current portion 和 embedded Finance Lease；但是 SimFin 的 `Short Term Capital Leases` 与 `Long Term Capital Leases` 没有返回可用值，不能仅靠 SimFin 重建或审计 lease components。当前 V1 使用该 standardized Total Debt，并对不可得的 lease components 保持 `unavailable` / warning。

### Shares

- `basic` 与 `diluted` 是报告期间的 weighted-average shares，不是期末 actual outstanding。FY2025 分别为 808.7m 与 811.1m。
- actual outstanding 由独立 `common-shares-outstanding` endpoint 返回，字段为 `value`，并保留 `endDate`。最新 observation 为 797,172,829 shares，日期 2026-06-30，与项目现有 validated value 一致。
- prices endpoint 的 `Common Shares Outstanding` 是按交易日携带的 point-in-time series，也不能与 weighted-average EPS denominator 混用。

### Quarterly Cash Flow

SimFin 返回的是 standalone quarter，不是原始 10-Q cumulative YTD：2021–2025 每一年，Q1+Q2+Q3+Q4 对 `Cash from Operating Activities`、`Depreciation & Amortization` 和 CapEx proxy 都与 FY 精确相等。以已验证的 2025 CFO 为例，600 + 884 + 1,261 + 1,453 = 4,198；这也与项目通过 cumulative difference 重建的 standalone quarters 完全一致。

因此 SimFin 已替用户做了季度化转换；API 结果没有暴露该转换的 cumulative source operands。当前 V1 接受 provider standardized standalone quarters，不再要求 SEC-derived lineage。

### Interest Expense

- 原始列 `Interest Expense` 在全部可见 CL annual/quarter observations 中均为 null。
- 实际返回的是 `Interest Expense, net`：2021–2025 为 -175 / -153 / -232 / -225 / -192 million（SimFin expense 使用负号）。
- 该字段不是 V1 需要的 gross financing Interest Expense。尤其 2021 的 net line 还包含 debt-extinguishment loss；2024–2025 则等于 gross Interest Expense 减 Interest income。它不能直接作为 Interest Coverage denominator。

## V1 判断

SimFin free API 的历史长度和大部分标准化字段足以支持 CL 的 V1 structured-data 主路径：2021–2025 annual 完整，quarterly 连续且已 standalone 化，price/adjusted close/SPY 也可用。已知限制包括：

1. 可稳定映射的独立 CapEx；现有宽口径 proxy 已出现实际数值偏差。
2. Gross Interest Expense、Interest income、Capitalized Interest 等可供 Interest Coverage 使用的分拆。
3. Finance Lease/current debt 等 Debt components 及其可审计 lineage。
4. 从 cumulative filing facts 到 standalone quarter 的 source operands 与 derivation lineage。
5. 与 SEC XBRL tag、context 和 company/year-specific mapping 等价的细粒度证据；architecture pivot 后该细粒度 reconstruction 不再是 V1 structured pipeline requirement。

本文原始 PoC recommendation 已被后续 architecture pivot 取代。当前 policy 使用 SimFin 作为 primary structured data source，Alpha Vantage 仅补 CapEx annual/quarterly 与 gross Interest Expense annual；unsupported data 标记 `unavailable` / warning，不自动回 SEC reconstruction。
