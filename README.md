# AI-Native Equity Analysis Workflow

## Project goal
Redesign a traditional listed-company analysis workflow for 2026 using Python + AI + human review.

The project tests which parts of equity analysis can be automated safely, which require AI reasoning, and which should remain under human control.

## V1 scope
- Market: US equities
- First company: Colgate-Palmolive (CL)
- Excludes financial institutions
- Core outputs:
  - Company analysis dashboard
  - Financial trends and anomaly detection
  - Peer comparison
  - Evidence-backed AI explanations
  - 5-year FCFF DCF
  - Human review / override layer

## Core design principle
**Code calculates facts. AI investigates and reasons. Human controls assumptions and final judgment.**

## Primary data sources
- Fundamentals / filings / events: SEC EDGAR + XBRL
- Market prices: Tiingo at runtime
- Public repository must not contain API keys or licensed raw market datasets.

## Current stage
Specification complete enough to begin implementation planning and data validation in VS Code.

See:
- `CONTEXT.md`
- `PROJECT_STATUS.md`
- `AGENTS.md`
