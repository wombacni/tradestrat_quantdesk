# Team D: portfolio construction and risk

**Everything we computed is exploratory, not pre-registered.** Sharpe ratios (SR) are above T-bills and net of costs, at lag 1. Brackets are 95% block-bootstrap intervals.

## Question
Is the desk's value in the combination, and how much of `portfolio_core` is equity beta?

## What we did
We re-analysed the corrected daily paths. Our rebuild of `portfolio_core` equals the record to 1e-9. We built 32 books: 24 main variants (3 universes x 4 weightings, with and without a 10% volatility target), 6 core-plus-one-stream pairs and 2 versions without crypto. The best was chosen on data to 2021 only. Its 2022-26 result is **semi-out-of-sample**: every component's later years had been read before.

## Findings

**1. The core book is mostly beta** (`a1_beta.py`)

| portfolio_core | 2010-21 | 2022-26 | 2010-26 |
|---|---|---|---|
| SR | 0.99 [0.44, 1.54] | 0.53 [-0.30, 1.42] | 0.86 [0.42, 1.32] |
| Beta to SPY / QQQ | 0.71 / 0.64 | 0.52 / 0.41 | 0.65 / 0.55 |
| Share of excess return explained by SPY beta | 76% | 52% | 69% |
| Alpha vs SPY (Newey-West t) | 3.6% (1.3) | 3.3% (0.8) | 3.9% (1.7) |
| Alpha vs QQQ (t) | 1.1% (0.4) | 3.2% (0.8) | 2.7% (1.3) |
| SR of the SPY-hedged residual | 0.38 [-0.13, 0.88] | 0.36 [-0.49, 1.21] | 0.41 [-0.02, 0.85] |
| Up / down capture | 80% / 59% | 69% / 48% | 77% / 55% |

- It is not distinguishable from naive books. SR difference 2010-21: SPY/bills at the same volatility +0.03 [-0.36, 0.39]; QQQ/bills -0.14 [-0.46, 0.18]; 60/40 -0.17 [-0.61, 0.23]; volatility-targeted SPY +0.17 [-0.26, 0.56]. Over 2010-26, against QQQ/bills: 0.00 [-0.30, 0.30].
- Smaller drawdown than the volatility-matched SPY blend (-22% against -31%).
- Returns, core / SPY: 2018 Q4 -16% / -14%; 2020 Q1 -7% / -19%; 2022 -6% / -18%.
- Momentum alone: beta 1.31 (Nasdaq-100) and 1.27 (S&P 500); alpha t 1.8 and 1.0 against SPY, 1.2 and 0.6 against QQQ.

**2. Few independent bets**
The three core parts hold 1.9 bets, the five single paper books 2.2 (average daily correlation 0.55). Ten broader streams hold 5.8 (0.18, common days from Oct 2016). On the worst 5% of SPY days the core falls 0.65 times as much as SPY, the momentum books 1.2 to 1.3 times, trend 0.05, Treasury month-end about 0. Correlations inside such a tail are biased down by the selection, so read the tail betas instead.

**3. Fixed-rule books** (`a2_books.py`, `a4_checks.py`)

| Book | SR 2010-21 | SR 2022-26 | 2010-26 | Max drawdown | Beta |
|---|---|---|---|---|---|
| portfolio_core | 0.99 | 0.53 | 0.86 | -22% | 0.65 |
| **Chosen on data to 2021: core + 4 December streams, risk parity** | **1.64** | **0.49** | 1.23 | -4% | 0.06 |
| Same seven, equal weight | 1.29 | 0.66 | 1.03 | -14% | 0.44 |
| Five live singles, inverse volatility | 0.93 | 0.51 | 0.81 | -24% | 0.69 |

- The chosen book collapses after 2021. It runs at 2% volatility, so its 2010-26 return is 4% a year. At double cost its 2022-26 SR is 0.21.
- Levering it to 10% volatility needs 5.4x, with gross exposure peaking near 4.8x.
- Ranking on 2010-21 said little about 2022-26 (rank correlation 0.13 over 24 variants; mean SR 0.98, then 0.42). The volatility target lowered the 2010-21 SR in all 12 pairs.
- One stream at a time beside the core, SR gain in 2010-21: crypto +1.01 [0.43, 1.58], muni funds +0.20, Treasury month-end +0.18, trend -0.15; only crypto's interval excludes zero. In 2022-26 all four lie between -0.06 and +0.05. They cut volatility and drawdown; a better return per unit of risk is not shown.
- **Selection bias.** The streams were picked after their results were known, so 2010-21 is flattered. The audit's hindsight-free mix of all 23 streams scored 0.52, then 0.24 (AUDIT.md, section 4). The pre-registered `multi_premium` is the cleanest evidence: 1.09, then 0.78, and +0.15 [-0.20, 0.48] over 60/40 in its locked period, which was not blind.

**4. Risk of the core book** (`a3_risk.py`, 10,000 three-year paths)

| | P(drawdown over 20%) | P(over 30%) |
|---|---|---|
| Estimated SR 0.86 | 21% | 2% |
| Halved SR 0.43 | 34% | 6% |
| Halved, 1.5x / 2x leverage | 79% / 94% | 34% / 67% |
| SPY, estimated / halved | 35% / 46% | 13% / 17% |

At T-bill + 1.5%, financing costs only 0.01 to 0.05 of SR at 1.5x to 2x; the drawdown is what rules leverage out.

**5. The hurdle decides the verdict** (`t5_hurdles.csv`, 2010-26; pass = interval above zero and positive in both periods; lean = positive in both periods only)

| Hurdle | Pass | Lean |
|---|---|---|
| Beat SPY outright | mom_rot_ndx100 | mom_rot_sp500 |
| Uncorrelated (beta up to 0.3), positive residual SR | DAX opening range, Treasury month-end, crypto trend | meanrev_etf_opt_1540, muni funds, rb_core |
| Equity-like, higher SR and smaller drawdown than SPY/bills | none | portfolio_core, equal-weight seven |

- The Nasdaq-100 pass uses the easier benchmark: against QQQ the interval includes zero (0.45 [-0.02, 0.93]).
- These are screens on known data without a trial-count correction; no official verdict changes. DAX dies at double cost and is not on Alpaca; Treasury month-end failed abroad.
- "Beat SPY" is the wrong test for a book with beta 0.65 or less. We would judge each sleeve on residual SR and the total book on SR and drawdown against a SPY/bills blend.

## Verdict
**The portfolio layer is the most sensible place to work, but it has not shown an edge.** It reduces drawdown; it does not create alpha, and about 70% of the core's excess return is market beta.

Realistic expectation (judgement: 5% equity premium, residual SR shrunk toward zero, then halved for selection):

| Book | Forward SR | Median / 1-in-20 worst three-year drawdown |
|---|---|---|
| portfolio_core | 0.30 (0.38 without the halving) | -18% / -32% |
| Chosen risk-parity book, 2% volatility | 0.40 (0.64) | -2% / -4% |
| Equal-weight seven | 0.35 (0.49) | -13% / -22% |

## Recommended next steps (ranked)
1. **Pre-register a beta budget.** Hold the wanted market exposure as SPY/bills and size sleeves on beta-hedged residual risk, tested against that blend. About 2 to 3 days, existing data.
2. **Count momentum once.** One momentum sleeve with a single risk budget, and the 15:40 reversal instead of the lag-1 form (history from 2016 only; beside the core it added +0.39 [-0.05, 0.83] in 2022-26). About 1 to 2 days.
3. **Equal weight by family, no volatility target, no leverage,** with a double-cost gate. Judge it on forward paper returns, because the history is used up. About 1 day plus years of waiting: with 16 years the standard error of an SR is still about 0.25.

## Limits
Momentum records lack delisted stocks, which flatters them. Two withheld paths came from the `fix` worktree's cache, read-only. We did not test other lookbacks or shrinkage levels. Muni results rest on one event a year, so its daily statistics overstate the evidence.

## Chart files
- `chart_corr.csv`: monthly correlations, 2010-26.
- `chart_books.csv`: all books and naive benchmarks, 2010-26, plus SR from 2022.
- `chart_equity.csv`: month-end equity, start = 1.
