# CL SEC Company Facts canonical-field availability

Entity: COLGATE-PALMOLIVE COMPANY (CIK 21665)

Source: SEC Company Facts API, checked against fiscal years 2021-2025. 
Only annual 10-K/FY observations are counted. Duration facts must start and 
end in the same target calendar year. No values are derived or interpolated.

| Canonical field | Candidate SEC XBRL tag and coverage | Missing / issue |
|---|---|---|
| `revenue` | `us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax`: 2021, 2022, 2023, 2024, 2025<br>`us-gaap:SalesRevenueNet`: none<br>`us-gaap:Revenues`: none | No year missing across candidates. |
| `cost_of_revenue` | `us-gaap:CostOfRevenue`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. |
| `gross_profit` | `us-gaap:GrossProfit`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. |
| `operating_income` | `us-gaap:OperatingIncomeLoss`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. |
| `interest_expense` | `us-gaap:InterestExpenseNonoperating`: 2022, 2023, 2024, 2025<br>`us-gaap:InterestExpenseDebt`: 2021, 2022, 2023 | No year missing across candidates. Tag transition and scope inconsistency: the tags overlap in 2022-2023 but reported values differ, so they must not be combined automatically. |
| `pretax_income` | `us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest`: 2021, 2022, 2023, 2024, 2025<br>`us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments`: none | No year missing across candidates. |
| `income_tax` | `us-gaap:IncomeTaxExpenseBenefit`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. |
| `net_income` | `us-gaap:NetIncomeLoss`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. |
| `diluted_eps` | `us-gaap:EarningsPerShareDiluted`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. |
| `cash_and_equivalents` | `us-gaap:CashAndCashEquivalentsAtCarryingValue`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. |
| `accounts_receivable` | `us-gaap:AccountsReceivableNetCurrent`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. |
| `inventory` | `us-gaap:InventoryNet`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. |
| `current_assets` | `us-gaap:AssetsCurrent`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. |
| `total_assets` | `us-gaap:Assets`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. |
| `current_liabilities` | `us-gaap:LiabilitiesCurrent`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. |
| `short_term_debt` | `us-gaap:ShortTermBorrowings`: none<br>`us-gaap:LongTermDebtCurrent`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. ShortTermBorrowings is absent. LongTermDebtCurrent covers current maturities and is not necessarily total short-term debt. |
| `long_term_debt` | `us-gaap:LongTermDebtNoncurrent`: 2021, 2022, 2023, 2024, 2025<br>`us-gaap:LongTermDebt`: 2024, 2025 | No year missing across candidates. |
| `total_debt` | `us-gaap:LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. Candidate includes current maturities and capital-lease obligations; it needs a documented total-debt definition before use. |
| `shares_outstanding` | `dei:EntityCommonStockSharesOutstanding`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. The 10-K cover-page observation is dated about one month after fiscal year-end and is not weighted-average shares. |
| `cash_from_operations` | `us-gaap:NetCashProvidedByUsedInOperatingActivities`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. |
| `capex` | `us-gaap:PaymentsToAcquireProductiveAssets`: 2021, 2022, 2023, 2024, 2025<br>`us-gaap:PaymentsToAcquirePropertyPlantAndEquipment`: 2021, 2022 | No year missing across candidates. PaymentsToAcquireProductiveAssets supplies the continuous recent series; the property/plant/equipment tag stops after 2022. |
| `depreciation_and_amortization` | `us-gaap:DepreciationDepletionAndAmortization`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. This is a combined D&A fact, not separate depreciation and amortization. |
| `dividends_paid` | `us-gaap:PaymentsOfOrdinaryDividends`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. |
| `share_repurchases` | `us-gaap:PaymentsForRepurchaseOfCommonStock`: 2021, 2022, 2023, 2024, 2025 | No year missing across candidates. |
| `raw_close` | N/A | Tiingo field; not in SEC Company Facts. |
| `adjusted_close` | N/A | Tiingo field; not in SEC Company Facts. |
| `volume` | N/A | Tiingo field; not in SEC Company Facts. |
| `benchmark_adjusted_close` | N/A | Tiingo benchmark field; not in SEC Company Facts. |

## Interpretation limits

- Coverage means that a candidate tag has an annual Company Facts observation; it does not prove semantic equivalence between alternative tags.
- Alternative tags with different scopes are shown separately and are not merged.
- Market fields remain outside this SEC validation because DATA_SPEC.md assigns them to Tiingo.
