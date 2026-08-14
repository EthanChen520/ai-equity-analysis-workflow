# Data Specification — V1

## Data-source hierarchy

### Fundamentals / filings / events
Primary source: SEC EDGAR / XBRL

Preferred access path:
1. SEC Company Facts / submissions API
2. Filing-level Inline XBRL fallback
3. Canonical field mapping
4. Missing / ambiguous values remain missing until resolved

### Market data
Runtime source: Tiingo

Use for:
- Company daily prices
- Peer daily prices
- SPY benchmark prices
- Volume where needed

Do not commit:
- API keys
- Licensed raw market-data caches

## Completeness requirement
Target:
- >= 5 annual periods
- >= 8–12 quarters where practical

Data quality priority:
1. Completeness
2. Consistency
3. Programmability
4. Reliability / officialness
5. Recency

## Canonical raw fields

### Income statement
- revenue
- cost_of_revenue
- gross_profit
- operating_income
- interest_expense
- pretax_income
- income_tax
- net_income
- diluted_eps

### Balance sheet
- cash_and_equivalents
- accounts_receivable
- inventory
- current_assets
- total_assets
- current_liabilities
- short_term_debt
- long_term_debt
- total_debt
- shares_outstanding

### Cash flow
- cash_from_operations
- capex
- depreciation_and_amortization
- dividends_paid
- share_repurchases

### Market
- raw_close
- adjusted_close
- volume
- benchmark_adjusted_close

## Evidence pool
Priority:
1. 10-K
2. 10-Q
3. 8-K
4. Filing exhibits, especially earnings releases

Useful evidence areas:
- MD&A
- Results of Operations
- Risk Factors
- Segment discussion
- Guidance
- Restructuring
- Acquisitions / divestitures
- Impairments
- Financing events
- Management changes

## Quarterly cash-flow rule
SEC cash-flow statements may be cumulative YTD.
The system must identify duration context before interpreting a value as a standalone quarter.

## Missing-data rule
Never use an LLM to invent or numerically interpolate an unavailable filing fact unless a deterministic, documented derivation rule exists.

## Industry / peers
- SEC SIC may be used as a basic classification reference.
- V1 peer group is manually confirmed.
- Do not rely on SIC alone to determine comparable companies.
