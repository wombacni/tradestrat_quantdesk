# Corrections of the published research records

Team 2B, 22 December 2026. The audit (`audit/AUDIT.md`) found labels and figures that were wrong or misleading. Every
record was recomputed with **unchanged rules, grids and parameters**; the old runs stay as history. New records:
`history/snapshots/local-2026-12-22/`. The tables are filled from them by `scripts/corrections/report.py`.

## Before and after

SR = Sharpe ratio, IR = information ratio against the benchmark. "Published before" is the newest earlier record; its Sharpe is on
total return, mostly without interest on idle cash. The corrected Sharpe is measured **above the T-bill**; the last but two column
gives it on total return. The headline ends in 2021 (2023 for the opening-range and breakout rules) where later years are kept
apart, and in 2026 where they are not ("n/a" in that column).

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

### The 18 VIX overlays

<!-- T:overlays -->
| Overlay | Published before | Corrected Sharpe | Unchanged strategy, same days | Difference [95%] | 2022 on | Unchanged, 2022 on | Test result |
|---|---|---|---|---|---|---|---|
| `dual_momentum_etf__ov_o1` | 0.67 | **0.51** | 0.57 | −0.06 [−0.36, 0.20] | 0.11 | 0.23 | trails benchmark |
| `dual_momentum_etf__ov_o2` | 0.64 | **0.56** | 0.57 | −0.01 [−0.19, 0.16] | 0.15 | 0.23 | trails benchmark |
| `dual_momentum_etf__ov_o3` | 0.70 | **0.59** | 0.57 | 0.02 [−0.19, 0.20] | 0.24 | 0.23 | no edge |
| `meanrev_etf_opt__ov_o1` | 0.70 | **0.56** | 0.79 | −0.22 [−0.62, 0.14] | 0.20 | 0.26 | trails benchmark |
| `meanrev_etf_opt__ov_o2` | 0.63 | **0.75** | 0.79 | −0.03 [−0.20, 0.16] | 0.19 | 0.26 | trails benchmark |
| `meanrev_etf_opt__ov_o3` | 0.62 | **0.75** | 0.79 | −0.04 [−0.13, 0.08] | 0.28 | 0.26 | trails benchmark |
| `mom_rot_ndx100__ov_o1` | 0.79 | **0.91** | 0.99 | −0.09 [−0.30, 0.13] | 0.48 | 0.61 | trails benchmark |
| `mom_rot_ndx100__ov_o2` | 0.83 | **1.02** | 0.99 | 0.02 [−0.14, 0.18] | 0.38 | 0.61 | no edge |
| `mom_rot_ndx100__ov_o3` | 0.82 | **1.01** | 0.99 | 0.01 [−0.14, 0.16] | 0.58 | 0.61 | no edge |
| `mom_rot_sectors__ov_o1` | 0.53 | **0.44** | 0.51 | −0.07 [−0.33, 0.19] | 0.31 | 0.42 | trails benchmark |
| `mom_rot_sectors__ov_o2` | 0.53 | **0.48** | 0.51 | −0.03 [−0.17, 0.10] | 0.27 | 0.42 | trails benchmark |
| `mom_rot_sectors__ov_o3` | 0.55 | **0.48** | 0.51 | −0.03 [−0.16, 0.07] | 0.37 | 0.42 | trails benchmark |
| `mom_rot_sp500__ov_o1` | 0.57 | **0.59** | 0.72 | −0.13 [−0.42, 0.12] | 0.47 | 0.59 | trails benchmark |
| `mom_rot_sp500__ov_o2` | 0.61 | **0.66** | 0.72 | −0.06 [−0.20, 0.07] | 0.34 | 0.59 | trails benchmark |
| `mom_rot_sp500__ov_o3` | 0.64 | **0.68** | 0.72 | −0.05 [−0.14, 0.05] | 0.48 | 0.59 | trails benchmark |
| `portfolio_core__ov_o1` | 0.73 | **0.80** | 0.99 | −0.19 [−0.51, 0.11] | 0.41 | 0.53 | trails benchmark |
| `portfolio_core__ov_o2` | 0.85 | **0.96** | 0.99 | −0.03 [−0.18, 0.13] | 0.31 | 0.53 | trails benchmark |
| `portfolio_core__ov_o3` | 0.87 | **0.99** | 0.99 | −0.01 [−0.07, 0.05] | 0.49 | 0.53 | trails benchmark |
<!-- /T -->

### What was corrected in each record

<!-- T:why -->
| Strategy | What was corrected | Daily file |
|---|---|---|
| `dual_momentum_etf` | The 21 Dec figure (-0.17) used settings chosen on the years it was judged on. Settings are now re-chosen each year from earlier years only. | withheld |
| `meanrev_etf_book` | Before, it traded at the same closing price that set off the signal. Now it trades one day later, spare cash earns T-bills and Sharpe is measured above T-bills. | yes |
| `meanrev_etf_fresh` | Before, it traded at the same closing price that set off the signal. Now it trades one day later, spare cash earns T-bills and Sharpe is measured above T-bills. | yes |
| `meanrev_etf_opt` | The 21 Dec figure (0.44) used one setting picked on the years it was judged on. Settings are now re-chosen each year from earlier years only; Sharpe is above T-bills. | yes |
| `meanrev_etf_opt_1540` | The 15:40 form that the paper account trades now has its own record; spare cash earns T-bills and Sharpe is measured above T-bills. | yes |
| `meanrev_index_etf` | Before, it bought at the same closing price that set off the signal. Now it trades one day later, spare cash earns T-bills and Sharpe is measured above T-bills. | yes |
| `mom_rot_ndx100` | The 21 Dec figure (0.50) used settings chosen on the years it was judged on. Settings are now re-chosen each year from earlier years only. Wrong or missing price series fixed. | yes |
| `mom_rot_sectors` | The 21 Dec figure (0.13) used settings chosen on the years it was judged on. Settings are now re-chosen each year from earlier years only. | yes |
| `mom_rot_sp500` | The 21 Dec figure (0.33) used settings chosen on the years it was judged on. Settings are now re-chosen each year from earlier years only. Wrong or missing price series fixed. | yes |
| `open_eu_orb` | Double cost and the deflated Sharpe now describe the same trades as the headline, spare cash earns T-bills, the years from 2024 stand alone. | yes |
| `open_us_orb` | Double cost and the deflated Sharpe now describe the same trades as the headline, spare cash earns T-bills, the years from 2024 stand alone. | yes |
| `orb_dax_futures` | The cost table now follows the same trades as the headline, spare cash earns T-bills, and the deflated Sharpe now uses the spread of the settings tried. | yes |
| `pairs_coint` | Traded at the signal's close; now a day later. Liquidity filter no longer sees later dividends. Double cost, luck test, cash interest and prices corrected. | yes |
| `pairs_distance` | Traded at the signal's close; now a day later. Liquidity filter no longer sees later dividends. Double cost, luck test, cash interest and prices corrected. | yes |
| `portfolio_core` | The 21 Dec figure (0.89) used parts with settings chosen on the test years and no interest on idle cash. Parts are now walk-forward and the Sharpe is over T-bills. | yes |
| `portfolio_multi` | The old figure (1.08) filled at the closing price that gave the signal and ignored interest on idle cash. Parts now trade a day later and the Sharpe is over T-bills. | yes |
| `pullback_stocks_st` | Double cost was missing and texts mixed paths. One path now, 2022 on apart; liquidity filter no longer sees later dividends; prices corrected. | withheld |
| `qm_breakout` | Liquidity filter no longer sees later dividends. Double cost and luck test now use the reported path, 2024 on is shown apart, prices corrected. | withheld |
| `qm_episodic_pivot` | Bought at the signal's close; now a day later. Liquidity filter no longer sees later dividends. Double cost, luck test, later years and prices fixed. | withheld |
| `qm_parabolic_short` | Sold at the signal's close; now a day later. Liquidity filter no longer sees later dividends. Double cost, luck test, later years and prices fixed. | withheld |
| `resid_reversal_sp500` | Trades a day after the signal; cash earns T-bills and Sharpe is above them; wrong-company series, broken prices and a size filter that saw later dividends are fixed. | yes |
| `sector_rel_high_leaders` | Position sizes and trading costs now follow the book's value; data errors and a size filter that saw later dividends are fixed; cash earns T-bills and Sharpe is above them. | yes |
| `sector_rel_resid_mom` | Position sizes and trading costs now follow the book's value; data errors and a size filter that saw later dividends are fixed; cash earns T-bills and Sharpe is above them. | yes |
| `sector_rel_reversal_conditioned` | Position sizes and trading costs now follow the book's value; data errors and a size filter that saw later dividends are fixed; cash earns T-bills and Sharpe is above them. | yes |
| `sector_rel_reversal_event` | Position sizes and trading costs now follow the book's value; data errors and a size filter that saw later dividends are fixed; cash earns T-bills and Sharpe is above them. | yes |
| `sector_rel_reversal_monthly` | Position sizes and trading costs now follow the book's value; data errors and a size filter that saw later dividends are fixed; cash earns T-bills and Sharpe is above them. | yes |
| `swing_ndx100` | Costs and luck-adjusted score now describe the tested path, cash follows the common T-bill rule, and data errors and a size filter that saw later dividends are fixed. | withheld |
| `swing_sp500` | Costs and luck-adjusted score now describe the tested path, cash follows the common T-bill rule, and data errors and a size filter that saw later dividends are fixed. | withheld |
| `vix_spike_spy` | Uninvested money now earns the T-bill rate instead of sitting in a T-bill fund, and Sharpe is now measured above T-bills. No daily file is published. | withheld |
| `vix_term_regime` | Uninvested money now earns the T-bill rate instead of sitting in a T-bill fund, and Sharpe is now measured above T-bills. No daily file is published. | withheld |
| `vix_vrp_spy` | Idle money now earns the T-bill rate, not a T-bill fund, which changes one yearly choice; Sharpe is measured above T-bills. No daily file is published. | withheld |
<!-- /T -->

## What was wrong and what was done

1. **Settings chosen on the years they were judged on** (six records of 21 December). Settings are now chosen again every year from
   earlier years only, one day of lag in training and test. The fixed setting is kept in each `meta.json` under `compare`.
2. **Trades at the price that gave the signal** (nine strategies, 18 overlays). All now have a path that trades one day later. The old
   way is shown only as "impossible". No strategy was left without a tradable path.
3. **Several figures from different paths.** Headline, double cost, cost table and deflated Sharpe now come from one path
   (`quantdesk/evidence.py`), and the Sharpe of every setting tried is stored in `trials.json`.
4. **Deflated Sharpe near 1 for very similar settings.** The spread between settings is never taken below what luck alone produces.
   A trial count without any spread is refused (`validation.deflated_sharpe`).
5. **Wrong companies and broken days.** 11 labels dropped, 16 renames added (`config/ticker_changes.yaml`), 13 price days and one
   VIX close corrected in memory (`config/price_corrections.yaml`). The store is untouched.
6. **Liquidity filters that saw the future.** Adjusted close times volume shrinks with every dividend paid later. Now
   `store.dollar_volume` (price of the day on the share basis of the volume). It adds about 80,000 member-days before 2010.
7. **One convention for cash.** Idle cash earns the T-bill, long positions above 100% pay the T-bill plus 2.5%, short proceeds earn
   nothing, Sharpe is above the T-bill, days are NYSE sessions (Xetra for the DAX). Sector books are divided by their own value.
8. **Prices that could be rebuilt.** Where one security is at least 90% of the exposure on 10% of the days or 21 days in a row, no
   daily file is published, only finished statistics. Books with costs in points publish no cost columns, and
   `qm_parabolic_short` no daily file, because its commission per share would give prices away.
9. **Labels.** "In sample" is said where it is true, the number of times a holdout was read is shown, and every strategy carries the
   audit's advice (improve, hold, retire) with one reason.

The rule for the test result was fixed before the reruns (`evidence.verdict`). It was made stricter twice afterwards: overlays must beat the
strategy they change (their pre-registered test, left out at first), and point 4. Before that one overlay
(`mom_rot_ndx100__ov_o2`) came out as "passed" although it adds nothing to its base; now none passes.

## How to read the momentum records

- The short list of settings was drawn up after seeing all years to 2021. When the whole design is repeated inside every year
  (from earlier years only), the information ratio falls: Nasdaq-100 0.17 instead of 0.42, S&P 500 0.07 instead of 0.25, sectors
  −0.21 instead of −0.04, dual momentum −0.61 instead of −0.29.
- The Nasdaq-100 figure rose from 0.27 (walk-forward of 14 December) to 0.42 because corrected data changed one choice, the one for 2010. Without
  that first test year the figure is 0.36 on corrected and 0.48 on old membership data. Treat the rise as noise.

## Two headlines went up. That is not good news

- `meanrev_etf_opt`: 0.44 became 0.79 up to 2021, but the years since 2022 fell from 0.74 to 0.26 (0.64 for the old fixed setting on the new
  basis). The yearly choice now picks other settings, which did well before 2022 and not after.
- `portfolio_core` contains that part: 0.89 became 0.99, the years since 2022 went from 0.85 to 0.53.

Which setting one picks decides the result, in both directions. That is a sign of noise, not of an edge.

## Two headlines that cover other years than before

- `pullback_stocks_st`: the old headline ran to 2026. The design was made on data to 2021, so the later years now stand apart as holdout. On the old
  window (2004 to 2026) the corrected figure is −0.31, about the same as before (−0.28).
- Records with no unseen period (`meanrev_index_etf`, `meanrev_etf_book`) keep their years and are labelled in sample.

## Not corrected

- **Old files in the public repository.** `vix_term_regime`, `vix_spike_spy`, `vix_vrp_spy`, `dual_momentum_etf` and its overlays,
  `orb_dax_futures`, `open_*` and others in the older run folders still allow single prices to be rebuilt. Old runs were to stay untouched, and
  deleting files would leave them in the git history. This needs the owner's decision.
- **Delisted stocks** are missing from the store; all stock results before about 2019 are too good.
- **Rebalancing day**: momentum results depend on trading at the month end; not re-tested.
- **Sector labels** are today's. **Borrowing** for shorts is assumed possible.
- **15:40 reversal**: IWM, DIA and the IEX feed cannot be tested with the data at hand.
- Two price days (DLX 2001-01-02, CNP 2002-10-01) are set to zero return because the true one could not be established.

## A cache error found afterwards

Three feature caches (`qullamaggie.py`, `swing.py`, `pullback.py`) used `id()` of an object as key. Python gives the id of a dead object to a new
one, so a new data set could have received the features of an old one; one test failed that way, depending on the order. The caches are now
tied to the living object (`tests/test_cache_identity.py`). The six records that use them were computed again from nothing: all 553 simulations of
the breakout and pullback books are bit-identical to those used before, and the headlines of all six records are unchanged.

## The paper account

Nothing it computes was changed: `config/paper.yaml`, `quantdesk/paper*.py` and `history/paper/` are untouched, and today's member lists resolve
to the same names with the new symbol map. Worth knowing: the core book takes its volatility history from the 14 December return
files, in which the reversal earns no interest and trades at the signal's own close.

## Reproduce

`export QUANTDESK_STORE=<store>`, then in `scripts/corrections/`: `rotation.py`, `reversal.py`, `opening_range.py`, `pairs.py`, `breakout.py`,
`pullback.py`, `vix.py`, `sector_relative.py`, `swing.py`, then `portfolio.py`, `overlays.py`, `report.py`.
