# Team B: the December 2026 programme (13 pre-registered ideas)

## Question
What did it teach, which ideas came close, why did each fail, and is the bar fair?

## What we did
Read protocol, amendments, ideas, all 13 results, audit, corrections and bench calibration. Re-analysed saved, already published paths for missing double-cost figures (double_cost.py). Grouped the older strategies (patterns.py). Ran an EXPLORATORY synthetic-data power simulation (power_sim.py: 10 scenarios, about 10 gate variants, all in power_sim.json). No new idea was tested on market data.

## Findings

Excess Sharpe, lag 1, net. Source: docs/research/next-level/results/<id>/RESULT.md. "2x" = locked period at double cost (dev in brackets); * computed by us. "Missed" = protocol section 6 criteria; F = own frozen falsifier.

| id: idea (asset) | Dev | Locked [95%] | 2x | DSR | Missed | Class |
|---|---|---|---|---|---|---|
| multi_premium: six sleeves (multi-asset) | 1.09 | 0.78 [0.19,1.42] not blind | 0.70 (1.01) | 0.99 | 3 | v |
| tsy_eom: Treasuries at month end | 0.71 | 0.44 [-0.15,1.04] | 0.13 (0.41) | 0.96 | 6, F | vi |
| crypto_trend: BTC/ETH long or cash | 1.57 | 0.54 [-0.52,1.45] | 0.36 (1.47) | >0.99 | 5 | iv |
| rb_core: inverse-vol 4 assets | 0.75 | 0.65 [0.03,1.32] | 0.65* (0.74) | 0.93 | 3,4, F | iii |
| muni_cef_january (closed-end funds) | 1.10 | 0.48 [-0.67,1.54] | 0.25* (0.96) | >0.99 | 5 (8 not shown), F | iv |
| index_reversal_live: 15:40 dip buy (SPY/QQQ) | 0.75 | 0.59 [0.14,1.09] | 0.50* (0.64) | 0.65 | 3,4,6,7 | iii |
| ind_trend: 48 industry trend | 0.61 | 0.55 [-0.11,1.17] | 0.51* (0.58) | 0.98 | (8 not shown), F | iii |
| xa_trend: 31-ETF trend | 0.56 | 0.46 [-0.18,1.14] | 0.40* (0.50) | 0.63 | 3,4, F | iii |
| mom_div: 30-100 stock momentum | 0.50 | 0.37 [-0.33,1.08] | 0.35 (0.49) | 0.96 | 3, F | iii |
| stockbond_flow: ahead of 60/40 rebalancing | 0.15 | -0.05 [-1.13,0.95] | -0.45 (-0.10) | 0.19 | 2,3,4,5,7, F | ii |
| loser_eom: short losers at month end | -0.05 | -0.11 [-0.82,0.65] | -0.28 (-0.22) | 0.16 | 2-8, F | ii |
| eq_composite: ten stock signals, active return | -0.20 | 0.23 [-0.54,1.04] | n/r (return +0.36%/y) | 0.00 | 2,3,4,5,7,8, F | i |
| xs_premia: neutral value/momentum, 40 ETFs | -0.71 | -0.42 [-1.19,0.50] | -0.53 (-0.84) | 0.00 | 2-8, F | i |

Classes: i no gross edge, ii costs, iii benchmark beta, iv decay, v low power, vi data/cost assumption. One primary class each is our judgement; most also suffer v.

All 10 ideas with positive development Sharpe were lower in the locked period (median ratio 0.73). Benjamini-Hochberg rejects 7 of 13, but the confirmatory test is alpha against SPY, which low-beta mixes pass easily (results/programme_bh.json).

### What it taught
1. Risk reduction is repeatable, extra return is not. Trend, inverse-volatility and mixing cut drawdowns; the gain over the natural benchmark was 0.00 to 0.3 Sharpe with intervals mostly including zero.
2. Calendar effects exist but are small: loser_eom replicated (t 2.7, 2.5) yet costs ate it; tsy_eom earns about 1% a year recently.
3. All three long/short candidates failed (xs_premia, loser_eom, stockbond_flow), as did the older pairs, residual reversal and parabolic short.

### Near misses
- multi_premium: only criterion 3 (alpha t 1.75 against 60/40, need 2.0). Weak spot: its Tier B rests on a replication the text itself calls not independent; without gold locked Sharpe is 0.60.
- tsy_eom: non-US pooled t 1.15, need 1.5. One thin contract (Swiss, unverified spread) drives it: t 3.6 without. But US futures 1979-89 also showed nothing (t 0.23) and locked double cost is 0.13. New bond markets or 2027 live data could settle it.
- crypto_trend: locked 0.54, needed 0.79 (half of 1.57). rb_core: alpha t 1.83 (2.0), DSR 0.93 (0.95; 0.97 on the six cells alone).

Arguably too strict: criterion 3 for a portfolio or diversifier. For: a retail desk wants a better return/risk mix, and 0.1-0.2 Sharpe cannot reach t 2 in this sample (minimum detectable 0.85). Against: without it market exposure passes; multi_premium earned less money than 60/40 in every period, and 60/40 is free. The crypto half-of-dev rule punishes a lucky development period; against that, holding the coins did almost as well (0.45), so relaxing it rescues nothing.

### Pattern over old and new
Corrected table (docs/STRATEGIES.md), patterns.py:
| Group | n | alpha>0 | median alpha/y | alpha t>=1.5 |
|---|---|---|---|---|
| Stock level | 15 | 3 | -0.4% | 0 |
| ETF, index, futures | 14 | 7 | +0.4% | 2 (both DAX breakout) |
| Combined books | 2 | 2 | +2.1% | 1 |

The better corner: ETF/portfolio level, long-only, low turnover, combined sleeves. It is better mainly because it carries market, bond and gold premia cheaply, not because of skill. Weak corners: single stocks (survivor-biased upwards and still weak), daily high turnover, shorts in a retail account (borrow, no interest on proceeds). Momentum books carry beta 1.2 (audit/AUDIT.md); vix_term_regime and dual momentum are SPY trend.

### Reserve and shortlist
All 12 shortlist files were tested, plus index_reversal_live (file still sits in reserve/). Untested: quality_payout_mom (drop: subset of eq_composite, which failed) and vol_carry (drop: equity crash tail, prior of alpha 0.30, Cboe data on hold). Among IDEAS.md "reserve" rows: worth holding as allocation choices, not alpha research: managed-futures ETFs, catastrophe-bond and fallen-angel ETFs (mostly untestable or beta). Drop: same-month seasonality, short-term momentum, country-ETF overreaction. Worthwhile follow-ups from results: tsy_eom on unused bond markets; sell weak names before the month-end window (execution rule, no added trades).

### Are the criteria calibrated?
No, not for true Sharpe 0.5-0.7. The project's own calibration (bench/VALIDATION.md 3.2): Tier A 16% at 0.5 and 59% at 0.8 (15 development years plus 4 locked plus 15 replication). Our simulation (11+4 years, 15 replication; upper bounds):

| True Sharpe | Tier A, uncorrelated | Tier A, corr 0.6 with market | A or B (uncorr / corr) |
|---|---|---|---|
| 0.5 | 11% | 4% | 22 / 17% |
| 0.6 | 21% | 10% | 33 / 29% |
| 0.7 | 34% | 20% | 45 / 42% |

No edge: 0.0% Tier A; market exposure only: 0.3%. Without replication data Tier A is impossible. A pooled gate (dev+locked t>=1.65, replication t>=1.5, locked>0) would pass 38/56/72% at 0.5/0.6/0.7, with 0.3% false passes for no edge but 10% for pure market exposure, so it needs a separate "beats the simple benchmark" check by point estimate. Such a gate suits "enter paper probation", not "proven".

## Verdict
The programme was well run and its "nothing passes" is mostly "not shown", as its own bench predicted. It is fair evidence that no large retail edge (Sharpe near 1) sits among these ideas, not that they have none. Continuing to screen single signals with this data and bar will keep returning nothing, whether or not ideas are sound. Treat the desk's product as a cheap diversified risk-premium book with small satellites, judged against 60/40.

## Recommended next steps (ranked; effort is a judgement)
1. Define two gates in advance: "allocation" (beats benchmark mix on drawdown and Sharpe point estimate) and "alpha" (current Tier A). Apply only to future tests, never retroactively. Low effort, no data.
2. Build the reference core (rb_core / multi_premium style) and require every new idea to improve it. Low to medium effort, data on disk.
3. Stop stock-level screens and market-neutral retail books unless survivor-free data arrives. Saves effort.
4. One new pre-registration for tsy_eom on unused bond data plus 2027 forward tracking. Low effort.
5. Any new idea: state power first; drop if the best available sample cannot detect the prior Sharpe.

Unchecked: results were not independently recomputed beyond the paths in double_cost.py; the simulation assumes iid t(5) returns, no decay, simplified DSR (t>=2.2) and ignores own falsifiers.

Chart data: chart_programme.csv (13 candidates; Sharpe development, locked with CI, double cost, class).
