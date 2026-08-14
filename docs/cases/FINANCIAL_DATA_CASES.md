# Financial Data Cases

本案例库记录项目中真实出现的财务数据核验与口径问题。仅记录已观察到的事实；尚未完成核验的结论保持 `unresolved`。

## Case 1 — `interest_expense` overlapping tags 与经济口径 reconciliation

- **Case 名称：** CL Interest incurred、Capitalized Interest 与 reported Interest line
- **业务概念：** Interest expense / Interest Coverage denominator
- **公司 / 财年：** Colgate-Palmolive；2021–2025
- **原始报表科目：** `Interest (income) expense, net`、`Interest incurred`、`Interest capitalized`、`Interest income`、`Loss on early extinguishment of debt`；2024 起 Income Statement 改为 `Interest expense` 与 `Interest income` 分列。
- **XBRL tag：** `us-gaap:InterestExpenseDebt`、`us-gaap:InterestCostsCapitalizedAdjustment`、`us-gaap:InterestExpenseNonoperating`、`us-gaap:InterestIncomeOther`、`us-gaap:InvestmentIncomeInterest`、`cl:InterestExpenseNet`。
- **发现的问题：** 2022–2023 两个 expense-related tags 同时存在但不同：172 vs 167、299 vs 287。它们不是冲突副本；前者是 Interest incurred，后者是扣除 Capitalized Interest 后计入损益的 gross expense。2021 原始披露还把 75 的 early-extinguishment loss 包在 Interest incurred 中，后续比较列将其单列。
- **核验过程：** 逐年核对 Company Facts、Consolidated Statements of Income、Supplemental Income Statement Information 与 Income Taxes note。2022 为 172 - 5 = 167，2023 为 299 - 12 = 287；2021 按最新比较列为 120 - 3 - 17 + 75 = reported net 175。
- **最终 canonical treatment：** 各 economic concepts 分别保存，不拼接 overlapping tags。CL-specific `interest_expense_for_coverage = interest_expense_gross`：2021 用 `interest_incurred - interest_capitalized = 117`，2022–2025 用 direct validated gross expense 167、287、292、267；Interest income、tax interest、pension interest cost 与 early-extinguishment loss 不进入 denominator。
- **如果处理错误的潜在影响：** 把 Interest income 净额化会机械高估 Interest Coverage；拼接重叠 tags 或混入 extinguishment / tax interest 会高估 financing cost，并扭曲 cost of debt 与趋势判断。
- **面试价值：** 展示 XBRL tag 名称与经济含义不能画等号，必须用 statement/footnote reconciliation 解释重叠差异并建立 year-aware mapping。

## Case 2 — `current_shares_outstanding` 的日期、freshness 与用途

- **Case 名称：** 10-K cover-page shares 不是财年加权平均股数
- **业务概念：** Valuation share denominator 与 EPS share denominator
- **公司 / 财年：** Colgate-Palmolive；2024 Q1–2026 Q2
- **原始报表科目：** 10-K/10-Q cover-page common shares outstanding；Income Statement diluted weighted-average shares
- **XBRL tag：** `dei:EntityCommonStockSharesOutstanding`、`us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding`
- **发现的问题：** current shares 是 point-in-time observation，diluted shares 是 duration-based EPS denominator。2024/2025 10-K cover-page dates 比 fiscal year-end 晚 31 天；如果回填年末或用 diluted average 代替，会制造不存在的日期或错误 denominator。
- **核验过程：** 将 2024 Q1 至 2026 Q2 十个 Company Facts values/dates 与正式 cover pages 逐项核对，并验证 Q2/Q3 diluted shares 使用 3M standalone duration。十个 cover-page comparisons 差异均为 0。
- **最终 canonical treatment：** `valuation_shares = current_shares_outstanding`；保留真实 `observation_date`。`diluted_weighted_average_shares` 仅用于 EPS。`staleness_days > 90` 只产生 warning，不估算、不回填、不 fallback。
- **如果处理错误的潜在影响：** per-share valuation denominator 错配，静默扭曲 implied share price，并把 instant 与 period-average shares 混为一谈。
- **面试价值：** 展示同一“股数”概念必须按用途、时间属性、duration 与 freshness policy 拆分，并通过 source reconciliation 防止方便性回填。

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

- **Case 名称：** CL cumulative YTD cash-flow facts 的 silent error 风险
- **业务概念：** Quarterly CFO、CapEx、D&A 与 quarterly FCF
- **公司 / 财年：** Colgate-Palmolive；2024–2025
- **原始报表科目：** Net cash provided by operations、Capital expenditures、Depreciation and amortization
- **XBRL tag：** `us-gaap:NetCashProvidedByUsedInOperatingActivities`、`us-gaap:PaymentsToAcquireProductiveAssets`、`us-gaap:DepreciationDepletionAndAmortization`
- **发现的问题：** Q2/Q3 Company Facts 的主要 Cash Flow contexts 从 1 月 1 日开始，是 6M/9M cumulative YTD。YTD 数据如果直接当季度数据会产生 silent error；例如 2024 CFO Q2 YTD 为 1,671，但 standalone Q2 实际为 1,671 - 681 = 990。
- **核验过程：** 逐项验证 10-Q/10-K 的 start/end、duration、form、fp 与 accession，并使用 Q2 = 6M - 3M、Q3 = 9M - 6M、Q4 = FY - 9M 重建。D&A 的 Q2/Q3 另有 reported 3M contexts，四个 direct comparisons 差异均为 0；六组 field-year 的季度合计与 FY 差异均为 0。
- **最终 canonical treatment：** Q1 reported 3M 为 `direct_validated`；Q2–Q4 为保留完整 `source_periods` 的 `derived_validated`。缺少必要累计期时保持 `unresolved`，不进行猜测。
- **如果处理错误的潜在影响：** 季度 CFO、FCF、margin、趋势与异常检测出现系统性高估，并且数值看似合理而不易被发现。
- **面试价值：** 展示通过 duration-aware parsing、deterministic derivation、lineage 与 FY reconciliation 防止 silent data error。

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
