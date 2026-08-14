# Metric Specification — V1

## Core metrics

### Growth
1. Revenue Growth = Revenue_t / Revenue_(t-1) - 1
2. Operating Income Growth = OI_t / OI_(t-1) - 1
3. Diluted EPS Growth = EPS_t / EPS_(t-1) - 1
4. FCF Growth = FCF_t / FCF_(t-1) - 1

当 base period <= 0 或发生符号变化时，显示 **N/M** 和 absolute change，不显示百分比。

### Profitability
5. Gross Margin = Gross Profit / Revenue
6. Operating Margin = Operating Income / Revenue
7. Net Margin = Net Income / Revenue
8. ROIC = NOPAT / Average Invested Capital

NOPAT = Operating Income × (1 - Effective Tax Rate)

Invested Capital = Total Assets - Cash & Cash Equivalents - Non-interest-bearing Current Liabilities

Non-interest-bearing Current Liabilities = Current Liabilities - Short-term Interest-bearing Debt

### Cash flow
9. CFO Margin = CFO / Revenue
10. FCF Margin = FCF / Revenue
11. CFO / Net Income = CFO / Net Income

FCF = CFO - CapEx

### Solvency / liquidity
12. Net Debt / EBITDA = (`total_debt_for_valuation` - Cash) / EBITDA
13. Interest Coverage = EBIT / validated gross interest-expense concept
14. Current Ratio = Current Assets / Current Liabilities

Interest Coverage 不使用简单 net interest line。gross interest expense、interest income、capitalized interest、Finance Lease interest 和其他 filing-specific concepts 必须分别保留；只有 denominator 的经济定义和 data lineage 验证完成后才计算，否则结果保持 unavailable。

CL 2021–2025 使用 `interest_expense_for_coverage = interest_expense_gross`：即计入当期损益、未与 Interest income 抵销的 financing Interest expense。2021 为 `interest_incurred - interest_capitalized`；2022–2025 为 `us-gaap:InterestExpenseNonoperating`。Interest income 不冲减 denominator；Capitalized Interest 因未计入当期损益而从 Interest incurred 中扣除；tax interest、pension interest cost 与 early-extinguishment loss 排除。该 treatment 仅对 CL-specific mapping 为 validated，不能未经 reconciliation 推广为 universal rule。

EBITDA = Operating Income + D&A

其中 D&A 必须使用已验证的 canonical `depreciation_and_amortization`。Impairment、Stock-based compensation、restructuring 和其他独立 non-cash items 不得加入 D&A。CL 2021–2025 使用 `us-gaap:DepreciationDepletionAndAmortization` 的 Cash Flow Statement 合计行，mapping 为 `direct_validated`。

如果 D&A 不可靠或缺失，EBITDA-based metrics 与 FCFF D&A add-back 保持 unavailable，不使用 AI 估算。

### Efficiency
15. Asset Turnover = Revenue / Average Total Assets

### Relative valuation
16. P/E = Current Price / Diluted EPS TTM
17. EV / EBITDA = Enterprise Value / EBITDA TTM
18. EV / Sales = Enterprise Value / Revenue TTM
19. FCF Yield = FCF TTM / Market Cap

## Optional metrics
20. CapEx / Revenue
21. Inventory Turnover = COGS / Average Inventory
22. Dividends / FCF
23. Net Share Repurchases / FCF

Optional metrics 仅在具有经济意义时展示。

## 必需的 absolute financial values
- Revenue
- Gross Profit
- Operating Income
- Net Income
- CFO
- FCF
- CapEx
- Cash
- Total Debt

## Quarterly handling

Income statement 使用 standalone quarter（如可得）；Balance sheet 使用 period-end values；Cash flow 使用：
- Q1 = three-month filing
- Q2 standalone = H1 YTD - Q1
- Q3 standalone = 9M YTD - H1 YTD
- Q4 standalone = FY - 9M YTD

当 Annual + TTM 能提供更稳定解释时，cash-flow ratios 优先采用该视角。

## 不作为通用 core metrics
- ROE
- Debt / Equity

原因：成熟公司累计大量 buybacks 后，book equity 可能很低或严重失真。
