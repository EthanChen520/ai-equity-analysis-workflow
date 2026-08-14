# CL SEC Company Facts canonical field 可得性

Entity: COLGATE-PALMOLIVE COMPANY (CIK 21665)

数据源：SEC Company Facts API；检查财年为 2021–2025。
仅统计 10-K/FY 年度 observations；duration facts 必须在同一目标日历年内开始和结束。
不推导、不插值，也不因 tag 名称相似而自动合并。

| Canonical field | 候选 SEC XBRL tag 与覆盖年份 | Validation status | 缺失或口径问题 |
|---|---|---|---|
| `revenue` | `us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax`: 2021, 2022, 2023, 2024, 2025<br>`us-gaap:SalesRevenueNet`: 无<br>`us-gaap:Revenues`: 无 | `candidate` | 候选 tag 合计覆盖五个财年。 |
| `cost_of_revenue` | `us-gaap:CostOfRevenue`: 2021, 2022, 2023, 2024, 2025 | `candidate` | 候选 tag 合计覆盖五个财年。 |
| `gross_profit` | `us-gaap:GrossProfit`: 2021, 2022, 2023, 2024, 2025 | `candidate` | 候选 tag 合计覆盖五个财年。 |
| `operating_income` | `us-gaap:OperatingIncomeLoss`: 2021, 2022, 2023, 2024, 2025 | `candidate` | 候选 tag 合计覆盖五个财年。 |
| `interest_expense` | `us-gaap:InterestExpenseNonoperating`: 2022, 2023, 2024, 2025<br>`us-gaap:InterestExpenseDebt`: 2021, 2022, 2023 | `validated` | 候选 tag 合计覆盖五个财年。 两个 tag 在 2022–2023 年重叠但不是同一 concept：InterestExpenseDebt 是 Interest incurred，InterestExpenseNonoperating 是扣除 Capitalized Interest 后的 gross Interest expense。CL-specific year-aware mapping 详见 CL_INTEREST_RECONCILIATION.md。 |
| `pretax_income` | `us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest`: 2021, 2022, 2023, 2024, 2025<br>`us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments`: 无 | `candidate` | 候选 tag 合计覆盖五个财年。 |
| `income_tax` | `us-gaap:IncomeTaxExpenseBenefit`: 2021, 2022, 2023, 2024, 2025 | `candidate` | 候选 tag 合计覆盖五个财年。 |
| `net_income` | `us-gaap:NetIncomeLoss`: 2021, 2022, 2023, 2024, 2025 | `candidate` | 候选 tag 合计覆盖五个财年。 |
| `diluted_eps` | `us-gaap:EarningsPerShareDiluted`: 2021, 2022, 2023, 2024, 2025 | `candidate` | 候选 tag 合计覆盖五个财年。 |
| `diluted_weighted_average_shares` | `us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding`: 2021, 2022, 2023, 2024, 2025 | `direct_validated` | 候选 tag 合计覆盖五个财年。 EPS duration denominator；不得用于 valuation_shares。 |
| `cash_and_equivalents` | `us-gaap:CashAndCashEquivalentsAtCarryingValue`: 2021, 2022, 2023, 2024, 2025 | `candidate` | 候选 tag 合计覆盖五个财年。 |
| `accounts_receivable` | `us-gaap:AccountsReceivableNetCurrent`: 2021, 2022, 2023, 2024, 2025 | `candidate` | 候选 tag 合计覆盖五个财年。 |
| `inventory` | `us-gaap:InventoryNet`: 2021, 2022, 2023, 2024, 2025 | `candidate` | 候选 tag 合计覆盖五个财年。 |
| `current_assets` | `us-gaap:AssetsCurrent`: 2021, 2022, 2023, 2024, 2025 | `candidate` | 候选 tag 合计覆盖五个财年。 |
| `total_assets` | `us-gaap:Assets`: 2021, 2022, 2023, 2024, 2025 | `candidate` | 候选 tag 合计覆盖五个财年。 |
| `current_liabilities` | `us-gaap:LiabilitiesCurrent`: 2021, 2022, 2023, 2024, 2025 | `candidate` | 候选 tag 合计覆盖五个财年。 |
| `short_term_debt` | `us-gaap:ShortTermBankLoansAndNotesPayable`: 2021, 2022, 2023, 2024, 2025<br>`us-gaap:NotesAndLoansPayableCurrent`: 2023, 2024, 2025<br>`us-gaap:LongTermDebtCurrent`: 2021, 2022, 2023, 2024, 2025 | `validated` | 候选 tag 合计覆盖五个财年。 使用 year-aware mapping：2021–2023 分别保存 notes/loans 与 current portion；2024–2025 的 aggregate current-debt tag 另用细粒度组成项核验。 |
| `long_term_debt` | `us-gaap:LongTermDebtNoncurrent`: 2021, 2022, 2023, 2024, 2025<br>`us-gaap:LongTermDebt`: 2024, 2025 | `validated` | 候选 tag 合计覆盖五个财年。 |
| `total_debt` | `us-gaap:LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities`: 2021, 2022, 2023, 2024, 2025<br>`us-gaap:ShortTermBankLoansAndNotesPayable`: 2021, 2022, 2023, 2024, 2025<br>`us-gaap:NotesAndLoansPayableCurrent`: 2023, 2024, 2025 | `derived_validated` | 候选 tag 合计覆盖五个财年。 采用互斥 year-aware formula；Finance Lease 已包含在 long-term aggregate 中，不再次相加。详见 CL_DEBT_RECONCILIATION.md。 |
| `current_shares_outstanding` | `dei:EntityCommonStockSharesOutstanding`: 2021, 2022, 2023, 2024, 2025 | `direct_validated` | 候选 tag 合计覆盖五个财年。 近期 10-K/10-Q Company Facts 已与 cover page 核对；保留真实 observation_date，且不得与 diluted_weighted_average_shares 混用。详见 CL_SHARES_RECONCILIATION.md。 |
| `cash_from_operations` | `us-gaap:NetCashProvidedByUsedInOperatingActivities`: 2021, 2022, 2023, 2024, 2025 | `candidate` | 候选 tag 合计覆盖五个财年。 |
| `capex` | `us-gaap:PaymentsToAcquireProductiveAssets`: 2021, 2022, 2023, 2024, 2025<br>`us-gaap:PaymentsToAcquirePropertyPlantAndEquipment`: 2021, 2022 | `validated` | 候选 tag 合计覆盖五个财年。 PaymentsToAcquireProductiveAssets 提供连续的近期序列；property/plant/equipment tag 在 2022 年后停止。 |
| `depreciation_and_amortization` | `us-gaap:DepreciationDepletionAndAmortization`: 2021, 2022, 2023, 2024, 2025<br>`us-gaap:Depreciation`: 无<br>`us-gaap:DepreciationAndAmortization`: 无<br>`us-gaap:AmortizationOfIntangibleAssets`: 2021, 2022, 2023, 2024, 2025<br>`us-gaap:SegmentReportingInformationDepreciationDepletionAndAmortizationExpense`: 无 | `direct_validated` | 候选 tag 合计覆盖五个财年。 仅 DepreciationDepletionAndAmortization 是经过 Cash Flow Statement reconciliation 的consolidated D&A；Amortization 是 component，segment fact 不作为 consolidated mapping。详见 CL_DA_RECONCILIATION.md。 |
| `dividends_paid` | `us-gaap:PaymentsOfOrdinaryDividends`: 2021, 2022, 2023, 2024, 2025 | `candidate` | 候选 tag 合计覆盖五个财年。 |
| `share_repurchases` | `us-gaap:PaymentsForRepurchaseOfCommonStock`: 2021, 2022, 2023, 2024, 2025 | `candidate` | 候选 tag 合计覆盖五个财年。 |
| `raw_close` | N/A | `not_applicable` | Tiingo field，不属于 SEC Company Facts。 |
| `adjusted_close` | N/A | `not_applicable` | Tiingo field，不属于 SEC Company Facts。 |
| `volume` | N/A | `not_applicable` | Tiingo field，不属于 SEC Company Facts。 |
| `benchmark_adjusted_close` | N/A | `not_applicable` | Tiingo benchmark field，不属于 SEC Company Facts。 |

## CapEx reconciliation

单位：USD million。Company Facts 使用 `us-gaap:PaymentsToAcquireProductiveAssets`；正式披露值来自对应 10-K 的 Cash Flow 说明和报表行项目。

| 财年 | Company Facts value | 正式披露 Capital expenditures | 10-K accession | Reconciliation result |
|---|---:|---:|---|---|
| 2021 | 567 | 567 | `0000021665-22-000003` | 一致 |
| 2022 | 696 | 696 | `0000021665-23-000007` | 一致 |
| 2023 | 705 | 705 | `0000021665-24-000003` | 一致 |
| 2024 | 561 | 561 | `0000021665-25-000008` | 一致 |
| 2025 | 564 | 564 | `0000021665-26-000006` | 一致 |

结论：2021–2025 五个财年逐年一致，因此该公司、该期间的 `capex` mapping 标记为 `validated`。该结论不自动推广至其他公司或其他年份。

## 解释边界

- Coverage 只表示候选 tag 存在年度 Company Facts observation，不证明不同 tag 具有相同经济含义。
- 不同口径的候选 tag 分开展示，不自动合并。
- Market fields 由 `docs/specs/DATA_SPEC.md` 指定给 Tiingo，不属于本次 SEC validation。
