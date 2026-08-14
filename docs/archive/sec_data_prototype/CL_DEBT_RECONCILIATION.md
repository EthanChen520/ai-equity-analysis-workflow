# CL Debt Reconciliation — 2021–2025

单位：USD million。所有 Company Facts 均限定为对应 accession 的 10-K/FY instant fact。

## Canonical treatment

`total_debt_for_valuation = notes_and_loans_payable + long_term_debt_including_current`。

其中 `long_term_debt_including_current` 已包含 Finance Lease，Finance Lease 只保存为 supplemental lineage，不再次相加。Operating Lease 单独保存，V1 不计入。2021–2023 与 2024–2025 对 `notes_and_loans_payable` 使用 year-aware tag mapping。

## 逐年 economic items

| FY | Economic item | XBRL tag | Value | Source form | Source location | Validation status |
|---|---|---|---:|---|---|---|
| 2021 | `notes_and_loans_payable` | `us-gaap:ShortTermBankLoansAndNotesPayable` | 39 | 10-K | [Consolidated Balance Sheets](https://www.sec.gov/Archives/edgar/data/21665/000002166522000003/cl-20211231.htm) | `validated` |
| 2021 | `current_portion_of_long_term_debt` | `us-gaap:LongTermDebtCurrent` | 12 | 10-K | [Consolidated Balance Sheets](https://www.sec.gov/Archives/edgar/data/21665/000002166522000003/cl-20211231.htm) | `validated` |
| 2021 | `long_term_debt` | `us-gaap:LongTermDebtNoncurrent` | 7194 | 10-K | [Consolidated Balance Sheets](https://www.sec.gov/Archives/edgar/data/21665/000002166522000003/cl-20211231.htm) | `validated` |
| 2021 | `long_term_debt_including_current` | `us-gaap:LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities` | 7206 | 10-K | [Note 6 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166522000003/cl-20211231.htm) | `validated` |
| 2021 | `finance_lease_liabilities_current` | `N/A — not separately tagged` | unavailable | 10-K | [Note 6 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166522000003/cl-20211231.htm) | `unavailable` |
| 2021 | `finance_lease_liabilities_noncurrent` | `N/A — not separately tagged` | unavailable | 10-K | [Note 6 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166522000003/cl-20211231.htm) | `unavailable` |
| 2021 | `finance_lease_liabilities_total` | `N/A — disclosed inside Debt footnote` | 44 | 10-K | [Note 6 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166522000003/cl-20211231.htm) | `validated` |
| 2021 | `operating_lease_liabilities_current` | `us-gaap:OperatingLeaseLiabilityCurrent` | 137 | 10-K | [Note 15 — Leases](https://www.sec.gov/Archives/edgar/data/21665/000002166522000003/cl-20211231.htm) | `validated` |
| 2021 | `operating_lease_liabilities_noncurrent` | `us-gaap:OperatingLeaseLiabilityNoncurrent` | 451 | 10-K | [Note 15 — Leases](https://www.sec.gov/Archives/edgar/data/21665/000002166522000003/cl-20211231.htm) | `validated` |
| 2021 | `company_reported_total_debt` | `N/A — narrative disclosure` | 7245 | 10-K | [MD&A — Liquidity and Capital Resources](https://www.sec.gov/Archives/edgar/data/21665/000002166522000003/cl-20211231.htm) | `direct_validated` |
| 2022 | `notes_and_loans_payable` | `us-gaap:ShortTermBankLoansAndNotesPayable` | 11 | 10-K | [Consolidated Balance Sheets](https://www.sec.gov/Archives/edgar/data/21665/000002166523000007/cl-20221231.htm) | `validated` |
| 2022 | `current_portion_of_long_term_debt` | `us-gaap:LongTermDebtCurrent` | 14 | 10-K | [Consolidated Balance Sheets](https://www.sec.gov/Archives/edgar/data/21665/000002166523000007/cl-20221231.htm) | `validated` |
| 2022 | `long_term_debt` | `us-gaap:LongTermDebtNoncurrent` | 8741 | 10-K | [Consolidated Balance Sheets](https://www.sec.gov/Archives/edgar/data/21665/000002166523000007/cl-20221231.htm) | `validated` |
| 2022 | `long_term_debt_including_current` | `us-gaap:LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities` | 8755 | 10-K | [Note 6 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166523000007/cl-20221231.htm) | `validated` |
| 2022 | `finance_lease_liabilities_current` | `N/A — not separately tagged` | unavailable | 10-K | [Note 6 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166523000007/cl-20221231.htm) | `unavailable` |
| 2022 | `finance_lease_liabilities_noncurrent` | `N/A — not separately tagged` | unavailable | 10-K | [Note 6 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166523000007/cl-20221231.htm) | `unavailable` |
| 2022 | `finance_lease_liabilities_total` | `N/A — disclosed inside Debt footnote` | 44 | 10-K | [Note 6 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166523000007/cl-20221231.htm) | `validated` |
| 2022 | `operating_lease_liabilities_current` | `us-gaap:OperatingLeaseLiabilityCurrent` | 108 | 10-K | [Note 15 — Leases](https://www.sec.gov/Archives/edgar/data/21665/000002166523000007/cl-20221231.htm) | `validated` |
| 2022 | `operating_lease_liabilities_noncurrent` | `us-gaap:OperatingLeaseLiabilityNoncurrent` | 397 | 10-K | [Note 15 — Leases](https://www.sec.gov/Archives/edgar/data/21665/000002166523000007/cl-20221231.htm) | `validated` |
| 2022 | `company_reported_total_debt` | `N/A — narrative disclosure` | 8766 | 10-K | [MD&A — Liquidity and Capital Resources](https://www.sec.gov/Archives/edgar/data/21665/000002166523000007/cl-20221231.htm) | `direct_validated` |
| 2023 | `notes_and_loans_payable` | `us-gaap:ShortTermBankLoansAndNotesPayable` | 310 | 10-K | [Consolidated Balance Sheets](https://www.sec.gov/Archives/edgar/data/21665/000002166524000003/cl-20231231.htm) | `validated` |
| 2023 | `current_portion_of_long_term_debt` | `us-gaap:LongTermDebtCurrent` | 20 | 10-K | [Consolidated Balance Sheets](https://www.sec.gov/Archives/edgar/data/21665/000002166524000003/cl-20231231.htm) | `validated` |
| 2023 | `long_term_debt` | `us-gaap:LongTermDebtNoncurrent` | 8219 | 10-K | [Consolidated Balance Sheets](https://www.sec.gov/Archives/edgar/data/21665/000002166524000003/cl-20231231.htm) | `validated` |
| 2023 | `long_term_debt_including_current` | `us-gaap:LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities` | 8239 | 10-K | [Note 6 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166524000003/cl-20231231.htm) | `validated` |
| 2023 | `finance_lease_liabilities_current` | `N/A — not separately tagged` | unavailable | 10-K | [Note 6 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166524000003/cl-20231231.htm) | `unavailable` |
| 2023 | `finance_lease_liabilities_noncurrent` | `N/A — not separately tagged` | unavailable | 10-K | [Note 6 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166524000003/cl-20231231.htm) | `unavailable` |
| 2023 | `finance_lease_liabilities_total` | `N/A — disclosed inside Debt footnote` | 53 | 10-K | [Note 6 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166524000003/cl-20231231.htm) | `validated` |
| 2023 | `operating_lease_liabilities_current` | `us-gaap:OperatingLeaseLiabilityCurrent` | 95 | 10-K | [Note 15 — Leases](https://www.sec.gov/Archives/edgar/data/21665/000002166524000003/cl-20231231.htm) | `validated` |
| 2023 | `operating_lease_liabilities_noncurrent` | `us-gaap:OperatingLeaseLiabilityNoncurrent` | 420 | 10-K | [Note 15 — Leases](https://www.sec.gov/Archives/edgar/data/21665/000002166524000003/cl-20231231.htm) | `validated` |
| 2023 | `company_reported_total_debt` | `N/A — narrative disclosure` | 8549 | 10-K | [MD&A — Liquidity and Capital Resources](https://www.sec.gov/Archives/edgar/data/21665/000002166524000003/cl-20231231.htm) | `direct_validated` |
| 2024 | `notes_and_loans_payable` | `us-gaap:NotesAndLoansPayableCurrent` | 8 | 10-K | [Note 5 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm) | `validated` |
| 2024 | `current_portion_of_long_term_debt` | `us-gaap:LongTermDebtCurrent` | 652 | 10-K | [Note 5 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm) | `validated` |
| 2024 | `long_term_debt` | `us-gaap:LongTermDebtNoncurrent` | 7289 | 10-K | [Consolidated Balance Sheets](https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm) | `validated` |
| 2024 | `long_term_debt_including_current` | `us-gaap:LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities` | 7941 | 10-K | [Note 5 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm) | `validated` |
| 2024 | `finance_lease_liabilities_current` | `N/A — not separately tagged` | unavailable | 10-K | [Note 5 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm) | `unavailable` |
| 2024 | `finance_lease_liabilities_noncurrent` | `N/A — not separately tagged` | unavailable | 10-K | [Note 5 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm) | `unavailable` |
| 2024 | `finance_lease_liabilities_total` | `N/A — disclosed inside Debt footnote` | 59 | 10-K | [Note 5 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm) | `validated` |
| 2024 | `operating_lease_liabilities_current` | `us-gaap:OperatingLeaseLiabilityCurrent` | 107 | 10-K | [Note 14 — Leases](https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm) | `validated` |
| 2024 | `operating_lease_liabilities_noncurrent` | `us-gaap:OperatingLeaseLiabilityNoncurrent` | 456 | 10-K | [Note 14 — Leases](https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm) | `validated` |
| 2024 | `company_reported_total_debt` | `N/A — narrative disclosure` | 7949 | 10-K | [MD&A — Liquidity and Capital Resources](https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm) | `direct_validated` |
| 2025 | `notes_and_loans_payable` | `us-gaap:NotesAndLoansPayableCurrent` | 2 | 10-K | [Note 6 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166526000006/cl-20251231.htm) | `validated` |
| 2025 | `current_portion_of_long_term_debt` | `us-gaap:LongTermDebtCurrent` | 1115 | 10-K | [Note 6 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166526000006/cl-20251231.htm) | `validated` |
| 2025 | `long_term_debt` | `us-gaap:LongTermDebtNoncurrent` | 6871 | 10-K | [Consolidated Balance Sheets](https://www.sec.gov/Archives/edgar/data/21665/000002166526000006/cl-20251231.htm) | `validated` |
| 2025 | `long_term_debt_including_current` | `us-gaap:LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities` | 7986 | 10-K | [Note 6 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166526000006/cl-20251231.htm) | `validated` |
| 2025 | `finance_lease_liabilities_current` | `N/A — not separately tagged` | unavailable | 10-K | [Note 6 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166526000006/cl-20251231.htm) | `unavailable` |
| 2025 | `finance_lease_liabilities_noncurrent` | `N/A — not separately tagged` | unavailable | 10-K | [Note 6 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166526000006/cl-20251231.htm) | `unavailable` |
| 2025 | `finance_lease_liabilities_total` | `N/A — disclosed inside Debt footnote` | 72 | 10-K | [Note 6 — Long-Term Debt and Credit Facilities](https://www.sec.gov/Archives/edgar/data/21665/000002166526000006/cl-20251231.htm) | `validated` |
| 2025 | `operating_lease_liabilities_current` | `us-gaap:OperatingLeaseLiabilityCurrent` | 118 | 10-K | [Note 15 — Leases](https://www.sec.gov/Archives/edgar/data/21665/000002166526000006/cl-20251231.htm) | `validated` |
| 2025 | `operating_lease_liabilities_noncurrent` | `us-gaap:OperatingLeaseLiabilityNoncurrent` | 448 | 10-K | [Note 15 — Leases](https://www.sec.gov/Archives/edgar/data/21665/000002166526000006/cl-20251231.htm) | `validated` |
| 2025 | `company_reported_total_debt` | `N/A — narrative disclosure` | 7988 | 10-K | [MD&A — Liquidity and Capital Resources](https://www.sec.gov/Archives/edgar/data/21665/000002166526000006/cl-20251231.htm) | `direct_validated` |

## Reconciliation

| FY | Notes/loans | Current portion | Long-term noncurrent | Long-term incl. current & Finance Lease | Finance Lease total (embedded) | Operating Lease total (excluded) | Reconstructed Total Debt | Reported Total Debt | Difference | Result |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 2021 | 39 | 12 | 7194 | 7206 | 44 | 588 | 7245 | 7245 | 0 | `direct_validated / derived_validated` |
| 2022 | 11 | 14 | 8741 | 8755 | 44 | 505 | 8766 | 8766 | 0 | `direct_validated / derived_validated` |
| 2023 | 310 | 20 | 8219 | 8239 | 53 | 515 | 8549 | 8549 | 0 | `direct_validated / derived_validated` |
| 2024 | 8 | 652 | 7289 | 7941 | 59 | 563 | 7949 | 7949 | 0 | `direct_validated / derived_validated` |
| 2025 | 2 | 1115 | 6871 | 7986 | 72 | 566 | 7988 | 7988 | 0 | `direct_validated / derived_validated` |

## Finance Lease double-counting check

Debt footnote 的 subtotal 由 Notes、Commercial paper 与 Finance Lease Obligations 组成；减去 current portion 后与 Balance Sheet 的 `long_term_debt` 一致。因此 `current_portion_of_long_term_debt + long_term_debt` 已包含全部 Finance Lease，不能再加 `finance_lease_liabilities_total`。

Finance Lease 的 current/noncurrent split 未单独披露或标记，保持 `unavailable`；这不妨碍 Total Debt 验证，因为包含 Finance Lease 的 aggregate 与 current/noncurrent debt 合计能够逐年 reconciliation。

## 结论

2021–2025 五年 Company-reported Total Debt 均符合 V1 policy，可标记为 `direct_validated`；结构化 Company Facts year-aware formula 与其逐年差异均为 0，可标记为 `derived_validated`。
