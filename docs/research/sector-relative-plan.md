# Sector-relative strategies: pre-registration plan

> **Amendment 21 Dec: lag 1 headline, decided before any result.** Per the realism rule in
> `docs/WORKPLAN.md`, every candidate below is run with signals using data through the close of
> t-1, entered at the close of t, earning from t+1 (lag 1). That is the headline. The same-close
> version of the section 3 rules (signal at the close of t, filled at that close: lag 0) is reported
> only as a labelled upper bound that cannot be traded. Everything else in this plan (rules, grids,
> trial counts, validation protocol, order of work) is unchanged. "Rebalance at the last trading day
> of the month" now means: signal rows are month ends, orders are filled at the close of the next
> trading day. No result of any new rule had been looked at when this was written.

Status: pre-registration, written 21 Dec 2026. No backtest has been run and no return of any new
rule has been looked at. Only data coverage was inspected. Every rule below is frozen once this file
is committed; changes after the first run are new trials and must be logged as such.

Question from the owner: (A) mean reversion when a stock deviates strongly from its sector baseline,
(B) a separate bet on stocks that outperform their sector once a threshold is broken.

## 1. Literature

Rows marked (m) are quoted from memory and not re-checked in this session. Verify before citing in
the site. Rows without a mark were checked against abstracts or indexes during this session.

| Paper | Finding and sample | Relevance and caveat |
|---|---|---|
| Moskowitz & Grinblatt (1999), J. Finance 54(4), 1249-90 | Industry momentum explains much of stock momentum; buying winning industries pays at 1-12 month horizons (sample about 1963-1995 (m)). | Basis for B. Already covered at ETF level by `mom_rot_sectors`. |
| George & Hwang (2004), J. Finance 59(5), 2145-76 | Nearness to the 52-week high forecasts returns, dominates past-return momentum (stock and industry), and does not reverse long-run. | Basis for B1. No source I found tests a within-industry version: B1 is our own design. |
| Blitz, Huij & Martens (2011), J. Empirical Finance 18(3), 506-21 | Ranking on residual (factor-adjusted) returns roughly doubles risk-adjusted momentum profit and cuts factor exposure (1930-2009 (m)). | Basis for B2. Residuals are against Fama-French factors, here against the sector median. |
| Da, Liu & Schaumburg (2014), Management Science 60(3), 658-74 | Reversal is concentrated in returns not backed by fundamental news (analyst revisions); the enhanced rule earns about 4x the risk-adjusted return of plain reversal; 1982-2009. | Argues for a news filter. We have no analyst data. |
| Hameed & Mian (2015), JFQA 50(1-2), 89-117 (precursor with Huang, 2010, SSRN; no separate publication verified) | Monthly returns reverse within industries, more than versus the market, also in large liquid stocks; driven by order imbalances, strongest after market declines and in volatile periods. | Basis for A1. |
| Dai, Medhat, Novy-Marx & Rizova (2024), FAJ 80(2), 122-51 | Industry-relative 5-day reversal, earnings-announcement returns removed; 58 bp/month gross after decimalisation (May 2001-2021) vs 18 bp for standard reversal (figures as already quoted in the repo, not re-checked). Higher volatility gives faster reversals, lower turnover more persistent ones. | Basis for A1 and A3. Gross, monthly, all stocks, uses real earnings dates. |
| Avellaneda & Lee (2010), Quantitative Finance 10(7), 761-82 | Mean-reversion of PCA or sector-ETF residuals; reported Sharpe 1.4-1.5 over 1997/2003-2007 (draft and abstract figures). | Pre-decay, pre-2008 sample, survivor-free data not assured. Closest to our residual book, which failed. |
| Hou (2007), RFS 20(4), 1113-38 | Lead-lag is mostly within industries: large firms lead small ones; driven by slow reaction to negative news; stronger in small, neglected industries. | Rejected for now: needs small stocks, S&P 500 is the wrong size range. Later work argues spurious (Tail Wags the Dog, Man. Sci.). |
| Cohen & Frazzini (2008), J. Finance 63(4), 1977-2011 (m) | Customer-supplier links predict returns, about 150 bp/month long-short, 1980-2004. | Needs link data we do not have. Not used. |
| Ang, Hodrick, Xing & Zhang (2006), J. Finance 61(1), 259-99 (m) | High idiosyncratic volatility predicts low returns, about -1%/month for the top quintile, 1963-2000. | A3 uses relative volatility as a conditioning variable only. Not a stand-alone candidate: it is a low-risk tilt, not sector-relative reversal. |
| McLean & Pontiff (2016), J. Finance 71(1), 5-32 | 97 anomalies: long-short return 26% lower out of sample, 58% lower post-publication. | Sets the prior: expect a published effect to retain well under half of its paper size. |
| Chordia, Subrahmanyam & Tong (2014), J. Accounting & Economics 58(1), 41-58 (m) | Many anomalies, short-term reversal included, are weak or insignificant in the recent high-liquidity decade. | Same direction as our own failed result. |

Honest summary. (i) Short-horizon reversal, raw or residual, has decayed in large caps; our own
`resid_reversal_sp500` lost money after costs (net Sharpe -0.34, break-even cost 2.8 bp per side).
(ii) The best evidence for industry-relative reversal (Dai et al.) is gross, monthly or weekly,
value-weighted, all stocks, with an earnings filter we cannot replicate. (iii) Industry and
sector-relative momentum has stronger and older support, but is crowded and subject to crashes;
publication decay applies. (iv) Nothing here is a demonstrated net-of-cost edge for an S&P 500
long-only or long-short book after 2012.

## 2. Overlap with what the repo already has

`residual_reversal` (B1-B4): 5-day sum of residuals from a 60-day OLS on SPY plus the R²-chosen
sector ETF, divided by residual sd; weekly tranches; decile long-short; S&P 500; failed.

| New candidate | Same as existing | Different, and why not a duplicate |
|---|---|---|
| A1 | Sector-relative reversal idea, S&P 500, long-short. | 21-day (or 10-day) return minus the leave-one-out sector median, no regression, no beta; monthly non-overlapping rebalance, about 8x lower turnover. Tests the horizon where Hameed & Mian found the effect, which B1-B4 never tested. |
| A2 | Long-only hedged loser book is close to B3. | Event-triggered by a vol-normalised deviation threshold, with a sector-crash gate and a time stop; hedge is a short of the stock's own sector ETF at 1:1, not SPY x beta. |
| A3 | A1 rules. | Conditioning on relative volatility and relative turnover (Dai et al.). Cannot be run without A1. |
| B1, B2 | Total-return momentum in `mom_rot_sp500` and sector ETF momentum in `mom_rot_sectors`. | Ranking is within the sector, so sector bets are removed; the signal is relative. Must be tested for incremental alpha over `mom_rot_sp500` (regress on its returns). |

## 3. Candidates, with frozen rules

### Common definitions (all candidates)

- **Universe U(t):** S&P 500 members at the close of t (`sp500_membership.csv`, end exclusive), raw
  close > $5, 60-day median dollar volume > $20M, at least 252 days of history, non-missing sector
  label. Same floors as `resid_reversal_sp500` (`config/strategies.yaml`).
- **Sector S(i):** the `sector` column of `data/store/meta/universe.csv` (iShares labels, 11 classes
  plus one "Other" which is dropped; `industry` is empty). **Look-ahead risk: the labels are today's,
  not point-in-time.** They are known to differ from history for reclassified names (examples: the
  2018 GICS move of Alphabet, Meta and Netflix to Communication, the 2023 move of Visa and
  Mastercard to Financials, Real Estate carved out in 2016). Affected names are a few percent of the
  universe and bias the peer median only mildly, but the bias is real and is reported, not hidden.
  A sector-date is used only if it has at least 15 eligible names (this drops Real Estate and
  Communication in the early years). Labels are missing for 118 of 772 priced S&P members (15%):
  those names are excluded, which is a selection (see section 6).
- **Peer baseline:** the median over the other eligible names of the same sector on the same date
  (leave-one-out). Median, not mean, so one outlier does not move the baseline.
- **Rebalance and timing:** all signals use data to the close of t; weights are set at the close of t
  and earn the return of t+1 (repo contract). Between rebalances positions hold shares and weights
  drift; no daily rebalancing to constant weights.
- **Gap screen:** as in the repo (overnight gap > 3 sd of 60-day volatility in t-5..t blocks a new
  entry). It is a crude stand-in for an earnings filter, which the store lacks.
- **Costs:** 5 bp per side on all turnover (2x = 10 bp), 50 bp a year on shorts; a stress run at
  150 bp a year on shorts because the extreme-loser and extreme-winner shorts are the hardest to
  borrow. Fills at the signal-day close. Idle cash earns nothing in the headline.
- **Alpaca implication of shorts:** single-stock shorts need a margin account and borrow
  availability. Hard-to-borrow names, fees and recalls are not modelled in a paper account, so a
  paper result with single-stock shorts is optimistic. Live-trial forms are therefore the long-only
  versions (A2, B1, B2) hedged with ETF shorts, which are easy to borrow. A1 is research-only unless
  its gross spread clearly exceeds its cost and its short-leg borrow assumption survives the stress.

### A1. Monthly sector-relative reversal (long-short, sector-neutral)

- Signal: `s = R(t-L+1..t) - median_peers R(t-L+1..t)`, simple return over L days.
- Rebalance at the last trading day of each month. Within each eligible sector, long the lowest
  fraction q of `s`, short the highest q. Total gross 1.0 (0.5 per side), split equally across
  eligible sectors, equal weight within a side. Buy/hold band: a held name stays while it is within
  the extreme 2q. Holding period one month (to the next rebalance). No stops.
- Sizing: dollar-neutral and sector-neutral by construction. Needs at least 3 names per side in a
  sector, otherwise the sector is skipped.
- Grid: L in {10, 21} x q in {0.10, 0.20} = 4 trials.

### A2. Event-triggered sector-relative reversal, long-only with sector-ETF hedge

- Signal: `z = (R(t-9..t) - median_peers R(t-9..t)) / (sd_i x sqrt(10))`, where `sd_i` is the
  stock's own daily return sd over the 60 days ending t-1.
- Sector-crash gate: no entry if the sector's equal-weight 10-day return is below minus 2 times the
  sector's 60-day daily sd x sqrt(10) (the whole sector fell: that is news, not a stock-specific
  deviation).
- Entry at the close of t if `z <= -theta` and the gap screen allows it. Exit at the close of the
  first day with `z >= -0.25`, or after H trading days, whichever comes first.
- Sizing: 1% of capital per position, at most 40 open positions (lowest z first when over the cap).
  Each position is hedged with a short of its sector's SPDR ETF for the same dollar amount (no fitted
  beta, to avoid a free parameter). Sectors with no ETF on a date (Communication before XLC, Real
  Estate before XLRE) are not traded then.
- Grid: theta in {1.5, 2.0, 2.5} x H in {5, 10} = 6 trials.

### A3. A1 conditioned on relative volatility and turnover

- Base rules of A1 with L = 21, q = 0.20 fixed in advance (not taken from A1 results). The tradable
  set within each sector is restricted to: C1, relative volatility `sd_i(60) / median_peers sd(60) > 1`;
  C2, relative turnover `dollar volume_i(60d median) / median_peers < 1`; C3, both. Dai et al.
  report faster reversal with higher volatility and stronger reversal with lower turnover.
- Sector skipped if fewer than 3 qualified names per side.
- Grid: C1, C2, C3 = 3 trials.

### B1. Sector-relative 52-week-high leaders (long-only, sector-neutral)

- `nearness = adjusted close(t) / max adjusted close(t-251..t)`. `rel = nearness - median_peers nearness`.
- Monthly rebalance (last trading day). Within each eligible sector, hold the top fraction q by
  `rel`, subject to the absolute threshold `nearness >= 0.90`. Kept while in the top 2q and
  `nearness >= 0.80`. Equal capital per eligible sector, equal weight within; a sector with no
  qualifying name is held in cash (no redistribution).
- Variant `hedge`: a short of SPY x the basket's trailing 60-day beta (as `resid_reversal` B3).
- Grid: q in {0.20, 0.33} x hedge in {no, yes} = 4 trials.

### B2. Threshold-triggered sector-relative momentum (long-only)

- `m = R(t-251..t-21) - median_peers R(t-251..t-21)` (12-1 month, one month skipped).
  `te` = sd of the daily return difference to the peer-median daily return over the same 231 days,
  times sqrt(231). `z = m / te` (the residual-momentum scaling of Blitz et al., with the sector median
  instead of factor betas).
- At each month end: enter names with `z >= theta`; exit names with `z < theta_exit`. Weight 1/N of
  names held, capped at 5% per name; the rest is cash (variable exposure, reported).
- Grid: theta in {0.75, 1.0, 1.5} x theta_exit in {0, 0.5} = 6 trials.

## 4. Trial count

| Candidate | Trials |
|---|---|
| A1, A2, A3 | 4 + 6 + 3 = 13 |
| B1, B2 | 4 + 6 = 10 |
| Baselines (plain unadjusted 21-day reversal, plain market-wide 12-1 momentum top quintile) | 2 |
| Label robustness, one run per candidate with sector assigned as in `residual_reversal` (R²-chosen ETF) | 5 |
| **Programme total** | **30** |

The deflated Sharpe is computed twice: with the candidate's own grid and with 30. A pass needs the
30-trial figure to be at least 0.95. Anything else run later adds to the 30.

## 5. Validation protocol (per docs/RESULTS.md)

1. Development period to 2021-12-31, evaluation from 2013 (training 2010-2012 on survivor-lighter
   years; 2005-2009 reported separately and flagged). Holdout 2022-01-01 to the last date, read once,
   after the design is frozen; `holdout` and `oos` flags and `read_count: 1` in `summary.json`.
2. Walk-forward: expanding window, one-year test folds, plateau selection from
   `quantdesk/validation.py` on the grid above; the in-sample optimum is reported too. `folds.json` and
   `sensitivity.json` written.
3. Headline: net Sharpe on `oos = 1`, `holdout = 0`, 95% bootstrap interval. Benchmarks: SPY and the
   equal-weight holding of the same point-in-time universe (`bench_ew`); for B also sector-neutral
   equal weight of the universe. Baselines in section 4 are the within-family comparison: the
   paired-bootstrap interval of the Sharpe difference must exclude zero.
4. Costs: 5 bp (base) and 10 bp (2x), `costs.json` with a break-even; short-borrow stress at
   150 bp a year.
5. Pass (all): net Sharpe >= 0.5 at 5 bp; > 0 at 10 bp; bootstrap lower bound > 0; deflated Sharpe
   (30 trials) >= 0.95; Sharpe excluding 2020 >= 0.3; beats its baseline (interval excludes zero);
   2010-onward Sharpe not below the full-period Sharpe by more than 30%; B1 and B2 also need
   positive alpha (Newey-West t > 2) on `mom_rot_sp500`.
6. Look-ahead test per module: truncating or altering all prices after day t must not change any
   weight at or before t; peer medians and labels must only use eligible names at t; the signal at t
   must not depend on t+1 data. Add a test that shuffling the future of one peer changes no past
   weight.
7. Output goes to `history/snapshots/local-2026-12/<strategy_id>/` (or the date of the run), with
   parameters in `config/strategies.yaml` and grids in `config/research/sector_relative.yaml`.

## 6. Data gaps and biases

| Issue | Effect |
|---|---|
| No delisted stocks (about 53% of point-in-time S&P members priced in 2001-07, 74% in 2010-19, 93% in 2020-26 in the repo's earlier run; 772 of 1,209 ever-members priced now) | A: losers that collapsed are missing, and the loser long leg would have bought them; takeover jumps in the short leg also missing. Results overstated. B: winners that later crashed (2000-02, 2008) are missing, so momentum-crash risk is understated. Report 2010 onward separately and treat earlier numbers as indicative. |
| Sector labels are today's | Peer medians contain a few percent of mislabelled names in the past. Mild, unknown sign. Robustness run with the repo's R²-based assignment. |
| 118 of 772 priced members have no sector label (15%); labels exist mostly for survivors and current members | Selection toward survivors. Coverage check at 2012-06: 349 of 372 priced members labelled; 2024-06: 476 of 488; 2005-06: 277 of 319. Gap is worst in the early years. |
| Small sectors (Real Estate and Communication under 15 names for years) | Dropped by the size rule; fewer sectors early on. |
| No earnings calendar, no analyst revisions | A cannot replicate Dai et al. or Da et al. filters. The gap screen is a weak proxy (it moved Sharpe by about 0.1 in the earlier test). |
| Ticker reuse and renames in the membership file (repair in progress) | Possible wrong history for a few names. Re-run the coverage audit before the first run. |
| Dollar volume uses adjusted close x volume | Approximate liquidity floor. |
| Borrow and impact modelled crudely | Short legs optimistic. |

## 7. Order of work and effort

1. Data audit and shared module (sector panel, leave-one-out peer median, size rule, look-ahead tests),
   no returns looked at: 1 day. Freeze the YAML at the end of this step.
2. B2, then B1 (monthly, cheap, best prior): 1 day each including snapshot and summary.
3. A1 (monthly sector-relative reversal; the fair test of the horizon the existing book never ran):
   1 day.
4. A2 and A3 only after A1 is run; A3 needs A1's plumbing. A2 is daily and event-driven and needs
   the ETF-hedge accounting: 2 days. Costs of A2 are the main risk given what the weekly book showed.
5. Opus review of each result before any status above `research`; the holdout read once at the end
   of the programme: 0.5 day. Total about 6-7 working days.

Prior expectations (not results): B2 and B1 likely deliver a Sharpe close to existing momentum
rotation with little incremental alpha; A1 is the better-supported reversal test but net edge after
costs is doubtful; A2 and A3 are least likely to clear the pass bar. A null result for all five is a
plausible and useful outcome.
