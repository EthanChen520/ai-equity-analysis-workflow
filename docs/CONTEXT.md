# Project Context

## One-sentence definition
An AI-native workflow that turns official US public-company filings and market data into structured financial analysis, anomaly explanations, peer comparison, and DCF valuation with human review.

## Why this project exists
The project is based on prior real-world listed-company analysis experience, but it is not a recreation of the old workflow. It redesigns the production process using Python, LLM reasoning, evidence retrieval, and human-in-the-loop controls.

## V1 company
Colgate-Palmolive (CL)

## V1 boundaries
- US non-financial listed companies
- No banks, insurers, REITs, or other financial institutions
- No full-market coverage
- No real-time trading system
- No stock recommendation engine
- No public deployment requirement
- No company-specific KPI framework as a hard V1 dependency

## Core outputs
1. Financial dashboard
2. KPI and trend views
3. Material-change / anomaly cards
4. Evidence-backed explanation of major changes
5. Peer comparison
6. 5-year FCFF DCF
7. Bear / Base / Bull valuation
8. WACC × terminal-growth sensitivity
9. Human review / override controls
10. Excel / PDF export may be added after the core dashboard works

## System responsibility split
### Code
Fetch, clean, normalize, calculate, compare, detect, validate.

### AI
Read, interpret, investigate, connect evidence, explain, propose assumptions, summarize.

### Human
Set or override assumptions, choose peers, accept/reject interpretations, approve final output.

## Data policy
Priority order:
**Completeness > consistency > programmability > reliability/officialness > recency**

Prefer a complete historical period over the newest but incomplete period.

Target history:
- At least 5 annual periods
- At least 8–12 quarters where practical

## Context-efficiency rule
Codex/agents should read only:
1. `AGENTS.md`
2. `docs/PROJECT_STATUS.md`
3. `docs/specs/` 中与任务直接相关的 specification

Do not read the whole repository by default.
