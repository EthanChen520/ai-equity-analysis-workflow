# Career Notes

Purpose: preserve project decisions, problems solved, and AI-native engineering lessons that may later support resumes and interviews.

## Current high-value stories

### 1. Rebuilt a real financial-analysis workflow instead of creating a generic AI report generator
Problem:
Traditional company analysis contains repetitive collection, calculation, document search, and explanation work.

Decision:
Redesign the workflow around deterministic code, evidence-constrained AI reasoning, and human review.

Interview value:
Shows business understanding plus workflow redesign, not keyword-level AI usage.

### 2. Designed explicit Code / AI / Human boundaries
Decision:
- Code calculates facts and rules.
- AI investigates, explains, and proposes assumptions.
- Human owns assumptions and final judgment.

Interview value:
Demonstrates understanding of where LLMs are useful and where deterministic systems are safer.

### 3. Reduced Agent token / context waste
Problem:
Repeatedly giving Codex the full project history wastes tokens and increases distraction.

Decision:
Use a short `AGENTS.md`, `docs/PROJECT_STATUS.md`, and task-specific files in `docs/specs/`.
Agents read only the minimum context needed for the task.

Interview value:
Shows practical AI-agent cost control, context engineering, and execution-boundary design.

### 4. Prioritized data completeness over recency
Decision:
Prefer complete, consistent historical periods over the newest but partially missing period.

Interview value:
Shows financial-data quality judgment rather than API-driven feature chasing.

### 5. Avoided misleading ROE / Debt-to-Equity metrics
Observation:
Mature US companies can have heavily reduced book equity because of cumulative buybacks.

Decision:
Use ROIC and leverage metrics such as Net Debt / EBITDA as more useful universal core measures.

Interview value:
Shows ability to challenge mechanically applied financial ratios.

### 6. Identified SEC quarterly cash-flow duration risk
Problem:
10-Q cash-flow values may be YTD rather than standalone-quarter figures.

Decision:
Explicitly reconstruct Q2/Q3/Q4 standalone values using duration-aware rules.

Interview value:
Concrete example of preventing silent financial-data errors.

### 7. Kept DCF reasoning separate from DCF mathematics
Decision:
AI proposes evidence-backed assumptions; humans may override; code performs all valuation mathematics.

Interview value:
Strong Human-in-the-loop design example.

### 8. Considered market-data licensing in system architecture
Problem:
A free API may still restrict redistribution/display.

Decision:
Separate runtime data access from what is committed or publicly deployed.

Interview value:
Shows awareness of production constraints beyond coding.

### 9. 减少重复 planning token / Agent 上下文成本
Decision:
- 业务需求、架构和方案优先在高层交互中确定，Coding Agent 不重复已经完成的业务方案设计。
- Codex 只读取当前任务所需的最小规范和代码上下文，Agent token 主要用于真实代码读取、实现、测试和修复。
- 该设计降低重复推理和上下文 token 消耗，同时减少 Agent 偏离已确认需求的概率。

### 10. 在项目早期建立分层 repo information architecture
Decision:
将项目说明、specifications、validation reports、financial data cases、源码、测试和数据目录分层组织，降低 Agent 定位与读取上下文的成本，并减少项目扩张后的结构混乱。

### 11. 以经济含义为核心标准化财务数据
Decision:
Canonical mapping 不依赖科目或 XBRL tag 名称相似性，而是通过 reconciliation、company-specific mapping 和 year-aware mapping 处理跨公司、跨期的经济口径差异。

### 12. 用互斥组成项防止 Finance Lease double counting
Decision:
Debt 标准化采用 mutually exclusive components + reconciliation，先确认 Finance Lease 是否已包含在 Debt aggregate 中，再构造 `total_debt_for_valuation`，避免机械叠加 XBRL fields。
