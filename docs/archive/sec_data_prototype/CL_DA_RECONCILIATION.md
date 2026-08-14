# CL D&A Reconciliation — 2021–2025

单位：USD million。Company Facts facts 均限定为对应 accession 的完整年度 10-K/FY duration context。

## Candidate assessment

| Candidate concept / tag | Assessment |
|---|---|
| `us-gaap:DepreciationDepletionAndAmortization` | Cash Flow Statement 的 `Depreciation and amortization` 合计行；完成五年 reconciliation 后可直接使用。 |
| `us-gaap:AmortizationOfIntangibleAssets` | Intangible Assets footnote 的 Amortization component，不是完整 D&A。 |
| `Depreciation` / `DepreciationAndAmortization` | CL Company Facts 中不存在对应独立 tag。 |
| `us-gaap:SegmentReportingInformationDepreciationDepletionAndAmortizationExpense` | Segment context，不作为 consolidated D&A。 |
| `us-gaap:AccumulatedDepreciationDepletionAndAmortizationPropertyPlantAndEquipment` | Balance Sheet accumulated amount，不是 period expense，拒绝用于 D&A add-back。 |

## Reconciliation

| FY | Reported D&A | Company Facts candidate | XBRL tag | Difference | Footnote amortization | Amortization difference | Implied depreciation | Validation result |
|---|---:|---:|---|---:|---:|---:|---:|---|
| 2021 | 556 | 556 | `us-gaap:DepreciationDepletionAndAmortization` | 0 | 89 | 0 | 467 | `direct_validated` |
| 2022 | 545 | 545 | `us-gaap:DepreciationDepletionAndAmortization` | 0 | 80 | 0 | 465 | `direct_validated` |
| 2023 | 567 | 567 | `us-gaap:DepreciationDepletionAndAmortization` | 0 | 72 | 0 | 495 | `direct_validated` |
| 2024 | 605 | 605 | `us-gaap:DepreciationDepletionAndAmortization` | 0 | 75 | 0 | 530 | `direct_validated` |
| 2025 | 630 | 630 | `us-gaap:DepreciationDepletionAndAmortization` | 0 | 78 | 0 | 552 | `direct_validated` |

## Source lineage

| FY | Cash Flow Statement | Relevant footnote | 10-K accession |
|---|---|---|---|
| 2021 | [Consolidated Statements of Cash Flows](https://www.sec.gov/Archives/edgar/data/21665/000002166522000003/cl-20211231.htm) | [Note 5 — Goodwill and Other Intangible Assets](https://www.sec.gov/Archives/edgar/data/21665/000002166522000003/cl-20211231.htm) | `0000021665-22-000003` |
| 2022 | [Consolidated Statements of Cash Flows](https://www.sec.gov/Archives/edgar/data/21665/000002166523000007/cl-20221231.htm) | [Note 5 — Goodwill and Other Intangible Assets](https://www.sec.gov/Archives/edgar/data/21665/000002166523000007/cl-20221231.htm) | `0000021665-23-000007` |
| 2023 | [Consolidated Statements of Cash Flows](https://www.sec.gov/Archives/edgar/data/21665/000002166524000003/cl-20231231.htm) | [Note 5 — Goodwill and Other Intangible Assets](https://www.sec.gov/Archives/edgar/data/21665/000002166524000003/cl-20231231.htm) | `0000021665-24-000003` |
| 2024 | [Consolidated Statements of Cash Flows](https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm) | [Note 4 — Goodwill and Other Intangible Assets](https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm) | `0000021665-25-000008` |
| 2025 | [Consolidated Statements of Cash Flows](https://www.sec.gov/Archives/edgar/data/21665/000002166526000006/cl-20251231.htm) | [Note 5 — Goodwill and Other Intangible Assets](https://www.sec.gov/Archives/edgar/data/21665/000002166526000006/cl-20251231.htm) | `0000021665-26-000006` |

## Excluded non-cash items

Cash Flow Statement 将 impairment、Stock-based compensation 和 restructuring adjustments 与 D&A 分列；这些正式披露值不进入 `depreciation_and_amortization`。2021 impairment 使用 CL custom extension，进一步说明不能仅依赖统一 tag 名称。

| FY | Impairment excluded | SBC excluded | Restructuring excluded |
|---|---:|---:|---:|
| 2021 | 571 | 135 | -21 |
| 2022 | 721 | 125 | 49 |
| 2023 | 0 | 122 | -23 |
| 2024 | 0 | 135 | 51 |
| 2025 | 919 | 155 | -7 |

## 结论

2021–2025 的 `us-gaap:DepreciationDepletionAndAmortization` 与正式 Cash Flow Statement D&A 逐年一致，且 impairment、SBC、restructuring 均为独立行。因此 canonical `depreciation_and_amortization` 使用该合计 tag，`mapping_method = direct_validated`。
