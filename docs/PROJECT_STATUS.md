# Project Status

## 当前阶段
需求与架构定义已基本完成；仓库 information architecture、CL SEC Company Facts 可得性验证、2021–2025 CapEx、Debt、D&A 与 Interest reconciliation、CL 2024–2025 quarterly cash-flow duration reconciliation，以及 recent-filings Shares reconciliation 已完成。下一阶段仍是最小 data-ingestion prototype，本次任务未开始该功能开发。

## 已确认
- 项目目标、V1 范围与首家公司 Colgate-Palmolive (CL)
- SEC 为 fundamentals、filings 和 events 的主要来源
- Tiingo 作为运行时 market-price source
- Code / AI / Human 职责边界
- Core metric framework、quarterly cash-flow handling rule 与 DCF methodology
- Evidence-backed AI explanation 要求
- Context-efficiency 和分层 repo information architecture
- Canonical mapping 以经济含义为核心，允许 company-specific / year-aware mapping
- Canonical mapping 必须具有 data lineage 和 `validation_status`
- `valuation_shares = current_shares_outstanding`，`diluted_weighted_average_shares` 仅用于 EPS 类分析
- `total_debt_for_valuation` 包含 interest-bearing debt 和 Finance Lease；Operating Lease V1 采用路线 A
- Interest Coverage 不直接使用简单 net interest line
- CL `PaymentsToAcquireProductiveAssets` 与 2021–2025 正式披露 Capital expenditures 逐年一致
- CL 2021–2025 `total_debt_for_valuation` 已完成 Balance Sheet、Debt footnote、Finance Lease、Operating Lease 和 company-reported Total Debt reconciliation
- CL Debt 使用 mutually exclusive year-aware components；Finance Lease 已 embedded 且只计入一次，Operating Lease V1 排除
- CL 2021–2025 `depreciation_and_amortization` 使用 Cash Flow Statement 的 `us-gaap:DepreciationDepletionAndAmortization`，标记为 `direct_validated`
- Impairment、Stock-based compensation 和 restructuring 与 D&A 分列，不进入 EBITDA 或 FCFF D&A add-back
- CL 2021–2025 Interest economic concepts 已完成 reconciliation；`interest_expense_for_coverage = interest_expense_gross` 为 CL-specific validated treatment
- CL 2022–2023 `InterestExpenseDebt` 是 Interest incurred，`InterestExpenseNonoperating` 是扣除 Capitalized Interest 后的 gross expense，重叠 tags 不拼接
- CL 2024–2025 CFO、CapEx 与 D&A 的 3M/6M/9M/FY contexts 已验证；Q2–Q4 standalone 使用 cumulative difference 重建，六组年度 reconciliation 差异均为 0
- CL 2024 Q1 至 2026 Q2 cover-page shares 已与 Company Facts 核对；`valuation_shares = current_shares_outstanding`，真实 observation date 不回填，超过 90 天仅 warning

## 下一任务
1. 构建最小 data-ingestion prototype。
2. 在扩展功能前增加自动 data-quality tests。
3. 逐项关闭仍为 `candidate` 或 `unresolved` 的 canonical mapping。

## 待验证问题
- Interest universal mapping；CL-specific treatment 已验证，但其他公司的 presentation、Capitalized Interest 与 filing-specific concepts 仍需逐家核验
- Finance Lease current/noncurrent split 未单独披露，保持 `unavailable`
- Operating Lease-heavy 行业未来的 lease-adjusted valuation
- market-data licensing boundaries
- exact peer set
- DCF risk-free rate / ERP source、normalized tax-rate rule 与 NWC definition

## 暂不实施
- Full Streamlit UI
- Multi-agent orchestration
- Public deployment
- Full-market coverage
- Automated peer selection
- Macro engine
