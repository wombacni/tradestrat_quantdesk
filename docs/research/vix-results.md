# VIX research: results

Implements `docs/research/vix-plan.md` as pre-registered (amendment 21 Dec: lag 1 for all inputs). Branch `worktree-agent-ac6b7ea2f775cca67`, run `local-2026-12-21`, code `quantdesk/vix_signals.py`, `scripts/research_vix.py`, config `config/research/vix.yaml`, frozen choices `config/research/vix_frozen.json` (committed before each holdout read). **Nothing is applied to any existing strategy: the overlays are only assessed and, where they pass, recommended.**

## 0. What was run, and how

- **Timing (realism rule).** The weight decided at the close of t uses SPY, VIX and VIX3M through t-1, is entered at the close of t and earns from t+1. Lag 0 (same close) appears only as a labelled, non-implementable upper bound. A look-ahead harness (`tests/test_vix_signals.py`) perturbs every input at rows after t-lag and checks that the weight at t does not move, for all six rules at lags 0, 1 and 2.
- **Overlay mechanics.** Overlay return = m x stored daily return + (1 - m) x cash return (BIL; SHY before 2007-05-30), less 5 bp per side on |change in m| (10 bp at 2x). This is exact for these long-only, fully invested books up to costs (the base books' own idle-cash return is kept inside the stored return). Base files: the 14 Dec records (`--base-dir` takes the lag-1 versions when the other task has produced them).
- **Selection.** One parameter set per rule for all six strategies, chosen by walk-forward (expanding, calendar-year folds, plateau selection, embargo 5 days) on the equal-weight pool of the five momentum/book targets; first test year 2010 (VIX3M starts 2006-07). meanrev_etf_opt is evaluated with the set chosen on the other five. Variants (2x cost, lag 0, lag 2, zero cash) reuse the headline fold choices and the frozen parameters; they are execution assumptions on the same design, not new holdout reads.
- **Standalone** S1, S2, S3 as specified (S1 without hysteresis, exactly as written in section 3 of the plan). First test years 2010 (S1), 2005 (S2), 2006 (S3: signals start after 3 years of VIX history), decided before any result.
- **Trials.** 15 overlay configurations x 6 strategies = 90, plus 3 + 9 + 4 = 16 standalone: 106 in one deflated-Sharpe pool.
- **Statistics.** Paired stationary block bootstrap (mean block 21 days, 5000 draws) for overlay Sharpe differences; `validation.sharpe_ci` (2000 draws, Politis-White block) for standalone Sharpe. S4 was not run (as planned).
- **Two choices where the plan was silent**, made before the run: criterion 3's "survives dropping 2008 and 2020" means both remaining windows (2018-02 and 2022) must improve; criterion 4 and the 2022 window are read from the holdout only after freezing. A reporting-only addition after the first holdout read: Sharpe in excess of cash is shown next to the plan's Sharpe, because in 2022-2026 a 5% T-bill yield makes a mostly-cash blend look extreme on total-return Sharpe (S1 and S2 were re-run unchanged to add it; the design and every number of the plan's metrics are identical).

## 1. Overlays on the six strategies: acceptance criteria

Pool = equal-weight basket of the five momentum/book targets (meanrev_etf_opt excluded from the parameter choice and from the pool). Development = walk-forward test years 2010-2021 on the days the base record is itself out of sample; holdout = 2022-01-03 to 2026-12-11, read once. Lag 1 throughout. 'Base' = the unchanged strategy on the same days.

| Criterion | O1 term structure (VIX/VIX3M) | O2 VIX percentile | O3 volatility targeting |
|---|---|---|---|
| **C1** pool: max drawdown down >= 20% relative and paired Sharpe-difference CI lower bound >= -0.15 | FAIL (dd -29% relative, CI lo -0.40) | FAIL (dd -23% relative, CI lo -0.22) | FAIL (dd -28% relative, CI lo -0.17) |
| **C2** drawdown down and CAGR cost <= 1.5 pp in >= 4 of 6 strategies | FAIL (0 of 6) | FAIL (1 of 6) | FAIL (1 of 6) |
| **C3** stress windows: drawdown improves in >= 3 of 4 and in both 2018-02 and 2022 | FAIL (3 of 4 windows; 2008 y, 2018 y, 2020 y, 2022 n) | FAIL (3 of 4 windows; 2008 y, 2018 y, 2020 y, 2022 n) | pass (4 of 4 windows; 2008 y, 2018 y, 2020 y, 2022 y) |
| **C4** holdout: drawdown down, Sharpe difference >= -0.10 | FAIL (dd not down, Sharpe diff -0.14) | FAIL (dd down, Sharpe diff -0.18) | pass (dd down, Sharpe diff -0.02) |
| **C5** C1-C4 hold at 2x cost (10 bp per side) | FAIL (C1-C4: nnnn) | FAIL (C1-C4: nnnn) | FAIL (C1-C4: nnyy) |
| **C6** C1-C4 hold with a 2-day lag (frozen choice) | FAIL (C1-C4: nnny) | FAIL (C1-C4: nnnn) | FAIL (C1-C4: nnyy) |
| Stability: frozen choice is the plateau choice in >= 70% of folds | FAIL (0% of 12 folds) | pass (100% of 12 folds) | pass (100% of 12 folds) |
| **Overall (all of C1-C6)** | **FAIL, report as no effect** | **FAIL, report as no effect** | **FAIL, report as no effect** |

Frozen parameters (plateau choice on all development data): O1 {'th': 1.05, 's': 0.5}; O2 {'W': 756, 'q': 80}; O3 {'L': 63}. Walk-forward choices by year are in `docs/research/vix-data/<rule>.json` and each record's `folds.json`.

### Pool results (the numbers behind C1 and C4)

| Overlay | Period | Sharpe base | Sharpe overlay | Difference [95% CI] | Max drawdown base | Max drawdown overlay | CAGR cost |
|---|---|---|---|---|---|---|---|
| O1 | 2010-2021 | 0.93 | 0.81 | -0.12 [-0.40, +0.13] | -31.7% | -22.6% | +5.9 pp |
| O1 | 2022-2026 holdout | 0.83 | 0.70 | -0.14 [-0.26, -0.03] | -25.7% | -26.9% | +4.4 pp |
| O2 | 2010-2021 | 0.93 | 0.88 | -0.04 [-0.22, +0.14] | -31.7% | -24.3% | +3.7 pp |
| O2 | 2022-2026 holdout | 0.83 | 0.65 | -0.18 [-0.37, -0.01] | -25.7% | -24.7% | +6.8 pp |
| O3 | 2010-2021 | 0.93 | 0.88 | -0.05 [-0.17, +0.07] | -31.7% | -22.7% | +3.5 pp |
| O3 | 2022-2026 holdout | 0.83 | 0.81 | -0.02 [-0.22, +0.17] | -25.7% | -19.6% | +5.9 pp |

### Stress windows (pool basket, drawdown inside the window)

2008 uses the frozen choice applied to the whole history (in sample for the choice; VIX3M-based O1 has no out-of-sample 2008). 2018 and 2020 are walk-forward out of sample; 2022 is the holdout.

| Window | Base | O1 | O2 | O3 |
|---|---|---|---|---|
| 2008-09_2009-03 | -35.3% | -25.1% (better) | -20.1% (better) | -24.0% (better) |
| 2018-02 | -8.6% | -7.6% (better) | -7.6% (better) | -8.3% (better) |
| 2020-02_2020-04 | -31.7% | -19.4% (better) | -20.7% (better) | -22.2% (better) |
| 2022 | -18.4% | -18.4% (not better) | -21.3% (not better) | -14.2% (better) |

Dropping 2008 and 2020 together leaves 2018-02 and 2022; O1 and O2 fail 2022 (a slow grind with little backwardation, the failure case named in the plan).

### Per strategy (lag 1, development 2010-2021 and holdout)

**O1 term structure (VIX/VIX3M)**, frozen {'th': 1.05, 's': 0.5}

| Strategy | Sharpe base to overlay (dev) | Difference [95% CI] | Max drawdown base to overlay | CAGR cost | Holdout Sharpe diff | Holdout drawdown base to overlay |
|---|---|---|---|---|---|---|
| mom_rot_ndx100 | 0.90 to 0.79 | -0.11 [-0.34, +0.12] | -38.7% to -34.2% | +7.5 pp | -0.13 | -41.8% to -43.4% |
| mom_rot_sp500 | 0.68 to 0.57 | -0.11 [-0.35, +0.12] | -49.4% to -37.3% | +5.6 pp | -0.12 | -41.3% to -42.4% |
| mom_rot_sectors | 0.58 to 0.53 | -0.05 [-0.31, +0.20] | -41.9% to -30.5% | +3.1 pp | -0.11 | -34.6% to -37.3% |
| dual_momentum_etf | 0.63 to 0.67 | +0.04 [-0.26, +0.30] | -33.7% to -21.7% | +1.9 pp | -0.10 | -25.6% to -25.6% |
| meanrev_etf_opt | 0.80 to 0.70 | -0.09 [-0.40, +0.24] | -12.6% to -9.3% | +2.8 pp | -0.10 | -10.1% to -10.1% |
| portfolio_core | 0.97 to 0.73 | -0.24 [-0.50, +0.02] | -20.1% to -26.1% | +5.7 pp | -0.13 | -14.9% to -15.3% |

**O2 VIX percentile**, frozen {'W': 756, 'q': 80}

| Strategy | Sharpe base to overlay (dev) | Difference [95% CI] | Max drawdown base to overlay | CAGR cost | Holdout Sharpe diff | Holdout drawdown base to overlay |
|---|---|---|---|---|---|---|
| mom_rot_ndx100 | 0.90 to 0.83 | -0.07 [-0.22, +0.08] | -38.7% to -39.2% | +5.8 pp | -0.17 | -41.8% to -43.6% |
| mom_rot_sp500 | 0.68 to 0.61 | -0.07 [-0.21, +0.06] | -49.4% to -40.7% | +3.8 pp | -0.16 | -41.3% to -39.8% |
| mom_rot_sectors | 0.58 to 0.53 | -0.05 [-0.19, +0.08] | -41.9% to -33.1% | +2.5 pp | -0.15 | -34.6% to -32.8% |
| dual_momentum_etf | 0.63 to 0.64 | +0.01 [-0.18, +0.18] | -33.7% to -24.9% | +1.5 pp | -0.04 | -25.6% to -25.8% |
| meanrev_etf_opt | 0.80 to 0.63 | -0.16 [-0.33, +0.01] | -12.6% to -12.4% | +2.7 pp | -0.29 | -10.1% to -11.4% |
| portfolio_core | 0.97 to 0.85 | -0.12 [-0.26, +0.03] | -20.1% to -20.4% | +3.6 pp | -0.25 | -14.9% to -14.4% |

**O3 volatility targeting**, frozen {'L': 63}

| Strategy | Sharpe base to overlay (dev) | Difference [95% CI] | Max drawdown base to overlay | CAGR cost | Holdout Sharpe diff | Holdout drawdown base to overlay |
|---|---|---|---|---|---|---|
| mom_rot_ndx100 | 0.90 to 0.82 | -0.08 [-0.24, +0.07] | -38.7% to -34.2% | +6.4 pp | -0.00 | -41.8% to -31.5% |
| mom_rot_sp500 | 0.68 to 0.64 | -0.04 [-0.14, +0.04] | -49.4% to -40.9% | +3.0 pp | -0.05 | -41.3% to -28.5% |
| mom_rot_sectors | 0.58 to 0.55 | -0.03 [-0.15, +0.07] | -41.9% to -32.7% | +2.6 pp | -0.02 | -34.6% to -27.0% |
| dual_momentum_etf | 0.63 to 0.70 | +0.07 [-0.10, +0.23] | -33.7% to -19.3% | +0.7 pp | +0.06 | -25.6% to -21.6% |
| meanrev_etf_opt | 0.80 to 0.62 | -0.18 [-0.40, +0.05] | -12.6% to -12.6% | +2.8 pp | -0.08 | -10.1% to -7.6% |
| portfolio_core | 0.97 to 0.87 | -0.10 [-0.20, -0.03] | -20.1% to -20.1% | +2.4 pp | -0.10 | -14.9% to -14.7% |

### Robustness variants (pool, development period; same fold choices and frozen parameters)

| Variant | O1 Sharpe diff / dd reduction | O2 Sharpe diff / dd reduction | O3 Sharpe diff / dd reduction |
|---|---|---|---|
| lag 1, 5 bp (headline) | -0.12 / 29% | -0.04 / 23% | -0.05 / 28% |
| lag 0 (same close, NOT implementable: upper bound only) | -0.09 / 26% | -0.05 / 14% | -0.04 / 28% |
| lag 2 | -0.06 / 30% | -0.03 / 21% | -0.07 / 26% |
| lag 1, 10 bp per side | -0.15 / 26% | -0.06 / 22% | -0.05 / 28% |
| lag 1, cash earns zero | -0.12 / 29% | -0.05 / 23% | -0.05 / 28% |

Supplement (walk-forward from 2003, the first fold with enough training data; pool, development days, 2008 out of sample): O1 Sharpe diff -0.12, drawdown reduction 29%, 2008 window -35.3% to -19.3%; O2 Sharpe diff -0.04, drawdown reduction 23%, 2008 window -35.3% to -21.1%; O3 Sharpe diff -0.05, drawdown reduction 28%, 2008 window -35.3% to -24.0%.

## 2. Standalone S&P 500 / VIX strategies (SPY and BIL only, lag 1)

Walk-forward headline (calendar-year test folds, expanding, plateau selection), holdout 2022-01-03 onward read once with the frozen choice. Sharpe is on total returns as in the rest of the repo; 'excess' is the Sharpe of returns over cash, which does not change with a SPY/cash blend (so the matched-exposure blend equals SPY on that metric). Deflated Sharpe: 106 pooled trials (90 overlay + 16 standalone), variance across the record's own grid.

| | vix_term_regime | vix_spike_spy | vix_vrp_spy |
|---|---|---|---|
| Rule | S&P 500 / cash by VIX term structure | S&P 500 spike buyer after VIX percentile spikes | S&P 500 / cash by variance risk premium |
| Frozen choice (plateau share of folds) | {'th': 0.95} (100%) | {'W': 504, 'q': 97.5, 'H': 5} (76%) | {'RW': 21, 'c': 0.33} (56%) |
| Walk-forward period | 2010-01-04 to 2021-12-31 | 2005-01-03 to 2021-12-31 | 2006-01-03 to 2021-12-31 |
| Sharpe [95% bootstrap CI] | 0.97 [0.50, 1.43] | 0.13 [-0.16, 0.66] | 0.55 [0.16, 1.03] |
| CAGR / max drawdown / time in SPY | 10.6% / -12.8% / 81% | 0.8% / -39.2% / 11% | 7.8% / -33.7% / 64% |
| SPY buy-and-hold: Sharpe / CAGR / max drawdown | 0.91 / 15.1% / -33.7% | 0.62 / 10.5% / -55.2% | 0.62 / 10.9% / -55.2% |
| Matched-exposure blend: Sharpe / CAGR / max drawdown | 0.92 / 12.4% / -28.1% | 0.98 / 2.2% / -6.2% | 0.65 / 7.7% / -38.3% |
| Paired Sharpe difference to matched blend [95% CI] | +0.05 [-0.39, +0.50] | -0.85 [-1.22, -0.49] | -0.10 [-0.39, +0.19] |
| Excess-of-cash Sharpe: strategy / SPY | 0.94 / 0.89 | 0.06 / 0.57 | 0.49 / 0.58 |
| Sharpe at double cost | 0.85 | 0.12 | 0.53 |
| Deflated Sharpe (106 trials) | 0.99 | 0.63 | 0.91 |
| Holdout Sharpe [95% CI] | 0.32 [-0.58, 1.23] | 1.18 [0.71, 2.15] | 0.66 [-0.03, 1.44] |
| Holdout: SPY Sharpe / matched blend Sharpe / excess strategy vs SPY | 0.62 / 0.68 / 0.02 vs 0.40 | 0.62 / 4.30 / 0.67 vs 0.40 | 0.62 / 0.75 / 0.40 vs 0.40 |
| Holdout max drawdown: strategy / SPY | -33.9% / -24.5% | -6.9% / -24.5% | -18.8% / -24.5% |
| Dev Sharpe: lag 0 (not implementable) / lag 2 / cash zero | 0.82 / 0.79 / 0.96 | 0.17 / 0.19 / 0.07 | 0.57 / 0.61 / 0.51 |
| Verdict (protocol item 9, with matched-exposure test) | **inconclusive** | **lags_benchmark** | **lags_benchmark** |

### Stress windows (strategy / SPY / matched blend, drawdown inside the window)

Frozen choice applied to the whole history; 'oos' marks windows inside the walk-forward period.

| Window | vix_term_regime | vix_spike_spy | vix_vrp_spy |
|---|---|---|---|
| 2008-09_2009-03 | -5.6% / -46.4% / -39.0% (in sample) | -39.2% / -46.4% / -4.5% (oos) | -27.2% / -46.4% / -33.4% (oos) |
| 2018-02 | -8.5% / -8.6% / -7.0% (oos) | -4.3% / -8.6% / -0.8% (oos) | -8.6% / -8.6% / -5.9% (oos) |
| 2020-02_2020-04 | -4.8% / -33.7% / -28.1% (oos) | -28.3% / -33.7% / -3.2% (oos) | -33.7% / -33.7% / -24.0% (oos) |
| 2022 | -33.9% / -24.5% / -20.1% (oos) | -3.3% / -24.5% / -2.2% (oos) | -13.6% / -24.5% / -16.9% (oos) |

S2 episode bootstrap (development path): 15 episodes, mean excess return over cash per episode 0.97%, 95% CI [-3.64%, 4.62%], 73% of episodes positive, t 0.44. The daily bootstrap above overstates the information: the episodes are the independent observations.

## 3. Recommendation

**Nothing for the owner to approve.** No overlay passes all six criteria, so all three are reported as no effect and none is proposed for any strategy (the plan: failing any item means no effect). None of the 18 overlay records has verdict `pass`.

See section 4 for the reading of each result and what is unresolved.

<!-- hand-written notes below; kept by the generator -->

## 4. Reading of the results, recommendations and what is unresolved

**Overlays (O1, O2, O3): no effect, none proposed.** All three fail C1, C2, C5 and C6; O3 passes C3 and C4, O1 and O2 fail both.

- **O3 volatility targeting (L = 63) is the closest and still fails.** It cuts the pool's maximum drawdown by 28% (31.7% to 22.7%) in 2010-2021 and by 24% in the 2022-2026 holdout, improves all four stress windows including 2022, and the choice is stable in 12 of 12 folds. It misses C1 by 0.02 (CI lower bound of the Sharpe difference -0.17 against -0.15), costs 3.5 pp of CAGR on the pool (C2 allows 1.5 pp per strategy: only dual_momentum_etf, at 0.7 pp, qualifies, 1 of 6 against the 4 required), and the CI lower bound is worse at double cost (-0.18) and at lag 2 (-0.19). The cost of insurance is real: Sharpe falls in five of six strategies.
- **O1 term structure and O2 VIX percentile do not de-risk when it matters out of sample.** Both fail the 2022 window; O1 does not reduce the holdout drawdown (-25.7% to -26.9%) and its fold choice is unstable (the walk-forward picked th = 0.95 in all 12 folds, while the plateau choice on all development data is th = 1.05 with s = 0.5, so the frozen set was never a walk-forward choice). This matches the plan's prior (Cederburg et al.): the 2008 and 2020 gains are real, but a policy that is chosen in advance does not protect against the slow decline of 2022.
- **meanrev_etf_opt (falsification control):** every overlay lowered its Sharpe (-0.09, -0.16, -0.18) with no drawdown gain, as predicted in the plan.
- **One hint, not a result:** dual_momentum_etf with O3 improves Sharpe by +0.07 (CI -0.10 to +0.23), drawdown 33.7% to 19.3% and the holdout (+0.06, drawdown 25.6% to 21.6%) at a 0.7 pp CAGR cost. It is one cell of 18 after the criteria failed, so it is a hypothesis for a new pre-registration, not a finding.

**Standalone strategies: nothing for Alpaca.**

- **S1 vix_term_regime (verdict inconclusive).** On development data it earns Sharpe 0.97 (CI 0.50 to 1.43) against 0.91 for SPY and 0.92 for the matched-exposure blend, with a maximum drawdown of 12.8% against 33.7%; deflated Sharpe 0.99. But the paired difference to the matched blend is +0.05 (CI -0.39 to +0.50): the data cannot distinguish the signal from simply holding less (81% time in SPY). In the holdout it is worse than both (Sharpe 0.32 against 0.62 for SPY, drawdown 33.9% against 24.5% in 2022, turnover 21 per year, the sum of absolute weight changes); the 2022 failure case named in the plan occurred. Not recommended as a live sleeve; it can stay a research record.
- **S2 vix_spike_spy (lags the benchmark).** In the market 11% of the time with CAGR 0.8% and a drawdown of 39% in 2008 (buying early spikes). Fifteen episodes with a mean excess return of +1.0% over cash per episode, CI -3.6% to +4.6%: no evidence. The holdout Sharpe of 1.18 comes from 5% of days in the market and cash yield; against a matched blend the difference is negative.
- **S3 vix_vrp_spy (lags the benchmark).** Sharpe 0.55 against 0.62 for SPY and 0.65 for the matched blend, deflated Sharpe 0.91, the plateau choice is stable in only 56% of folds.
- **S4 was not run** and stays closed unless the owner asks for a separate pre-registration.

**What I recommend the owner approve** (the overlays are not applied anywhere; nothing here changes `config/strategies.yaml`, the paper book or the dashboard strategies):

1. Close O1, O2, O3 and S2, S3 as "no effect" (their records stay in `history/snapshots/local-2026-12-21/`). No config, paper-book or live change.
2. Keep S1 as a research record only; do not add it to Alpaca. Revisit with the 2027 forward data if wanted.
3. Optional, only if the owner wants: a new pre-registration of O3 (L = 63, a single configuration) on dual_momentum_etf alone, to be judged on data after 2026-12-11 or with a fresh trial budget.
4. Re-run the three overlays once T1's lag-1 base records are merged: `python scripts/research_vix.py o3 dev --base-dir <lag-1 snapshot folder>`, then `final` (the frozen file must be reset for that run).

**Unresolved or limits**

- The base returns are the 14 Dec records, whose signals use data through the close of t (the engine contract), not the lag-1 versions T1 is producing; the overlay lag is lag 1 but the base is not. Base Sharpes will fall a little under lag 1, which would not rescue an overlay but should be re-checked (item 4).
- The overlay is a return-level transformation with cost on |change in m| only; it does not model the share trades of the underlying book (exact up to costs for long-only, fully invested books, as stated).
- The holdout was read once per rule with the frozen choice; for S1 and S2 the final stage was run a second time only to add the excess-of-cash Sharpe column (identical numbers, no design change). The 2022 window and C4 are holdout reads and were judged only after freezing.
- VIX and VIX3M are cash indices published until 16:15 ET: with lag 1 only the previous close is used. Intraday VIX is not in the store, so a same-day signal from 1-minute data was not tested.
- Sharpe in this repo is on total returns, not excess of cash; where a blend holds mostly cash (S2) the matched-exposure comparison on total-return Sharpe is extreme. The excess-of-cash Sharpe is reported next to it for that reason.
- The 18 overlay records and 3 standalone records appear in the site's research desk (all with stage `research`); only the three standalone records have `benchmark: SPY`.
