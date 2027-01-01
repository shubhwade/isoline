---
description: "How Isoline estimates value with a discounted cash flow model, and how the reverse DCF finds the growth a share price implies."
---

# Valuation (DCF)

```bash
isoline value AAPL --discount 0.09 --growth 0.07 --terminal 0.025 --years 5
isoline value MSFT --json
```

`isoline value` estimates the equity value of a company from its own reported cash flow and
shows every assumption, three scenarios and a sensitivity grid. It is an illustration of what
your assumptions imply. It is **not a price target, a recommendation or investment advice.**

## Method

| Step | What is done |
|---|---|
| Cash flow | Free cash flow = operating cash flow minus the absolute capital expenditure. It is measured after interest, so it approximates free cash flow to equity. |
| Base | Mean of up to the last three reported years, to smooth one-off swings. If this is not positive the DCF is not computed (a perpetuity of a negative cash flow has no meaningful value). |
| Growth | Year-1 growth (`--growth`, default: 3-year revenue CAGR limited to 0-15%) fades linearly to terminal growth by the last explicit year. |
| Terminal value | Gordon growth: FCF in the last year x (1 + g) / (r - g), discounted back. Requires r > g. |
| Equity value | Present value of the explicit cash flows plus the present value of the terminal value. Because the cash flow is already after interest, **net debt is not subtracted again**. |
| Per share | Equity value divided by all shares outstanding, including share classes that are not quoted. |
| Margin of safety | (value per share - price) / value per share, only when price and the estimate are in the same currency. |

Scenarios: **Bear** lowers growth by half of its size and adds 1 point to the discount rate; **Bull**
raises growth by a quarter of its size and subtracts 1 point; **Base** uses your inputs. For example,
8% growth becomes 4% and 10%, and -8% becomes -12% and -6%. The grid varies the discount rate by +/-2
points and terminal growth by +/-1 point.

Enter rates as decimals, so 9% is `0.09`. The discount rate must be 0 to 1, growth -1 to 1 and
terminal growth -0.05 to 0.2. Anything else is an error, in the CLI, SDK and TUI alike.
The MCP server applies the same limits, with growth no lower than -0.5.

## Reverse DCF

What would a company have to earn in free cash flow to justify a given price? Run
`isoline reverse AAPL` for a market quote or `isoline reverse AAPL --price 200` to test a
hypothetical price.

For the website’s **synthetic Acme Industrial** example, average free cash flow is
$111.67 million and there are 100 million shares. Hold the discount rate at 10% and
let growth move linearly to 2.5% by year five.

| Price per share | Implied year-one growth | Year-one free cash flow |
|---|---:|---:|
| $15 | 1.74% | $113.61 million |
| $20 | 14.86% | $128.26 million |
| $25 | 25.82% | $140.49 million |

At $20, lowering the discount rate to 9% reduces the required growth to 8.15%.
The result is conditional on the assumptions. It does not predict future growth.

Isoline multiplies price by shares and uses bisection to find the first-year growth
that reproduces that equity value in the forward model. It needs positive average
free cash flow and shares, but no revenue history. For a one-year forecast the solved
rate applies to year one and terminal growth starts in year two.

- Use a positive `--price` in the financial statements’ currency when a quote is missing
  or the currencies cannot be confirmed to match. Isoline does no exchange conversion.
- Use decimal rates. Discount accepts 0 to 1 and must exceed terminal growth, which
  accepts -0.05 to 0.20. The forecast runs for 1 to 15 years. Defaults match `value`.
- The sensitivity table holds price fixed and varies discount by up to two percentage
  points. Invalid rates and solutions outside the search range of -100% to +100%
  show as `n/a` (`null` in JSON). Check `notes` if the main result is missing.

## Assumptions you must own

- **Discount rate.** The default of 10% is a placeholder, not an estimate of any company's cost
  of equity. Set `--discount`.
- **Terminal growth.** Stable growth should not exceed the growth of the economy; the risk-free
  rate is a common cap (Damodaran). Isoline flags terminal growth above 4%.
- **Terminal weight.** When more than 75% of the value comes from the terminal value the output says so.

## When it returns "not computed"

Missing cash-flow items, a non-positive average free cash flow, too little revenue history to
derive growth (pass `--growth`), or a discount rate at or below terminal growth. Data fetched
from the SEC fallback has no market price, so the margin of safety is `n/a`.

## Sources

- Damodaran, *Getting Closure in Valuation* (terminal value, stable growth cannot exceed the economy's growth): <https://pages.stern.nyu.edu/~adamodar/pdfiles/valonlineslides/session9.pdf>
- Damodaran, *Terminal value* notes (risk-free rate as a cap on stable growth): <https://pages.stern.nyu.edu/~adamodar/pdfiles/country/TerminalValue.pdf>
