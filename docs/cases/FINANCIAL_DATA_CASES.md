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

- **Case 名称：** CL debt aggregation 不能仅依赖单一聚合 tag
- **业务概念：** Interest-bearing debt、Finance Lease 与 valuation net debt
- **公司 / 财年：** Colgate-Palmolive；2021–2025
- **原始报表科目：** 尚未完成逐项 debt footnote reconciliation
- **XBRL tag：** `us-gaap:ShortTermBorrowings`（缺失）、`us-gaap:LongTermDebtCurrent`、`us-gaap:LongTermDebtNoncurrent`、`us-gaap:LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities`
- **发现的问题：** `LongTermDebtCurrent` 只覆盖一年内到期长期债务；聚合 tag 包含 capital-lease obligations，但不能证明已覆盖全部目标 interest-bearing debt。
- **核验过程：** 检查 Company Facts tag availability 与 tag 定义；尚未完成 debt note 逐项勾稽。
- **最终 canonical treatment：** `unresolved`；`total_debt_for_valuation` 应包含 interest-bearing debt 和 Finance Lease，Operating Lease V1 路线 A 不计入，但 CL 数值仍待 reconciliation。
- **如果处理错误的潜在影响：** 扭曲 Enterprise Value、Net Debt / EBITDA 和 DCF equity bridge。
- **面试价值：** 展示 accounting aggregation 与 valuation definition 之间的差异。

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
