# DCF Specification — V1

## 方法
V1 固定使用 Gordon Growth terminal value 的 5-year FCFF DCF。

## Calculation chain
Revenue → EBIT → NOPAT → + D&A → - CapEx → - Change in Operating NWC → FCFF → discounted FCFF → Terminal Value → Enterprise Value → Equity Value → Implied Value per Share

其中：
- `total_debt_for_valuation` 包含 interest-bearing debt 和 Finance Lease。
- Operating Lease 采用路线 A，不计入 `total_debt_for_valuation`。
- `valuation_shares = current_shares_outstanding`。
- `diluted_weighted_average_shares` 仅用于 EPS 类分析，不作为 Implied Value per Share 的 denominator。

Operating Lease-heavy 行业可能需要 lease-adjusted valuation；V1 必须提示这一隐患，但不得静默修改固定方法。

## 职责边界

### Code
负责 historical calculations、forecast mathematics、FCFF、discount factors、terminal value、Enterprise Value、Equity Value、per-share value、WACC、scenarios、sensitivity table 和 validation checks。

### AI
可以为 Revenue growth、Operating Margin、D&A / Revenue、CapEx / Revenue、Operating NWC / Revenue 和 Terminal growth 提出有证据的假设，也可标记 tax rate、beta、cost of debt 与 capital structure 异常。

### Human
可以 override 任一假设；修改后必须触发确定性重算。

## Forecast assumptions

### Revenue
AI 根据 historical growth、latest trends、management guidance、filing evidence 和 peer context 建议 Y1–Y5 growth。

### Operating Margin
AI 根据 historical margins、current margins、cost / pricing / mix commentary、restructuring / savings 和 peer context 建议 Y1–Y5 Operating Margin。

### Tax
默认 anchor 为 normalized recent effective tax rate。AI 可标记 distortion，但不得静默替换 tax-rate methodology。

### D&A、CapEx 与 Working capital
- D&A 主要按 D&A / Revenue forecast。
- CapEx 主要按 CapEx / Revenue forecast。
- Working capital 使用 Operating NWC / Revenue，并推导 yearly Change in Operating NWC。
- DCF V1.1 Operating NWC 固定定义为 `(current_assets - cash) - (current_liabilities - short_term_debt)`。不得再以 total current assets - total current liabilities 作为 FCFF working-capital requirement。
- `current_assets`、`cash`、`current_liabilities` 或 `short_term_debt` 任一缺失时，Operating NWC 必须明确 unavailable / validation error；不得 silent zero-fill，也不得自动回 SEC 重建。

## WACC
Cost of Equity = Risk-free Rate + Beta × Equity Risk Premium。WACC 由程序计算，AI 可解释或标记 inputs，但不得静默覆盖公式。

- 默认 valuation beta 使用 CL 相对 SPY 的五年 aligned weekly adjusted-close returns。
- shorter-window daily beta 仅作为 diagnostic/reference，不默认进入长期 DCF WACC。
- 输出必须同时保留 `raw_beta`、`valuation_beta`、`valuation_beta_source` 及 window/frequency/observations/benchmark metadata。
- valuation beta 小于等于零时必须输出强 warning；Human 可以显式 override，但必须保存 override value/date 和 `source = human_override`。不得设置 silent beta floor 或 WACC floor。
- Risk-free Rate 与 ERP 保持带 source/date metadata 的 external inputs；V1.1 不自动抓取。
- Cost of Debt 继续使用 latest FY gross Interest Expense / average debt。

## Tax-rate reference

最近三个完整且有效 FY 的 `-income_tax / pretax_income` median 可以作为 historical reference。Forecast tax rate 始终是 explicit assumption，不自动强制替换为历史 median。

## Terminal growth
AI 可在预设合理区间内建议数值；超出区间必须由 Human 明确确认。

## Scenarios
Base 使用 AI-supported central assumptions。Bear / Bull 按预设确定性调整由 Base 生成；AI 只解释业务含义，不自由发明其他 scenario mathematics。

## 必需 dashboard outputs
- Current Price
- Bear / Base / Bull implied value
- Upside / downside
- Key assumptions 与 Historical anchors
- AI rationale 与 Confidence
- Human override controls
- WACC × terminal-growth sensitivity matrix
- Expandable full DCF table

## Validation
至少包括：
- WACC > terminal growth
- 无缺失 critical balance-sheet inputs
- `valuation_shares` > 0，且 observation date 可追溯
- `total_debt_for_valuation` 已完成 interest-bearing debt 与 Finance Lease reconciliation
- 无无法解释的 extreme forecast jump
- terminal-value concentration warning
- FCF anomaly warning
- assumption-boundary warning
- Operating Lease-heavy industry warning
