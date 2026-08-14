# CL Shares Reconciliation

核对范围：CL 2024 Q1 至 2026 Q2 的正式 10-K/10-Q cover pages 与 SEC Company Facts。`current_shares_outstanding` 是 instant；`diluted_weighted_average_shares` 是 EPS duration denominator，两者不得混用。

| FY/Period | Form | Company Facts current shares | Cover-page shares | Observation date | Fiscal period end | Date difference | Diluted weighted-average shares | Diluted duration | Filed | Filing staleness | Result |
|---|---|---:|---:|---|---|---:|---:|---|---|---:|---|
| 2024 Q1 | 10-Q [0000021665-24-000015](https://www.sec.gov/Archives/edgar/data/21665/000002166524000015/cl-20240331.htm) | 820,441,114 | 820,441,114 | 2024-03-31 | 2024-03-31 | 0 | 825,900,000 | 2024-01-01–2024-03-31 | 2024-04-26 | 26 | `direct_validated` |
| 2024 Q2 | 10-Q [0000021665-24-000031](https://www.sec.gov/Archives/edgar/data/21665/000002166524000031/cl-20240630.htm) | 817,087,145 | 817,087,145 | 2024-06-30 | 2024-06-30 | 0 | 823,700,000 | 2024-04-01–2024-06-30 | 2024-07-26 | 26 | `direct_validated` |
| 2024 Q3 | 10-Q [0000021665-24-000044](https://www.sec.gov/Archives/edgar/data/21665/000002166524000044/cl-20240930.htm) | 817,010,957 | 817,010,957 | 2024-09-30 | 2024-09-30 | 0 | 822,500,000 | 2024-07-01–2024-09-30 | 2024-10-25 | 25 | `direct_validated` |
| 2024 FY | 10-K [0000021665-25-000008](https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm) | 811,536,437 | 811,536,437 | 2025-01-31 | 2024-12-31 | 31 | 823,200,000 | 2024-01-01–2024-12-31 | 2025-02-13 | 13 | `direct_validated` |
| 2025 Q1 | 10-Q [0000021665-25-000020](https://www.sec.gov/Archives/edgar/data/21665/000002166525000020/cl-20250331.htm) | 810,420,118 | 810,420,118 | 2025-03-31 | 2025-03-31 | 0 | 815,000,000 | 2025-01-01–2025-03-31 | 2025-04-25 | 25 | `direct_validated` |
| 2025 Q2 | 10-Q [0000021665-25-000041](https://www.sec.gov/Archives/edgar/data/21665/000002166525000041/cl-20250630.htm) | 808,220,815 | 808,220,815 | 2025-06-30 | 2025-06-30 | 0 | 813,300,000 | 2025-04-01–2025-06-30 | 2025-08-01 | 32 | `direct_validated` |
| 2025 Q3 | 10-Q [0000021665-25-000053](https://www.sec.gov/Archives/edgar/data/21665/000002166525000053/cl-20250930.htm) | 806,064,942 | 806,064,942 | 2025-09-30 | 2025-09-30 | 0 | 810,200,000 | 2025-07-01–2025-09-30 | 2025-10-31 | 31 | `direct_validated` |
| 2025 FY | 10-K [0000021665-26-000006](https://www.sec.gov/Archives/edgar/data/21665/000002166526000006/cl-20251231.htm) | 801,548,028 | 801,548,028 | 2026-01-31 | 2025-12-31 | 31 | 811,100,000 | 2025-01-01–2025-12-31 | 2026-02-23 | 23 | `direct_validated` |
| 2026 Q1 | 10-Q [0000021665-26-000023](https://www.sec.gov/Archives/edgar/data/21665/000002166526000023/cl-20260331.htm) | 800,189,310 | 800,189,310 | 2026-03-31 | 2026-03-31 | 0 | 805,100,000 | 2026-01-01–2026-03-31 | 2026-05-01 | 31 | `direct_validated` |
| 2026 Q2 | 10-Q [0000021665-26-000042](https://www.sec.gov/Archives/edgar/data/21665/000002166526000042/cl-20260630.htm) | 797,172,829 | 797,172,829 | 2026-06-30 | 2026-06-30 | 0 | 801,800,000 | 2026-04-01–2026-06-30 | 2026-07-31 | 31 | `direct_validated` |

## Canonical schema

- `current_shares_outstanding`：cover-page point-in-time shares，tag 为 `dei:EntityCommonStockSharesOutstanding`。
- `observation_date`：保留 cover page / Company Facts 的真实 instant date；不回填 fiscal year-end。
- `diluted_weighted_average_shares`：Income Statement EPS denominator，tag 为 `us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding`，必须保留 duration；Q2/Q3 使用 3M standalone context。
- `valuation_shares = current_shares_outstanding`；缺失时保持 unavailable，不用 diluted shares fallback。
- `staleness_days = as_of_date - observation_date`；超过 90 天只添加 warning，原值和日期保持不变。

## Latest valuation selection

As of 2026-08-14，最新 `valuation_shares` 为 797,172,829，observation date 为 2026-06-30，`staleness_days = 45`，warning: `none`。

2024 与 2025 10-K cover-page dates 分别比 fiscal year-end 晚 31 天；报告保留 2025-01-31 与 2026-01-31，不改写为 12 月 31 日。全部十个 filings 的 Company Facts value/date 均与正式 cover page 一致。
