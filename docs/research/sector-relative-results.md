# Sector-relative strategies: results

Run 21 Dec 2026, `scripts/research_sector_relative.py`, plan `sector-relative-plan.md` (pre-registered,
amended before any run: lag 1 headline). Records in `history/snapshots/local-2026-12-21/`. Rules, grids, trial
counts and pass criteria are those of the plan; nothing was changed after the first result was seen.

**Bottom line: a null result for all five.** None of the candidates passes. The two momentum candidates
(B1, B2) earn a Sharpe of 0.8 to 0.9 in 2013-2021, but that is market exposure: both trail SPY (1.00) and the
equal-weight universe (0.92), neither beats plain 12-1 momentum, and neither shows incremental alpha over
`mom_rot_sp500`. The three reversal candidates (A1, A2, A3) earn nothing before costs and lose after them.

## Timing and method

- Headline is **lag 1**: signals use data through the close of t-1, orders fill at the close of t, the
  position earns from t+1 (docs/WORKPLAN.md realism rule). Lag 0 (signal and fill at the same close) is
  shown as a labelled upper bound that cannot be traded. For monthly books the two are close; for A2 lag 0
  is not even an upper bound in this sample (it was worse), which is noise, not a finding.
- Universe, floors, gap screen, costs and bootstrap code are those of `resid_reversal_sp500`
  (`scripts/research_meanrev.py`): point-in-time S&P 500, raw close > $5, 60-day median dollar volume > $20M,
  5 bp per side (10 bp = 2x), 50 bp a year on shorts (stress 150 bp), idle cash earns nothing.
- Development to 2021-12-31. Walk-forward: expanding window, one-year folds, plateau selection, first test
  fold 2013 (matrix from 2010). Headline = stitched out-of-sample path 2013-01-04 to 2021-12-31. The design
  was frozen (`frozen.json`, plateau choice on 2010-2021) and committed before the **2022+ holdout was read
  once** (`read_count: 1`; the script refuses a second read).
- Deflated Sharpe with the candidate's own grid and with the programme's 30 trials.
- Sectors: today's iShares labels (11 classes, 15% of priced members unlabelled and excluded); sector-dates
  with fewer than 15 eligible names dropped. Robustness: the same frozen design with the R2-chosen sector ETF
  of `residual_reversal` as the (dated) label.
- Look-ahead tests: `tests/test_sector_relative.py` (future prices scrambled, one peer's future shuffled, an
  ineligible name cannot enter a peer median, lag-1 fill row, A2 weights up to t unchanged by data after t).
- Interpretation notes: A3 ranks within the conditioned set and skips a sector with fewer than 3 names per
  side (literal reading, so C3 trades few sectors). A2 uses 1% positions and averages only 3 open positions
  (exposure 0.06), so its Sharpe rests on a small book. The B1 hedge variants lost almost all their return
  (Sharpe 0.04 and -0.05 over the sample): the "leaders" are beta, not alpha.

## Headline per candidate (net 5 bp, lag 1, out-of-sample 2013-2021)

| Candidate (frozen choice) | Sharpe [95% CI] | Lag-0 bound | 10 bp | Ex-2020 | DSR own / 30 | Holdout 2022-26 (Sharpe [CI]) | Verdict |
|---|---|---|---|---|---|---|---|
| B2 residual momentum (theta 0.75, exit 0) | 0.91 [0.40, 1.45] | 0.88 | 0.89 | 1.11 | 0.99 / 0.99 | 0.59 [-0.20, 1.51] | lags benchmark |
| B1 52-week-high leaders (q 0.20, no hedge) | 0.81 [0.24, 1.49] | 0.78 | 0.78 | 1.01 | 0.81 / 0.28 | 0.59 [-0.18, 1.46] | lags benchmark |
| A1 monthly reversal (L 21, q 0.10) | -0.22 [-0.79, 0.32] | -0.21 | -0.39 | -0.09 | 0.15 / 0.08 | -0.06 [-0.88, 0.71] | loses |
| A3 conditioned reversal (C2) | -0.02 [-0.45, 0.36] | 0.16 | -0.18 | -0.04 | 0.41 / 0.32 | -0.19 [-1.00, 0.67] | loses |
| A2 event reversal, ETF hedge (theta 2.5, H 10) | -0.27 [-0.82, 0.26] | -0.74 | -0.56 | -0.16 | 0.07 / 0.03 | 0.06 [-0.61, 0.89] | loses |

Same window: SPY Sharpe 1.00 (holdout 0.62), equal-weight universe 0.92 (0.57), sector-neutral equal weight
0.88. All holdout intervals contain zero. Note the DSR of 0.99 for B2 is a statement about luck among 30
trials only; it does not say B2 beats the market, which it does not.

## Pass criteria of the plan (section 5.5)

| Criterion | B2 | B1 | A1 | A3 | A2 |
|---|---|---|---|---|---|
| Net Sharpe >= 0.5 at 5 bp | pass (0.91) | pass (0.81) | fail | fail | fail |
| Sharpe > 0 at 10 bp | pass | pass | fail | fail | fail |
| Bootstrap lower bound > 0 | pass (0.40) | pass (0.24) | fail | fail | fail |
| Deflated Sharpe (30 trials) >= 0.95 | pass (0.99) | fail (0.28) | fail | fail | fail |
| Sharpe ex-2020 >= 0.3 | pass (1.11) | pass (1.01) | fail | fail | fail |
| Beats its baseline, paired CI excludes 0 | fail (+0.09 [-0.00, 0.23]) | fail (-0.00 [-0.33, 0.32]) | fail (-0.22 [-0.72, 0.27]) | fail (-0.01 [-0.51, 0.38]) | fail (-0.27 [-0.80, 0.28]) |
| 2010-onward Sharpe not >30% below full period | pass (0.86 vs 0.59) | pass (0.96 vs 0.60) | fail (0.00 vs 0.07) | fail (0.10 vs 0.26) | pass (-0.20 vs -0.20) |
| Alpha t > 2 on `mom_rot_sp500` (B only) | fail (t 1.85) | fail (t 1.45) | n/a | n/a | n/a |
| **All criteria** | **no** | **no** | **no** | **no** | **no** |

Baselines: plain 12-1 momentum top quintile (Sharpe 0.82) for B1 and B2; plain 21-day reversal, no sector
adjustment (Sharpe -0.01) for A1, A2 and A3.

## Incremental alpha of B1 and B2 against `mom_rot_sp500`

Regression of each candidate's out-of-sample net return on the daily return of the `mom_rot_sp500` record
(history/snapshots/local-2026-12-14, same-close contract, so it is slightly generous to the benchmark's timing),
Newey-West errors:

| | alpha (annual) | t (NW) | beta to mom_rot_sp500 |
|---|---|---|---|
| B2 | +6.9% | 1.85 | 0.45 |
| B1 | +4.7% | 1.45 | 0.35 |

Neither clears t > 2. Against SPY alone the alpha is negative (B2 -0.8%, t -0.6, beta 0.98; B1 -1.3%, t -0.7,
beta 0.76): the books are long-only equity beta with a momentum tilt, so they behave like SPY with extra
dispersion. Some incremental return over the older rotation book is visible, but it is not statistically
distinguishable from zero on nine years of data.

## Costs and where the reversal edge goes

| | Gross return a year | Turnover a year | Break-even per side | Sharpe at 0 / 5 / 10 / 20 bp | Borrow 150 bp |
|---|---|---|---|---|---|
| B2 | 15.5% | 5.7x | 271 bp | 0.92 / 0.91 / 0.89 / 0.86 | 0.91 |
| B1 | 14.7% | 10.7x | 137 bp | 0.85 / 0.81 / 0.78 / 0.70 | 0.81 |
| A1 | 0.5% | 23.0x | 2.1 bp | -0.05 / -0.22 / -0.39 / -0.71 | -0.30 |
| A3 | 1.0% | 19.7x | 4.9 bp | 0.14 / -0.02 / -0.18 / -0.50 | -0.10 |
| A2 | 0.0% | 3.6x | 0.3 bp | 0.02 / -0.27 / -0.56 / -1.13 | -0.32 |

Costs are not the issue for B (long-only, low turnover). For A there is no gross edge to protect: the monthly
sector-relative reversal earns half a percent a year before costs in 2013-2021, the same order as the
existing weekly residual book, which is consistent with the decay literature (McLean & Pontiff; Chordia et
al.) cited in the plan. Using the 21-day horizon of Hameed & Mian did not rescue it.

## Robustness and biases

- Label robustness (R2-chosen ETF labels, same frozen design, Sharpe): B2 0.90 vs 0.91, B1 0.98 vs 0.99, A1
  0.13 vs -0.09, A3 0.09 vs -0.00, A2 -0.52 vs -0.27. Nothing turns positive enough to change a verdict.
- **Full data, 31 Dec 2026 (`reruns_wave3`), March 2001 to January 2017:** residual momentum 8.1% a year and near the high 6.5%, SPY 5.9%; from 2017 to 2021 the second lost 1.4 points a year against the old data.
- 2001-2009 (survivorship-biased, no delisted stocks) is reported but flagged: frozen-design Sharpe B2 0.12,
  B1 0.04 for 2005-2009; the reversal books are near zero. 2010-2021 Sharpe: B2 0.86, B1 0.96, A1 0.00, A3 0.10,
  A2 -0.20.
- Known gaps from the plan stand: today's sector labels, no earnings calendar (the gap screen is a weak
  proxy), crude borrow, no delisted stocks, so the momentum books' crash risk is understated.
- Within the plan's 30-trial programme this work used its own grids (B2 6, B1 4, A1 4, A2 6, A3 3) plus the two
  baselines and five label runs; nothing else was tried.

## What this means

- Sector-relative momentum (B1, B2) adds nothing detectable over what the repo already has (`mom_rot_sp500`,
  `mom_rot_sectors`). No stage change; they stay `research`, verdict "lags benchmark".
- Sector-relative reversal at monthly and event horizons has no net edge in large caps after 2012. The reversal
  family (`resid_reversal_sp500`, A1, A2, A3) is now closed unless a data source with earnings dates and
  point-in-time sectors changes the picture; the plan flagged both as the missing pieces behind the published
  gains.
- No change to `config/strategies.yaml`: no candidate passed, so none is configured for the daily build or the
  paper book.
