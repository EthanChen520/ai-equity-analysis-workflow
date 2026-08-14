# Financial Data Cases

本案例库记录项目中真实出现的财务数据核验与口径问题。仅记录已观察到的事实；尚未完成核验的结论保持 `unresolved`。

## Case 1 — `interest_expense` tag 切换与经济口径冲突

- **Case 名称：** CL `interest_expense` 跨年 tag transition
- **业务概念：** Interest expense / Interest Coverage denominator
- **公司 / 财年：** Colgate-Palmolive；2021–2025
- **原始报表科目：** 尚未逐年完成报表科目 reconciliation
- **XBRL tag：** `us-gaap:InterestExpenseDebt`、`us-gaap:InterestExpenseNonoperating`
- **发现的问题：** 前者覆盖 2021–2023，后者覆盖 2022–2025；重叠年度数值不同（2022：172 vs 167；2023：299 vs 287，单位 USD million）。
- **核验过程：** 检查 SEC Company Facts 的 10-K/FY duration facts，并比较重叠年度值。
- **最终 canonical treatment：** `unresolved`；两个 economic concepts 分别保留，不自动拼接。Interest Coverage 暂不使用简单 net interest line。
- **如果处理错误的潜在影响：** 扭曲 Interest Coverage、cost of debt 与趋势判断。
- **面试价值：** 展示 tag 连续性不等于经济口径连续性，以及对静默拼接风险的控制。

## Case 2 — `current_shares_outstanding` 的日期与用途

- **Case 名称：** 10-K cover-page shares 不是财年加权平均股数
- **业务概念：** Valuation share denominator 与 EPS share denominator
- **公司 / 财年：** Colgate-Palmolive；2021–2025
- **原始报表科目：** 10-K cover page 的 common shares outstanding
- **XBRL tag：** `dei:EntityCommonStockSharesOutstanding`
- **发现的问题：** observation date 通常为次年 1 月 31 日，并非 12 月 31 日 fiscal year-end，也不是 diluted weighted-average shares。
- **核验过程：** 比较 10-K `fy`、cover-page `end` date 与字段定义。
- **最终 canonical treatment：** `valuation_shares = current_shares_outstanding`，保留真实 observation date；`diluted_weighted_average_shares` 仅用于 EPS 类分析。
- **如果处理错误的潜在影响：** per-share valuation denominator 错配，或把 point-in-time shares 与 period-average shares 混用。
- **面试价值：** 展示同一“股数”概念必须按用途、时间属性和报表位置拆分。

## Case 3 — `short_term_debt` / `total_debt_for_valuation`

- **Case 名称：** CL Debt aggregation 与 Finance Lease double counting
- **业务概念：** Interest-bearing debt、Finance Lease 与 valuation net debt
- **公司 / 财年：** Colgate-Palmolive；2021–2025
- **原始报表科目：** Notes and loans payable、Current portion of long-term debt、Long-term debt、Finance Lease Obligations，以及 MD&A company-reported Total debt。
- **XBRL tag：** `us-gaap:ShortTermBankLoansAndNotesPayable`、`us-gaap:NotesAndLoansPayableCurrent`、`us-gaap:LongTermDebtCurrent`、`us-gaap:LongTermDebtNoncurrent`、`us-gaap:LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities`。
- **发现的问题：** 财务数据聚合不能只看字段名称；构造 Total Debt 时必须确认组成字段是否已经包含 Finance Lease，否则会 double count。CL 的 long-term debt subtotal 已包含 Finance Lease；同时 `ShortTermBankLoansAndNotesPayable` 在 2024–2025 表示 aggregate debt payable within one year，不能沿用 2021–2023 的细分含义。
- **核验过程：** 逐年核对 Company Facts、Consolidated Balance Sheets、Debt footnote、Finance Lease disclosure、Lease footnote 与 MD&A company-reported Total debt。`current_portion + long_term_noncurrent = long_term_including_current`，再加 year-aware `notes_and_loans_payable` 后与 reported Total Debt 五年差异均为 0。
- **最终 canonical treatment：** `total_debt_for_valuation = notes_and_loans_payable + long_term_debt_including_current`；Finance Lease 已 embedded，只保存不重复相加；Operating Lease 单独保存但 V1 排除。Reported value 为 `direct_validated`，结构化 formula 为 `derived_validated`。
- **如果处理错误的潜在影响：** Finance Lease double counting 会高估 Debt、Enterprise Value 与 Net Debt / EBITDA，并压低 DCF Equity Value。
- **面试价值：** 展示使用 mutually exclusive components + reconciliation，而不是机械叠加 XBRL fields。

## Case 4 — `capex` 必须与正式披露 reconciliation

- **Case 名称：** CL `PaymentsToAcquireProductiveAssets` 与 Capital expenditures
- **业务概念：** CapEx / FCF
- **公司 / 财年：** Colgate-Palmolive；2021–2025
- **原始报表科目：** Capital expenditures
- **XBRL tag：** `us-gaap:PaymentsToAcquireProductiveAssets`；旧候选 `us-gaap:PaymentsToAcquirePropertyPlantAndEquipment`
- **发现的问题：** 旧候选 tag 在 2022 年后停止；新候选虽然覆盖完整，但仅凭覆盖不能确认经济含义。
- **核验过程：** 将 Company Facts 值逐年与 10-K Cash Flow 正式披露核对：567、696、705、561、564 USD million，五年全部一致。
- **最终 canonical treatment：** CL 2021–2025 的 `PaymentsToAcquireProductiveAssets` → `capex` 标记为 `validated`；不推广到其他公司或年份。
- **如果处理错误的潜在影响：** 直接扭曲 FCF、CapEx / Revenue 和 DCF forecast anchors。
- **面试价值：** 展示从 tag availability 升级到报表 reconciliation 的验证过程。

## Case 5 — Quarterly CFO YTD 与 standalone quarter

- **Case 名称：** SEC cash-flow duration context 风险
- **业务概念：** Quarterly CFO 与 quarterly FCF
- **公司 / 财年：** Colgate-Palmolive；具体季度数值尚未核验
- **原始报表科目：** Net cash provided by operations
- **XBRL tag：** 候选 `us-gaap:NetCashProvidedByUsedInOperatingActivities`
- **发现的问题：** 10-Q cash-flow facts 可能是 cumulative YTD，不能直接解释为 standalone Q2 或 Q3。
- **核验过程：** 已确定必须检查 start/end duration 与 comparative context；尚未完成 CL 真实季度逐项案例。
- **最终 canonical treatment：** `unresolved`；按 Q2 = H1 YTD - Q1、Q3 = 9M YTD - H1 YTD、Q4 = FY - 9M YTD 的确定性规则处理，前提是 context 验证通过。
- **如果处理错误的潜在影响：** 季度 CFO、FCF、margin 与异常检测产生数量级错误。
- **面试价值：** 展示对 XBRL duration facts 和 silent data error 的理解。

## Case 6 — D&A 合计 tag 与其他 non-cash items 的边界

- **Case 名称：** CL `depreciation_and_amortization` direct mapping
- **业务概念：** EBITDA 与 FCFF D&A add-back
- **公司 / 财年：** Colgate-Palmolive；2021–2025
- **原始报表科目：** Consolidated Statements of Cash Flows 的 Depreciation and amortization
- **XBRL tag：** `us-gaap:DepreciationDepletionAndAmortization`；组成核验使用 `us-gaap:AmortizationOfIntangibleAssets`
- **发现的问题：** Taxonomy tag 名包含 Depletion，但公司报表正式科目是 Depreciation and amortization；同时 impairment、Stock-based compensation 和 restructuring 也属于 non-cash adjustments，却不能因此并入 D&A。
- **核验过程：** Company Facts 合计值 556、545、567、605、630 与五年 Cash Flow Statement 逐年一致；Amortization component 89、80、72、75、78 与 Intangible Assets footnote 一致；其他 non-cash items 均在 Cash Flow Statement 单列。
- **最终 canonical treatment：** `us-gaap:DepreciationDepletionAndAmortization` → `depreciation_and_amortization`，`mapping_method = direct_validated`。不加入 impairment、SBC 或 restructuring。
- **如果处理错误的潜在影响：** 高估 EBITDA 和 FCFF add-back，并扭曲 Net Debt / EBITDA、EV / EBITDA 与 DCF。
- **面试价值：** 展示以报表位置和 reconciliation 判断 economic meaning，而不是机械解读 tag 名或汇总所有 non-cash items。
