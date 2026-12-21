# Methodology

Isoline reads annual statements from Yahoo Finance and reports **screening statistics**, not
investment advice. Rules that apply everywhere:

* A missing input gives `n/a`, never `0`. A genuine zero stays zero.
* A score is shown only when every input it needs exists for the required years.
* Statement rows are looked up by canonical name, so both old and current yfinance labels work.
* Year *t* is the latest fiscal year, *t-1* the one before.

## Piotroski F-score (0-9)

Piotroski (2000), *Value Investing: The Use of Historical Financial Statement Information to
Separate Winners from Losers*, Journal of Accounting Research 38. One point per signal:

| Signal | Passes when |
|---|---|
| ROA positive | Net income(t) / total assets(t-1) > 0 |
| CFO positive | Operating cash flow(t) > 0 |
| ROA improving | ROA(t) > ROA(t-1), each over beginning-of-year assets |
| Low accruals | Operating cash flow(t) > net income(t) |
| Leverage falling | Long-term debt / average total assets lower than last year |
| Liquidity rising | Current ratio(t) > current ratio(t-1) |
| No dilution | Shares outstanding(t) <= shares outstanding(t-1) |
| Gross margin rising | Gross margin(t) > gross margin(t-1) |
| Asset turnover rising | Revenue(t) / total assets(t-1) > same for t-1 |

Needs three balance-sheet years. If any signal cannot be computed the score is withheld and the
missing signals are listed. Designed for value stocks; interpret with care elsewhere.

## Altman Z″-score

Altman (1983/1995) model for non-manufacturers and emerging markets:

`Z″ = 6.56·X1 + 3.26·X2 + 6.72·X3 + 1.05·X4`

X1 = working capital / total assets, X2 = retained earnings / total assets,
X3 = EBIT / total assets, X4 = **book** equity / total liabilities.
Zones: above 2.6 safe, 1.1-2.6 grey, below 1.1 distress. Not computed for financial firms.

## Beneish M-score

Beneish (1999), *The Detection of Earnings Manipulation*, Financial Analysts Journal 55(5).

`M = -4.84 + 0.920·DSRI + 0.528·GMI + 0.404·AQI + 0.892·SGI + 0.115·DEPI - 0.172·SGAI + 4.679·TATA - 0.327·LVGI`

| Index | Definition |
|---|---|
| DSRI | (Receivables/Sales)(t) ÷ (Receivables/Sales)(t-1) |
| GMI | Gross margin(t-1) ÷ gross margin(t) |
| AQI | (1 - (current assets + net PP&E)/total assets)(t) ÷ same(t-1) |
| SGI | Sales(t) ÷ Sales(t-1) |
| DEPI | (Dep/(Dep + net PP&E))(t-1) ÷ same(t) |
| SGAI | (SG&A/Sales)(t) ÷ (SG&A/Sales)(t-1) |
| LVGI | ((current liabilities + long-term debt)/total assets)(t) ÷ same(t-1) |
| TATA | (Net income - operating cash flow) / total assets(t) |

TATA uses the cash-flow form of total accruals. A score above **-2.22** raises a high-severity flag
(Beneish's paper also discusses -1.78, which flags fewer companies). Not computed for financial firms.

## Ratios and flags

* **Debt / equity** is total liabilities / shareholders' equity. Not reported when equity <= 0;
  negative equity raises its own high-severity flag.
* **Interest coverage** = EBIT / |interest expense|. EBITDA is never substituted for EBIT.
* **Negative FCF** flag: free cash flow (operating cash flow minus |capex|) negative in 2+ of the last 3 years.
* **Liabilities/equity > 2** raises a medium flag.

## Known limitations

Annual data only; no restatement tracking; no currency conversion (ratios are unit-free, absolute
values are in the reporting currency); fiscal years are not calendar-aligned across companies;
peer context requires an explicit cohort; data quality is bounded by Yahoo Finance.

## Quality metrics (v0.3.3, `isoline/core/engines/quality.py`)

All flow items are for the latest fiscal year; return denominators use the average of year-end and prior year-end balances. Missing inputs give `n/a` plus a note, never zero, and no tax rate is assumed.

| Metric | Formula |
|---|---|
| Net margin | Net income / Revenue |
| Asset turnover | Revenue / Average total assets |
| Equity multiplier | Average total assets / Average equity |
| ROE (DuPont) | Net margin x Asset turnover x Equity multiplier = Net income / Average equity (n/a if average equity <= 0) |
| ROIC | EBIT x (1 - effective tax rate) / Average invested capital, where invested capital = equity + total debt - cash and effective tax rate = tax provision / pretax income (n/a for financials or if the tax rate is unavailable) |
| FCF | Operating cash flow - abs(capex); FCF margin = FCF / Revenue; FCF / Net income only when net income > 0 |
| Accruals ratio | (Net income - Operating cash flow) / Average total assets (Sloan, 1996) |
| DSO / DIO / DPO | Receivables x 365 / Revenue; Inventory x 365 / COGS; Payables x 365 / COGS (year-end balances) |
| Cash conversion cycle | DSO + DIO - DPO; n/a unless all three are computable (n/a for financials) |
| Share count change | (Shares t - Shares t-1) / Shares t-1 |

Verification: every row is covered by a hand-computed test in `tests/test_scores.py`, including the DuPont identity. Not yet verified against live provider data.

## Annual indicators and history

The additional annual indicators use the period end in `score_history`. Years appear
oldest first, with up to ten available years. Each lookback stops at a missing fiscal
year (accepted spacing 340–390 days). Period-end balances are used unless otherwise
specified. Missing inputs produce null with a reason. Historical values reflect the
latest available filings, which may include restatements.

| Indicator | Definition and reference |
|---|---|
| Montier C | Count of six year-over-year tests. Net income less CFO increases, receivables/sales rises, inventory/cost of sales rises, other current assets/sales rises, cash-flow depreciation (possibly including amortization) / gross PPE falls, assets grow over 10%. All six are required. Adaptation of Montier (2008), *Cooking the Books, or, More Sailing Under the Black Flag*. |
| Zmijewski | Rounded X = −4.3 − 4.5 × net income/assets + 5.7 × liabilities/assets − 0.004 × current assets/current liabilities. Zmijewski (1984), *Methodological Issues Related to the Estimation of Financial Distress Prediction Models*. This is a discriminant index, not a probability. |
| Springate | S = (1.03 × working capital + 3.07 × EBIT + 0.4 × sales)/assets + 0.66 × pretax income/current liabilities. Springate (1978), *Predicting the Possibility of Failure in a Canadian Firm*, Simon Fraser University. |
| Sloan cash proxy | (net income − operating cash flow) / mean beginning and ending assets. Cash-flow adaptation of Sloan (1996), *Do Stock Prices Fully Reflect Information in Accruals and Cash Flows About Future Earnings?* The original study used balance-sheet accruals. |
| Graham number | √(22.5 × annual diluted EPS × closing equity / ordinary shares). Positive inputs only. Graham, *The Intelligent Investor*, chapter 14, combined P/E and P/B ceiling. Annual EPS substitutes for normalized earnings. |
| Greenblatt components | Earnings yield = EBIT / current enterprise value in matching currency. Return on capital = EBIT / (current assets − current liabilities + net PPE). Positive denominators only. Simplified working capital includes cash and short debt. Greenblatt, *The Little Book That Beats the Market*, appendix. |
| Rule of 40 | Revenue change / prior revenue + (CFO − absolute capex) / current revenue. Decimal 0.40 denotes 40 points. Software industry only. FCF-margin variant of Brad Feld (2015), *The Rule of 40% for a Healthy SaaS Company*. Heuristic only. |

Working capital is current assets less current liabilities. EBIT can use reported operating
income as a proxy. A growth rate uses positive prior balances. Isoline flags receivables
or inventory that grew and outpaced sales growth by over ten percentage points as
low-severity review items. Share count growth above 5% and positive earnings with
negative free cash flow are medium-severity checks. These thresholds are house rules.
