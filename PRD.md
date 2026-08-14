# Product Requirements Document — V1

## Product
AI-Native Equity Analysis Workflow

## User
An analyst reviewing a non-financial US listed company after a financial reporting update.

## Core user need
Reduce time spent on repetitive data collection, calculation, document searching, and evidence organization while preserving analyst control over valuation assumptions and final judgment.

## Core workflow
Company selection
→ filings / market-data retrieval
→ financial normalization
→ metric calculation
→ anomaly detection
→ evidence retrieval
→ AI explanation
→ peer comparison
→ DCF valuation
→ automated validation
→ human review
→ structured dashboard output

## V1 required capabilities
- Fetch and normalize SEC financial data
- Calculate core financial metrics
- Support annual and quarterly histories
- Correctly handle YTD cash-flow disclosures
- Detect material changes using deterministic rules
- Retrieve relevant 10-K / 10-Q / 8-K / exhibits
- Generate evidence-backed explanations
- Compare against a manually defined peer set
- Run 5-year FCFF DCF
- Allow users to edit valuation assumptions
- Recalculate valuation deterministically after edits
- Show concise structured output rather than long AI prose

## V1 explicitly excluded
- Financial companies
- Real-time alerts
- Full US-equity coverage
- Automated stock recommendations
- Automated trading
- Mandatory macro-data engine
- Mandatory earnings-call transcript ingestion
- Fully automated peer selection
- Company-specific operating KPI ontology
- Public production deployment

## Success definition
A complete CL analysis can be produced with:
- reliable historical data
- deterministic metric calculations
- traceable evidence for AI explanations
- functional DCF
- human-editable assumptions
- measurable reduction in manual work without material loss of analytical quality
