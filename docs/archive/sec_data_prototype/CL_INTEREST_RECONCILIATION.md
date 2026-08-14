# CL 2021–2025 Interest Reconciliation

单位：USD million。来源为 SEC Company Facts 与对应正式 10-K；2021 使用 2023 10-K 的重分类比较列，以便将 $75 debt-extinguishment loss 与 financing interest 分开。

## Reconciliation

| FY | Reported Interest line | Interest incurred | Capitalized | Interest income | Relevant tags | Reconciliation relationship | Coverage treatment | Status |
|---|---:|---:|---:|---:|---|---|---:|---|
| 2021 | Interest (income) expense, net: 175 | 120 | 3 | 17 | `InterestExpenseDebt`; `InterestCostsCapitalizedAdjustment`; `InterestIncomeOther` | 120 - 3 - 17 + 75 = 175; difference 0 | 117 (`derived_validated`) | `derived_validated` |
| 2022 | Interest (income) expense, net: 153 | 172 | 5 | 14 | `InterestExpenseDebt`; `InterestCostsCapitalizedAdjustment`; `InvestmentIncomeInterest`; `InterestExpenseNonoperating` | 172 - 5 - 14 + 0 = 153; difference 0 | 167 (`direct_validated`) | `direct_validated` |
| 2023 | Interest (income) expense, net: 232 | 299 | 12 | 55 | `InterestExpenseDebt`; `InterestCostsCapitalizedAdjustment`; `InvestmentIncomeInterest`; `InterestExpenseNonoperating` | 299 - 12 - 55 + 0 = 232; difference 0 | 287 (`direct_validated`) | `direct_validated` |
| 2024 | Interest expense: 292 | unavailable | unavailable | 67 | `InterestExpenseNonoperating`; `InvestmentIncomeInterest` | 292 - 67 = 225; separate presentation | 292 (`direct_validated`) | `direct_validated` |
| 2025 | Interest expense: 267 | unavailable | unavailable | 75 | `InterestExpenseNonoperating`; `InvestmentIncomeInterest` | 267 - 75 = 192; separate presentation | 267 (`direct_validated`) | `direct_validated` |

## Economic concepts 与 lineage

| Concept | 2021–2025 values | Source / tag | Economic meaning | Validation |
|---|---|---|---|---|
| `interest_incurred` | 120, 172, 299, unavailable, unavailable | Supplemental Income Statement Information; `us-gaap:InterestExpenseDebt` | 当期发生的 borrowing interest，尚未扣除 Capitalized Interest；2024 起不再单独披露。 | 2021–2023 `validated`; 2024–2025 `unavailable` |
| `interest_capitalized` | 3, 5, 12, unavailable, unavailable | Supplemental Income Statement Information; `us-gaap:InterestCostsCapitalizedAdjustment` | 资本化进入资产成本、未计入当期 Interest expense 的部分。 | 2021–2023 `validated`; 2024–2025 `unavailable` |
| `interest_expense_gross` | 117, 167, 287, 292, 267 | 2021 derived; 2022–2025 `us-gaap:InterestExpenseNonoperating` | 计入当期损益、且未与 Interest income 抵销的 financing Interest expense。 | 2021 `derived_validated`; 2022–2025 `direct_validated` |
| `interest_income` | 17, 14, 55, 67, 75 | 2021 `us-gaap:InterestIncomeOther`; 2022–2025 `us-gaap:InvestmentIncomeInterest` | Interest-bearing assets 产生的 nonoperating income；单独保存，不冲减 coverage denominator。 | `direct_validated` |
| `interest_expense_net_reported` | 175, 153, 232, unavailable, unavailable | Income Statement / Supplemental note; CL extension `cl:InterestExpenseNet` | 2021–2023 报表净行，包含 Interest income 的抵减；2021 还包含 $75 early-extinguishment loss。2024 起改为 expense 与 income 分列。 | 2021–2023 `direct_validated`; 2024–2025 `unavailable` |
| `interest_paid` | 194, 151, 280, 302, 270 | Supplemental Cash Flow Information; `us-gaap:InterestPaidNet` | 现金支付口径，受支付时点影响，不等于 accrual expense。 | `direct_validated`; 不用于本次 coverage denominator |
| tax interest expense | 10, 8, 10, 22, 26 | Income Taxes note; `us-gaap:UnrecognizedTaxBenefitsInterestOnIncomeTaxesExpense` | 与 unrecognized tax benefits 有关，计入 Provision for income taxes，不是 financing interest。 | `direct_validated`; excluded |
| Finance Lease interest | unavailable | 未找到 standalone Company Facts / 10-K disclosure | 可能包含在 aggregate financing Interest expense 中，但无法可靠拆分。 | `unavailable`; 不另行估算或加总 |
| pension interest cost | separately disclosed by plans | Postretirement Benefits note; `us-gaap:DefinedBenefitPlanInterestCost` | Defined-benefit obligation 的 actuarial component，不是 debt financing interest。 | excluded |

## Source lineage

| FY | Concept | XBRL tag / formula | Source form | Accession | Source location | Status |
|---|---|---|---|---|---|---|
| 2021 | `interest_incurred` | `us-gaap:InterestExpenseDebt` | 10-K | `0000021665-24-000003` | Supplemental Income Statement Information | `validated` |
| 2021 | `interest_capitalized` | `us-gaap:InterestCostsCapitalizedAdjustment` | 10-K | `0000021665-24-000003` | Supplemental Income Statement Information | `validated` |
| 2021 | `interest_expense_gross` | `interest_incurred - interest_capitalized` | 10-K | `0000021665-24-000003` | Consolidated Statements of Income / Supplemental Income Statement Information | `derived_validated` |
| 2021 | `interest_income` | `us-gaap:InterestIncomeOther` | 10-K | `0000021665-24-000003` | Consolidated Statements of Income / Supplemental Income Statement Information | `direct_validated` |
| 2021 | `interest_expense_net_reported` | `cl:InterestExpenseNet` | 10-K | `0000021665-24-000003` | Consolidated Statements of Income | `direct_validated` |
| 2021 | `interest_paid` | `us-gaap:InterestPaidNet` | 10-K | `0000021665-24-000003` | Supplemental Cash Flow Information | `direct_validated` |
| 2021 | tax interest expense | `us-gaap:UnrecognizedTaxBenefitsInterestOnIncomeTaxesExpense` | 10-K | `0000021665-24-000003` | Income Taxes note | `direct_validated — excluded` |
| 2022 | `interest_incurred` | `us-gaap:InterestExpenseDebt` | 10-K | `0000021665-24-000003` | Supplemental Income Statement Information | `validated` |
| 2022 | `interest_capitalized` | `us-gaap:InterestCostsCapitalizedAdjustment` | 10-K | `0000021665-24-000003` | Supplemental Income Statement Information | `validated` |
| 2022 | `interest_expense_gross` | `us-gaap:InterestExpenseNonoperating` | 10-K | `0000021665-25-000008` | Consolidated Statements of Income / Supplemental Income Statement Information | `direct_validated` |
| 2022 | `interest_income` | `us-gaap:InvestmentIncomeInterest` | 10-K | `0000021665-25-000008` | Consolidated Statements of Income / Supplemental Income Statement Information | `direct_validated` |
| 2022 | `interest_expense_net_reported` | `cl:InterestExpenseNet` | 10-K | `0000021665-24-000003` | Consolidated Statements of Income | `direct_validated` |
| 2022 | `interest_paid` | `us-gaap:InterestPaidNet` | 10-K | `0000021665-25-000008` | Supplemental Cash Flow Information | `direct_validated` |
| 2022 | tax interest expense | `us-gaap:UnrecognizedTaxBenefitsInterestOnIncomeTaxesExpense` | 10-K | `0000021665-25-000008` | Income Taxes note | `direct_validated — excluded` |
| 2023 | `interest_incurred` | `us-gaap:InterestExpenseDebt` | 10-K | `0000021665-24-000003` | Supplemental Income Statement Information | `validated` |
| 2023 | `interest_capitalized` | `us-gaap:InterestCostsCapitalizedAdjustment` | 10-K | `0000021665-24-000003` | Supplemental Income Statement Information | `validated` |
| 2023 | `interest_expense_gross` | `us-gaap:InterestExpenseNonoperating` | 10-K | `0000021665-25-000008` | Consolidated Statements of Income / Supplemental Income Statement Information | `direct_validated` |
| 2023 | `interest_income` | `us-gaap:InvestmentIncomeInterest` | 10-K | `0000021665-25-000008` | Consolidated Statements of Income / Supplemental Income Statement Information | `direct_validated` |
| 2023 | `interest_expense_net_reported` | `cl:InterestExpenseNet` | 10-K | `0000021665-24-000003` | Consolidated Statements of Income | `direct_validated` |
| 2023 | `interest_paid` | `us-gaap:InterestPaidNet` | 10-K | `0000021665-25-000008` | Supplemental Cash Flow Information | `direct_validated` |
| 2023 | tax interest expense | `us-gaap:UnrecognizedTaxBenefitsInterestOnIncomeTaxesExpense` | 10-K | `0000021665-25-000008` | Income Taxes note | `direct_validated — excluded` |
| 2024 | `interest_incurred` | unavailable | 10-K | `0000021665-25-000008` | Not separately disclosed | `unavailable` |
| 2024 | `interest_capitalized` | unavailable | 10-K | `0000021665-25-000008` | Not separately disclosed | `unavailable` |
| 2024 | `interest_expense_gross` | `us-gaap:InterestExpenseNonoperating` | 10-K | `0000021665-25-000008` | Consolidated Statements of Income / Supplemental Income Statement Information | `direct_validated` |
| 2024 | `interest_income` | `us-gaap:InvestmentIncomeInterest` | 10-K | `0000021665-25-000008` | Consolidated Statements of Income / Supplemental Income Statement Information | `direct_validated` |
| 2024 | `interest_expense_net_reported` | unavailable | 10-K | `0000021665-25-000008` | Not separately presented | `unavailable` |
| 2024 | `interest_paid` | `us-gaap:InterestPaidNet` | 10-K | `0000021665-25-000008` | Supplemental Cash Flow Information | `direct_validated` |
| 2024 | tax interest expense | `us-gaap:UnrecognizedTaxBenefitsInterestOnIncomeTaxesExpense` | 10-K | `0000021665-25-000008` | Income Taxes note | `direct_validated — excluded` |
| 2025 | `interest_incurred` | unavailable | 10-K | `0000021665-26-000006` | Not separately disclosed | `unavailable` |
| 2025 | `interest_capitalized` | unavailable | 10-K | `0000021665-26-000006` | Not separately disclosed | `unavailable` |
| 2025 | `interest_expense_gross` | `us-gaap:InterestExpenseNonoperating` | 10-K | `0000021665-26-000006` | Consolidated Statements of Income / Supplemental Income Statement Information | `direct_validated` |
| 2025 | `interest_income` | `us-gaap:InvestmentIncomeInterest` | 10-K | `0000021665-26-000006` | Consolidated Statements of Income / Supplemental Income Statement Information | `direct_validated` |
| 2025 | `interest_expense_net_reported` | unavailable | 10-K | `0000021665-26-000006` | Not separately presented | `unavailable` |
| 2025 | `interest_paid` | `us-gaap:InterestPaidNet` | 10-K | `0000021665-26-000006` | Supplemental Cash Flow Information | `direct_validated` |
| 2025 | tax interest expense | `us-gaap:UnrecognizedTaxBenefitsInterestOnIncomeTaxesExpense` | 10-K | `0000021665-26-000006` | Income Taxes note | `direct_validated — excluded` |

## 为什么 2022–2023 overlapping tags 数值不同

`InterestExpenseDebt` 标记 note 中的 Interest incurred；`InterestExpenseNonoperating` 标记 Income Statement 中扣除 Capitalized Interest 后的 Interest expense。2022 为 172 - 5 = 167，2023 为 299 - 12 = 287。两者是 reconciliation relationship，不是可相加的候选字段。

2021 原始 2021 10-K 将 $75 early-extinguishment loss 包在 Interest incurred 195 中；2022 与 2023 10-K 的比较列将其单列，并把 Interest incurred 重分类为 120。为保持经济含义与历史连续性，本报告采用最新的 2023 10-K 比较列：120 - 3 = 117。

## Recommended treatment

CL-specific `interest_expense_for_coverage = interest_expense_gross`，即计入当期损益但未扣除 Interest income 的 financing Interest expense。2021 使用 `interest_incurred - interest_capitalized`；2022–2025 使用经 note relationship 或报表直接验证的 `InterestExpenseNonoperating`。Capitalized Interest 不进入当期 denominator；Interest income、tax interest、pension interest cost 与 early-extinguishment loss均不混入。

该 treatment 对 CL 2021–2025 为 validated；跨公司 universal mapping 仍为 `unresolved`，必须重新核验 statement presentation、capitalization policy 与 filing-specific concepts。

## Unresolved

- 2024–2025 `interest_incurred` 与 `interest_capitalized` 未单独披露。
- Finance Lease interest 未单独披露，不能确认其 standalone value；不从 aggregate expense 中猜测拆分。
- DCF / Cost of Debt 后续应选 accrual expense、Interest incurred 还是 cash Interest paid，仍取决于届时 metric methodology；本次只建立底层 concepts，不预先指定公式。
- 跨公司 universal Interest mapping 保持 `unresolved`。
