# Current Assumptions

These are provisional and may change after implementation evidence.

1. CL remains a suitable V1 company for the first end-to-end equity analysis workflow.
2. Five annual periods and 8–12 reliable standalone quarters are sufficient for V1.
3. SimFin can provide the primary standardized PL / BS / CF, Debt, Shares, and CL/SPY prices required by V1.
4. Alpha Vantage can provide the approved limited fallback: CapEx annual + quarterly and gross Interest Expense annual only.
5. Quarterly gross Interest Expense and quarterly Interest Coverage can remain unavailable in V1 without blocking the core annual analysis workflow.
6. Missing or anomalous provider data should produce unavailable/warning status and Human review, not automated SEC reconstruction.
7. A manually selected peer set is acceptable for V1.
8. Most non-financial companies can use the universal metric framework, with optional metrics enabled only when meaningful.
9. A full macro-data engine is not required to prove the core workflow.
10. Company-specific operating KPIs are valuable but are not a V1 hard dependency.
11. Streamlit is the leading dashboard candidate but is not yet an irreversible architecture decision.
