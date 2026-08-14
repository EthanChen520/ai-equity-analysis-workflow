# Product Requirements Document — V1

## Product

AI-Native Equity Analysis Workflow

## User

An analyst reviewing a non-financial US listed company after a financial reporting update.

## Core user need

Reduce time spent on repetitive data collection, calculation, document searching, and evidence organization while preserving analyst control over valuation assumptions and final judgment.

## Core workflow

Company selection
→ standardized financial / market-data retrieval
→ provider field normalization
→ availability and warning checks
→ metric calculation
→ anomaly detection
→ separate evidence retrieval
→ AI explanation
→ peer comparison
→ DCF valuation
→ automated validation
→ human review
→ structured dashboard output

## V1 required capabilities

- Use SimFin as the primary structured source for PL / BS / CF, Debt, Shares, and CL/SPY prices
- Use Alpha Vantage only for approved fallback fields: CapEx annual + quarterly and gross Interest Expense annual only
- Preserve annual and standalone quarterly histories without reconstructing SEC fundamentals
- Mark missing or anomalous data unavailable / warning for Human review
- Calculate core financial metrics deterministically
- Detect material changes using deterministic rules
- Keep future SEC/company filing evidence retrieval separate from structured financial data
- Generate evidence-backed explanations
- Compare against a manually defined peer set
- Run 5-year FCFF DCF
- Allow users to edit valuation assumptions
- Recalculate valuation deterministically after edits
- Show concise structured output rather than long AI prose

Quarterly gross Interest Expense and quarterly Interest Coverage are not V1 required capabilities.

## V1 explicitly excluded

- SEC Company Facts / XBRL fundamentals reconstruction as a production pipeline or automatic fallback
- Net-to-gross Interest Expense estimation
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

- reliable standardized historical data
- explicit unavailable / warning states for unsupported fields
- deterministic metric calculations
- traceable evidence for AI explanations
- functional DCF
- human-editable assumptions
- measurable reduction in manual work without material loss of analytical quality
