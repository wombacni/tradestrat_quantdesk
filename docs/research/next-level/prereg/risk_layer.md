---
id: risk_layer
title: One fixed risk layer for every strategy, size by volatility, trailing stop, less exposure in turbulent markets
team: technical team
published_evidence:
  - "Kaminski, Lo 2014, When do stop-loss rules stop losses?, J. Financial Markets 18"
  - "Lo, Remorov 2017, Stop-loss strategies with serial correlation, regime switching, and transaction costs, J. Financial Markets 34"
  - "Han, Zhou, Zhu 2016, Taming momentum crashes, working paper"
  - "Bongaerts, Kang, van Dijk 2020, Conditional volatility targeting, FAJ 76(4)"
  - "Moskowitz, Ooi, Pedersen 2012, Time series momentum, JFE 104"
role: alpha
universe: the holdings of seven existing rules, listed in the text
dataset: data/store daily, ext/etf_daily, frozen weights of the seven rules
dev_start: 2005-01-03
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-11
replication:
  - name: momentum_books_five_countries
    dataset: "ext/intl_stocks (see tech_momentum); market volatility from ext/index_daily ^FTSE ^GDAXI ^FCHI ^N225 ^GSPTSE"
    start: 2009-01-05
    end: 2026-12-18
    reason: single stocks outside the US were never loaded in this project
    costs: text
    cash: text
benchmark: the same strategy without the layer
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: the layer itself, gross never above the strategy's own, no leverage
max_tier: B
falsified_if:
  - mean paired Sharpe difference over the six trend and momentum strategies, layer minus bare, is not positive in development
  - the same mean is not positive in the foreign set
---
# risk_layer

**What the owner asks:** a standard way to cut losses sooner and make strategies more profitable. **What the evidence allows us to expect:** smaller losses, yes; more profit, hardly.

**Prior.** Mean Sharpe difference over the six trend strategies +0.02 (-0.08 to +0.12). Largest loss in points: a quarter smaller, most of it simply from holding less; at equal volatility about a tenth smaller. Return 0.5 to 1.5% a year lower. Probability: smaller largest loss as it stands 0.85, at equal volatility 0.60;
Sharpe difference positive in development, locked period and abroad 0.25; **recommended for at least one live book 0.12.**

**Not blind.** Volatility targets, trend filters and 18 VIX overlays were tried on the live books before and did not help. The layer is new in its parts (sizing, position stop, market-volatility cut) and is fixed from the literature, but the locked years are known. The weight lies on the foreign set.

## The layer, exact

One function, one parameter set for all: `quantdesk/risk_layer.py`, parameters in `config/research/risk_layer.yaml`, measures from `quantdesk/risk_metrics.py` and `scripts/tech/measures.py`. Input: the order rows of a strategy (weights b, dated F-1, filled at F) and prices. Output: order rows of the layered book. All inputs through F-1, for daily checks through t-1. Drift as in C4.2.

**1. Size by volatility** (on the strategy's own order rows)
- s_i = daily volatility at F-1: `ewma_vol(log_returns(P), lam=60/61, seed_window=60)`. The 60-day centre of mass is that of Moskowitz et al.
- With G = sum of b: w_i = G x (b_i/s_i) / sum(b_j/s_j), at most 2 x b_i, the excess stays in T-bills.
- Off where the strategy already sizes by volatility (table below), otherwise it would be done twice. No effect with one holding.

**2. Trailing stop per position** (checked every session)
- At entry (the layered weight goes from zero to positive, filled at day e) freeze s = s_i at e-1. H(t) = highest adjusted close from e to t, the entry close included. Stop level L(t) = H(t) x exp(-10 s).
- If the close of t-1 is below L(t-1), the position is sold at the close of t. Because H starts at the entry price, this is the initial stop and the trailing stop in one.
- Blocked for 21 sessions after the sale; afterwards bought again only if the strategy has an order row that wants it. The money waits in T-bills, the other positions are not raised. A new entry freezes a new s.
- Size: 10 daily standard deviations are about 15% for a large stock (1.6% a day), 10% for SPY, 4 to 5% for a bond fund. Sources: Lei and Li use 5, 10 and 20; Han et al. 15%; Dai et al. 10 to 20%. The distance adapts, so one number serves stocks, sectors and bonds.

**3. Less exposure in turbulent markets** (once a month)
- V = `realised_vol(log_returns(SPY), 21)`, rank = `percentile_in_window(V, 2520, 1260)`, long-run level = `realised_vol(log_returns(SPY), 2520, 1260)`, all at the last session of a completed month.
- From the first session of the next month: exposure m = min(1, long-run level / V) if the rank is at least 0.80, else 1. The whole book is multiplied by m; when m changes, all positions are traded in proportion.
- Bongaerts et al. use the strategy's own volatility and all past months. Here the market's volatility over ten years is used for every strategy, because books of five names or two weeks of holding have no usable volatility of their own. That is a change to the source and is named as such.

**Order.** Row = m x (0 if stopped or blocked, else 1) x w. The locked run is the same run continued, counted from 2 January 2019; the foreign run starts empty on 5 January 2009. A stop day writes zero for the stopped name and the drifted weights for the others.

**In the module but off in the headline** (switches, one registered extra each): time stop, conventional volatility target, exposure cut in drawdown. A limit on total risk at the stops ("heat") follows from equal slots and the fixed stop and needs no rule; it is reported.

## The strategies, frozen parameters, lag 1

| Strategy | Source | Step 1 | Start | Cost, bp a side | Expected Sharpe difference | Expected largest loss, equal volatility | Why |
|---|---|---|---|---|---|---|---|
| `tech_momentum` | frozen grid average after its development; the layer acts on each cell | on | 2005 | 5 | +0.02 (-0.10 to 0.12) | slightly smaller | has its own trend exit, the stop adds little |
| `mom_rot_ndx100`, 5 names | `config/paper.yaml`, generation 2 | on | 2007-03 | 5 | +0.04 (-0.12 to 0.18) | smaller | few names, violent moves |
| `mom_rot_sp500`, 5 names | same | off (already 1/volatility) | 2005 | 5 | +0.04 (-0.12 to 0.18) | smaller | as above; momentum breaks after turbulent markets |
| `mom_rot_sectors` | same | on | 2005 | 5 | +0.01 (-0.12 to 0.12) | about equal | monthly rotation already leaves losers |
| `dual_momentum_etf` | same | no effect | 2005 | 5 | 0.00 (-0.12 to 0.12) | about equal | slow trend rule does the same job |
| `xa_trend` | frozen, 12 cells | off (already 1/volatility) | 2008 | 2 or 5 | -0.02 (-0.12 to 0.08) | about equal | step 3 also cuts bonds just when they help |
| `meanrev_etf_opt`, index reversal, lag 1 | `config/paper.yaml` rule at lag 1 | on | 2005 | 2, IWM 4 | **-0.10 (-0.25 to 0.05): harm** | about equal | reversal pays most in turbulent markets; theory says stops hurt it |

The first six are the **trend group**; the last is the control in which the layer should fail. If it helps there and not in the group, the theory behind the layer is wrong and that is said. `portfolio_core` is not run: it is built from three of these. The live reversal book trades at 15:40; its layer test on daily data is a proxy.

## What is measured

**The result starts with the plain answer to the owner's question** (ruling of the main session): does cutting losses sooner pay? Figures: tight stop (R5) against the wide one (R2) and against the layer without a stop (R4), for the trend group and for the reversal book, in return, Sharpe and largest loss at equal volatility.

For each strategy, bare and layered, on excess returns, development and locked period, from the strategy's start to the end of the period, base and double cost: return, volatility, Sharpe, largest loss, mean of the worst 5% of days and of 21-day windows (expected shortfall), turnover, average exposure, number of stops, share of stops after which the price stood higher 21 sessions later.

**Main figure.** D = mean over the trend group of (Sharpe layered minus Sharpe bare), 2008 to 2018, all strategies resampled on the same days, stationary block bootstrap, mean block 21 days, 5,000 draws, 95% interval. A Sharpe ratio does not depend on scale, so holding less cannot improve it.

**Fair comparison of losses.** Three books side by side: (a) bare; (b) layered; (c) *twin*: bare held at the constant share that gives it the volatility of (b), rest in T-bills. Largest loss and expected shortfall are compared between (b) and (c), with paired intervals from the same bootstrap. The share is known only afterwards, so this is a yardstick, not a strategy.
A second twin with the same average exposure is shown. **No table may show the smaller loss of (b) against (a) without (c) next to it.**

## Replication

The foreign set of `tech_momentum`: its frozen book and its plain-momentum book B3, each with and without the layer, per country and pooled; market volatility from the local index (price index, history from 1965 to 1990 on), own sessions, 10 bp, same cash, same treatment of holes in a series. Falsifier 2 uses the mean of the two differences.
Read once, in the same read as `tech_momentum`. Survivor data make stops look slightly **worse** than they are, because stocks that went to zero are missing; the size is unknown.

## Registered extras, development and one locked read, never headline

| | Change | Question |
|---|---|---|
| R1, R2, R3 | step 1, 2 or 3 alone | which part does the work? |
| R4 | layer without the stop | the version the literature supports best |
| R5 | stop alone at 5 standard deviations | **does cutting sooner help?** Expected: no |
| R7 | stop alone at a fixed 15% | does scaling by volatility matter? |
| R8 | stop alone, trader standard: 3 x average range of 22 days below the highest close (`atr_pct(…, 22)`) | the books' default |
| R9 | layer plus time stop: sold if after 63 sessions the close is not above the entry close; block as in step 2 | does dead money cost? |
| R10 | conventional target instead of step 3: m = min(1, own long-run volatility / own 126-day volatility), monthly, own bare book, at least 252 days | the usual alternative |
| R11 | step 3 replaced by a drawdown rule: half exposure once the bare book is one annual standard deviation (its own to date) below its peak, full again when half of the loss is recovered | Van Hemert et al. |

## When may it be recommended for a live paper book?

All of these, otherwise the answer is "not recommended":
1. Group: no falsifier met, and D also at or above zero in the locked period.
2. That book: Sharpe difference at or above zero in both periods, at base and at double cost.
3. That book: largest loss **and** 21-day expected shortfall smaller than the twin (c) in both periods, and the interval of the expected-shortfall gain over both periods together above zero.
4. Whole shares at the book's size (one sixth of 100,000 USD) change the Sharpe by less than 0.05; orders per month stated.
5. The independent re-implementation agrees (criterion 9).

Then the owner sees the expected cost in return next to the gain and decides. The change is a new book version in a new generation, beside the old one for comparison, never a silent edit. **The live books are not touched by this test.** No part may be promoted because it looks best in R1 to R11: that would need its own pre-registration.
If 1 to 3 fail but the owner wants less risk, the honest answer is a smaller share of the book.

Tier: B at most. A layer is no strategy, so criterion 3 is read as "D with an interval above zero", criterion 5 as "same sign in the locked period", criterion 6 as "same sign abroad"; the bench tier check does not apply and the table is made by hand. For Benjamini-Hochberg: one-sided bootstrap p of D in development.

**Power.** With a correlation of 0.95 between bare and layered book, the standard error of one Sharpe difference over 14 years is about 0.085; the group mean is only a little sharper. A true gain of 0.02 cannot be seen. A null result means "not visible", and then the layer is not adopted.

## For the developer

Rebuild the bare books first, **before** the layer is switched on, in two steps. (i) On the data as the record used them: match `history/snapshots/local-2026-12-21-lag1/<id>` (the run with the frozen parameters; the records of 22 December are walk-forward paths), `xa_trend` its saved development path; days to 31 December 2018 only,
daily correlation at least 0.99, Sharpe within 0.02. (ii) Then the version that is tested: clean members, verified price corrections (C5.1), bench costs. Both arms, bare and layered, always use (ii). Bare books carry no filter their live rule does not have. Unit tests: all switches off returns the input rows bit for bit; a hand-made fall triggers the stop on the right day and fills one day later; a stop day leaves the other weights alone; block and re-entry;
exposure changes only at a month's first session; gross never above the strategy's; scrambling data after F-1 changes nothing. `tech_momentum` enters only after its development run is frozen, whatever its verdict.

## Rulings of the main session (22 Dec 2026, 12:02, before any run)

- The wide stop stays in the headline, because the owner's question is about cutting losses. R4 is the version without it and **cannot be promoted from this test**. The extra at 20 standard deviations is dropped, the numbering of the others stays.
- Market volatility for all strategies in step 3: accepted. Order: `tech_momentum` development and freeze, then the layer's development, then one reader for all locked and foreign reads.
- Second Benjamini-Hochberg table with `tech_momentum` and `pairs_vecm`. Developer, re-implementer and reader are three agents. PROTOCOL.md with amendments A1 to A11 applies. The live books are not touched.
