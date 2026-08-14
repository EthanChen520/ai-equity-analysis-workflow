# Agent Instructions

## Mandatory principles
1. Read the minimum context required for the task.
2. Do not read the entire repository unless explicitly required.
3. Do not expand V1 scope without an explicit recorded decision.
4. Never fabricate missing financial data.
5. Deterministic calculations belong in code, not in the LLM.
6. AI-generated interpretations must retain traceable evidence.
7. Do not change metric definitions or DCF methodology without updating the relevant spec and decision record.
8. SEC is the primary fundamentals / filings source.
9. Licensed market-data raw files and API keys must not be committed.
10. Prefer simple, testable solutions over unnecessary multi-agent complexity.

## Before implementation
Read:
- `PROJECT_STATUS.md`
- The relevant specification file

## After implementation
- Run relevant tests
- Report changed files
- Update `PROJECT_STATUS.md` if the project stage changed
- Add meaningful design/engineering lessons to `CAREER_NOTES.md` when appropriate
