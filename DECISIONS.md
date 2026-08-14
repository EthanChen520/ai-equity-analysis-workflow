# Decision Log

## D001 — Market
Use US listed companies for V1 because SEC EDGAR / XBRL provides strong public filing infrastructure.

## D002 — Company type
Exclude financial institutions in V1.

## D003 — First company
Use Colgate-Palmolive (CL) as the first implementation and validation company.

## D004 — Fundamentals source
SEC is the primary source for fundamentals, filings, and events.

## D005 — Market source
Use Tiingo as the V1 runtime market-price source.
Do not publish licensed raw market data in the repository.

## D006 — Data priority
Completeness and consistency take priority over recency.

## D007 — System split
Code handles deterministic work.
AI handles semantic investigation and assumption proposals.
Human controls assumptions and final judgment.

## D008 — DCF
V1 must include a full 5-year FCFF DCF using Gordon Growth terminal value.

## D009 — DCF control
AI may propose assumptions, but cannot alter the valuation methodology or deterministic formulas.

## D010 — Peer selection
V1 peers are manually confirmed rather than fully auto-selected.

## D011 — Core metrics
ROE and Debt/Equity are not universal core metrics because buybacks can severely distort book equity.

## D012 — AI evidence
AI explanations must be traceable to provided source evidence.

## D013 — Scope discipline
No mandatory macro engine, transcripts, public deployment, or company-specific KPI framework in V1.

## D014 — Context efficiency
Agents should use minimum-required context and task-specific specs rather than repeatedly reading project history.
