# Strategies

All strategies share one contract: given prices up to the close of day *t*, return target weights
(fractions of capital, negative = short). The backtester holds those weights over day *t+1* and
charges `cost_bps` on every unit of turnover. Parameters live in `config/strategies.yaml`.

## Verdicts and direction, 22 Dec 2026

A review of all results on 22 Dec 2026 ranked the strategies and the owner set the direction that follows from it.
The full record is `docs/research/department-review-2026-12/DECISION.md`. In short:

- **Most promising:** the diversified premia book (`multi_premium`, `rb_core`) as the modest, uncorrelated part;
  the 15:40 index reversal as the best single rule (mostly market exposure, alpha unproven); the core book as
  equity exposure with smaller drawdowns; Nasdaq-100 momentum as a return-seeking, high-beta book without proven
  skill beyond QQQ plus the momentum factor.
- **Goal (restated by the owner, `DECISION.md` section 9):** strategies that outperform the market; for now a
  momentum strategy with high returns, market exposure accepted and named, with rules that limit drawdowns.
- **Direction:** a two-part book, return-seeking plus uncorrelated. Momentum and technical rules stay open.
  New lines: small-cap quality, futures trend and carry, closed-end fund discounts.
- **Explored and not continued:** option selling, the VIX roll, carry through funds, overnight holding and
  calendar effects.

## Since 23 Dec 2026

Further rules have been tested: the batch of 23 and 24 Dec, pairs in ranges, chart patterns and learned models. None
passed. They are not described here: read `docs/research/next-level/results/<id>/` and the knowledge base. The momentum
and sector-relative records below were run again with the companies that disappeared
(`docs/research/next-level/results/reruns_wave1`, `reruns_wave2`): the momentum records were not flattered from
2016 to 2018 on, the sector rules earn somewhat less. On 31 Dec 2026 seven of them ran on the bought prices with
every company from 1999 and 2007 to 2021 (`reruns_wave3`): both five-name books earned 3 to 4 points a year less to 2016,
within chance, and still more than their funds; cut at 2021 `mom_div` and `sector_rel_high_leaders` lose about 1.5 points.

## Corrected results, 22 Dec 2026

**These figures replace every result quoted further down.** The sections below describe the rules and keep the first results as history: many of
those traded at the closing price that gave the signal, some used settings chosen on the years they were judged on, and their
Sharpe ratios count the T-bill interest or leave it out, depending on the section. Here every strategy trades at a price it could have
had, idle cash earns the T-bill, and the Sharpe ratio (SR) is measured above the T-bill; IR is the information ratio against the
benchmark. No strategy passes. Details and reasons: `docs/research/next-level/corrections.md`; advice per strategy:
`docs/research/next-level/audit/AUDIT.md`.

<!-- T:main -->
| Strategy | Published before | Corrected headline [95%] | At double cost | 2022 on (ORB, qm: 2024 on) | Same-close fill, impossible | Deflated Sharpe | Alpha a year (t) | Total-return Sharpe | Test result | Audit |
|---|---|---|---|---|---|---|---|---|---|---|
| `dual_momentum_etf` | −0.17 (IR) | **−0.29** [−0.95, 0.13] (IR) | −0.30 | −0.30 | −0.22 | 0.00 | 1.9% (0.7) | 0.55 | trails benchmark | improve |
| `meanrev_etf_opt_1540` | new record | **0.80** [0.25, 1.38] (SR) | 0.71 | 0.77 | 1.17 | 0.31 | 1.4% (0.9) | 1.01 | not proven | improve |
| `mom_rot_ndx100` | 0.50 (IR) | **0.42** [−0.08, 0.93] (IR) | 0.37 | 0.56 | 0.48 | 0.15 | 4.3% (0.9) | 1.01 | no edge | improve |
| `mom_rot_sp500` | 0.33 (IR) | **0.25** [−0.16, 0.68] (IR) | 0.21 | 0.53 | 0.28 | 0.12 | 4.7% (1.1) | 0.60 | no edge | improve |
| `portfolio_core` | 0.89 (SR) | **0.99** [0.49, 1.53] (SR) | 0.92 | 0.53 | n/a | 0.53 | 3.6% (1.3) | 1.03 | not proven | improve |
| `mom_rot_sectors` | 0.13 (IR) | **−0.04** [−0.41, 0.35] (IR) | −0.07 | 0.23 | 0.05 | 0.01 | 0.8% (0.2) | 0.45 | trails benchmark | hold |
| `open_eu_orb` | 0.51 (SR) | **0.51** [−0.10, 1.14] (SR) | 0.04 | 0.60 | n/a | 0.00 | 6.3% (1.5) | 0.66 | no edge | hold |
| `orb_dax_futures` | 0.49 (SR) | **0.49** [−0.10, 1.09] (SR) | 0.23 | 0.81 | n/a | 0.00 | 5.5% (1.4) | 0.65 | no edge | hold |
| `pairs_coint` | 0.35 (SR) | **0.03** [−0.32, 0.39] (SR) | −0.19 | n/a | 0.08 | 0.01 | −0.0% (−0.2) | 3.68 | no edge | hold |
| `meanrev_etf_book` (in sample) | 0.59 (SR) | **−0.02** [−0.42, 0.40] (SR) | −0.38 | n/a | 0.53 | 0.03 | −4.4% (−2.0) | 0.10 | loses | retire |
| `meanrev_etf_fresh` | 0.73 (SR) | **−0.00** [−0.38, 0.40] (SR) | −0.29 | n/a | 0.68 | 0.04 | −2.1% (−1.7) | 0.22 | loses | retire |
| `meanrev_etf_opt` | 0.44 (SR) | **0.79** [0.27, 1.33] (SR) | 0.65 | 0.26 | 0.78 | 0.57 | 2.3% (0.9) | 0.84 | not proven | retire |
| `meanrev_index_etf` (in sample) | 0.78 (SR) | **0.30** [−0.05, 0.73] (SR) | 0.11 | n/a | 0.75 | 0.37 | 0.0% (0.0) | 0.45 | no edge | retire |
| `open_us_orb` | −0.28 (SR) | **−0.28** [−1.10, 0.56] (SR) | −0.50 | 0.36 | n/a | 0.00 | −3.4% (−0.6) | −0.13 | loses | retire |
| `pairs_distance` | −0.18 (SR) | **−0.89** [−1.36, −0.53] (SR) | −1.23 | n/a | −0.63 | 0.00 | −0.9% (−5.6) | 1.19 | loses | retire |
| `portfolio_multi` | 1.08 (SR) | **1.15** [0.62, 1.68] (SR) | 0.94 | 0.49 | n/a | 0.73 | 0.5% (2.4) | 1.69 | not proven | retire |
| `pullback_stocks_st` | −0.28 (IR) | **−0.16** [−0.52, 0.20] (IR) | −0.57 | −0.63 | −0.01 | 0.00 | −0.2% (−0.2) | 0.60 | trails benchmark | retire |
| `qm_breakout` | −0.41 (SR) | **−0.33** [−0.80, 0.08] (SR) | −0.45 | 0.32 | n/a | 0.00 | −0.4% (−1.7) | 1.03 | loses | retire |
| `qm_episodic_pivot` | 0.16 (SR) | **−0.21** [−0.70, 0.26] (SR) | −0.31 | −0.43 | 0.05 | 0.00 | −1.3% (−1.3) | 0.10 | loses | retire |
| `qm_parabolic_short` | 0.44 (SR) | **−0.06** [−0.50, 0.33] (SR) | −0.26 | −0.82 | 0.38 | 0.01 | −0.0% (−0.1) | 0.35 | loses | retire |
| `resid_reversal_sp500` | −0.34 (SR) | **−0.49** [−1.29, 0.15] (SR) | −1.30 | n/a | −0.53 | 0.00 | −3.0% (−2.0) | −0.15 | loses | retire |
| `sector_rel_high_leaders` | 0.81 (SR) | **0.75** [0.21, 1.42] (SR) | 0.73 | 0.29 | 0.76 | 0.22 | −1.8% (−1.0) | 0.80 | trails benchmark | retire |
| `sector_rel_resid_mom` | 0.91 (SR) | **0.82** [0.36, 1.41] (SR) | 0.81 | 0.37 | 0.83 | 0.65 | −1.8% (−1.1) | 0.86 | trails benchmark | retire |
| `sector_rel_reversal_conditioned` | −0.02 (SR) | **0.04** [−0.38, 0.40] (SR) | −0.10 | −0.58 | 0.25 | 0.02 | −0.5% (−0.3) | 0.14 | trails benchmark | retire |
| `sector_rel_reversal_event` | −0.27 (SR) | **−0.31** [−0.85, 0.21] (SR) | −0.59 | −0.13 | −0.59 | 0.00 | −0.2% (−0.9) | 0.71 | loses | retire |
| `sector_rel_reversal_monthly` | −0.22 (SR) | **−0.27** [−0.81, 0.26] (SR) | −0.41 | −0.36 | −0.00 | 0.00 | −2.3% (−0.9) | −0.17 | loses | retire |
| `swing_ndx100` | −1.05 (IR) | **−1.04** [−1.49, −0.64] (IR) | −1.06 | −0.40 | n/a | 0.00 | 0.3% (0.2) | 0.38 | trails benchmark | retire |
| `swing_sp500` | −0.55 (IR) | **−0.57** [−1.07, −0.18] (IR) | −0.59 | −0.56 | n/a | 0.00 | −0.4% (−0.5) | 0.31 | trails benchmark | retire |
| `vix_spike_spy` | 0.13 (SR) | **0.06** [−0.22, 0.53] (SR) | 0.04 | 0.67 | 0.10 | 0.01 | −4.1% (−1.8) | 0.15 | trails benchmark | retire |
| `vix_term_regime` | 0.97 (SR) | **0.93** [0.45, 1.38] (SR) | 0.81 | 0.01 | 0.78 | 0.74 | 3.9% (1.5) | 0.97 | not proven | retire |
| `vix_vrp_spy` | 0.55 (SR) | **0.39** [0.02, 0.90] (SR) | 0.38 | 0.39 | 0.44 | 0.16 | −1.4% (−0.7) | 0.46 | trails benchmark | retire |
<!-- /T -->

---

## 1. Pairs trading (`quantdesk/strategies/pairs.py`)

> **Note of 22 Dec 2026.** This section describes the first version of the rule and keeps its first results as history. The classic pairs rule has no corrected record of its own; it was replaced by the discovery versions of section 1b, which did not work either (`pairs_coint` 0.03, `pairs_distance` -0.89), and by `pairs_vecm` (Tier C, `docs/research/next-level/results/pairs_vecm/RESULT.md`). Four pairs designs have now failed. Corrected figures: the table at the top of this file. Advice per strategy: `docs/research/next-level/audit/AUDIT.md`. Entry with what would reopen it: `docs/research/knowledge_base.yaml`.

**Idea.** Two securities driven by the same economics (KO/PEP, XOM/CVX, V/MA, EWA/EWC, HD/LOW)
drift apart temporarily and then converge. Buy the cheap leg, short the rich leg, wait.

**Mechanics.**
1. Hedge ratio β: rolling OLS slope of log(A) on log(B) over `hedge_lookback` (120d).
2. Spread = log(A) − β·log(B); z-score over `z_lookback` (60d).
3. **Cointegration gate:** an Engle-Granger test over `coint_lookback` (252d), refreshed monthly.
   New trades only while p < `coint_pvalue`. This is what separates a pair from two correlated
   stocks.
4. Enter at |z| > 2, exit at |z| < 0.5, stop at |z| > 4 or after `max_hold_days`.
5. Equal capital per pair, legs sized 1 : β, so each pair is roughly market neutral.

**Diagnostics on the dashboard:** current z, β, cointegration p-value, half-life of mean
reversion (from an AR(1) fit on the spread), open position, trade count, P&L per pair, the z-score
chart with entry/exit bands.

**Half-life filter.** The spread's mean-reversion half-life (from an AR(1) / Ornstein-Uhlenbeck fit,
re-estimated monthly) must lie between `min_half_life` and `max_half_life` days. Too fast is noise,
too slow ties up capital beyond the holding limit (Avellaneda & Lee 2010).

**Research basis.** Gatev, Goetzmann & Rouwenhorst (2006, RFS): ~11% a year 1962-2002, the
benchmark study. Do & Faff (2010, FAJ): profits fell after 2002 but survive in turbulent markets
and within industries. Rad, Low & Faff (2016, QF): distance, cointegration and copula methods
compared; cointegration holds up best in volatile periods. Krauss (2017, JES) surveys the field.

**Known weaknesses / next steps.**
- Hand-picked pairs carry hindsight. Next: automated screening within sectors, re-run yearly,
  with out-of-sample evaluation.
- Rolling OLS β lags regime changes. Next: Kalman-filter β.
- Pairs break permanently (mergers, business-model shifts). The stop and the cointegration gate
  limit damage, but do not prevent it.
- On the local store (2006-2026, see 1b) it made 5 round trips in 20 years, Sharpe -0.04: the
  combined entry gate almost never opens. Kept for comparison; 1b replaces it.

---

## 1b. Pairs with discovery (`quantdesk/strategies/pairs_auto.py`)

> **Note of 22 Dec 2026.** This section describes the first version of the rule and keeps its first results as history. Corrected headlines: `pairs_coint` Sharpe 0.03 [-0.32, 0.39], audit advice hold; `pairs_distance` -0.89 [-1.36, -0.53], retire. Where the text below says a variant "stays research", the audit's advice applies instead. Corrected figures: the table at the top of this file. Advice per strategy: `docs/research/next-level/audit/AUDIT.md`. Entry with what would reopen it: `docs/research/knowledge_base.yaml`.

Two configured strategies of the family `pairs_auto`: **`pairs_coint`** (cointegration
selection) and **`pairs_distance`** (the Gatev distance baseline).

**Idea.** Let the data choose the pairs, from information available at the time, and fix
everything about a pair when it is chosen, so the spread can only "revert" when the prices
actually converge. Formation 12 months, trading 6 months (Gatev, Goetzmann & Rouwenhorst
2006).

**Mechanics.**
1. **Schedule.** A new portfolio is formed at every month end (`step_months: 1`, Gatev's
   staggered overlapping portfolios: six live at a time, each with 1/6 of the capital;
   `step_months: 6` = one portfolio at a time). Formation window: the 12 calendar months up to
   the formation date F; trading window: the next 6 months.
2. **Candidates at F.** Local store: point-in-time S&P 500 members on F (raw close ≥ $5, median
   dollar volume ≥ $5M over the window), curated ETFs (config/data.yaml) grouped by the theme
   headers of that list, and share-class twins derived from `extra_tickers` (GOOG/GOOGL,
   BRK-A/BRK-B, ...). Complete price history over the formation window. Stock pairs only
   within a sector (today's iShares classification). Daily Yahoo build and synthetic data: the
   `groups` in config (the tickers the job already downloads), no price or liquidity filter.
3. **Selection, cointegration (`method: coint`).** Per group, a pre-filter on the correlation
   of daily log returns (≥ 0.5, at most 200 pairs per group) keeps the tests tractable (about
   1,900 per date). Engle-Granger on log prices (OLS of the alphabetically first leg on the
   second, ADF with one lagged difference, MacKinnon p-value; matches statsmodels' `coint`),
   then **Benjamini-Hochberg FDR at 5%** across all tests of that date (`selection: tstat` with
   `t_threshold` is the alternative). Survivors need a formation half-life of 2-40 days, a
   hedge ratio β of 0.2-5 and a spread sigma of at least 20 bp per unit of gross (drops index
   trackers whose spread cannot pay for its round trip). Ranked by the t-statistic, top
   `max_pairs`.
4. **Selection, distance (`method: distance`).** Prices normalised to 1 at the start of the
   formation window; pairs ranked by the sum of squared deviations; same sigma floor.
5. **Trading.** Hedge ratio, spread mean and sigma come from the formation window and stay
   fixed. Spread = log A − β log B − α (coint) or A/A_F − B/B_F (distance, mean 0). Enter at
   |z| ≥ `entry_z`, exit when z is back within `exit_z` of the mean, time stop after
   `time_stop_hl_mult` × formation half-life (coint; the distance baseline has none, as in
   Gatev, `max_hold_days` is available), optional `stop_z` (off). A pair that hit a time or z
   stop is not re-opened in the same window. Everything closes at the end of the window; a leg
   without a price closes the pair at the last available price.
6. **Sizing.** Committed capital: each portfolio has `max_pairs` equal slots, unused slots stay
   in cash. A trade puts 2 × slot gross into its legs (1 : β in dollars, 1 : 1 for distance)
   and then holds the shares, so the weights move only with prices. Gross capped at 2.
7. **Speed.** The per-date statistics (candidates, tests, β, sigma, half-life) do not depend on
   the trading parameters and are cached, so a grid over entry, exit, FDR level and slot count
   reuses them. On the local store (946 tickers, 312 formation dates, 2000-2026): about 9 s
   for the first run, then about 0.5 s per parameter set including the backtest.

**Research grid** (`research.grid`). coint: entry_z {1.5, 2, 2.5} × max_pairs {10, 20, 40} ×
fdr_alpha {5%, 10%} × exit_z {0, 0.5} = 36; distance: entry_z × max_pairs × exit_z = 18.

### Results on the local store (run 13 Dec 2026, `history/snapshots/local-2026-12/`)

*Superseded: first results, kept as history. Corrected figures are at the top of this page.*

Yahoo daily data 2000-2026, returns from 2001; walk-forward with an **expanding** training
window (3-year burn-in, 1-year test windows, out of sample 2004-2026), plateau selection,
switch cost scaled by gross. (Table corrected on 22 Dec 2026 to the figures of the record; an earlier
run was quoted before. Both trade at the close that gives the signal, see the top of this page.) Costs 5 bp per unit of turnover and double (10 bp). Deflated
Sharpe counts the grid plus five reported variants (coint 41, distance 23 trials).

| | coint 5 bp | coint 10 bp | distance 5 bp | distance 10 bp | old 5 pairs 5 bp |
|---|---|---|---|---|---|
| Walk-forward OOS Sharpe | **0.35** | 0.14 | −0.18 | −0.51 | −0.04 (2006-26) |
| 95% bootstrap CI | [0.03, 0.67] | | [−0.58, 0.14] | | |
| OOS CAGR | 0.13% | 0.04% | −0.23% | −0.55% | −0.02% |
| Deflated Sharpe (full sample, chosen set) | 0.89 | | 0.37 | | |
| Rolling 3-year training instead | 0.18 [−0.16, 0.56] | −0.02 | −0.31 | −0.62 | |
| Max drawdown (OOS) | −0.9% | | −5.3% | | |
| Average gross exposure | 2% | | 46% | | 0.7% |
| Round trips (chosen set, 2001-26) | 1,909 | | 4,514 | | 5 |
| Win rate (before / after cost) | 56% / 51% | | 57% / 51% | | |
| Average holding | 9 days | | 48 days | | |
| Exits: mean crossing / time stop / window end | 5% / 94% / 1% | | 31% / – / 69% | | |

Chosen set (plateau on the full sample): coint entry 2.5, FDR 10%, 40 slots, exit at the mean;
distance entry 2.5, 20 slots, exit band 0.5. Plateau stability (neighbours' Sharpe / chosen)
0.63 for coint, 0.30 for distance.

Walk-forward OOS Sharpe by period (5 bp; 2001-2003 is burn-in, so the first column is 2004-07):

| | 2001-2007 | 2008-2009 | 2010-2019 | 2020-2026 |
|---|---|---|---|---|
| coint | 0.23 | 0.99 | −0.01 | 0.43 |
| distance | −0.86 | 0.43 | −0.42 | −0.35 |

**FDR survivors per formation date** (coint, from about 1,900 tests): median 11.5, mean 19;
after the half-life, β and sigma filters a median of 3 pairs are tradable. 1-8 per date in
2000-2006, about 47 in 2009, 70-76 in 2020-21, and one extreme: 596 at Feb 2021, whose
formation year holds the COVID crash and rebound. A single common V-shaped swing makes
hundreds of log-price pairs look cointegrated, so the weak-dependence assumption behind
BH fails exactly then.

**Sensitivities** (chosen set, same OOS period, 5 / 10 bp): one portfolio every 6 months 0.38 /
0.25; wide z stop at 4: 0.41 / 0.13; time stop 4 × half-life 0.46 / 0.27; trading one day
after each signal (bid-ask bounce check) 0.32 / 0.07; stock pairs only 0.45 / 0.26. Distance:
without the sigma floor (pure Gatev) 0.50 / −0.63 (ETF-clone pairs earn tiny spreads; cost
doubles kill them), 63-day max hold −0.34 / −0.74, one-day delay −0.55 / −0.93, stocks only
0.05 / −0.15.

**Reading.** The cointegration version earns a positive but small and fragile out-of-sample
Sharpe: significant at 5 bp only under the expanding window, not at 10 bp, not under the
rolling window, and the deflated Sharpe (0.89) is below 0.95. Its profit comes from 2008-09
and 2020-21 (turbulent markets, as Do & Faff found); 2010-2019 is flat. It is economically
tiny as specified: few pairs pass the FDR filter, trades last about 9 days and average gross
exposure is 2%, so CAGR is 0.1% a year on committed capital. 94% of trades end at the time
stop: the formation half-life (selected for speed of reversion) overstates the reversion that
follows. The distance baseline, filled with ETF trackers and twins, loses after costs; its
stock pairs alone earn about +1.6% per trade net, but they are only a tenth of its trades.
Verdict: **not a credible edge after costs**; status stays `research`.

**Known biases (results likely too good).** No delisted stocks: the store covers 47% of
point-in-time S&P 500 members in 2000, 53% in 2001-07, 62% in 2008-09, 74% in 2010-19 and
93% in 2020-26 (the rest are delisted, acquired or renamed). Pairs whose losing leg collapsed
are missing, and a long-loser / short-winner strategy would have held them. Sector map is
today's, not point in time. Yahoo adjusted prices; non-synchronous or stale closes in thinly
traded twins (BRK-A moves ±3-6% against BRK-B for one day and reverses) create profits no one
could trade. Ticker reuse in old membership data. No short-borrow fees, no hard-to-borrow
limits, no interest on cash. Engine costs include the price drift of held legs (3-8% of
turnover): a small cost overstatement. No earnings filter: the store has no earnings calendar,
and a proxy from price gaps would not be sound.

**Research basis.** Gatev, Goetzmann & Rouwenhorst (2006); Do & Faff (2010, 2012); Rad, Low &
Faff (2016); Engle & Granger (1987); Benjamini & Hochberg (1995); Krauss (2017).

---

## 2. Momentum pullback, short-term (`quantdesk/strategies/pullback.py`)

> **Note of 22 Dec 2026.** This section describes the first version of the rule and keeps its first results as history. Corrected headline: `pullback_stocks_st` information ratio -0.16 [-0.52, 0.20] against its benchmark, -0.57 at double cost; audit advice retire. The stage table below is the first one and is out of date; "stays research" no longer holds. Corrected figures: the table at the top of this file. Advice per strategy: `docs/research/next-level/audit/AUDIT.md`. Entry with what would reopen it: `docs/research/knowledge_base.yaml`.

Rebuilt in Dec 2026 (family `trend_pullback`, id `pullback_stocks_st`). The old version (strong
run, one-third retrace, 20/50 MA cross, exit only below the correction low) never sold winners:
on its own list of 60 of today's large caps it made 20 round trips from 2012 to 2026, 10 still
open, median holding 5 years, and more than 100% of its profit came from positions held longer
than a year. It was buy-and-hold of a hindsight list: simply holding the 60 names equally earned
21.9% a year against its 16.0% (SPY 14.1%). Table: `history/snapshots/local-2026-12/
pullback_stocks_st/before.csv`.

**Idea.** A simple, self-made cousin of Qullamaggie-style swing trading: own the market's
leaders, buy them after a pullback that leaves the trend intact, cut trades that do not get going
within days, and let working trades run on a trailing exit.

**Mechanics (decided at the close of day t, filled at the next close, `lag: 1`).**
1. **Leaders.** Eligible stocks are ranked every day against each other on `score` (default
   nearness to the 52-week high; also 12-1 month return, 6-month return or a rank composite).
   The top `top_pct` (20%) above their 200-day average are leaders. The ranking is
   cross-sectional, so in a falling market the leaders are the stocks that hold up best; no
   market uptrend is required.
2. **Pullback.** A closing high inside the last `high_window` (20) days, at least 3 days old,
   and a correction low since then `depth_min`–`depth_max` (2–8) ATR below it. ATR here is the
   20-day mean absolute close-to-close change, so the strategy runs the same on the close-only
   Yahoo feed. Optional filters: no news-like crash day (a fall beyond `shock_atr` ATR on volume
   above `shock_vol` x its 50-day average; off, it did not help), no close below the 200-day
   average (off). Data guards: no |1-day move| over 40% and no spike-and-reverse bar in the past
   year.
3. **Trigger.** The 10-day EMA crosses above the 20-day EMA (`trigger: ema_10_20`) within 10 days
   of the correction low. Alternatives: `ema_10_50`, `reclaim_ema10` (close back above the
   10-day EMA after 2 closes below it), `breakout` (close above the highest close of the last 5
   days), `none` (control).
4. **Exits.** Stop: a close below the correction low. Failure exit: a trade that is not
   *working* (best close since entry less than 1 ATR above the entry) is closed once it has been
   held `fail_days` (5) days and is not above the entry. Working trades are managed only by the
   trailing exit, a close below the 10-day EMA. `max_hold` (120 days) is a backstop.
5. **Portfolio.** 20 slots of 5%, signals ranked by momentum, at most 5 new entries a day.
   Unused slots hold SPY (`idle_asset`), so the book is "market plus stock selection".
   Switchable: market regime filter on entries (SPY above its 200- or 50-day average, SPY 10/20
   EMA, breadth), inverse-volatility sizing, book volatility targeting.

On the local store the universe is point-in-time S&P 500 members with a raw close of at least $5
and a 50-day median dollar volume of at least $10M (`research_data`). The daily Pages build has no
membership file and uses the configured 60-name list (today's large caps, so it inherits the
hindsight bias above; read its numbers as a demo of the rules, not as evidence).

**Dashboard:** watchlist of the leaders with their stage (Not a leader, Near high, Pulling back,
Too deep / news, Signal, Holding), the pullback in ATR against the buy zone, stop distance and
"working" flag for holdings, win rate and holding days of winners and losers, the latest trades
with their exit reason.

**How it was researched** (`scripts/research_pullback.py`, results in
`history/snapshots/local-2026-12/pullback_stocks_st/`). Five design questions were answered one
at a time on 2001-2021 only, judged on the *selection return* (the stock book's net return minus
SPY's return on the capital it occupies) and its information ratio, with a pre-stated rule: adopt
an alternative only if it improves the selection IR on 2001-2021 and on 2010-2021 and beats the
incumbent in at least half of the years. 2022-2026 stayed untouched until the design was frozen
and was then read once. All 58 design variants and the 27-combination final grid (85 trials) are
counted in the deflated Sharpe (`design_trials.csv`).

- **Trigger:** none of the triggers produced a positive selection return. The slow crosses
  looked best mainly because they trade least (10/50 EMA: 4.5% average exposure); 10/20 EMA was
  kept as the owner's choice with more signals. Entries come about 4 ATR above the correction low
  and 1-2% below the prior high. Buying the leaders with no pullback at all (same exits) was the
  worst variant: the fast exits themselves cost about 7% a year per unit invested.
- **Exits:** a 5-day failure rule beat 2 and 3 days; trailing variants, ATR stops, break-even and
  the working threshold made little difference.
- **Filters:** the news-like crash filter did not help (turned off); the 52-week-high score beat
  momentum returns; the data guards helped. **Next-day execution** (`lag: 1`) was adopted for
  realism and was also better, consistent with short-term reversal (Lehmann 1990, Jegadeesh 1990):
  a close-triggered buy after an up day and a close-triggered sell after a down day both trade
  against next-day reversal.
- **Portfolio:** slots, ranking, daily entry caps and inverse-volatility sizing changed little.
  The SPY 200-day regime filter improved the selection IR but failed the yearly-consistency test;
  it is reported as an alternative, not switched on.

*Superseded: first results, kept as history. Corrected figures are at the top of this page.*

**Results (local store, 5 bp per unit of turnover; observed).**

| | 2001-2021 | 2010-2021 | held out 2022-2026 |
|---|---|---|---|
| Strategy with idle SPY: CAGR / excess over SPY | 8.1% / -0.2% | 15.2% / +0.1% | 6.2% / -3.5% |
| Same at 10 bp: excess over SPY | -1.3% | -1.0% | -5.2% |
| Stock book alone (idle cash): CAGR / Sharpe / max DD | 2.1% / 0.44 / -11% | 2.9% / 0.55 / -9% | -0.5% / -0.05 / -9% |
| Top-20 momentum held monthly: excess over SPY | -3.3% | -4.6% | -9.1% |

Walk-forward out of sample (expanding window, 3-year burn-in, 2004-2026, selection on the active
return): information ratio -0.28, 95% bootstrap interval -0.68 to +0.11, at double cost -0.62 (corrected on
22 Dec 2026 to the figures of the record; -0.38 was another selection path); deflated Sharpe of the active return 0.01 with 85 trials.
The total-return Sharpe of the idle-SPY book (0.57 out of sample) is SPY's, not the strategy's.
Trades: about 120 a year, win rate 46%, average win +4.1% (+1.1 R), average loss -2.6% (-0.9 R),
losers held 5.7 days and winners 13.7 days on average, median 6 days, 99th percentile 37 days,
none longer than 70. Average 4.4 positions of 20; no position on 16% of days. In market
drawdowns the idle-SPY book tracks SPY (2022: -16% vs -24%; Q4 2018: -14% vs -19%; 2008: equal);
the stock book alone lost little in every drawdown because it was mostly in cash, and the leaders
lagged SPY by 8 points in the three months after the March 2020 low (Daniel & Moskowitz 2016).

**Verdict: no credible edge after costs.** The trade profile is what was asked for (small, fast
losses; winners held two to three weeks), but the expectancy per trade (+0.06 R) is about the
market's drift over the holding period, and it turned negative in the held-out years. Status
stays `research`.

**Literature.** Jegadeesh & Titman (1993) and George & Hwang (2004) for stage 1; Jegadeesh (1990)
and Lehmann (1990) for short-term reversal (the dip that should bounce, and the reason a
next-day fill helps); Da, Liu & Schaumburg (2014), Bernard & Thomas (1989) and Medhat & Schmeling
(2022) for rejecting news-driven, heavy-volume declines (tested, no help here); Han, Yang & Zhou
(2013) and Han, Zhou & Zhu (2016) for moving-average signals (strongest in volatile,
information-uncertain stocks, not S&P 500 large caps); Barroso & Santa-Clara (2015) and Daniel &
Moskowitz (2016) for volatility scaling and momentum crashes; Sullivan, Timmermann & White (1999)
for data snooping. Links in the module's `REFERENCES`.

**Known biases.** Survivorship: the share of point-in-time S&P 500 members with prices in the
store is about 47% in 2000, 53% in 2001-07, 62% in 2008-09, 74% in 2010-19 and 93% in 2020-26, so
pre-2010 results (and downturn results) are indicative only and likely flattered. Ticker reuse
and renames in the membership file. Fills at the close after the signal, costs only per unit of
turnover, no cash yield. Re-run after a data repair with
`python scripts/research_pullback.py design` and `python scripts/research_pullback.py report`.

---|---|---|---|---|
| `pullback_stocks_st` (short-term) | 60 US large caps | ≥ 20% in 12 m | 33–80% | 20 over 50 |

**Dashboard:** a watchlist of every asset with its stage (No trend → No pullback → Armed →
Crossed → Holding, or Too deep), its pullback inside the buy zone, the stop distance for open
positions, and the latest trades. The win rate counts open trades at the last close, because a
stop-only exit closes mainly the losers while the winners keep running.

**Research basis.** Jegadeesh & Titman (1993) for 3-12 month winners continuing; Moskowitz, Ooi &
Pedersen (2012) for time-series momentum across asset classes; George & Hwang (2004): nearness to
the 52-week high predicts returns; Brock, Lakonishok & LeBaron (1992) for MA crossover rules;
Sullivan, Timmermann & White (1999) for why rule variants must be tested for data snooping.

**Known weaknesses.** The stock universe is today's large caps, so the backtest carries
survivorship bias (yesterday's losers that dropped out are missing). Crossover signals lag, and
the correction-low stop can sit far below price after a long run.

---

## 3. Opening strategies (`quantdesk/strategies/opening.py`)

> **Note of 22 Dec 2026.** This section describes the first version of the rule and keeps its first results as history. Corrected headlines: `open_us_orb` Sharpe -0.28, retire; `open_eu_orb` 0.51 [-0.10, 1.14] and 0.04 at double cost, hold; `orb_dax_futures` 0.49 [-0.10, 1.09] and 0.23 at double cost, hold. The review of 22 Dec judged the DAX rule not tradable on present evidence (CFD quotes, break-even 4.3 points a round trip). Corrected figures: the table at the top of this file. Advice per strategy: `docs/research/next-level/audit/AUDIT.md`. Entry with what would reopen it: `docs/research/knowledge_base.yaml`.

Intraday strategies, flat every night. They return daily P&L directly instead of weights (their
own fill simulation). Sessions in exchange-local time: US 09:30–16:00 New York, Europe
09:00–17:30 Berlin, so daylight-saving shifts between the two do not move either rule (the US
open falls into the DAX afternoon at 15:30 Berlin, 14:30 in the 2-3 weeks a year when the
clocks differ).

### Opening range breakout (`mode: orb`)

**Rule.** The first `or_minutes` define the range (high, low) and the bias (range candle up =
long, down = short, unchanged = no trade). `entry`: `open` = market order at the open of the
first bar after the range in the bias direction (Zarattini & Aziz 2023), `break` = stop order at
the range high or low in the bias direction (Zarattini, Barbon & Aziz 2024), `either` = stop
orders on both sides, no bias. Stop: `stop_atr` × 14-session ATR from the fill, or `null` = the
opposite side of the range. `exit`: `eod` (last bar's close), `target` (`target_r` × initial
risk) or `trail` (stop trails `trail_atr` × ATR behind the best close). Switches: `gap_min_atr`
(|overnight gap| ≥ x ATR), `rvol_min` (range volume / its 14-session average, US only),
`atr_rank_min` (ATR/price percentile over 252 sessions), `side`. `sizing`: `unit` (one
unlevered position) or `risk` (`risk_pct` = 1% of equity to the stop, at most `max_leverage` =
4x, the papers' sizing).

**Fill model** (`simulate`, checked bar by bar against an independent loop in
`tests/test_opening.py` and on 17,000 real day-variants): on the local store fills are simulated
on 1-minute bars and the range is the 5/15/30/60-minute candle; on Yahoo the same code runs on
5-minute bars. Range and bias use only the range's bars; ATR, gap, regime and relative-volume
averages use prior sessions only. A stop entry fills at the level or at the open of a bar that
gaps through it; a stop loss at the stop or the gap-through open. A touch of the stop in the
entry bar counts as stopped (order inside a bar is unknown); stop and target in one bar = stop;
no target fill in the entry bar and no price improvement on targets; a trailing stop for bar t
uses closes up to t-1. Days with data holes (missing range bars, session ending early, < 90% of
bars) are skipped and counted (QQQ 4, SPY 4, DAX 45 of 2,752 / 2,752 / 3,345 sessions); US half
days are traded and exit at 12:59.

**Costs** (`costs`, per side, price units, all × `cost_mult`): half the quoted spread on every
fill, `slip_market` on market orders (open entry, close exit), `slip_stop` on stop orders
(breakout entries, stop losses), `commission`. QQQ/SPY: spread $0.01 (QQQ's usual quote),
$0.005 / $0.01 slippage, $0.0035 commission (IBKR fixed) = about $0.03 per share round trip.
DAX: the data is the Dukascopy Germany 40 CFD bid, so the trade is a CFD: 1.5-point spread (IG
lists 1.2 in core hours, 1.4-1.5 in other regions; the FDAX/FDXM future is cheaper: 1 tick plus
about 0.1-0.2 points commission), 0.5 / 1.0 point slippage, no commission = about 3 points round
trip (1.5 bp at 20,000). Every result is shown at this base cost and at double cost, with the
break-even cost and cost as a share of the initial risk (R). Tight stops make cost large in R:
the paper rule's median risk is $0.43 per QQQ share, so $0.03 is 0.07R (mean 0.12R).

**Research** (`scripts/orb_research.py dev | final`, grid in `research.local`, results in
`history/snapshots/local-2026-12/open_us_orb/` and `open_eu_orb/`). Development sample
QQQ/SPY Jan 2016–Dec 2023 (Alpaca SIP 1-minute), DAX Oct 2013–Dec 2023; held-out
2024-01-01–2026-12-11, read once after the design was frozen in the config. Grid: range
{5, 15, 30, 60} × entry {open, break, either} × stop {range, 0.05, 0.10, 0.25, 0.5 ATR} × exit
{eod, 10R target, 0.5-ATR trail} = 180; the 60-minute range and the 0.5 ATR stop were added after
a first development pass picked the edge of the 108-set grid (counted). Filters and sides are
on/off switches on the chosen set. Trials counted for the deflated Sharpe: 185 (US), 184 (DAX).
Walk-forward: rolling 3-year training, 1-year tests, plateau selection, no switch cost (flat
every night). SPY runs the same procedure as a robustness check, not a separate fit.

**Replication of Zarattini & Aziz (2023)** (checked on SSRN 4416622 summaries: enter at 09:35 in
the first candle's direction, stop at its other end, 10R or the close, 1% risk, 4x cap,
$0.0005/share commission, no spread or slippage, 1 Jan 2016–17 Feb 2023; +676% vs +169% buy and
hold, 24% hit rate, +0.13R per trade). Ours, same period and costs, risk-sized: **+603%**, CAGR
31.5%, hit rate 24.1%, +0.18R gross, Sharpe 1.09 [0.42, 1.70], max drawdown −23%, average
leverage 3.5x (cap binding on 60% of trades). The gross result replicates. With our base costs:
Sharpe 0.61 [−0.09, 1.24], +162%; double cost 0.12. After the paper (18 Feb 2023–Dec 2026, the
true out-of-sample): Sharpe 0.52 [−0.45, 1.39] at the paper's costs, 0.31 [−0.68, 1.21] at ours,
gross +0.10R per trade. Break-even cost $0.075 per share round trip (3.7 bp).

*Superseded: first results, kept as history. Corrected figures are at the top of this page.*

**Results** (Sharpe with stationary-bootstrap 95% interval; unit = unlevered, risk = 1% / 4x).

| | QQQ | SPY | DAX CFD |
|---|---|---|---|
| Walk-forward OOS (dev) unit, base cost | −0.28 [−1.10, 0.56] | −0.04 [−0.86, 0.85] | 0.51 [−0.10, 1.14], P(≤0) 0.05 |
| same, double cost | −0.18 | −0.24 | −0.16 |
| same, risk-sized base / double | 0.33 [−0.51, 1.05] / 0.01 | 0.51 [−0.35, 1.32] / 0.42 | −0.13 / −0.49 |
| OOS CAGR / max DD (unit, base) | −4.2% / −38% | −1.1% / −22% | 5.3% / −22% |
| OOS CAGR / max DD (risk, base) | 5.3% / −28% | 8.7% / −35% | −3.2% / −38% |
| First pass (108 sets), unit / risk | 0.57 / 0.50 | 0.27 / 0.58 | 0.32 / 0.26 |
| Deflated Sharpe, cross-trial / null variance | 0.001 / 0.24 | 0.000 / 0.09 | 0.000 / 0.03 |
| Chosen set (plateau, dev) | 30 min, open, 0.5 ATR, 10R (≈ close) | 5 min, open, 0.5 ATR, trail | 60 min, either, 0.5 ATR, trail |
| its dev Sharpe unit base / double | 0.72 [0.11, 1.31] / 0.47 | 0.50 [−0.01, 1.01] / 0.25 | 0.26 [−0.15, 0.66] / −0.38 |
| trades a year, win rate | 249, 49% | 247, 44% | 243, 43% |
| avg win / loss, gross per trade | +0.85R / −0.72R, +0.063R | +0.84R / −0.60R, +0.051R | +0.77R / −0.56R, +0.055R |
| cost per trade (mean, median), break-even | 0.023R, 0.015R, 3.8x base | 0.021R, 0.016R, 3.0x | 0.041R, 0.038R, 1.4x |
| Plateau stability (neighbours / chosen) | 0.76 | 0.68 | 0.79 |
| **Holdout 2024–Dec 2026**, chosen set, unit | 0.21 [−0.90, 1.22] | 0.44 [−0.62, 1.56] | 0.41 [−0.76, 1.46] |
| holdout, double cost / risk-sized | 0.11 / 0.33 | 0.29 / 0.35 | −0.01 / 0.41 |
| holdout, walk-forward continued, unit | 0.36 [−0.77, 1.42] | −0.05 | 0.60 [−0.59, 1.62] (double −0.07) |
| holdout by year (chosen, unit) | 2024 0.5, 2025 0.8, 2026 −0.8 | −0.2, 1.0, 0.3 | −0.9, 0.9, 0.8 |
| Paper rule in the holdout, risk base | 0.30 [−0.79, 1.28] | | |

**Research questions** (walk-forward restricted to one value, unit sizing, base cost, dev OOS):
1. *Range length.* QQQ 5 / 15 / 30 / 60 min: −0.52, 0.17, 0.58, 0.93 [0.21, 1.59]; SPY 0.29,
   0.38, −0.14, 0.23; DAX 0.36, −0.09, 0.05, 0.00. Full-sample averages are flat. The longer
   range only helps on QQQ, one of 16 restricted views: not evidence.
2. *Direction.* Entering at the end of the range in the first candle's direction ranks first on
   every instrument (plateau means QQQ 0.31 vs 0.12 break vs −0.17 either; DAX −0.16 vs −0.38 vs
   −0.42), but no walk-forward difference is significant.
3. *Stop.* 0.05 ATR loses everywhere (means −1.0 to −1.4: cost is 0.1-0.3R a trade); 0.25-0.5
   ATR or the range's other side are the better region. Tight stops are a cost trap, not an edge.
4. *Exit.* Close, 10R target and trailing stop are indistinguishable (QQQ 0.26 / 0.28 / 0.31);
   with wide stops the 10R target is never reached.
5. *Filters* (on the chosen set, two-column walk-forward vs always off): QQQ gap 0.61 vs 0.63,
   ATR regime 0.46, relative volume never selected (fixed on 0.18 vs 0.63: a busy opening
   **hurts** the index ETF, unlike the stocks-in-play result). The gap filter helped SPY (0.77 vs
   0.37) but not QQQ or the DAX (0.07 vs 0.24): inconsistent, so nothing was adopted. Day of the
   week was not tested (no prior reason).
6. *Long vs short.* The long side carries the result (QQQ dev OOS period long-only 0.83, short
   0.08; holdout long 0.56, short −0.33): mostly the equity drift, not the breakout.

**Verdict: no credible out-of-sample edge after costs on QQQ, SPY or the DAX.** The published
QQQ rule replicates gross on its own period, but costs that the paper left out take about two
thirds of its return, and after publication its Sharpe is 0.3-0.5 with intervals wide across
zero. Walk-forward results change sign with a one-step change of the grid, the chosen
parameters move between folds, no deflated Sharpe is near 0.95, and no holdout interval excludes
zero. Status stays `research`; live params are the development-sample plateau choice.

**Known biases.** US bars are SIP consolidated trade prints, not executable quotes, and the
16:00 closing auction is missing (the close exit uses the 15:59 bar). The DAX series is a
broker CFD bid quote, not the Xetra index or the future; its volume is a broker figure (no
volume filter on the DAX). No market impact, partial fills or queue position. Skipped data-hole
days are chosen with the whole day's data. The 2024 paper's details (10% ATR stop, all-stock
Sharpe 0.48) are from our earlier notes; its PDF could not be read here.

**Stocks in play (Zarattini, Barbon & Aziz 2024: top 20 by opening relative volume, Sharpe 2.81
net, 2016-2023) is not tested.** It needs 1-minute bars (or at least the first 5-minute bar's
volume plus a 1-minute path for the day's top 20) for all ~7,000 US stocks from 2016 including
delisted ones, the 14-session average opening volume per stock, and point-in-time price, volume
and ATR filters. With Alpaca SIP that is roughly 7,000 × 130 months ≈ 1 million monthly
requests (about 280 hours at 1 s each) and on the order of 100+ GB; a cheaper route is daily
opening-volume screening first, then 1-minute bars only for each day's candidates. Survivorship
needs a vendor with delisted symbols (Polygon, Norgate, Bloomberg).

**References.** Zarattini & Aziz (2023), SSRN 4416622; Zarattini, Barbon & Aziz (2024), SSRN
4729284; Crabel (1990).

### Follow-up 14 Dec 2026: the DAX rule at futures costs (`orb_dax_futures`)

*Superseded: first results, kept as history. Corrected figures are at the top of this page.*

Question: does the DAX result change sign with the cheaper instrument? Same data, same grid
(180 sets), same walk-forward; only the cost model changes
(`python scripts/orb_research.py final --only open_eu_orb --cost-scenario futures`, record built
by `python scripts/research_meanrev_ext.py dax`, results in
`history/snapshots/local-2026-12-14/orb_dax_futures/`). No new parameter search.

*Cost assumption (checked against Eurex pages found by search, 14 Dec 2026).* FDXM (Mini-DAX
future): EUR 5 per index point, minimum price change 1 point = EUR 5, trading 01:00-22:00 CET
(Eurex contract specifications and DAX factsheet). Eurex order-book fee from 1 Jan 2026 about
EUR 0.18-0.30 per contract and side (circular 094/25; the table layout could not be read
unambiguously). The broker's fee was not verified from a broker page; EUR 1.25 per side (0.25
point) is an assumption. Scenario `futures`: 1 tick of spread (half crossed per fill), no extra
slippage, 0.25 point commission = **1.5 points per round trip** (CFD: 3.2 measured). Scenario
`futures_slip` adds 0.5 point of slippage on stop orders (2.2 points). Both also at double.

Observed (Sharpe, unit sizing, development Oct 2013-2023 walk-forward out of sample; interval =
stationary bootstrap):

| | CFD (yesterday) | futures 1.5 pt | futures + stop slippage 2.2 pt |
|---|---|---|---|
| Walk-forward, base cost | 0.51 [-0.10, 1.14] | 0.49 [-0.10, 1.09] | 0.68 [0.09, 1.29] |
| Walk-forward path at double cost | -0.16 (re-selected) | 0.23 | 0.16 (re-selected) |
| Yesterday's fixed set (60 min, either, 0.5 ATR, trail), development | 0.26 [-0.15, 0.66] | 0.60 [0.20, 1.01] | 0.46 [0.06, 0.86] |
| same, double cost | -0.38 | 0.31 [-0.10, 0.71] | 0.02 |
| same, break-even cost multiple | 1.4x | 3.0x | 2.0x |
| Holdout 2024-Dec 2026, fixed set / walk-forward | 0.41 / 0.60 | 0.64 / 0.81 | 0.54 / 0.73 |

The walk-forward path barely moves although the cost is halved, because every fold re-selects from
a noisy grid (9-10 distinct sets in 16 folds); the fixed set gains 0.34. Gross (zero cost) the
walk-forward Sharpe is only 0.84: at most this strategy has a modest raw edge. Deflated Sharpe
with 364 trials (184 + the grid re-run at new costs): 0.05. The 2024-2026 holdout was read
yesterday; this is its second read (costs only), so it counts as confirmation of nothing.

*What this means (inference).* At futures costs the sign at base cost is no longer in doubt for
the fixed set (interval above zero in development), and it survives double cost with an interval
that touches zero. But the walk-forward interval still includes zero, the deflated Sharpe is
near zero, and the realised futures cost depends on the broker, on the stop-order slippage of a
trailing rule, and on the points above, none of which this data measures. Verdict stays
`inconclusive`.

*The data is not the future.* The series is the Dukascopy Germany 40 CFD bid quote. The future
trades at a basis to the index (financing less dividends, converging to zero at the quarterly
expiry, with a roll), has its own session from 01:00 CET so the 09:00 Xetra opening range is
not the future's opening range (the overnight move is already priced in the future before 09:00),
and has its own spread and depth. A real test needs FDXM 1-minute bars (Eurex, or a broker
export) with the roll handled. The result above is the CFD's price path at the future's cost, an
upper-bound-style approximation, not a test of the future.

---

## 3b. Qullamaggie swing setups (`quantdesk/strategies/qullamaggie.py`)

> **Note of 22 Dec 2026.** This section describes the first version of the rule and keeps its first results as history. The first results below filled at the close that gave the signal and paid nothing on idle cash. The corrected records trade a day later and idle cash earns the T-bill. Corrected headlines: `qm_breakout` -0.33, `qm_episodic_pivot` -0.21, `qm_parabolic_short` -0.06; audit advice retire for all three. Corrected figures: the table at the top of this file. Advice per strategy: `docs/research/next-level/audit/AUDIT.md`. Entry with what would reopen it: `docs/research/knowledge_base.yaml`.

Family `qullamaggie`, three strategies: **`qm_breakout`**, **`qm_episodic_pivot`** and
**`qm_parabolic_short`**, each evaluated and judged on its own. A daily-bar approximation of
Kristjan Kullamägi's swing setups ("My 3 timeless setups that have made me tens of millions",
qullamaggie.com, 2021, and his FAQ; both checked 13 Dec 2026).

**Why this family.** The rebuilt momentum pullback (section 2) found no edge in S&P 500 large
caps and pointed at two leads: moving-average timing pays mainly in volatile, smaller stocks
(Han, Yang & Zhou 2013), and buying at the close after an up day fights short-term reversal.
This family trades volatile small and mid caps and enters with a buy-stop above a prior high,
with a hard stop at the entry day's low.

**What comes from his site, what is ours.**

| | His rule (site) | Our daily-bar version / our parameter |
|---|---|---|
| Leaders | top 1-2% by 1, 3 or 6-month return | cross-sectional percentile among eligible stocks every day, `top_pct` 2%, any of 21/63/126 days |
| Prior move | 30-100%+ within 1-3 months | pivot ≥ 30% above the lowest low of the last 63 days |
| Consolidation | 2 weeks to 2 months, higher lows, tightening, surfing the rising 10/20-day | highest high of the last 40 days set ≥ 10 days ago; lowest low since then ≤ 3 ADR below it and in the older half of the base; close within 1 ADR of the high, above a rising 20-day average |
| Entry | opening-range high (1/5/60-minute) | buy-stop at the consolidation high for the next day, fill at max(open, trigger) |
| EP | gap ≥ 10% on heavy volume, best if no rally in 3-6 months, entry at the opening-range high | gap ≥ 10% (open / prior close), volume ≥ **3x** 50-day average (ours), ≤ +30% over the prior 126 days (ours, adopted), entry at the **gap day's close** (proxy, see below) |
| Stop | low of the day, not wider than the ADR | see fill model; skip if wider than 1 ADR; a stop closer than 0.25 ADR is widened to 0.25 ADR (ours) |
| Exits | sell 1/3-1/2 after 3-5 days, stop to break-even, trail on the first close below the 10/20-day; EP has no partial rule | partial third at the close of day 3, break-even stop, first close below the 10-day average exits at the next open; EP: trail only |
| Parabolic short | +50-100% (large caps) / +300-1000% (small caps), 3-5+ up days, short the opening-range low or first red 5-minute candle, stop at the high of the day, cover at the 10/20-day | +50% if 50-day dollar volume ≥ $250M (our size proxy, no market caps in the store) else +300% from the 20-day low, ≥ 3 up closes in a row; short the close of the first down day, stop at its high, cover with a limit at the 10-day average |
| Sizing | risk mostly 0.3-0.5% (rarely > 1%), positions generally 5-25% | 0.5% risk, position cap 20%, gross ≤ 100%, ≤ 10 positions |
| Universe | none stated | raw close ≥ $5, 50-day average dollar volume ≥ $5M ($20M for the EP, adopted), ADR% ≥ 5, common stocks only: **all ours** |
| Market filter | none stated | QQQ 10-day above 20-day, both rising (secondary sources): tested, off |

**Fill model** (`simulate`, an event-driven loop over candidate events; signals are a
vectorised scan over all stocks; about 2-5 s per variant on 5,886 stocks x 27 years).
Orders are placed after the close of day t for day t+1. A buy-stop fills at max(open, trigger)
if the high reaches the trigger, otherwise not; if the open gaps so far above the trigger that
the stop would be wider than 1 ADR, the order is cancelled at the open. **The entry-day stop:**
his stop is the low of the day *at the moment of the fill*, which daily bars cannot show. The
default stand-in is the prior day's low during the entry day, switching to the entry day's own
low from the next day; a bar that touches both trigger and stop counts as stopped (at the
stop). Alternatives tested: 1 ADR below the fill, and an "oracle" that uses the entry day's
final low and never stops out on the entry day (look-ahead, reported only as an upper bound).
Stops fill at the stop or at the open when the open gaps through. The EP and the parabolic short
enter at the close (a market-on-close order placed minutes before the close, when the gap and
nearly all the day's volume are known), so their stop (that day's low / high) is exact. Exits on
a close below the average are executed at the next open. Equity is marked to the close every
day; returns go to `StrategyOutput.returns`, the `weights` are end-of-day position weights for
display only. Orders of one day are filled in priority order (momentum percentile; EPs by
volume ratio) until capacity runs out, not in time order. Idle cash earns nothing; the reports
also show the book with idle capital in SPY.

**Costs** (per fill, all x `cost_mult`; double cost = 2x everything). Half spread =
max(half a cent on the raw price, 10 bp x (dollar volume / $10M)^-0.5), clipped to 1-50 bp:
about 10 bp a side at $10M a day, 3 bp at $100M, 1 bp at $1B. The shape follows the evidence
that spreads fall steeply with liquidity (e.g. Corwin & Schultz 2012); the level is our
assumption. Stop orders slip a further 3% of the ADR (about 18 bp at ADR 6%), market and close
orders 2 bp. Commission IBKR fixed ($0.005 a share, min $1, max 1% of value) on a $100,000
account. Check: on breakout signal days the median Corwin-Schultz two-day estimate is a 1.4%
full spread against our model's 0.15%; that estimator reads intraday volatility as spread and is
known to be biased upward for volatile stocks, so it is an upper bound, but it says our base
cost may be low; the double-cost results matter. Typical round trip: 0.1-0.2R of cost.
Parabolic short: borrow 30% a year on the short notional (punitive for most names, cheap for
true hard-to-borrow ones), sensitivity 10% and 100%. **Borrow availability is not modelled:
the hardest-to-borrow parabolic names may not have been shortable at all.**

**Data guards** (`guards`). Bars with zero volume or an inconsistent range are dropped (850,510
ticker-days, almost all zero-volume days of illiquid names); a ticker is locked for 60 days after
an unconfirmed jump (|move| > 50% on volume below 2x its average, the shape of a missed split
adjustment) or a spike-and-reverse print (known the next day). Signals removed by the locks:
breakout 53 of 8,220 signal-days, EP 202 of 7,229, parabolic 191 of 3,251. A random sample of 12
of the 40 best trades per setup was checked by hand against the raw bars (adjusted and raw
close, volume): all were real moves (earnings gaps such as BBY Aug 2015, MELI May 2020, REGN Jan
2012, SMCI Jul 2022; meme and momentum spikes such as KODK Sep 2020, AI May 2023, ASST May 2025),
with raw/adjusted ratios consistent with later splits; no bad print was found among them.

### Research (`scripts/research_qullamaggie.py`, results in `history/snapshots/local-2026-12/qm_*/`)

*Superseded: first results, kept as history. Corrected figures are at the top of this page.*

Universe: every common stock in the local store (5,886 tickers, 2000-2026), point-in-time
filters. Development window 2001-2023; **held out 2024-01-01 to 2026-12-11**, read once after
the design was frozen in the config. Design questions were answered one at a time on the
development window; the pre-stated rule adopts an alternative only if it raises the selection
information ratio (book minus SPY on the capital it occupies) on 2001-2023 and on 2010-2023 and
beats the incumbent in at least half of the years. After a first pass showed that this rule
rewards trading less when a book loses (it adopted a 2-trade variant), two conditions were
added before continuing: the net expectancy per trade must rise and at least max(100, half the
incumbent's) trades must remain. All runs are counted. The breakout consolidation was also
redefined after a first pass (a fixed 10/20/40-day window whose depth included the lows of the
prior advance, so only 10-day "bases" ever qualified); both first-pass rounds are counted.
Final grids (walk-forward with an expanding window, 3-year burn-in, 1-year folds, plateau
selection, switch cost scaled by gross): breakout base_min {5, 10} x depth {2, 3, 4, 5 ADR} x
trail {10, 20} = 16; EP volume {2, 3, 5}x x trail {10, 20} x prior-rally cap {0, 30%, 100%} = 18;
parabolic small-cap move {200, 300, 400%} x up days {3, 4, 5} x large-cap move {50, 100%} = 18.
Trials counted for the deflated Sharpe (distinct variants): **breakout 113, EP 39, parabolic
short 29**. Re-run: `python scripts/research_qullamaggie.py design` and `... report` (`diag`
for the survivorship and guard diagnostics, `inspect` prints bars of top trades to the console).

**Design answers (development window, observed).**
- *Setups.* Breakout alone vs both: "both" is dominated by the EP's volume of trades and was
  worse (selection IR -0.45 vs -0.10); breakout and EP are reported separately.
- *Universe thresholds (ours).* Breakout: none passed the rule. A $20M dollar-volume floor
  looked better on 40 trades; ADR cutoffs of 3-4% raised IR and expectancy slightly but beat
  the 5% cutoff in under half the years; 8% was worse (-0.31R). Results vary smoothly, no
  spike. EP: the $20M floor
  was adopted (IR -0.03 vs -0.12, expectancy +0.07R vs +0.05R); $10 minimum price was similar.
- *Momentum window.* 1, 3, 6 months alone and top 1/5/10%: none adopted; wider slices trade
  more and lose more (top 10%: -0.16R).
- *Consolidation.* Minimum age 5 days: 478 trades at -0.25R; 20 days: 1 trade. Depth 2 / 4 ADR,
  10/50-day averages, no higher-low rule, a contraction filter, a 50% prior move: none better.
  Under the first (fixed-window) definition the breakout traded 300-830 times at -0.17R to
  +0.02R net (gross -0.06R to +0.13R): no version of the setup had a positive net edge.
- *Exits.* 20-day trail, no partial, partial after 5 days, half instead of a third, no
  break-even: all within 0.05R of each other on 95 trades; none adopted. EP: the 20-day trail
  raised expectancy from +0.07R to +0.27R but beat the 10-day in only 39% of years (not adopted;
  it is in the final grid).
- *Entry-day stop.* 1 ADR stand-in: -0.25R; oracle (look-ahead): -0.13R on 187 trades. The
  stand-in matters for trade count more than for the sign. In the first-pass breakout the oracle
  lifted expectancy from +0.02R to +0.41R: much of whatever edge the setup has lies in intraday
  information daily bars do not contain.
- *EP entry proxy.* Gap-day close -0.08R vs next-day buy-stop above the gap-day high -0.20R
  (107 trades) vs next open -0.12R (first question, before the later choices); close kept.
- *Market filter (QQQ 10/20).* Breakout: better IR and expectancy (-0.04R) but only 52 trades
  in 23 years (fails the trade floor). EP: lower IR. Not adopted for any setup.
- *Parabolic short.* +100% / +200% small-cap thresholds traded more and earned less; 5 up days
  and a +100% large-cap threshold looked better (+0.36R, +0.54R) but on too few trades to pass
  the rule; low-break entry -0.13R; covering at the 20-day average -0.05R.

### Results (local store; observed)

*Superseded: first results, kept as history. Corrected figures are at the top of this page.*

| | Breakout | Episodic pivot | Parabolic short |
|---|---|---|---|
| Walk-forward OOS Sharpe 2004-2023 (95% CI) | **-0.41** [-0.87, -0.01] | **0.16** [-0.28, 0.56] | **0.44** [0.06, 0.70] |
| same at double cost | -0.45 | 0.02 | 0.30 [-0.14, 0.58] |
| Walk-forward OOS IR vs SPY (selection) | -0.39 [-0.78, -0.05] | 0.19 [-0.23, 0.54] | 0.44 (overlay on SPY) |
| Deflated Sharpe (chosen set, dev) / trials | 0.00 / 113 | 0.16 / 39 | 0.24 / 29 |
| Chosen set dev 2001-2023: CAGR / Sharpe / max DD | -0.2% / -0.11 / -5% | 0.7% / 0.11 / -33% | 0.7% / 0.14 / -25% |
| same at double cost: CAGR / Sharpe | -0.4% / -0.25 | -1.1% / -0.03 | -0.9% / -0.12 |
| Alpha / beta vs SPY (dev) | -0.2% / 0.01 | 0.2% / 0.13 | 1.3% / -0.05 |
| Idle capital in SPY: excess CAGR over SPY, dev | -0.2% | -1.0% | +0.9% (SPY + shorts) |
| Share of years beating SPY (idle in SPY), dev | 26% | 30% | 57% |
| Average gross exposure / days flat (dev) | 0.5% / 94% | 14% / 57% | 2.5% / 87% |
| Trades per year (dev) | 4 | 43 | 29 |
| Win rate | 32% | 25% | 45% |
| Average win / loss | +1.07R / -0.65R | +4.0R / -1.25R | +1.64R / -1.23R |
| Expectancy net (gross) | -0.10R (0.00R) | +0.07R (+0.19R) | +0.08R (+0.20R) |
| Without the best 10 trades | -0.39R | -0.16R | -0.03R |
| Top 5% of trades / total net profit | n/a (loss) | 958% | 348% |
| Holding: median / winners / losers (days) | 2 / 9.1 / 1.7 | 2 / 12.9 / 2.1 | 1 / 2.6 / 1.7 |
| 2001-2007 / 2008-09 / 2010-19 / 2020-23 Sharpe | -0.70 / -1.53 / 0.14 / -0.15 | -0.59 / -0.25 / 0.44 / 0.25 | 0.07 / 0.52 / 0.39 / 0.11 |
| **Held out 2024-2026**: Sharpe (95% CI) | -0.63 [-2.07, 0.55] | -0.57 [-1.82, 0.47] | **-1.39 [-2.46, -0.45]** |
| held out: CAGR / max DD / expectancy | -1.5% / -6% / -0.30R | -11.9% / -42% / -0.18R | -19.3% / -54% / -0.22R |
| held out, double cost: CAGR | -2.0% | -17.3% | -27.9% |
| held out, idle in SPY: CAGR (SPY 15.6%) | 14.0% | -6.7% | -6.4% |
| Walk-forward continued into 2024-26: Sharpe | 0.21 | -0.41 | -0.17 |

Baselines on the same universe (dev 2001-2023, SPY 7.8% CAGR, Sharpe 0.48): equal weight of the
eligible universe (price, dollar volume, ADR ≥ 5%) 1.1% CAGR, Sharpe 0.22, max drawdown -75%;
top-10 momentum held monthly in it -7.1% CAGR, max drawdown -95% (held out: -52% a year); the
momentum pullback snapshot (S&P 500) -0.2% excess over SPY on 2001-2021. Volatile small-cap
leaders, held without a setup, lose badly even in a survivor-only store.

In the market drawdowns (2000-02, 2007-09, 2011, 2015-16, Q4 2018, Feb-Mar 2020, 2022, Aug-Oct
2023, Feb-Apr 2025) the breakout and parabolic books were almost flat (-5% to +3.5%) because they
were mostly in cash; the EP lost up to 13% (Feb-Apr 2025 at 27% exposure, SPY -19%). With idle
capital in SPY all three track SPY within about 1-7 points.

**Verdict, per setup.**
- **Breakout: no edge.** Negative out of sample (interval excludes zero on the wrong side),
  negative in the held-out years, negative gross of costs. On daily bars the setup is rare (4
  trades a year) once the stop must fit inside one ADR, and its result depends on the intraday
  stop that daily bars cannot show. Because survivorship flatters a long book, a negative answer
  here is informative.
- **Episodic pivot: no credible edge.** A small positive development result (+0.07R net,
  Sharpe 0.11-0.16, intervals wide across zero, deflated Sharpe 0.16), carried by a handful of
  outliers (the best 10 trades are more than the total), gone at double cost, and clearly
  negative in the held-out years, the period with the least survivorship bias.
- **Parabolic short: no credible edge.** The development walk-forward was positive at base cost
  (0.44, interval above zero) but the deflated Sharpe is 0.24, double cost removes significance,
  100% borrow turns it negative, and the held-out years lost 19% a year with an interval below
  zero. Its sample is also almost entirely 2020 onward (6 trades a year before 2020, 100-200
  after), a survivorship signature: earlier pump-and-dumps that collapsed and delisted are
  missing. Status of all three stays `research`.

**Survivorship diagnostics.** Of the tickers with prices in year Y (1,702 in 2000, 4,885 in
2023), none are gone one, three or five years later through 2011, and at most 4 in any later
year (0.0-0.14% within five years); only 6 of 5,886 stock tickers end before the store's last
date. In reality a material share of small listed companies disappears every year (failures,
mergers, delistings; Shumway 1997 documents the large negative delisting returns that such
data omits). The store is therefore survivor-only, and the bias is strongest in the early years
and for exactly the small, volatile names this family trades. Inference: long results here are
an upper bound; the breakout's and the EP's held-out losses are the most trustworthy numbers in
this section. For the short side the sign of the bias is unknown (collapsed names would have
been winning shorts, bought-out names losing ones).

**Known biases.** Survivorship (above); intraday entry and stop approximated (the oracle
sensitivity shows how much this can matter); spread model not measured (Corwin-Schultz suggests
it may be low for these names); no borrow availability; dollar volume understated by the
dividend factor; size proxy for the parabolic thresholds is dollar volume, not market cap; trade
counts rise with the store's coverage (more young listings after 2020), so recent years weigh
more in trade statistics. **What would make the answer trustworthy:** a survivorship-free daily
history with delisting returns (CRSP, Norgate, Polygon with delisted symbols), 1- or 5-minute
bars around each signal for the opening-range entry and the true low of day, and historical
borrow availability and fees for the short.

**References.** Kullamägi (2021, site and FAQ); Jegadeesh & Titman (1993); George & Hwang
(2004); Han, Yang & Zhou (2013); Bernard & Thomas (1989); Gervais, Kaniel & Mingelgrin (2001);
Bali, Cakici & Whitelaw (2011); D'Avolio (2002); Shumway (1997); Corwin & Schultz (2012); Bailey &
López de Prado (2014). Links in the module's `REFERENCES`.

---

## 3c. Mean reversion A: next-day reversal in index ETFs (`quantdesk/strategies/meanrev_index.py`)

> **Note of 22 Dec 2026.** This section describes the first version of the rule and keeps its first results as history. The first results below filled at the close that gave the signal, which cannot be traded. Corrected headlines: `meanrev_index_etf` 0.30 (in sample), `meanrev_etf_fresh` -0.00, `meanrev_etf_book` -0.02, `meanrev_etf_opt` 0.79 [0.27, 1.33] at lag 1: audit advice retire for all four. The tradable form is `meanrev_etf_opt_1540` (decision at 15:40, Sharpe 0.80 [0.25, 1.38], advice improve). The exit variant called "the most promising change" below was judged on same-close fills; "stays research" no longer holds. The review found 96% of the 15:40 rule's alpha in 2020 and 2022. Corrected figures: the table at the top of this file. Advice per strategy: `docs/research/next-level/audit/AUDIT.md`. Entry with what would reopen it: `docs/research/knowledge_base.yaml`.

Family `meanrev_index`, id `meanrev_index_etf`. Pre-registered on 13 Dec 2026: rules,
thresholds and pass/fail criteria were fixed before any result was computed, with no
parameter search. Reproduce with `python scripts/research_meanrev.py index` (about 10 s).
Results are in `history/snapshots/local-2026-12/meanrev_index_etf/`.
The daily dashboard build loads closes only, so it runs A2 (RSI(2)). A1 and A4 need
highs and lows; without them they hold nothing and the Signals tab says "needs OHLC".

**Idea.** Since about 2000, index returns have been negatively autocorrelated. Baltussen, van
Bekkum & Da (2019) link this to the growth of indexing. Buying an index ETF after a weak close
should earn a premium on the next day. The risk is that a long-only "buy weakness" rule only
earns the equity premium on volatile days. So the baselines decide the result, not the
headline Sharpe.

**Rules** (SPY, QQQ, IWM, DIA; equal capital of 1/4 per ETF, gross at most 1; decided and
filled at the close of day t, held over t+1):
- **A1** IBS = (close − low) / (high − low) < 0.2: long for the next session. The position
  is closed at the next close unless IBS is again below 0.2.
- **A2** (Connors & Alvarez 2009, a practitioner book): long when RSI(2) < 10 (Wilder) and
  the close is above its 200-day average. Exit when the close is above its 5-day average.
- **A3** (after Baltussen et al.): weight = −sign(sum of the last 5 daily returns), long or
  short, always invested.
- **A4** A1 scaled by VIX / its 252-day median, capped at 2 (after Nagel 2012), then cut to
  gross 1.

**Cost model.** 2 bp per side for SPY, QQQ and DIA, 4 bp for IWM, charged on turnover, and
the same at double. The engine pays nothing on idle cash. The research adds the T-bill rate
(FRED DTB3) on 1 − gross held and reports both versions. The criteria use returns net of
costs, with cash, in excess of the T-bill rate.

**Execution checks.** (1) *15:50 signal*: on SPY and QQQ 1-minute bars from 2016, the signal
uses the 15:50 price and the day's high and low up to 15:50 (RSI and averages with today's
close replaced by that price; VIX at the previous close). The fill is the 15:59 bar's close,
dividend-adjusted with the daily close / close_raw ratio. (2) *Next open*: the order is
filled at the next day's open. The old position earns the overnight move, the new one the
session.

**Pre-registered pass criteria** (2008-2026; all must hold for at least one variant):
1. Alpha against SPY (Newey-West) has t > 2.
2. The block-bootstrap 95% interval of the alpha lies above 0.
3. The deflated Sharpe is at least 0.95, with 12 trials: the 4 rules, their 4 next-open
   executions and 4 for the surveyor's earlier unvalidated look at this data.
4. The alpha is positive in both 2008-2016 and 2017-2026.
5. The strategy beats the 95th percentile of 1,000 random-entry schedules on both Sharpe and
   mean return. Each schedule has the same trades per ETF, holding lengths, signs and sizes,
   placed at random dates.
6. The 15:50-signal Sharpe is at least 70% of the close-signal Sharpe on the same 2016-2026
   sample, and positive. The 70% figure was defined before any result, borrowing B's skip
   threshold.
7. At double cost, the alpha still has t > 2.

### Results (local store, run 13 Dec 2026; observed)

*Superseded: first results, kept as history. Corrected figures are at the top of this page.*

2008-2026, base cost unless stated. Sharpe values have stationary-bootstrap 95% intervals.
"Excess" means with cash at the T-bill rate, minus the T-bill rate. Alpha is annualised,
on excess returns.

| | A1 IBS | A2 RSI(2) | A3 5-day L/S | A4 IBS × VIX |
|---|---|---|---|---|
| Sharpe, no cash | **0.78** [0.47, 1.08] | 0.52 [0.15, 0.96] | 0.07 [−0.24, 0.36] | 0.68 [0.41, 0.96] |
| Sharpe, excess with cash | 0.75 [0.44, 1.05] | 0.49 [0.13, 0.94] | −0.01 [−0.33, 0.28] | 0.66 [0.38, 0.94] |
| Alpha vs SPY (NW t) | 4.3% (2.24) | 1.8% (1.53) | −2.8% (−0.75) | 3.7% (1.79) |
| Alpha bootstrap 95% | [0.3%, 9.3%] | [−0.5%, 3.7%] | [−8.7%, 3.1%] | [−0.1%, 8.3%] |
| Beta to SPY | 0.29 | 0.12 | 0.25 | 0.33 |
| CAGR no cash / with cash | 7.5% / 8.7% | 3.1% / 4.4% | −0.4% / −0.4% | 7.1% / 8.3% |
| Max drawdown (with cash) | −13% | −15% | −48% | −18% |
| Average exposure | 19% | 12% | 100% | 19% |
| Turnover a year | 76× | 16× | 100× | 78× |
| Trades a year (all ETFs) | 152 | 33 | 200 | 152 |
| Gross / net per trade | +0.25% / +0.20% | +0.43% / +0.38% | +0.08% / +0.03% | +0.25% / +0.20% |
| Break-even cost per side | 12.6 bp (5.0× base) | 22 bp (9.0×) | 3.8 bp (1.5×) | 12.1 bp (4.8×) |
| Double cost: Sharpe no cash, alpha t | 0.59, **1.25** | 0.46, 1.19 | −0.07, −1.43 | 0.50, 0.82 |
| Deflated Sharpe (12 trials) | 0.952 | 0.66 | 0.04 | 0.88 |
| Alpha 2008-16 / 2017-26 (t) | 7.2% (2.5) / 1.8% (0.7) | 2.1% / 1.4% | 1.8% / −7.2% | 6.1% (2.0) / 1.4% (0.5) |
| Exposure-matched buy-and-hold: CAGR with cash | 3.5% | 2.8% | 11.1% | 3.5% |
| Strategy minus that baseline (NW t) | +5.3% a year (2.7) | +1.7% (1.6) | −11.4% (−2.2) | +5.0% (2.4) |
| Random entries: 95th pct Sharpe, strategy's rank | 0.39, 100th | 0.58, 91st | −0.01, 98th | 0.40, 99.9th |
| 15:50 test, SPY+QQQ 2016-26: close → 15:50 Sharpe | 0.89 → 0.75 (84%) | 0.65 → 0.56 (87%) | 0.02 → 0.08 | 0.83 → 0.78 (94%) |
| Next open: excess Sharpe, alpha t (base / double) | 0.59, 1.54 / 0.40, 0.42 | 0.47, 1.41 / 0.41, 1.07 | 0.19, 0.27 / 0.05 | 0.55, 1.32 / 0.37, 0.24 |
| **Criteria met** | 6 of 7 (fails 7) | 2 of 7 | 2 of 7 | 4 of 7 |

For context, SPY's excess Sharpe over 2008-2026 was 0.54 (CAGR 10.6%). Buy-and-hold of the
four ETFs has an excess Sharpe of 0.55 at any exposure. The 15:50 and close signals agree
on 91% of days for A1 and A4, and on 98% for A2 and A3.

Sharpe by period (no cash, base cost):

| | 2000-2007 | 2008-2009 | 2010-2019 | 2020-2026 |
|---|---|---|---|---|
| A1 | 0.66 | 1.37 | 0.57 | 0.81 |
| A2 | 0.72 | 0.96 | 0.34 | 0.75 |
| A3 | 0.15 | 0.05 | 0.06 | 0.10 |
| A4 | 0.62 | 1.01 | 0.58 | 0.72 |
| SPY | 0.18 | −0.15 | 0.93 | 0.73 |

**Verdict: FAIL.** No variant meets every criterion. A1 comes closest. It beats exposure-matched
buy-and-hold by 5.3% a year (t 2.7) and every random-entry schedule, keeps 84% of its Sharpe
with a 15:50 signal, and reaches a deflated Sharpe of 0.952. But at double cost its alpha
t-statistic falls to 1.25, and its 2017-2026 alpha is small (1.8% a year, t 0.7). Next-open
execution loses about a quarter of the Sharpe. The VIX scaling (A4) did not help. The
Baltussen-style long-short rule (A3) earns nothing after costs: the long-short version has no
edge. Status stays `research`.

*Inference, not a criterion:* A1 looks like a real but modest conditional premium for buying
weakness. It is concentrated in 2008-2016 and in turbulent years, and its size is close to
plausible retail costs. The pre-registered costs (2 bp per side) are above SPY's quoted
half-spread, so real costs may be lower. Whether A1 survives depends mainly on the cost of
trading at the close, which this data cannot measure.

**Known biases.** A1 and A4 signal and fill at the same close (a real order must be sent
before the close; test 6 measures this on 2016-2026 only). The highs and lows are Yahoo
adjusted daily bars. Early IWM bars have IBS exactly 0 or 1 on 5-8% of days in 2000-2007,
against below 2% later, which suggests poor early high/low data. Daily IBS matches IBS from
1-minute bars closely in 2016-2026 (correlation 0.993). There is no market impact. The 15:59
bar stands in for the closing auction. Index ETFs have no survivorship problem.

**References.** Baltussen, van Bekkum & Da (2019, JFE), "Indexing and stock market serial
dependence around the world"; Nagel (2012, RFS), "Evaporating liquidity"; Connors & Alvarez
(2009), *Short Term Trading Strategies That Work* (practitioner, no peer-reviewed test).
Links in the module's `REFERENCES`.

### Follow-up 14 Dec 2026: ETFs never used, optimisation, one book

*Superseded: first results, kept as history. Corrected figures are at the top of this page.*

Criteria, universes, grid and sizing were written to `config/research/meanrev_ext.yaml` before
any result for the new ETFs, the grid or the book was computed (timestamp 2026-12-14T08:41Z).
Code: `scripts/research_meanrev_ext.py fresh | opt | book` (about 25 s together; additions
`ibs_positions`, `regime_gate`, `hold_state`, `risk_weights` in `meanrev_index.py`). Records in
`history/snapshots/local-2026-12-14/meanrev_etf_{fresh,opt,book}/`. Trials: yesterday's 12, plus
1 (rule on new ETFs, 13), plus 60 grid variants (72), plus 2 for the book (15 for the book).

**A1: the unchanged rule on 22 ETFs it was never fitted to** (9 SPDR sectors, EWJ, EWG, EWU,
EWZ, FXI, EFA, EEM, TLT, IEF, LQD, HYG, GLD, SLV; 2008-2026, equal slot 1/22, 2 bp per side and
4 bp for EWU, EWG, EWJ, IEF, HYG, which had under USD 100m median daily volume in 2008-2012).
Observed: net Sharpe 0.73 [0.36, 1.06], alpha vs SPY +2.4% a year (t 1.96, interval -0.2% to
+5.6%), exposure 20%. Pre-registered criteria, 4 of 8 met:

| criterion | value | |
|---|---|---|
| alpha t > 2 | 1.96 | fail |
| alpha bootstrap interval above 0 | [-0.2%, +5.6%] | fail |
| deflated Sharpe >= 0.95 (13 trials) | 0.90 | fail |
| alpha positive in 2008-2016 and 2017-2026 | +4.4% / +0.7% | pass (second half t 0.49) |
| beats random entries (95th percentile) | rank 100% / 100% | pass |
| alpha t > 2 at double cost | 0.37 | fail |
| beats exposure-matched buy-and-hold | Sharpe 0.68 vs 0.44 | pass |
| mean net per trade > 0 in 2 of 3 groups | sectors +15 bp, countries +19 bp, bonds/commodities -1.4 bp | pass |

By group (book Sharpe, alpha t): sectors 0.73 (1.90), countries 0.76 (2.38), bonds and
commodities -0.13 (-1.13). By ETF the equity ETFs are positive (XLK, FXI, EEM, EWJ best, 25-32 bp
per trade) and the bond ETFs IEF, HYG and SLV negative. The 15:50 check could not be run (no
1-minute bars). Verdict: `inconclusive`. Inference: the effect is real in the sense that it
shows up in equity ETFs the rule was not fitted to, with the same sign and about the same
size, and it is absent in bonds and gold; it is not strong enough to meet the criteria written
for the original four. Caveat: same calendar period as the development sample, so this is
out of sample across instruments, not across time. The edge also fades: second-half alpha is
small in both samples.

**A2: parameter optimisation on SPY, QQQ, IWM, DIA** (grid: IBS threshold {0.1, 0.15, 0.2,
0.25, 0.3} x exit {next close, close above the prior high, IBS > 0.5, up to 3 days} x regime
{none, SPY above its 200-day mean, VIX above its 1-year median} = 60; walk-forward expanding
from a 3-year start, 1-year folds, plateau selection; development 2008-2021, holdout
2022-2026). Observed:

- Walk-forward out of sample, development 2011-2021 (headline, days with oos 1 and holdout 0): net
  Sharpe **0.80** [0.31, 1.24], alpha vs SPY +2.2% (t 0.87, interval -2.2% to +7.2%), 0.64 at
  double cost (alpha t 0.36), deflated Sharpe 0.92 with 72 trials. The unchanged rule over the
  same days: 0.61. The same walk-forward path continued through the holdout 2022-Dec 2026 (each
  fold trained on earlier data only): 0.98 [0.19, 1.81], alpha +5.9% (t 2.05).
- It picked the same set in 14 of 16 folds: IBS < 0.15, exit when IBS > 0.5, no regime filter.
  Both regime filters were never selected. The gain comes from the exit (holding longer
  after deep dips cut turnover from 74 to 52 a year, in units of capital), not from the
  threshold.
- In-sample optimum (IBS < 0.2, IBS > 0.5, no filter): 1.03 in 2008-2021, **0.70** in the
  holdout 2022-2026 (gap -0.33). Plateau choice on the development period (0.15, IBS > 0.5): 1.02 then 0.87. Unchanged rule: 0.83 then
  0.63. Mean train Sharpe per fold 1.09 against test 0.99. The mean of all 60 variants is 0.73
  in development and 0.72 in the holdout, so the grid as a whole has no decay; selection
  within it adds about 0.15-0.25.
- 15:50 signal on SPY and QQQ 2016-2026, fill at the 15:59 bar: survival 0.84 (unchanged), 0.89
  (plateau choice), 0.89 (in-sample best); all pass the 70% rule.
- Overfitting inference: the walk-forward gain over the original rule is 0.19 Sharpe in development, with
  intervals that overlap, one grid of 60 related variants and one exit rule doing the work.
  It is suggestive, not proven; development alpha vs SPY is far below t 2 and the double-cost alpha
  is not significant. Verdict `no_edge` on the development days (the holdout path looks better,
  but is one 5-year read).

**A3: one risk-sized book** (unchanged rule, original four plus the 16 equity ETFs of the two
groups with positive mean per trade; each signal sized to 0.25% daily volatility of NAV,
60-day vol, cap 0.5 per ETF, gross at most 1, cash at the T-bill). Observed: 20 ETFs, average
exposure 43% (gross at the cap on 28% of days), net Sharpe 0.59 [0.20, 0.94], CAGR with cash
7.5%, max drawdown -19%, alpha vs SPY +2.2% (t 0.97), -0.99 at double cost, break-even 6.2 bp per
side, turnover 187 per year. It beats random entries but not by a margin that survives
costs: sector ETFs are mostly SPY beta (beta 0.41 vs 0.29 for the four ETFs), so alpha per unit
of risk is lower, and the book trades more (turnover 187 a year), so costs take more. The A2 final
variant on the same book: 0.72, alpha t 1.46. The groups were chosen on the same 2008-2026
results (no clean out-of-sample). Verdict `no_edge` against SPY, status stays `research`.

**Overall (inference).** Rule A1 is probably a real, equity-specific, shrinking effect, but
as a stand-alone strategy it still does not clear alpha t > 2 net of realistic cost; the
walk-forward exit variant (IBS > 0.5) is the most promising change and needs data it has not
seen. More ETFs in one book do not help.

---

## 3d. Mean reversion B: weekly residual reversal in S&P 500 stocks (`quantdesk/strategies/residual_reversal.py`)

> **Note of 22 Dec 2026.** This section describes the first version of the rule and keeps its first results as history. The first results below filled at the signal's close and paid nothing on idle cash; the corrected record trades a day later and idle cash earns the T-bill. Corrected headline: `resid_reversal_sp500` Sharpe -0.49 [-1.29, 0.15], -1.30 at double cost; audit advice retire, not "stays research". Corrected figures: the table at the top of this file. Advice per strategy: `docs/research/next-level/audit/AUDIT.md`. Entry with what would reopen it: `docs/research/knowledge_base.yaml`.

Family `residual_reversal`, id `resid_reversal_sp500`. Pre-registered on 13 Dec 2026, with no
parameter search. Reproduce with `python scripts/research_meanrev.py stocks` (about 1 min).
Results are in `history/snapshots/local-2026-12/resid_reversal_sp500/`.
The daily build runs B1 on the configured 60 large caps (today's list, hindsight, demo
only) with the sector ETFs it downloads. It has no opening prices, so the gap screen is
off, and no membership or liquidity filter applies.

**Idea.** Stocks whose returns over a week were unusually low *relative to the market and
their sector* tend to bounce. The reason is that the move was likely a liquidity shock, not
news (Blitz, Huij, Lansdorp & Verbeek 2013; Dai, Medhat, Novy-Marx & Rizova 2024). Raw
short-term reversal has almost vanished, and turnover is high. The deciding question is
whether the residual version clears costs.

**Mechanics** (everything at the close of t uses data up to t):
1. **Universe.** Point-in-time S&P 500 members with a raw close above $5 and a 60-day median
   dollar volume above $20M. Primary evaluation is 2012-2026, with 2010-2011 as warm-up.
2. **Sector ETF.** At each month end, each stock gets the SPDR sector ETF whose regression on
   SPY plus that ETF has the highest R² over the previous 252 days. This replaces today's
   (not point-in-time) sector labels. The choice is used from the next day. An ETF needs a
   full window to qualify (XLRE from late 2016, XLC from mid 2019). A stock needs a year of
   history.
3. **Residual.** The day-t return minus the fitted value (intercept, SPY, sector ETF) of an
   OLS over the 60 days ending at t−1. The residual is therefore out of sample.
4. **Signal.** The sum of the last 5 residuals divided by the 60-day residual standard
   deviation.
5. **News screen.** A crude stand-in for an earnings calendar, which the store does not have:
   a stock gets no new entry if any day in t−5..t had an overnight gap larger than 3 × its
   60-day daily volatility. Results are reported with and without it.
6. **Portfolio.** Five overlapping tranches. Tranche *i* mod 5 is re-formed on day *i*: long
   the bottom decile and short the top decile, equal weight, 0.5 gross per side, 1/5 of the
   capital. A buy/hold band keeps a name while it stays in the extreme quintile. Between
   re-formations a tranche holds its shares and lets the weights drift. Daily rebalancing to
   constant weights would itself be a free reversal trade.
7. **Variants.** B1 is as above. B2 scales the tranche gross by VIX / its 1-year median,
   capped at 2. B3 holds the long side only, hedged with short SPY × the long basket's
   trailing 60-day beta (what a small account can do). B4 is the same book on the raw 5-day
   return: the naive baseline. The bid-ask bounce check ranks on the signal of t−1.

**Cost model.** 5 bp per side on all turnover, plus 50 bp a year borrow on every short
position (the SPY hedge included). Everything is also run at 10 bp. There is no cash yield;
the book is dollar-neutral.

**Pre-registered pass criteria** (B1, out of sample 2012-2026; all must hold):
1. Net Sharpe at least 0.5 at 5 bp.
2. Net Sharpe above 0 at 10 bp.
3. Bootstrap 95% lower bound above 0.
4. Deflated Sharpe at least 0.95, with 10 trials: B1-B4 with and without the gap screen, plus
   B1 and B4 with the skip.
5. Sharpe excluding 2020 at least 0.3.
6. B1 beats B4, with a paired-bootstrap interval of the Sharpe difference that excludes zero.
7. The skip result is at least 70% of the no-skip result.

### Results (local store, run 13 Dec 2026; observed)

*Superseded: first results, kept as history. Corrected figures are at the top of this page.*

The store state was 6,149 daily files, membership file sha256 `8e189cf5…`, and
`config/ticker_changes.yaml` sha256 `239d31ad…`. The ticker-rename repair was in progress, so
the universe can shift slightly on a rerun. 768 member tickers have prices. Eligible names at
mid-year were 110 in 2000, 295 in 2009, 348 in 2012 and 480 in 2024. Figures are for
2012-2026 at 5 bp unless stated.

| | B1 residual | B2 × VIX | B3 long + SPY hedge | B4 raw 5-day |
|---|---|---|---|---|
| Net Sharpe [95% CI] | **−0.34** [−1.05, 0.27] | −0.03 [−0.86, 0.55] | −0.30 [−0.81, 0.15] | 0.10 [−0.37, 0.54] |
| Net Sharpe at 10 bp | −1.11 | −0.56 | −0.84 | −0.34 |
| Alpha vs SPY (NW t), beta | −2.5% (−1.6), 0.05 | −1.4% (−0.5), 0.08 | −1.7% (−1.5), 0.03 | −1.3% (−0.6), 0.15 |
| CAGR / max drawdown | −1.9% / −35% | −0.6% / −44% | −1.3% / −26% | +0.5% / −32% |
| Gross exposure / turnover a year | 0.97 / 83× | 1.02 / 88× | 0.98 / 45× | 0.94 / 80× |
| Positions opened a year, average days held | 17,600, 6.2 | 17,600, 6.2 | 8,700, 6.2 | 17,000, 6.5 |
| Gross / net per position | +0.05% / −0.05% | +0.05% / −0.05% | +0.41% / +0.31% (long leg, before hedge) | +0.12% / +0.01% |
| Gross return / costs / borrow a year | 2.6% / 4.1% / 0.2% | 4.4% / 4.4% / 0.3% | 1.3% / 2.3% / 0.2% | 5.1% / 4.0% / 0.2% |
| Break-even cost per side | 2.8 bp | 4.7 bp | 2.3 bp | 6.1 bp |
| Deflated Sharpe (10 trials) | 0.01 | 0.11 | 0.01 | 0.23 |
| Sharpe excluding 2020 | −0.76 | −0.61 | −0.44 | −0.04 |
| Without gap screen | −0.45 | −0.09 | −0.34 | 0.06 |
| One-day skip | −0.33 | | | −0.10 |

Sharpe by period at 5 bp. The pre-2010 columns are flagged: survivorship-biased. In this run
62% of members had prices in 2000, 68% in 2006 and 73% in 2009, against 98% in 2024.

| | 2000-2007 ⚠ | 2008-2009 ⚠ | 2010-2019 | 2020-2026 |
|---|---|---|---|---|
| B1 | 0.30 | 0.14 | −0.75 | −0.09 |
| B2 | 0.42 | 0.48 | −0.54 | 0.21 |
| B3 | 0.57 | 0.80 | −0.48 | −0.17 |
| B4 | 1.15 | 0.79 | 0.02 | 0.26 |

**Criteria (B1):**
1. Sharpe at 5 bp −0.34: fail.
2. Sharpe at 10 bp −1.11: fail.
3. Bootstrap lower bound −1.05: fail.
4. Deflated Sharpe 0.01: fail.
5. Sharpe excluding 2020 −0.76: fail.
6. B1 − B4 Sharpe −0.44 [−0.94, −0.09]: fail. The residual version is *significantly worse*
   than raw reversal.
7. Skip ratio undefined, because B1's Sharpe is not positive: fail.

**Verdict: FAIL**, clearly. Weekly gross spreads are far below costs: B1 earns about 2.6% a
year gross against 4.1% of trading costs, and break-even is 2.8 bp per side. The decile spread
of the forward 5-day return was 9 bp a week for the residual signal against 18 bp for the raw
signal (2012-2026, eligible names). Removing the sector and market component removed more
signal than noise in these large caps. 2020 alone made +16% for B1. The other fourteen years
of 2012-2026 together lost 43%, and 2008-09 made +2% net. The gap screen excluded 3% of
candidate name-days and raised Sharpe by about 0.1 throughout. That is a small effect, and
the screen is a crude proxy. VIX scaling (B2) helps, which matches Nagel's liquidity story,
but it stays below zero. The hedged long-only version (B3) fails like B1. The book is
market-neutral in practice (beta 0.05) and sector-neutral (average net weight per sector ETF
group within ±0.3%). Today's pairs result (`pairs_coint`, walk-forward OOS Sharpe 0.23 over
2012-2026) is better than any B variant but also fails. The correlation with B1 is 0.17.
Status stays `research`.

*Inference:* the published residual edge (Blitz et al., 1990-2008) and the industry-relative
edge (Dai et al., 58 bp a month gross, May 2001-2021) do not carry over to a weekly,
equal-weighted, S&P 500-only book after 2012 at realistic costs. Dai et al. form portfolios
monthly, value-weighted, across all stocks, and remove earnings-announcement returns using
actual dates. This test has none of that.

**Known biases.** Survivorship: no delisted stocks, and before 2010 the losers that collapsed
are missing (the long side would have bought them). The gap screen is not an earnings
filter. There is ticker reuse in the membership file. Shorts are assumed always borrowable at
50 bp, with no recalls. Fills are at the signal close, with no impact. The sector ETF choice
by R² sometimes gives unexpected labels (over the last year AAPL and HD fit XLP better than
XLK/XLY, because SPY already holds their own weight). This is part of the pre-registered
definition, not tuned.

**References.** Blitz, Huij, Lansdorp & Verbeek (2013, J. Financial Markets), "Short-term
residual reversal"; Dai, Medhat, Novy-Marx & Rizova (2024, FAJ), "Reversals and the returns to
liquidity provision" (headline numbers checked in the PDF: IRRX 58 bp/month, t 3.29, against
REV 18 bp, t 0.62, May 2001-Dec 2021, value-weighted, monthly); Nagel (2012, RFS); Novy-Marx &
Velikov (2016, RFS), "A taxonomy of anomalies and their trading costs". Links in the module's
`REFERENCES`.

---

## 3e. Momentum swing on index leaders (`quantdesk/swing.py`, research only)

> **Note of 22 Dec 2026.** This section describes the first version of the rule and keeps its first results as history. Corrected headlines: `swing_ndx100` information ratio -1.04 [-1.49, -0.64], `swing_sp500` -0.57 [-1.07, -0.18]; audit advice retire for both. Corrected figures: the table at the top of this file. Advice per strategy: `docs/research/next-level/audit/AUDIT.md`. Entry with what would reopen it: `docs/research/knowledge_base.yaml`.

Family `momentum_swing`, records `swing_ndx100` (benchmark QQQ) and `swing_sp500` (SPY), run 14 Dec 2026.
Not registered as a strategy. The fair version of the owner's idea after sections 2 and 3b failed on
the wrong ground: stop-order entries (not a close after an up day) on momentum leaders among large,
liquid, point-in-time index members (Nasdaq-100 from 2007-02-01, the first date with a logged
membership; S&P 500 from 2000), tested against the index and against the equal-weight holding of the
same members.

**Mechanics** (decided at the close of t, acting from the open of t+1; `config/research/momentum_swing.yaml`).
Leaders: members with raw close of at least $5 and 50-day dollar volume of at least $20M, top 20% of an
average rank of 6-1 and 12-1 month return and 52-week-high proximity, close above a rising 50-day
average that is above the 200-day, 3- and 6-month return above the benchmark's. Setups: S1 buy-stop above
the 20- or 50-day high (optionally after a tight 10-day base), S2 leader closing below its 10-day EMA after
a run, buy-stop above that day's high, S3 inside day or NR7, S4 gap of 3% and 1.5 ATR on twice the average
volume, buy-stop above the gap-day high for 3 days. Fill at max(open, trigger); a bar touching trigger and
stop counts as stopped; gaps through the stop fill at the open. Stop: the higher of the setup low and 2.5 ATR
below the fill, at least 1 ATR away; failure exit if below +0.5R at the close of day N; chandelier (3 ATR
below the highest close) or 20-day EMA trail; optional half off at 2R with break-even; 120-day backstop.
Sizing 0.75% of equity at risk, 20% position cap, 8 positions, 100% gross, priority by momentum rank.
Costs 5 bp a side plus 5 bp on stop entries and stop exits; double cost reported. Idle cash earns the
T-bill rate in `ret`; the variant with idle cash in the benchmark is the "selection return".

**Method.** `scripts/research_momentum_swing.py design|final|inspect <universe>`. Design questions were
answered one at a time on the development period (to 2021-12-31): an alternative is adopted only if the
selection information ratio rises over the full period and over 2010-2021, the net expectancy rises, at
least 100 trades remain and it beats the incumbent in half the years (20 variants per universe). Then an 81-combination grid
(volume multiple 1.5/2/3, failure day 3/5/8, top share 10/20/30%, stop 2/2.5/3.5 ATR), walk-forward with an
expanding window, 1-year test folds and plateau selection on the selection return. Trials counted: 101 per universe
(20 design + 81 grid; the controls are reported, not counted). The holdout 2022-01-01 to 2026-12-11 was read
with the frozen parameters. Disclosure: the first run of `final` for the S&P 500 read the holdout while I was
testing the code path; the design and the grid were not changed afterwards (later runs repeat the same
frozen parameters), but the S&P 500 holdout is not a pristine single read.

**Design answers (development period, observed).**
- *Setups.* S1, S2, S3 and their combination lose to the benchmark in the capital they occupy in both
  universes (selection IR S&P 500 -0.9 to -1.4, Nasdaq-100 -0.3 to -0.8); S1 is invested 60-85% of the time
  with turnover of about 20 times a year and costs of about 4.7% a year. Only S4 (gap continuation) is
  positive: selection IR -0.09 and +0.20 (466 and 140 trades), expectancy +0.08R and +0.17R. Adopted.
- *Exits.* Chandelier vs 20-day EMA, failure after 3/5/8 days, partial at 2R: no variant met the rule in
  either universe (differences within noise on 140-470 trades).
- *Leaders.* Without the trend filter, without the relative-strength filter or with 30%: no better. Top 10%
  adopted for the S&P 500 only (+0.03 vs -0.09).
- *Market filter.* Benchmark above its 50- or 200-day average raised the IR slightly in the S&P 500 but cut the
  expectancy; not adopted.
- *Timing vs plain holding* (dev, monthly rebalance, 5 bp): top-20 holding of the leader definition, S&P 500
  Sharpe 0.52, 8.1% a year; Nasdaq-100 0.96, 11.4% (top-20 of all members 19.9%).

*Superseded: first results, kept as history. Corrected figures are at the top of this page.*

**Results (walk-forward out of sample 2004-2021 for the S&P 500, 2010-2021 for the Nasdaq-100; holdout
2022-2026; observed).**

| | S&P 500 (SPY) | Nasdaq-100 (QQQ) |
|---|---|---|
| Frozen parameters | S4, top 10%, volume 3x, failure 5 d, stop 2.5 ATR | S4, top 10%, volume 3x, failure 8 d, stop 2.5 ATR |
| IR of `ret` vs benchmark (95% interval) | -0.55 [-1.05, -0.17] | -1.05 [-1.50, -0.64] |
| at double cost / deflated Sharpe (101 trials) | -0.57 / 0.00 | -1.06 / 0.00 |
| IR with idle cash in the benchmark | -0.01 [-0.43, +0.36]; 2x -0.12 | +0.18 [-0.39, +0.75]; 2x +0.11 |
| CAGR of `ret` / benchmark / equal weight | 1.5% / 10.5% / 13.2% | 1.3% / 21.8% / 20.1% |
| CAGR with idle cash in the benchmark | 10.4% | 22.4% |
| Sharpe of `ret` (interval) / max drawdown / beta | 0.39 [0.00, 0.75] / -12.6% / 0.04 | 0.38 [-0.21, 0.93] / -9.3% / 0.03 |
| Exposure / trades a year / win rate | 10% / 13.7 / 43% | 6% / 7.0 / 45% |
| Average win / loss, expectancy | +0.93R / -0.67R, +0.02R | +1.55R / -0.93R, +0.18R |
| Holding days: winners / losers (median) | 17.2 / 6.1 (6) | 20.0 / 6.5 (9) |
| Top 5% of trades / profit; best 10 removed | 598%; -0.17R | 199%; -0.43R |
| Plain top-20 holding (monthly) CAGR / Sharpe, same days | 8.5% / 0.49 (leaders only 10.1% / 0.61) | 26.5% / 1.16 (leaders only 13.2% / 1.04) |
| Swing (idle in benchmark) minus top-20 holding, IR | +0.11 [-0.25, +0.48] | -0.45 [-0.82, -0.07] |
| 2010 onward: CAGR of `ret` / benchmark | 0.7% / 13.5% | 1.3% / 21.8% |
| Mean training vs test IR over the folds / in-sample best | 0.32 vs -0.16 / 0.12 | 0.57 vs 0.23 / 0.36 |
| **Holdout 2022-26**: IR of `ret` | -0.56 [-1.39, +0.21] | -0.40 [-1.10, +0.49] |
| holdout: CAGR of `ret` / benchmark / equal weight | 1.2% / 9.8% / 8.3% | 3.7% / 10.8% / 6.9% |
| holdout: trades / win rate / expectancy | 69 / 35% / -0.25R | 18 / 39% / -0.10R |
| holdout: top-20 holding CAGR | 8.6% | 9.6% |

Cost sweep of the frozen set on the development period (Sharpe of `ret` at 0 / 5 / 10 / 20 / 40 bp a side):
S&P 500 0.67 / 0.59 / 0.50 / 0.33 / 0.00; Nasdaq-100 0.63 / 0.58 / 0.53 / 0.43 / 0.23.

**Verdict, both universes: `lags_benchmark`, stage `research`.** Observed: no variant of the swing book
beat its benchmark out of sample; the swing book is invested 6-10% of the time, so it lags in CAGR by
construction, and with idle cash in the benchmark it is indistinguishable from the benchmark (intervals
straddle zero, deflated Sharpe 0.00 and 0.12 on the selection return). In the held-out years it lost money on
average per trade. The breakout, pullback and contraction setups, the ones the owner has in mind, are
negative on the development period in both universes. Swing timing did not add anything over simply holding
the leaders: in the S&P 500 the difference to plain top-20 holding is not significant; in the Nasdaq-100 plain
momentum holding was better, 26.5% a year against QQQ's 21.8% in 2010-2021, but it earned less than QQQ in
2022-2026. Inference: stop-order swing entries add turnover and cost, and the only positive setup (large-cap
gaps on volume, a post-earnings drift) is too rare to matter and rests on a few winners. Hand check: the five
biggest winners per universe (BIDU Feb 2010, MU Sep 2017, BIIB Apr 2011, AAPL Aug 2018 and Oct 2004, QCOM May
2024, TSN Feb 2010, ATI Jan 2006) are real earnings or news gaps in members on the entry date.

**Known biases.** No delisted stocks (survivorship; Nasdaq-100 members before 2007 are unknown, so that
universe has 12 out-of-sample years); the design rule favours low-exposure books, which is why the grid was
judged by walk-forward; the intraday path after a fill is unknown; flat bps costs; the S&P 500 holdout caveat
above. Needed from the shared modules: nothing (the composite rank is computed in `swing.py`).

---

## 3f. Momentum rotation: the best-running stocks and ETFs (`quantdesk/strategies/momentum_rotation.py`, research only)

> **Note of 31 Dec 2026, with every company that vanished** (`docs/research/next-level/results/reruns_wave3`). Five names of the S&P 500, February 1999 to 2021: 19.1% a year bought on the month's last day, but **13.4% spread over all days of the month**, largest loss 58 to 61%; SPY 7.9%, 55%. Five names of the Nasdaq-100, March 2007 to 2021: 24.0%, 60%; QQQ 17.2%, 53%, level per unit of risk. Against the old data 3 to 4 points a year less before the summer of 2016, within chance.

> **Note of 22 Dec 2026.** This section describes the first version of the rule and keeps its first results as history. Corrected headlines (information ratio against the benchmark): `mom_rot_ndx100` 0.42 [-0.08, 0.93], `mom_rot_sp500` 0.25 [-0.16, 0.68], both advice improve; `mom_rot_sectors` -0.04, hold; `dual_momentum_etf` -0.29, improve. The trend-filter and volatility-target figures below are first results at same-close timing. This family is the desk's current focus (`docs/research/department-review-2026-12/DECISION.md`, section 9): return-seeking, beta about 1.3, alpha over QQQ plus the momentum factor unproven, stock data without delisted companies. Corrected figures: the table at the top of this file. Advice per strategy: `docs/research/next-level/audit/AUDIT.md`. Entry with what would reopen it: `docs/research/knowledge_base.yaml`.

Family `momentum_rotation`, records `mom_rot_ndx100`, `mom_rot_sp500`, `mom_rot_sectors`,
`dual_momentum_etf` in `history/snapshots/local-2026-12-14/`. Not registered as a live strategy.
Reproduce: `python scripts/research_momentum_rotation.py` (parameters and grids in
`config/research/momentum_rotation.yaml`).

**Question.** Does buying the best-running stocks, especially among the Nasdaq-100, beat the
market? Tested in its best-documented form: monthly cross-sectional rotation into the top N of a
universe ranked by past return, with risk rules, in universes taken as of each date (Nasdaq-100
from 2007-02, S&P 500, SPDR sector and industry ETFs, global ETFs with an absolute-momentum switch
to bonds). Judged against the universe's cap-weighted benchmark (QQQ, SPY) AND an equal-weight
holding of the same point-in-time members (`bench_ew`), so that "the Nasdaq-100 beat the market"
is not mistaken for skill.

**Mechanics (decided at the close of t, earns t+1; 5 bp per unit of turnover on real trades; idle
cash earns the T-bill rate).** Rank the members on a signal, hold the top N (equal or
inverse-volatility weights), rebalance monthly or every second week, optional rank buffer (keep a
holding while it ranks inside 2N), optional trend filter (benchmark above its 200-day average, else
T-bills), optional volatility target (Barroso & Santa-Clara: 15% a year, 126-day window, never above
1x). Dual momentum: a selected ETF whose own return over the lookback does not beat T-bills is
replaced by AGG. Signals (higher is better): total return 12-1, 6-1, 3-1; distance to the 52-week
high; residual momentum (Blitz et al.); volatility-adjusted return; frog-in-the-pan continuity
(among names with a positive 12-1 return); a composite of four of them (`quantdesk/signals.py`).

**Universes** (`quantdesk/universes.py`). A ticker counts only on days it was a member AND has a
price. Nasdaq-100 membership (`scripts/fetch_data.py ndx`, see docs/DATA.md) exists from 2007-02-01
only; nothing is filled before that. The store has no delisted stocks, so members without prices
are missing from the universe and from the equal-weight benchmark alike. Share of members with
prices (year-end): Nasdaq-100 57% (2007), 63% (2010), 78% (2016), 93% (2021), 100% (2026);
S&P 500 about 47% (2000), 62% (2008), 92% (2021).

**Design questions** (development period to 2021-12-31 only, one question at a time, the winner
stays; every variant is a trial; ranking on the union of the walk-forward test years; observed).
Information ratio (IR) against the primary benchmark in that window:

| Question | Nasdaq-100 (QQQ) | S&P 500 (SPY) | Sectors (SPY) |
|---|---|---|---|
| Signal | 6-1 +0.46, 3-1 +0.40, FIP +0.29, composite +0.23, 12-1 +0.22, 52w-high +0.14, resid. +0.13 | 3-1 +0.19, 6-1 +0.13, 12-1 -0.03, 52w-high -0.44 | 6m +0.07, 12m -0.13, vol-adj. -0.39 |
| Top N | 5 +0.68, 10 +0.52, 20 +0.46, 30 +0.19 | 10 +0.24, 20 +0.19, 5 +0.17, 30 +0.13 | 1 to 4 all +0.02 to +0.08 |
| Weighting | equal = inverse vol | equal = inverse vol | equal better |
| Overlay | none +0.68; trend +0.21; vol-target -0.33 | none +0.25; trend +0.08; vol-target -0.20 | none +0.08; all others negative |
| Rebalance | monthly +0.68, biweekly +0.49 | monthly +0.25, biweekly +0.15 | monthly +0.08, biweekly -0.04 |
| Buffer 2N | +0.73 vs +0.68 (turnover 7.5 vs 10.7 a year) | +0.23 vs +0.25 | +0.21 vs +0.08 (turnover 4.9 vs 8.6) |

- The signal ranking is not stable across universes: 6-1 and 3-1 lead in both stock universes, but
  the 52-week high has the best Sharpe among the Nasdaq-100 books (1.19) and the worst information
  ratio in the S&P 500 (-0.44). 12-1, the textbook signal, is mid-table or negative everywhere. Differences between
  signals are within sampling noise (intervals are about +-0.6 on 12 years). Inference.
- More concentration helped in the Nasdaq-100, made little difference in sectors and the S&P 500,
  and deepens drawdowns (S&P 500 top 5: -79%).
- Trend filter and volatility targeting did what they are meant to do for risk and nothing for
  return. Drawdown in 2008 / March 2020 against the benchmark (-49% / -29% for QQQ): Nasdaq-100
  book -52% / -39% unprotected; with the trend filter -21% / -27%; trend plus volatility target
  -9% / -18%. In the S&P 500 the trend filter cut the 2008 drawdown from -67% to -3% (benchmark
  -47%). But the information ratio fell in every universe, because the filter sits in cash through
  rebounds and raises turnover (Nasdaq-100 16 against 11 a year). The 2022 drawdown (read once, after
  the freeze, not used for any choice): Nasdaq-100 -29% unprotected, -24% trend, -13% vol target,
  -10% both, against QQQ -35%.
- Dual momentum: the absolute-momentum switch is what matters (without it the 2008 drawdown is
  -49%, with it -13% to -18%); relative momentum alone adds nothing. The broad risk set is worse
  than SPY/EFA only.

*Superseded: first results, kept as history. Corrected figures are at the top of this page.*

**Results** (walk-forward out of sample = expanding window, 1-year test folds, plateau selection
on the information ratio against the benchmark; development period; 5 bp per side; observed):

| | Nasdaq-100 | S&P 500 | Sectors+industries | Dual momentum |
|---|---|---|---|---|
| Out-of-sample span | 2010-03 to 2021 | 2005 to 2021 | 2005 to 2021 | 2008 to 2021 |
| IR vs benchmark, 95% interval | +0.27 [-0.38, +0.87] vs QQQ | +0.16 [-0.27, +0.61] vs SPY | +0.05 [-0.32, +0.44] vs SPY | -0.22 [-0.82, +0.17] vs SPY |
| IR vs equal-weight universe | +0.34 [-0.34, +0.93] | +0.03 [-0.36, +0.45] | +0.06 [-0.31, +0.47] | +0.10 [-0.36, +0.54] |
| Sharpe (strategy / benchmark) | 0.90 / 1.09 | 0.52 / 0.62 | 0.50 / 0.62 | 0.61 / 0.61 |
| CAGR (strategy / benchmark / equal weight) | 24.7% / 21.4% / 19.8% | 11.5% / 10.5% / 12.8% | 10.0% / 10.5% / 9.7% | 8.3% / 11.0% / 7.4% |
| Max drawdown (strategy / benchmark) | -39% / -29% | -66% / -55% | -48% / -55% | -34% / -52% |
| Beta, holdings, turnover (a year) | 1.17, 5.8, 13x | 1.12, 7.1, 13x | 0.92, 2.7, 7x | 0.47, 1.0, 4x |
| In-sample optimum IR / walk-forward IR | +0.69 / +0.27 | +0.49 / +0.16 | +0.27 / +0.05 | -0.07 / -0.22 |
| IR at double cost | +0.23 | +0.13 | +0.03 | -0.24 |
| 2010 onward: IR | +0.27 | +0.19 [-0.26, +0.66] | -0.03 [-0.55, +0.42] | -0.68 [-1.08, -0.35] |
| Deflated Sharpe / trials | 0.17 / 36 | 0.20 / 38 | 0.20 / 34 | 0.03 / 36 |
| Frozen parameters | 6-1, top 5, no overlay | 6-1, top 5, no overlay | 6m, top 3, buffer 2N | volatility-adjusted 12m, top 1, 6m switch |
| Holdout 2022-01 to 2026-12 (read once): IR [95%] | +0.63 [-0.27, +1.43] | +0.71 [-0.17, +1.53] | +0.17 [-0.63, +0.92] | -0.32 [-1.01, +0.33] |
| Holdout CAGR: strategy / benchmark / equal weight | 26.1% / 10.8% / 6.9% | 31.0% / 9.8% / 8.1% | 10.9% / 9.8% / 10.6% | 6.0% / 9.8% / 5.0% |

Out of sample against SPY (not QQQ), the Nasdaq-100 book has IR +0.50 and +9.4 points of CAGR
(24.7% against SPY's 15.3% over the same days): most of that comes from the
Nasdaq-100 being a better universe than the S&P 500 (QQQ itself beat SPY), not from the ranking;
against QQQ the excess is +3.2 points with an interval that includes zero, and 4.9 points against
the equal-weight Nasdaq-100. The ranking did not demonstrably add anything.

**Where the return comes from** (observed). The top ten contributors in the Nasdaq-100 book
(TSLA, NVDA, STX, MU, WDC, MRNA, ISRG, ZM, AMD, PLTR) supplied 64% of total contribution; all were
members on the decision day of every holding spell. It is a five-name book at 1.2 beta: it earns
the Nasdaq-100's own factor tilt (semiconductors, a few mega-winners) with more risk, so Sharpe
(0.90) is below QQQ's (1.09) although CAGR is higher. In the S&P 500 book the top ten are WDC,
SNDK, NFLX, MU, PLTR, FCX, NVDA, ADSK, DVN, GNW (also all members when bought), 45% of the total.
Sectors: XME, SMH, GDX, XLE, IBB (industry ETFs bring the single best-contributing holdings).

**Verdict (relative to the benchmark: pass needs an IR interval above zero, double cost, deflated
Sharpe at least 0.95): no demonstrated edge for any of the four; stage stays `research`.**
Nasdaq-100, S&P 500 and sectors are `no_edge` (positive point estimates, intervals include zero,
deflated Sharpe 0.2 at best); dual momentum `lags_benchmark`. The honest reading of the owner's
belief: buying the best-running Nasdaq-100 names earned more than QQQ and the equal-weight
Nasdaq-100 on average in 2010-2021 (+3 and +5 points a year) and again in the holdout (+15 and
+19 points), but the walk-forward interval is wide, the optimised book is five stocks with a
-39% drawdown, and the in-sample optimum (IR +0.69) shrank to +0.27 out of sample. The holdout is
a single five-year path (interval -0.27 to +1.43) dominated by a few names. Evidence of
direction, not of significance. Dual momentum worked as risk control (drawdown -34% against -52%
for SPY) but not as return. The 5 bp cost is not the problem: at 20 bp the Nasdaq-100 excess
over QQQ falls to +0.5 points.

**Known biases.** Survivorship (shares above) flatters stock results before about 2015, and
equally flatters `bench_ew`; 2010-onward is reported separately (for the Nasdaq-100 the whole
out-of-sample span is after 2010). The Nasdaq-100 membership is Wikipedia's change log patched in
four places (docs/DATA.md). The 2022 drawdown table above is information after the freeze. The
`mid` days between the last full test fold and 2021-12-31 use the frozen parameters.

**Literature.** Jegadeesh & Titman (1993); George & Hwang (2004); Blitz, Huij & Martens (2011);
Da, Gurun & Warachka (2014); Barroso & Santa-Clara (2015); Daniel & Moskowitz (2016); Moskowitz &
Grinblatt (1999); Antonacci (2014). Links in the module's `REFERENCES`.

---

## 4. Parameter research (`quantdesk/research.py`)

> **Note of 22 Dec 2026.** This section describes the first version of the rule and keeps its first results as history. The validation standard described here is still in use. For pre-registered tests it is extended by `docs/research/next-level/PROTOCOL.md` (timing, costs, the trial register, locked periods, the bar). Corrected figures: the table at the top of this file. Advice per strategy: `docs/research/next-level/audit/AUDIT.md`. Entry with what would reopen it: `docs/research/knowledge_base.yaml`.

Each strategy's `research.grid` in the config lists alternative parameter values; every
combination is backtested after each daily close (`--research`).

- **Out-of-sample split:** parameters are ranked on data before `research.split` (a date, or a
  fraction such as 0.7 for the short intraday sample) and then checked on the data after it.
- **Deflated Sharpe ratio** (Bailey & López de Prado 2014): the probability that the best
  in-sample Sharpe is real after accounting for the number of trials, skewness and kurtosis.
  Above 95% counts as significant.
- Results are appended to `history/research/<id>.csv` with the config hash, so the history of
  every run is kept. The Research tab plots in-sample vs out-of-sample Sharpe for each set.
- **Live parameters are never switched automatically.** Promoting a set is a config change, which
  creates a new config version visible in the Evolution card.

### Validation standard (`quantdesk/validation.py`)

Every strategy change is judged out of sample, never by its best in-sample number. The same
yardstick applies to every strategy; defaults are in the `validation:` section of the config.

- **Walk-forward.** Each parameter combination is backtested once over the full history (allowed
  because of the no-look-ahead contract). Time is cut into consecutive test windows (1 year);
  before each, a combination is chosen using only the preceding training window (3 years
  rolling, or everything before it), with an embargo of 5 trading days between the two. The
  chosen combination's test-window returns are stitched into one out-of-sample series. When the
  chosen set changes at a fold boundary, a switching cost (10 bps) is charged, because the
  stitched series would otherwise assume the book changes for free. Given each combination's
  daily gross exposure (`gross=`), the charge scales with it: half the rate on outgoing plus
  incoming gross. Without it the flat 10 bps assumes gross 1, which can dominate the result of
  a low-exposure book (seen with the pairs families, average gross 2-46%).
- **Runner.** `scripts/run_validation.py <id> --source local` runs a strategy's grid at the
  configured cost and at double it and writes `validate()`, the trials, the daily OOS and
  chosen-set returns and a `meta.json` (source, dates, universe, costs, commit, biases) to
  `history/snapshots/local-2026-12/<id>/`. Families can supply `research_data()` (their own
  universe), `validation_report()` (family statistics) and `KNOWN_BIASES`.
- **Plateaus, not peaks.** The selection rule scores each combination by the average training
  Sharpe of itself and its grid neighbours (one step up or down on one parameter). A broad region
  of good values beats a single lucky spike. The plateau report shows the metric per parameter
  value and the neighbours' mean relative to the chosen set (about 1 = plateau, near 0 = spike).
- **Uncertainty.** A stationary block bootstrap (Politis & Romano 1994; block length from the
  Politis-White rule on returns and squared returns) gives a 95% interval for the out-of-sample
  Sharpe and the probability that it is not above zero.
- **Multiple testing.** The deflated Sharpe ratio (Bailey & López de Prado 2014) discounts the
  full-sample Sharpe for the number of combinations tried, their spread, skewness and fat tails.
  Count every combination ever tried for a strategy, not just the current grid.
- A strategy is worth promoting when the walk-forward Sharpe is positive with a bootstrap
  interval mostly above zero, most folds are positive, the choice sits on a plateau and the
  deflated Sharpe is high (above 95% counts as significant).

---

## 5. Strategy book (`quantdesk/portfolio.py`, research only)

> **Note of 22 Dec 2026.** This section describes the first version of the rule and keeps its first results as history. The text below calls `portfolio_core` "lags_benchmark (IR -0.31)". The corrected record reads Sharpe 0.99 [0.49, 1.53] for 2010 to 2021 and 0.53 since 2022, verdict "not proven", advice improve; the review found about 70% of its excess return to be SPY exposure. `portfolio_multi` reads 1.15 [0.62, 1.68], advice retire (parts chosen with hindsight). Corrected figures: the table at the top of this file. Advice per strategy: `docs/research/next-level/audit/AUDIT.md`. Entry with what would reopen it: `docs/research/knowledge_base.yaml`.

Records `portfolio_multi` (P2, five components) and `portfolio_core` (P3, parent `portfolio_multi`;
promoted to its own record after P2 turned out to be 95% pairs) in
`history/snapshots/local-2026-12-14/`, family `portfolio`. Reproduce:
`python scripts/research_portfolio.py`. Design, weights, windows and statistics were written to
`config/research/portfolio.yaml` (timestamp 2026-12-14T09:04Z) before any combined result was
computed; nothing was tuned afterwards. The file was re-saved once at 10:08 local time only to
fix YAML quoting (content unchanged; the first run crashed on the parse error before any result).

**Question.** Momentum rotation and short-term reversal come from different sources of return.
Does a book of the five records with positive but uncertain out-of-sample results beat its best
component and SPY, risk-adjusted and at equal volatility?

**Components** (each record's `ret`, only days with `oos` = 1; before that a component is absent,
not zero): Nasdaq-100 momentum (`mom_rot_ndx100`, from 2010-03), S&P 500 momentum
(`mom_rot_sp500`, 2005), index-ETF reversal (`meanrev_etf_opt`, 2011), DAX opening range at
futures costs (`orb_dax_futures`, 2016-10), cointegration pairs (`pairs_coint`, 2004).

**Weights** (decided on the last trading day of a month from data up to that day, charged and
effective from the next day, drifting in between; a component enters at the first month end with
126 out-of-sample days, volatility = trailing 252 days of its own returns; 5 bp per unit of
weight traded between components, entry included): P1 equal weight; **P2 inverse volatility
(headline)**; P3 inverse volatility of Nasdaq-100 momentum, S&P 500 momentum and ETF reversal
only. No other scheme was run. Volatility-matched view: the book scaled to SPY's trailing
252-day volatility at month ends (cap 2x), borrowing at T-bill + 0.5%, unlevered cash at the
T-bill rate; labelled levered. Benchmarks SPY, QQQ, 60/40 SPY/IEF (monthly, no cost), computed in
memory.

**Windows.** Common: from 2010-09-01, the first day three components are in the book (the
record's `oos` = 1 from there); headline = to 2021-12-31 (2,887 days), holdout 2022-01-03 to
2026-12-11 (1,278 days, the untouched holdout of the momentum and reversal components, read
before by each of them); union from 2004-08 (fewer components early). Sharpe is raw, intervals
are stationary bootstrap (2,000 draws).

**Observed, headline window 2010-09 to 2021-12** (Sharpe [95%]; IR = Sharpe of the book minus
SPY; beta vs SPY):

| | P1 equal | P2 inv. vol (headline) | P3 mom+ETF | SPY | QQQ | 60/40 |
|---|---|---|---|---|---|---|
| Sharpe | 0.99 [0.54, 1.45] | 1.08 [0.64, 1.52] | 0.97 [0.51, 1.45] | 0.99 | 1.15 | 1.22 |
| CAGR / volatility | 12.2% / 12.5% | 0.7% / 0.6% | 13.1% / 13.6% | 16.3% / 16.7% | 22.5% / 19.3% | 11.2% / 9.1% |
| Max drawdown | -19% | -0.9% | -20% | -34% | -29% | -19% |
| IR vs SPY [95%] | -0.40 [-0.87, 0.03] | -0.97 [-1.55, -0.53] | -0.31 [-0.87, 0.23] | | | |
| Beta vs SPY | 0.58 | 0.03 | 0.63 | 1 | | |
| Sharpe at double cost | 0.92 | 0.85 | 0.89 | | | |
| Holdout 2022-26: Sharpe | 0.98 | 0.89 | 1.07 | 0.61 | 0.54 | 0.52 |
| Holdout IR vs SPY [95%] | +0.44 [-0.65, 1.37] | -0.59 [-1.45, 0.15] | +0.40 [-0.43, 1.25] | | | |

- Against its components on the same days, P2's Sharpe difference: Nasdaq-100 momentum (Sharpe
  1.00) +0.08 [-0.27, +0.46]; S&P 500 momentum (0.69) +0.39 [-0.01, +0.78]; ETF reversal (0.79)
  +0.23 [-0.28, +0.77]; DAX (0.26 over 2016-2021) +1.02; pairs (0.38) +0.70 [0.21, 1.19]. P3 vs
  Nasdaq-100 momentum: -0.03 [-0.33, +0.28]. P2 minus SPY: +0.09 [-0.40, +0.47]. So the book is
  not better than its best component (Nasdaq-100 momentum) or than SPY on Sharpe in the
  development period; the data cannot tell them apart.
- **P2 is a pairs book.** Pairs earns a 0.3% volatility on committed capital, so inverse
  volatility gives it 95% of the weight (DAX 1%, ETF reversal 3%, each momentum book under 1%).
  Pairs still supplies 18% of the variance (momentum 27% each, ETF reversal 22%, DAX 6%). Its
  Sharpe 1.08 is the diversification of five weakly related streams, but its return is 0.7% a
  year. This is the pre-registered scheme, reported as such; it is not the interesting book.
- **Volatility-matched (levered).** P2 cannot be matched: the cap binds on every day
  (leverage 2.0, volatility 1.3%), and borrowing at T-bill + 0.5% costs more than the book
  earns: levered Sharpe 0.28 in the headline window, -3.0 in the holdout. P3 reaches SPY's
  risk (mean leverage 1.18, volatility 15.9% against 16.7%): Sharpe 1.02, CAGR 16.0% against
  SPY 16.3%, IR -0.03 [-0.73, +0.64], Sharpe difference +0.03 [-0.50, +0.49]; holdout CAGR
  18.9% against 9.5%, IR +0.67 [-0.14, +1.51]. P1 levered: Sharpe 1.00, IR -0.02
  [-0.58, +0.51]; holdout IR +0.58 [-0.25, +1.33]. At equal risk the book matches SPY in
  development and beats it in the holdout with intervals that include zero.
- **How much rests on 2022 onward.** P2's Sharpe is 1.08 before and 0.89 in the holdout, and
  SPY's 0.99 and 0.61, so the gap to SPY widens after 2021 (+0.28 [-0.47, +0.98] over the
  holdout days). For P3 and P1 the IR against SPY is negative in development (-0.31, -0.40) and
  positive in the holdout (+0.40, +0.44), and the levered P3 CAGR edge is -0.3 points before and
  +9.4 points after. The case for a book beating SPY at equal risk rests on the 2022-26 path,
  which is one five-year read driven by the two momentum books (each 27-48% of the variance of
  P1 and P3).
- **Correlations** (daily, days both exist, 2010-09 to 2021; the five on common days
  2016-10 to 2026, 2,632 days, are in the record): Nasdaq-100 vs S&P 500 momentum 0.71
  (0.78 on all common days), momentum vs ETF reversal 0.39 and 0.44, DAX against everything -0.04
  to -0.13, pairs against everything 0.05 to 0.08. The momentum and reversal streams are
  positively correlated (0.3-0.4), not negatively. The diversifiers (DAX, pairs) are
  uncorrelated, but weak.
- **Risk contribution** (share of return variance, headline window): P1: Nasdaq-100 momentum
  47%, S&P 500 momentum 45%, ETF reversal 8%, DAX 0.4%, pairs 0%. P3: 38%, 36%, 27%. P2: 27%,
  27%, 22%, 6%, 18%.
- **Stress** (return over the exact windows below; book against SPY, QQQ, 60/40; windows are
  also in each record's `meta.json` as `stress_windows`). 2008-09-01 to 2009-03-09 (only S&P 500
  momentum and pairs in the book): P2 -1.0%, P1 -30%, P3 (S&P 500 momentum only) -53%, SPY -46%,
  60/40 -28%. 2020-02-19 to 2020-03-23 (the crash, all five in the book): P2 -0.8%, P1 -14%, P3
  -7.1%, SPY -33%, QQQ -27%, 60/40 -19%. 2022-01-03 to 2022-10-12 (SPY peak to trough): P2 0.0%,
  P1 -3.2%, P3 -6.1%, SPY -24%, QQQ -34%, 60/40 -21%. Checked against the components over the 2020
  window: Nasdaq-100 momentum -33.5%, S&P 500 momentum -38.7%, ETF reversal +7.2%, DAX -0.4%,
  pairs -0.3%. P3 held about 75% ETF reversal then (inverse volatility: momentum volatility is
  high), so its -7.1% is mostly the weighting, not protection by the momentum books. Why the ETF
  reversal gained was not analysed. The pre-registration listed the 2022 window as ending 14 Oct;
  it was changed to 12 Oct (SPY's trough) after the first run, a descriptive change that affects no
  headline number. 2008 shows that without pairs the book had no protection.
- **Double cost:** components' `ret_2x` and 10 bp rebalancing: Sharpe 0.85 (P2), 0.92 (P1), 0.89
  (P3); IR vs SPY unchanged in sign (P2 -0.98, P1 -0.48, P3 -0.41).
- **Deflated Sharpe:** 0.75 for P2 with 554 trials (3 schemes plus 36 + 38 + 72 + 364 + 41 of
  the components; a lower bound, since other records were looked at and not used; variance across
  the eight Sharpes of the three schemes and five components). It would be 1.00 counting only the
  three schemes, which is not the relevant count.
- **Full union 2004-2026:** P2 Sharpe 0.81 [0.47, 1.15] against SPY 0.63; P3 0.59, IR 0.00
  [-0.40, +0.41]; P1 0.74 (the early years hold fewer components).

**Verdict (docs/RESULTS.md section 9, information ratio vs SPY as the relative test): `lags_benchmark`
for the headline P2** (IR upper bound below zero), because it earns 0.7% against SPY's 16%; it
does not lose money, and it is effectively a pairs book because of the weighting rule. That is a
statement about return, not risk: P2's Sharpe is level with SPY's. `portfolio_core` (P3) is also
`lags_benchmark` (IR -0.31 [-0.87, +0.23]; deflated Sharpe 0.62 with the same 554 trials). For the schemes that hold the
return-bearing components, IR is negative in development and positive in the holdout with
intervals including zero (`no_edge` territory). Stage stays `research`.

**What this means (inference).** Combining the records does not improve on its best component in
the development period, and not demonstrably on SPY. What combining adds is drawdown control
(-19% to -20% against SPY's -34% development; 2020 and 2022 losses a third to a fifth of SPY's)
at lower return; at SPY's risk the book matches SPY before 2022 and leads after. The book is
mostly the two momentum books, which are 0.71-0.78 correlated. Inverse volatility is the wrong
rule when one component is a near-cash stream; P3 or a capped version would be the next question
(not run: it would be a fourth scheme chosen after seeing this result).

**Selection bias.** The five components were picked after their results were seen, from a larger
set (the swing, sector, dual-momentum, ETF-book and other records were dropped), so every number
above is optimistic. The deflated Sharpe counts only trials we know of. The components' own
biases carry over: survivorship in the momentum books and pairs, the DAX CFD quote at assumed
futures costs. The holdout was read before by every component; the book's read is not independent.

---

## 6. Should we add arbitrage, market making, or others?

_Superseded on 22 Dec 2026, kept as history: this section is the first assessment of 13 Dec 2026. The direction is
now set by "Verdicts and direction" at the top of this file and by
`docs/research/department-review-2026-12/DECISION.md`. Since the table was written, short-term reversal, risk parity
and the VIX rules were tested (none passed); the VIX roll and option selling were explored on real contracts and not
continued; a scan of 17 further areas is in `docs/research/department-review-2026-12/teams/G_scan`. Not tested from
this table: PCA residual reversal, ETF premium to net asset value, merger arbitrage. Every tested or considered idea
is listed in `docs/research/KNOWLEDGE_BASE.md`. The recommendation at the end of this section no longer applies._

Rule of thumb: on **free daily data, published as a static site**, a strategy fits if its edge
plays out over **days to months** and needs only prices (and maybe slowly changing fundamentals).

| Strategy | Fit | Why |
|---|---|---|
| **Statistical arbitrage** (PCA residual mean reversion, sector baskets) | ✅ Strong | The natural generalisation of pairs; daily data is standard in the academic literature. Phase 2. |
| **Short-term reversal** (1-week losers bounce) | ✅ Good | Simple, daily data, but turnover-heavy, so costs matter. Good test of the cost model. |
| **Risk parity / vol targeting** | ✅ Good | A strong diversified benchmark and the basis for the portfolio layer. |
| **Carry** (bond-ETF term structure, FX via ETFs, dividend yield) | 🟡 Partial | Doable with ETFs; true futures carry needs futures curves, which free sources lack. |
| **Volatility strategies** (VIX term structure via VIXY/SVXY) | 🟡 Partial | ETP data is free, but the products have path dependence and blow-up risk (Feb 2018). Research only. |
| **ETF premium/discount to NAV** | 🟡 Partial | Needs daily NAV from issuers (scrapable). Edge mostly in less liquid ETFs. |
| **Cross-exchange / triangular crypto arbitrage** | ❌ Not here | Needs real-time order books and execution in milliseconds. A daily static site can only show *historical* spreads after the fact. |
| **Merger arbitrage** | 🟡 Partial | Price data is easy, but deal terms and timelines need a curated event dataset. A manual "deal list" config could work. |
| **Riskless arbitrage** (index vs futures, ETF creation/redemption, put-call parity) | ❌ Not here | Exists for microseconds to seconds, captured by firms with co-location and AP status. Daily closes show none of it. |
| **Market making** | ❌ Not here | Earns the bid-ask spread while managing inventory. Needs Level-2 order-book data, queue position, sub-second latency, and exchange connectivity. Daily bars contain no bid-ask, no order flow, no queue. A daily backtest of market making would be fiction. |

**On market making specifically.** If you want to *learn* it, the honest route is a separate
simulation module: a synthetic limit-order-book with a market maker following the
Avellaneda-Stoikov model (inventory-skewed quotes), shown as an educational page. Real research
would use recorded crypto order books (free from exchanges' public websockets, but you need an
always-on recorder, which GitHub Actions is not). I'd keep it out of the core dashboard and add it,
if at all, as a clearly labelled simulation in Phase 3 or later.

**Recommendation:** next additions in this order: (1) PCA stat-arb on a sector universe,
(2) short-term reversal, (3) risk-parity benchmark plus a portfolio layer, (4) ETF NAV
premium/discount. Skip market making and riskless arbitrage unless the project moves to intraday
data and live infrastructure.

---

## Adding a strategy

1. Create `quantdesk/strategies/<family>.py` with `SUMMARY`, `REFERENCES`, `rules(params)`,
   `tickers(params)` and `run(prices, params) -> StrategyOutput` (intraday: `INTRADAY = True`,
   `intraday_tickers(params)` and `run_intraday(bars, params)` returning daily returns).
2. Register it in `quantdesk/strategies/__init__.py`.
3. Add an entry to `config/strategies.yaml`.
4. Add a test in `tests/` (at minimum: runs, finite weights, no look-ahead).
5. Add a `research.grid` to test alternatives out of sample.
6. Optionally add a family panel in `site/assets/strategy-live.js` (`FAMILIES`; `extras.kind` picks the panel).
