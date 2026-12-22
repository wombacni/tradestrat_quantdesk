# Audit of the 30 existing strategies

Team 1A, 22 December 2026. Diagnosis only, nothing was tuned. Rules: `../PROTOCOL.md`. All numbers for
reuse: `audit.json`. Tables are filled by `scripts/nl/audit/build_audit.py`.

## 1. Verdict

**None of the 30 strategies has a proven edge, and none reaches Tier A.** After correction for 30 looks the best alpha
(DAX opening range, t 1.96) is what the luckiest of 30 skill-less strategies would show (expected best t: 2.07); 0 of 30 pass
Benjamini-Hochberg at 10%. Five ideas deserve work (one is the 15:40 form of
`meanrev_etf_opt`), four records can stay as they are, 22 records and the 18 overlays should be closed.

How to read the table. *Alpha* is what remains after the benchmark (SPY; QQQ for the two Nasdaq books). *Net Sharpe* is return
above the T-bill per unit of risk: a strategy that merely owns shares gets a high P(net Sharpe > 0) from the share market
itself, so **the alpha columns are the ones that count**. Percentages are rounded to 5 points; the range is the result under a
skeptical and an open prior.

<!-- T:verdicts -->
| Strategy | Verdict | P(alpha > 0) | P(alpha IR > 0.3) | P(net Sharpe > 0) | P(net Sharpe > 0.3) | Main flaw |
|---|---|---|---|---|---|---|
| `meanrev_etf_opt@15:40` | **improve** | 85% (70% to 85%) | 40% | >95% | 70% | Best 10 days give all of the alpha, 2020 and 2022 give 96%; tested on SPY and QQQ only, the live book adds IWM and DIA and reads the IEX feed |
| `portfolio_core` | **improve** | 65% (50% to 65%) | 15% | 95% | 55% | 63% of its weight sits in a sleeve that is 19% invested and earns no interest; two of three parts are the same bet |
| `mom_rot_ndx100` | **improve** | 65% (50% to 65%) | 10% | 95% | 50% | Five names, 44% volatility in 2022-26, top 5 names 68% of the holdout gain, survivorship before 2019 |
| `dual_momentum_etf` | **improve** | 65% (55% to 65%) | 10% | 95% | 45% | A SPY trend rule in disguise (trend beta 0.33, t 7.5); one asset at a time; alpha gone once trend is counted |
| `mom_rot_sp500` | **improve** | 60% (50% to 60%) | 10% | 95% | 45% | Same bet as ndx100; level with SPY only on its own rebalance day (3rd best of 21) |
| `orb_dax_futures` | **hold** | 75% (65% to 80%) | 25% | 70% | 25% | Best alpha t of all (1.96), about what the luckiest of 30 would show; CFD quotes, cannot be traded on Alpaca |
| `open_eu_orb` | **hold** | 75% (65% to 80%) | 25% | 70% | 20% | Same rule as orb_dax_futures at CFD costs; negative at double cost |
| `mom_rot_sectors` | **hold** | 65% (50% to 65%) | 10% | 95% | 45% | Momentum beta 0.52 and nothing left; ETF list chosen with hindsight |
| `pairs_coint` | **hold** | 50% (45% to 50%) | 5% | 60% | 10% | 0.1% a year at 2% exposure; same-close fill; no gain since 2022 |
| `portfolio_multi` | **retire** | 75% (55% to 75%) | 20% | 95% | 55% | 97% pairs by weight, 0.6% volatility, earns almost nothing |
| `meanrev_index_etf` | **retire** | 70% (55% to 70%) | 15% | 95% | 45% | Published Sharpe 0.78 needs the closing price it fills at; alpha 0.0% at lag 1 |
| `meanrev_etf_opt` | **retire** | 60% (50% to 60%) | 15% | 90% | 40% | Lag-1 form loses the effect in 2011-21; only the 15:40 form is worth keeping |
| `vix_term_regime` | **retire** | 45% (45% to 50%) | 5% | 90% | 30% | A trend rule (trend beta 0.35, t 13); alpha -3.5% since 2022, drawdown larger than SPY |
| `vix_vrp_spy` | **retire** | 40% (40% to 45%) | 5% | 95% | 40% | Beta 0.68 and no alpha |
| `open_us_orb` | **retire** | 35% (35% to 40%) | 5% | 35% | 5% | No edge on QQQ or SPY |
| `vix_spike_spy` | **retire** | 30% (30% to 35%) | <5% | 80% | 15% | 15 episodes; -39% in 2008 |
| `sector_rel_high_leaders` | **retire** | 25% (15% to 25%) | <5% | 95% | 35% | Market beta, alpha -1.7% |
| `sector_rel_resid_mom` | **retire** | 25% (15% to 25%) | <5% | 95% | 45% | SPY with extra steps: R2 0.92, alpha -0.8%; weights not normalised |
| `meanrev_etf_fresh` | **retire** | 20% (15% to 25%) | <5% | 65% | 10% | Sharpe 0.73 becomes 0.00 at lag 1: no edge on 22 other ETFs |
| `swing_ndx100` | **retire** | 20% (20% to 35%) | <5% | 30% | <5% | 6% invested, no alpha |
| `sector_rel_reversal_event` | **retire** | 20% (20% to 35%) | <5% | 20% | <5% | No gross edge, 3 positions |
| `sector_rel_reversal_monthly` | **retire** | 15% (15% to 30%) | <5% | 20% | <5% | No gross edge |
| `sector_rel_reversal_conditioned` | **retire** | 10% (10% to 25%) | <5% | 20% | <5% | No gross edge |
| `qm_episodic_pivot` | **retire** | 10% (10% to 25%) | <5% | 20% | <5% | Same-close fill, outlier trades, loses since 2024 |
| `pullback_stocks_st` | **retire** | 10% (10% to 25%) | <5% | 95% | 45% | 95% SPY; the stock part subtracts |
| `meanrev_etf_book` | **retire** | 5% (5% to 10%) | <5% | 50% | 5% | Sharpe 0.59 becomes 0.0 at lag 1, alpha -4.4% (t -2.0) |
| `swing_sp500` | **retire** | 5% (5% to 20%) | <5% | 15% | <5% | Loses since 2022 (Sharpe -0.70) |
| `qm_parabolic_short` | **retire** | 5% (5% to 20%) | <5% | 5% | <5% | Sharpe 0.44 is a same-close fill; -0.20 and -1.08 at lag 1; borrow unknown |
| `qm_breakout` | **retire** | 5% (5% to 15%) | <5% | 5% | <5% | Loses before costs |
| `resid_reversal_sp500` | **retire** | 5% (5% to 15%) | <5% | 5% | <5% | Costs exceed the gross return |
| `pairs_distance` | **retire** | 5% (<5% to 10%) | <5% | 10% | <5% | Loses after cost |
| 18 VIX overlays (`*__ov_*`) | **retire** | 15% (median; best cell 55%) | <5% | as base | as base | Lower the Sharpe of the base in 17 of 18 cases since 2022; built on same-close bases |
<!-- /T -->

**These percentages are mostly prior, not proof.** With 5 clean years the holdout can only detect a Sharpe of about 1.3 (80%
power); 11 years of development detect 0.85. For the momentum books the prior alone says 65%, the data leave it at 60 to 65%.
Only six entries end above their prior: the 15:40 reversal, dual momentum, the original index reversal, both DAX records and
the multi book. The 15:40 rule (70% to 85%) shows the only clear rise in something that can be traded on Alpaca.

## 2. Are the published numbers right?

**The arithmetic is right, several labels are wrong.** All 54 record files reproduce within 0.005 (point, double cost, holdout).
The twelve strategies re-implemented without the original code (`rederive_*.md`) reproduce to rounding once documented details
are taken from the code. From the text alone, reversal, `vix_term_regime`, `sector_rel_resid_mom` and the core book match (daily
correlation above 0.99); the four rotation books (0.94 to 0.97) and `qm_parabolic_short` (0.90 to 0.96) do not: their written
rules are incomplete. No look-ahead was found in any strategy: decisions do not change when later data are cut or scrambled.

Errors in existing records, most serious first:

1. **Nine headlines and all 18 overlays use a fill that cannot be traded** (signal from the closing price, bought at that
   close): `meanrev_index_etf`, `_fresh`, `_book`, both pairs, `portfolio_multi`, `qm_episodic_pivot`, `qm_parabolic_short`,
   `resid_reversal_sp500`. Published Sharpe at lag 1 on the same basis: 0.78 becomes 0.33, 0.73 becomes 0.04, 0.59 becomes
   0.04; the parabolic short 0.14 (frozen set) becomes −0.20. The lead checked the first two with separate code.
2. **Six records marked out of sample are not.** The lag-1 records use parameters chosen on the same years. `mom_rot_ndx100`:
   information ratio 0.50 published, 0.27 on the walk-forward path. The note discloses it, the `oos` flag does not.
3. **A deflated Sharpe of 0.99 does not mean skill here.** It tests against zero, not against the market: SPY itself scores 0.98
   in the `vix_term_regime` test, and the strategy minus its matched blend scores 0.06. With 5,000 trials and the textbook null
   variance no record passes 0.95 (highest 0.49).
4. **Wrong company in the price store:** `EP` (El Paso is priced as Empire Petroleum, held on 522 days), `WEN` and `CB` in early
   years, `PARA`. **Broken spin-off adjustments:** DHR on 5 July 2016 shows +61%, XRX on 3 January 2017 +38%, EXPE on 21 December
   2011 −34%. Effect on the S&P 500 book: Sharpe 0.62 to 0.60; on ndx100 0.01.
5. `sector_rel_*` books that use `hold_weights` never divide by book value (exposure 0.68 to 1.21) and pay cost on price
   drift. Effect on `sector_rel_resid_mom`: 0.91 to 0.89.
6. The reversal sleeve of `portfolio_core` earns no interest on idle cash. With interest the holdout Sharpe (excess) is 0.72, not 0.55.
7. Three 2026 holidays count as trading days in the ETF records; `docs/STRATEGIES.md` is stale for pairs and pullback; 42 of 48
   records lack the `lag` field. `vix_term_regime/returns.csv` equals SPY's daily return on 77% of days (public-repo rule).
8. "About 5,000 trials" is the sum of the records' counters (5,015). Counting each programme once gives about 1,450.

## 3. Evidence per strategy

Net, in excess of the T-bill, on a tradable path where one exists. Development = walk-forward days (the four rotation books at
lag 0, the only walk-forward path there is); holdout = 2022 to 11 December 2026 (from 2024 for ORB and `qm_`), already read
before. Intervals: 95% stationary bootstrap. Drawdowns are on excess returns.

<!-- T:evidence -->
| Strategy | Published (metric) | Honest Sharpe, development | Holdout | Alpha vs benchmark, all (t) | Six-factor alpha (t) | R² | Max drawdown |
|---|---|---|---|---|---|---|---|
| `meanrev_etf_opt@15:40` | n/a | 0.80 [0.20, 1.41] | 0.77 [0.24, 1.32] | +2.0% (1.67) | n/a | n/a | n/a |
| `portfolio_core` | 0.89 (SR) | 0.79 [0.26, 1.38] | 0.72 [−0.03, 1.52] | +2.3% (1.04) | +1.8% (0.91) | 0.69 | −28% |
| `mom_rot_ndx100` | 0.50 (IR) | 0.89 [0.34, 1.45] | 0.61 [−0.21, 1.45] | +4.6% (0.84) | +9.0% (1.76) | 0.62 | −46% |
| `dual_momentum_etf` | −0.17 (IR) | 0.58 [0.11, 1.12] | 0.23 [−0.56, 1.08] | +2.0% (0.89) | +1.2% (0.52) | 0.49 | −35% |
| `mom_rot_sp500` | 0.33 (IR) | 0.48 [0.06, 0.92] | 0.59 [−0.20, 1.41] | +4.8% (1.02) | +4.5% (1.10) | 0.63 | −66% |
| `orb_dax_futures` | 0.49 (SR) | 0.49 [−0.19, 1.19] | 0.82 [−0.32, 1.77] | +6.4% (1.96) | +6.1% (1.84) | 0.01 | −22% |
| `open_eu_orb` | 0.51 (SR) | 0.51 [−0.20, 1.21] | 0.61 [−0.61, 1.65] | +6.4% (1.82) | +6.2% (1.72) | 0.01 | −22% |
| `mom_rot_sectors` | 0.13 (IR) | 0.46 [0.05, 0.89] | 0.42 [−0.38, 1.25] | +2.6% (0.66) | +1.3% (0.37) | 0.57 | −49% |
| `pairs_coint` | 0.35 (SR) | 0.41 [0.04, 0.78] | −0.11 [−0.85, 0.59] | +0.1% (1.55) | +0.1% (1.57) | 0.02 | −1% |
| `portfolio_multi` | 1.08 (SR) | 0.98 [0.39, 1.59] | 0.66 [−0.12, 1.52] | +0.3% (1.94) | +0.2% (1.84) | 0.49 | −2% |
| `meanrev_index_etf` | 0.78 (SR) | 0.21 [−0.23, 0.74] | 0.69 [−0.14, 1.49] | +0.0% (0.01) | −0.6% (−0.30) | 0.32 | −23% |
| `meanrev_etf_opt` | 0.44 (SR) | 0.43 [−0.10, 1.10] | 0.65 [−0.12, 1.44] | +0.7% (0.35) | +0.5% (0.23) | 0.33 | −21% |
| `vix_term_regime` | 0.97 (SR) | 0.92 [0.41, 1.43] | 0.01 [−0.98, 1.00] | +1.5% (0.71) | +2.2% (0.96) | 0.47 | −34% |
| `vix_vrp_spy` | 0.55 (SR) | 0.48 [0.07, 0.99] | 0.39 [−0.27, 1.14] | +0.5% (0.25) | −0.4% (−0.21) | 0.65 | −35% |
| `open_us_orb` | −0.28 (SR) | −0.28 [−1.08, 0.58] | 0.36 [−0.74, 1.41] | −0.6% (−0.14) | −0.8% (−0.20) | 0.00 | −38% |
| `vix_spike_spy` | 0.13 (SR) | 0.04 [−0.26, 0.42] | 0.64 [0.13, 1.30] | −2.5% (−1.30) | −3.4% (−1.67) | 0.40 | −39% |
| `sector_rel_high_leaders` | 0.81 (SR) | 0.77 [0.16, 1.48] | 0.28 [−0.45, 1.08] | −0.7% (−0.43) | −1.7% (−1.05) | 0.80 | −30% |
| `sector_rel_resid_mom` | 0.91 (SR) | 0.87 [0.27, 1.54] | 0.34 [−0.44, 1.17] | −0.3% (−0.25) | −0.8% (−0.68) | 0.92 | −35% |
| `meanrev_etf_fresh` | 0.73 (SR) | −0.01 [−0.46, 0.44] | 0.05 [−0.76, 0.88] | −2.1% (−1.69) | −2.3% (−1.86) | 0.31 | −19% |
| `swing_ndx100` | −1.05 (IR) | 0.24 [−0.38, 0.77] | −0.16 [−0.99, 0.62] | +0.1% (0.10) | +0.2% (0.23) | 0.03 | −9% |
| `sector_rel_reversal_event` | −0.27 (SR) | −0.27 [−0.81, 0.26] | 0.06 [−0.63, 0.85] | −0.1% (−0.37) | −0.0% (−0.13) | 0.01 | −3% |
| `sector_rel_reversal_monthly` | −0.22 (SR) | −0.22 [−0.87, 0.40] | −0.06 [−0.82, 0.71] | −1.8% (−0.96) | −1.3% (−0.68) | 0.07 | −30% |
| `sector_rel_reversal_conditioned` | −0.02 (SR) | −0.02 [−0.55, 0.48] | −0.19 [−1.02, 0.66] | −1.2% (−0.80) | −0.8% (−0.55) | 0.14 | −23% |
| `qm_episodic_pivot` | 0.16 (SR) | 0.16 [−0.28, 0.53] | −0.41 [−1.57, 0.62] | −0.6% (−0.21) | +0.2% (0.08) | 0.06 | −44% |
| `pullback_stocks_st` | −0.28 (IR) | 0.55 [0.16, 1.01] | 0.12 [−0.57, 0.86] | −0.7% (−0.77) | −1.7% (−1.66) | 0.92 | −58% |
| `meanrev_etf_book` | 0.59 (SR) | 0.06 [−0.43, 0.61] | −0.28 [−1.03, 0.45] | −4.4% (−2.03) | −4.7% (−2.14) | 0.40 | −33% |
| `swing_sp500` | −0.55 (IR) | 0.10 [−0.32, 0.49] | −0.70 [−1.38, −0.06] | −0.7% (−0.90) | −0.8% (−0.98) | 0.07 | −18% |
| `qm_parabolic_short` | 0.44 (SR) | −0.20 [−0.62, 0.19] | −1.08 [−2.09, 0.00] | −1.8% (−1.61) | −2.3% (−2.07) | 0.03 | −47% |
| `qm_breakout` | −0.41 (SR) | −0.41 [−0.87, 0.01] | 0.21 [−1.06, 0.83] | −0.4% (−1.91) | −0.4% (−1.99) | 0.01 | −9% |
| `resid_reversal_sp500` | −0.34 (SR) | −0.19 [−1.26, 0.58] | −0.64 [−1.36, 0.10] | −2.4% (−1.55) | −2.8% (−1.81) | 0.06 | −35% |
| `pairs_distance` | −0.18 (SR) | −0.11 [−0.53, 0.28] | −0.62 [−1.46, 0.25] | −0.3% (−1.63) | −0.2% (−1.38) | 0.10 | −5% |
<!-- /T -->

For `resid_reversal_sp500`, both pairs and `qm_episodic_pivot` only a same-close path exists; their numbers are upper bounds.

### What the returns are made of

Daily regressions, Newey-West errors. A star marks |t| above 2. The last two factors are ours: buying SPY after a weak five days,
and following SPY's own trend. Neither is a tradable product.

<!-- T:betas -->
| Strategy | Market | Size | Value | Profitability | Investment | Momentum | Index reversal | SPY trend | Alpha, 8 factors (t) |
|---|---|---|---|---|---|---|---|---|---|
| `portfolio_core` | 0.62* | 0.07* | −0.04 | −0.17* | −0.01 | 0.21* | 0.07* | −0.01 | +1.9% (0.98) |
| `mom_rot_ndx100` | 1.19* | −0.04 | −0.25* | −0.76* | −0.45* | 0.56* | 0.03 | 0.12* | +8.8% (1.72) |
| `dual_momentum_etf` | 0.52* | 0.02 | −0.02 | 0.01 | 0.10 | 0.19* | 0.11* | 0.33* | −1.0% (−0.51) |
| `mom_rot_sp500` | 1.21* | 0.10* | 0.18* | −0.68* | −0.09 | 0.67* | 0.02 | 0.06 | +4.1% (1.02) |
| `orb_dax_futures` | −0.04 | 0.02 | −0.06* | 0.02 | 0.02 | −0.01 | −0.05* | −0.03 | +6.0% (1.80) |
| `open_eu_orb` | −0.05* | 0.02 | −0.04 | 0.02 | 0.00 | −0.01 | −0.06* | −0.05 | +6.1% (1.69) |
| `mom_rot_sectors` | 0.96* | 0.30* | 0.22* | −0.19* | 0.03 | 0.52* | 0.05* | 0.09* | +0.7% (0.20) |
| `pairs_coint` | 0.00* | 0.00 | −0.00 | 0.00 | −0.00 | −0.00 | 0.00 | −0.00* | +0.1% (1.64) |
| `portfolio_multi` | 0.02* | 0.01* | −0.00 | −0.01* | −0.00 | 0.01* | 0.00* | 0.00 | +0.2% (1.92) |
| `meanrev_index_etf` | 0.28* | 0.01 | −0.00 | 0.03 | −0.00 | 0.02 | 0.11* | −0.06* | −0.5% (−0.30) |
| `meanrev_etf_opt` | 0.29* | 0.01 | 0.03 | −0.00 | −0.02 | 0.04* | 0.12* | −0.07 | +0.6% (0.36) |
| `vix_term_regime` | 0.43* | 0.03 | −0.05 | −0.03 | −0.02 | −0.04* | −0.11* | 0.35* | +1.5% (0.92) |
| `vix_vrp_spy` | 0.68* | −0.06 | −0.03 | 0.04 | 0.20* | 0.08* | 0.09* | 0.06 | −1.0% (−0.51) |
| `open_us_orb` | −0.03 | −0.02 | 0.04 | −0.02 | −0.06 | 0.00 | −0.07* | −0.10* | −0.7% (−0.17) |
| `vix_spike_spy` | 0.42* | −0.18* | 0.02 | 0.11* | 0.07 | 0.01 | 0.07* | −0.38* | −2.1% (−1.29) |
| `sector_rel_high_leaders` | 0.73* | −0.00 | 0.06* | 0.10* | 0.21* | 0.11* | 0.03* | 0.01 | −1.6% (−1.03) |
| `sector_rel_resid_mom` | 0.93* | 0.08* | 0.11* | 0.03 | 0.12* | 0.15* | −0.03* | −0.01 | −0.8% (−0.71) |
| `meanrev_etf_fresh` | 0.19* | −0.02 | 0.01 | 0.01 | 0.04 | −0.00 | 0.07* | −0.03 | −2.3% (−1.97) |
| `swing_ndx100` | 0.02* | 0.02* | −0.00 | −0.00 | −0.01 | 0.02* | −0.01* | 0.04* | +0.1% (0.15) |
| `sector_rel_reversal_event` | −0.00 | 0.01* | −0.01* | 0.00 | 0.00 | −0.00 | −0.00 | −0.01* | −0.0% (−0.07) |
| `sector_rel_reversal_monthly` | 0.05 | 0.04 | −0.07 | 0.01 | 0.12* | −0.10* | 0.00 | −0.11* | −1.0% (−0.54) |
| `sector_rel_reversal_conditioned` | 0.05* | 0.04* | −0.00 | 0.03 | 0.03 | −0.12* | −0.02* | −0.06* | −0.7% (−0.46) |
| `qm_episodic_pivot` | 0.12* | 0.09* | −0.08* | −0.17* | −0.07 | −0.11* | −0.03* | 0.06* | +0.1% (0.04) |
| `pullback_stocks_st` | 0.95* | −0.10* | 0.04* | 0.13* | 0.14* | 0.05* | 0.03* | −0.04* | −1.6% (−1.66) |
| `meanrev_etf_book` | 0.39* | −0.00 | 0.02 | 0.03 | 0.05 | 0.02 | 0.12* | 0.02 | −5.1% (−2.49) |
| `swing_sp500` | 0.04* | 0.03* | 0.01 | −0.02 | 0.01 | 0.04* | −0.01* | 0.04* | −0.9% (−1.20) |
| `qm_parabolic_short` | −0.02* | −0.02 | 0.00 | 0.07* | 0.04* | 0.01 | 0.03* | 0.01 | −2.4% (−2.22) |
| `qm_breakout` | 0.00* | 0.00 | 0.00 | 0.00 | −0.00 | 0.00 | −0.00* | 0.00* | −0.4% (−2.03) |
| `resid_reversal_sp500` | 0.04* | 0.05 | 0.02 | 0.02 | −0.07 | 0.06* | −0.00 | −0.05* | −2.7% (−1.72) |
| `pairs_distance` | 0.01* | −0.01 | 0.00 | −0.00 | 0.00 | −0.01* | 0.00 | −0.01* | −0.2% (−1.20) |
<!-- /T -->

- **Stock momentum is momentum plus unprofitable growth.** Market beta 1.2, momentum beta 0.56 and 0.67, profitability beta −0.76
  and −0.68. The remaining alpha (9.0% and 4.5% a year, t 1.8 and 1.1) is before survivorship, which alone is worth 1 to 4 points.
- **Dual momentum and the VIX term rule are SPY trend-following.** Counting trend takes alpha to −1.0% and 1.5%, neither significant.
- **`sector_rel_resid_mom` and `pullback_stocks_st` are SPY** (R² 0.92) with a slightly negative alpha.
- **The reversal books carry market beta of 0.2 to 0.4** and a reversal beta with t of 3 to 5, and no alpha at lag 1.

### Three findings that change how the live books should be seen

- **Rebalance-day luck.** `mom_rot_sp500` equals SPY in 2005-21 only because it trades on the last day of the month: Sharpe
  0.62 against a median of 0.49 over 21 possible days (rank 3 of 21). In the holdout the same day was nearly the worst (0.68 against
  0.84). Best and worst day differ by 0.2 to 0.6 Sharpe in every rotation book. (Total-return Sharpe, frozen rule at lag 1.)
- **The index reversal is real but almost untradable a day late.** After a weak close (IBS < 0.15) the four index ETFs gain 18 bp
  more than on other days (t 4.1, 1,749 distinct days). Waiting for the next close loses it. With the 15:40 price, as the paper
  book trades, SPY and QQQ keep Sharpe 0.81 and 0.77, at double cost 0.71 and 0.66. Alpha is 2.0% a year (t 1.7), at double cost
  1.5% (t 1.2). The best 10 days supply all of it. It behaves like insurance sold in panics.
- **Volatility of the momentum books is a bet on a few names:** 44% a year since 2022 (`live-candidates-review.md`).

## 4. Correlation and combinations

**The six live paper books are about two independent bets,** 1.6 in the 15% worst SPY months (eigenvalue count of the
correlation matrix). All 28 single strategies together hold about 8 bets, 6 in bad months.

<!-- T:paper_corr -->
| All days / stress months | `mom_rot_ndx100` | `mom_rot_sp500` | `mom_rot_sectors` | `dual_momentum_etf` | `meanrev_etf_opt` | `portfolio_core` |
|---|---|---|---|---|---|---|
| `mom_rot_ndx100` | 1 | 0.76 / 0.83 | 0.57 / 0.71 | 0.58 / 0.74 | 0.37 / 0.52 | 0.81 / 0.83 |
| `mom_rot_sp500` | 0.76 / 0.83 | 1 | 0.73 / 0.83 | 0.56 / 0.77 | 0.38 / 0.54 | 0.81 / 0.84 |
| `mom_rot_sectors` | 0.57 / 0.71 | 0.73 / 0.83 | 1 | 0.58 / 0.80 | 0.41 / 0.60 | 0.67 / 0.81 |
| `dual_momentum_etf` | 0.58 / 0.74 | 0.56 / 0.77 | 0.58 / 0.80 | 1 | 0.54 / 0.65 | 0.68 / 0.82 |
| `meanrev_etf_opt` | 0.37 / 0.52 | 0.38 / 0.54 | 0.41 / 0.60 | 0.54 / 0.65 | 1 | 0.72 / 0.87 |
| `portfolio_core` | 0.81 / 0.83 | 0.81 / 0.84 | 0.67 / 0.81 | 0.68 / 0.82 | 0.72 / 0.87 | 1 |
<!-- /T -->

What diversifies: the DAX opening range (−0.05 to the core book, also in stress), stock reversal (0.0 to 0.2) and pairs (0.1,
rising to 0.35 in stress). DAX is the only one of these with a positive alpha in both periods, and Alpaca does not offer it (judgement).
The full 30 × 30 matrices (daily, weekly, calm, stress) are in `audit.json`.

Nine combinations, weights by rule only, monthly, through the day before, cost on weight changes. SPY's Sharpe is 0.89 in 2011-21 and
0.39 in 2022-26, the core book's 0.69 and 0.72, that of the part that looked best in 2011-21 (`mom_rot_ndx100`) 0.96 and 0.61. A
mix of SPY and T-bills at equal volatility has the same excess Sharpe as SPY.

<!-- T:combos -->
| Combination | Sharpe 2011-21 | Sharpe 2022-26 | Alpha vs SPY 2011-21 (t) | Alpha 2022-26 (t) | Sharpe minus SPY 2022-26, 95% | Minus core 2022-26, 95% | Minus best part 2022-26, 95% |
|---|---|---|---|---|---|---|---|
| Six live books, equal capital | 0.81 [0.28, 1.42] | 0.64 [−0.11, 1.45] | +1.0% (0.40) | +7.6% (1.21) | [−0.35, 0.83] | [−0.37, 0.20] | [−0.37, 0.44] |
| Five single paper books, inverse volatility | 0.78 [0.25, 1.40] | 0.61 [−0.14, 1.45] | +0.3% (0.11) | +6.3% (1.14) | [−0.36, 0.80] | [−0.41, 0.20] | [−0.46, 0.47] |
| Five single paper books, equal risk | 0.58 [0.07, 1.23] | 0.66 [−0.11, 1.45] | −1.7% (−1.08) | +3.1% (1.33) | [−0.28, 0.82] | [−0.36, 0.26] | [−0.48, 0.64] |
| P5 + DAX + pairs, inverse volatility † | 0.84 [0.31, 1.43] | 0.89 [0.08, 1.75] | +0.9% (0.56) | +5.0% (1.95) | [−0.14, 1.12] | [−0.20, 0.58] | [−0.29, 0.86] |
| P5 + DAX + pairs, equal risk † | 0.65 [0.12, 1.31] | 0.84 [0.08, 1.68] | −0.7% (−0.56) | +3.5% (1.84) | [−0.16, 1.05] | [−0.24, 0.51] | [−0.33, 0.82] |
| All 23 tradable-timing streams, inverse volatility | 0.52 [0.00, 1.13] | 0.24 [−0.38, 0.88] | −0.6% (−1.15) | −0.3% (−0.45) | [−0.69, 0.35] | [−1.00, 0.04] | [−1.11, 0.40] |
| All 23, equal risk | 0.43 [−0.11, 1.12] | 0.30 [−0.35, 0.99] | −2.3% (−2.04) | −0.2% (−0.23) | [−0.57, 0.35] | [−0.87, 0.04] | [−1.04, 0.41] |
| All 23 by family, inverse volatility | 0.41 [−0.13, 1.08] | 0.22 [−0.42, 0.87] | −2.1% (−1.93) | −0.6% (−0.58) | [−0.65, 0.25] | [−1.06, 0.06] | [−1.17, 0.37] |
| All 23 by family, equal risk | 0.33 [−0.20, 0.99] | 0.17 [−0.48, 0.83] | −3.5% (−2.02) | −1.1% (−0.72) | [−0.73, 0.22] | [−1.10, 0.03] | [−1.23, 0.37] |
<!-- /T -->

† Not blind: the project had already seen that DAX and pairs were its positive uncorrelated streams; the pairs are filled at the
same close and DAX is not on Alpaca. Without pairs the holdout Sharpe is 0.80, without DAX 0.61.

**No combination is demonstrably better than SPY, the core book or its best part.** Every 2022-26 interval against all three
contains zero. Without hindsight (all 23 streams, losers included) the mix is worse than SPY in both periods, significantly so in
2011-21. Combining cuts drawdowns, because it cuts exposure. Diversification needs parts with an edge, and these are missing.

## 5. What to improve, what to retire

Order = our preference. Every item needs its own pre-registration; "unseen data" means nobody in this project has tested a strategy
on it (some files were downloaded today by team 1B). None of these changes was tested here.

| # | Idea | Weakness to fix | Hypothesis, and why before looking | Unseen data for the test |
|---|---|---|---|---|
| 1 | **Index reversal at 15:40** | One tuned cell; four ETFs that are one bet (day-one returns correlate 0.85); profit from a few panic days; IEX feed | Closing pressure from index products and hedgers reverts and pays whoever takes the other side. A fixed average of published entry and exit rules removes the tuning risk; it should not raise the mean | MDY, IJR, RSP, VTI from 2003 (lag 1 only); S&P 500 daily range 1972-1998 as a placebo; the paper account's own 15:38 log |
| 2 | **One stock momentum book** instead of two | Five names, single trading day, the two books share names and correlate 0.76, 44% volatility | The premium belongs to the cross-section, so 20 to 30 names and four or more tranches should keep the average return and remove name and calendar risk. **Expect a lower headline:** in the old grid 20 names had an information ratio of 0.38 against 0.69 for five. Fixed volatility scaling is for risk only; the old overlay test found no Sharpe gain | French momentum deciles 1926-2001 and size-by-momentum portfolios outside the US (gross, no single names) |
| 3 | **Momentum in profitable firms** | Profitability beta −0.7 | Loss-making winners crash hardest; profitability carries its own long-run premium, so removing the negative loading should cost nothing | JKP country factors, French profitability sorts before 2002; needs point-in-time accounts for a tradable version |
| 4 | **Diversified trend** in place of dual momentum | One asset at a time, all from SPY's trend | Trend premia on shares, bonds, gold and commodities are only loosely related, so equal risk across them should raise the Sharpe where one market cannot | Long index histories before 2000, contract-level futures 1970-2024 |
| 5 | **Core book as a real multi-risk book** | Two of three parts are the same bet; 63% of weight in a sleeve that is 19% invested; no interest on cash | Mechanical: pay interest, weight by risk source, not by record. Gains only as much as its parts have | No new data needed; success depends on 1, 2 and 4 |

Before any of this: fix the wrong-company and spin-off series, normalise `hold_weights`, set the ETF calendar to NYSE days, add `lag` to
every record.

**Retire** the 22 records and 18 overlays marked so. The clearest cases are three families in which every version tried points the
same way: stock-level reversal, VIX timing and swing setups.

**For the live paper account** (owner's decision; `config/paper.yaml` was not touched): about 70% of the capital sits in momentum
and trend rules (four of six sleeves plus the momentum part of the core). Its backtest since 2022 shows Sharpe 0.64 at 22% volatility, against 0.39 for SPY, with an interval for the
difference of −0.35 to +0.83. One year of paper trading cannot confirm or reject any of these books.

## 6. Method for the probabilities

- Skill = information ratio (alpha per unit of residual risk). Two estimates per strategy, development and holdout, each with
  Newey-West error.
- Corrections before use: selection (expected maximum of the effective number of trials; full if chosen on the window, half for
  walk-forward), survivorship in points a year, 0.10 for same-close records, plus 0.15 noise for skill that drifts.
- Shrinkage toward a normal prior by family, for example momentum 0.10 ± 0.25, index reversal 0.15 ± 0.30, VIX timing 0 ± 0.25, stock
  reversal and swing −0.10 ± 0.30. Skeptical prior 0 ± 0.15, open prior 0.10 ± 0.40. Net Sharpe adds a market Sharpe of 0.35 ± 0.15.
- **The priors are a judgement made by someone who had read the project's results.** Without any correction `vix_term_regime`,
  `vix_vrp_spy` and `open_us_orb` would rise above 50%; no "improve" or "retire" verdict hangs on that alone.
- Calibration cannot be shown: development-based forecasts of the holdout score 0.24 (Brier; a coin 0.25, the priors alone 0.24).
- A prior fitted to our own 30 estimates (mean −0.21) is in `audit.json`, but its spread rests on an arbitrary floor. Do not use it.

**Errors of this audit, found and fixed.** After the first run the lead corrected the survivorship scale of four small books, the
basis of `portfolio_multi`, empty bootstrap samples, and added the 15:40 rule (largest change: `portfolio_multi` 86% to 73%). A second,
independent implementation (`second_check.md`) then found a real bug: streams without trades broke the inverse-volatility weights, and
leverage inside family books was free. Corrected values agree with the checker's (all 23 streams: 0.30 / 0.33 became 0.52 / 0.24). The
affected register rows are marked INVALID. No verdict changed.

## 7. Not verified

- Delisted stocks: the size of the survivorship effect is an estimate; the store holds almost no delisted names.
- IWM and DIA at 15:40, and the IEX feed's highs and lows. There are no 1-minute bars for the first and no record for the second.
- Point-in-time sector labels; borrow cost and availability for shorts; DAX futures prices (CFD quotes were used).
- Two published deflated Sharpes (`sector_rel_high_leaders`, `_reversal_conditioned`) could not be reproduced.
- The original research scripts were not re-run end to end; the walk-forward choices of the four rotation books were taken as given.
- The Alpaca statement about DAX products is judgement; no API was called.

## 8. Reproduce

`export QUANTDESK_STORE=<store>`, then in `scripts/nl/audit/`: `fetch_french.py` (with `python -I`), `rederive_momentum.py`,
`rederive_reversal.py`, `rederive_stock.py`, `recompute_headlines.py`, `lookahead_probe.py`, `export_ps_lag1.py`, `verify_workers.py`,
`analyse.py`, `second_check.py`, `build_audit.py`. French data may not be redistributed; only regression results are published.
