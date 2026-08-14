# Metric Specification — V1

## Core metrics

### Growth
1. Revenue Growth = Revenue_t / Revenue_(t-1) - 1
2. Operating Income Growth = OI_t / OI_(t-1) - 1
3. Diluted EPS Growth = EPS_t / EPS_(t-1) - 1
4. FCF Growth = FCF_t / FCF_(t-1) - 1

If the base period is <= 0 or there is a sign change, show **N/M** and absolute change instead of a percentage.

### Profitability
5. Gross Margin = Gross Profit / Revenue
6. Operating Margin = Operating Income / Revenue
7. Net Margin = Net Income / Revenue
8. ROIC = NOPAT / Average Invested Capital

NOPAT = Operating Income × (1 - Effective Tax Rate)

Invested Capital =
Total Assets
- Cash & Cash Equivalents
- Non-interest-bearing Current Liabilities

Non-interest-bearing Current Liabilities =
Current Liabilities - Short-term Interest-bearing Debt

### Cash flow
9. CFO Margin = CFO / Revenue
10. FCF Margin = FCF / Revenue
11. CFO / Net Income = CFO / Net Income

FCF = CFO - CapEx

### Solvency / liquidity
12. Net Debt / EBITDA = (Interest-bearing Debt - Cash) / EBITDA
13. Interest Coverage = EBIT / Interest Expense
14. Current Ratio = Current Assets / Current Liabilities

EBITDA = Operating Income + D&A

If D&A is unreliable or missing, EBITDA-based metrics become unavailable; do not estimate with AI.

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

Optional metrics should only appear when economically meaningful.

## Required absolute financial values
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
Income statement:
- standalone quarter where available

Balance sheet:
- period-end values

Cash flow:
- Q1 = three-month filing
- Q2 standalone = H1 YTD - Q1
- Q3 standalone = 9M YTD - H1 YTD
- Q4 standalone = FY - 9M YTD

Cash-flow ratios should emphasize Annual + TTM when that produces more stable interpretation.

## Excluded as universal core metrics
- ROE
- Debt / Equity
Reason: mature companies with large cumulative buybacks can have extremely low or distorted book equity.
