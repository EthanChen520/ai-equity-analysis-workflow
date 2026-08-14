# DCF Specification — V1

## Method
5-year FCFF DCF using Gordon Growth terminal value.

The methodology is fixed for V1.

## Calculation chain
Revenue
→ EBIT
→ NOPAT
→ + D&A
→ - CapEx
→ - Change in NWC
→ FCFF
→ discounted FCFF
→ Terminal Value
→ Enterprise Value
→ Equity Value
→ Implied Value per Share

## Responsibility split

### Code
- Historical calculations
- Forecast mathematics
- FCFF
- discount factors
- terminal value
- enterprise value
- equity value
- per-share value
- WACC calculation
- scenario calculations
- sensitivity table
- validation checks

### AI
Proposes and explains assumptions for:
- Revenue growth
- Operating margin
- D&A / Revenue
- CapEx / Revenue
- NWC / Revenue
- Terminal growth

AI may flag anomalies affecting:
- tax rate
- beta
- cost of debt
- capital structure

### Human
Can override any assumption.
Human changes must trigger deterministic recalculation.

## Forecast assumptions

### Revenue
AI proposes Y1–Y5 growth based on:
- historical growth
- latest trends
- management guidance
- filing evidence
- peer context

### Operating margin
AI proposes Y1–Y5 operating margins based on:
- historical margins
- current margins
- cost / pricing / mix commentary
- restructuring / savings
- peer context

### Tax
Default anchor:
normalized recent effective tax rate.

AI can flag distortion, but the model must not silently replace the tax-rate methodology.

### D&A
Forecast primarily as D&A / Revenue.

### CapEx
Forecast primarily as CapEx / Revenue.

### Working capital
Forecast using NWC / Revenue and derive yearly Change in NWC.

## WACC
Cost of Equity = Risk-free Rate + Beta × Equity Risk Premium

WACC calculation is programmatic.

AI may explain or flag inputs but cannot silently override the formula.

## Terminal growth
AI may propose a value within a predefined reasonable range.
Outside-range values require explicit human confirmation.

## Scenarios
Base:
AI-supported central assumptions.

Bear / Bull:
Generated using predefined deterministic adjustments around Base.
AI may explain business meaning but does not freely invent unrelated scenario mathematics.

## Required dashboard outputs
- Current Price
- Bear / Base / Bull implied value
- Upside / downside
- Key assumptions
- Historical anchors
- AI rationale
- Confidence
- Human override controls
- WACC × terminal-growth sensitivity matrix
- Expandable full DCF table

## Validation
At minimum:
- WACC > terminal growth
- no missing critical balance-sheet inputs
- shares > 0
- no unexplained extreme forecast jump
- terminal-value concentration warning
- FCF anomaly warning
- assumption-boundary warning
