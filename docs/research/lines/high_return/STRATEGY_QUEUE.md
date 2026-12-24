# Strategy queue (started 23 Dec 2026)

The owner asked on 23 Dec 2026 for proper trading strategies and for backtests of them, on the longest history
available, with the first results on the site; a strategy is not dismissed after its first run (protocol amendment
A13). Six search notes produced the rules below (`notes/hunt_*.md`; brief: `notes/02_hunt_brief.md`). Each test is
pre-registered and frozen before its first run (`docs/research/next-level/prereg/<id>.md`), developed on the bench,
read once on the locked period by another agent, and published with its result whatever it shows.
How a test is designed and developed: `notes/03_test_brief.md` (it requires the longest history and a statement
of the data granularity each rule needs).

All ten tests of waves 1 and 2 that were started and the twelve of wave 3 are finished (23 Dec); the comparison is in
[BATCH_RESULT.md](BATCH_RESULT.md).

Status words: *design* (pre-registration being written), *frozen*, *development*, *locked read*, *published*,
*queued* (not started).

## Wave 1: index and fund rules

| Id | Rule in one line | Source | Longest history | Status at the end of 23 Dec |
|---|---|---|---|---|
| `tech_energy_barbell` | Technology and energy 50/50, reset once a year (the owner's example) | Post of March 2026; rebalancing literature | 12 industries from 1926 | Tier C: more return than the market, within chance; the pair was not special ([result](../../next-level/results/tech_energy_barbell/RESULT.md)) |
| `turning_point_lev` | Twice the index after months with a positive 12-month and 1-month return, less otherwise | Goulding, Harvey, Mazzoleni 2023 | US market from 1926, other indices | Tier B at the cap, unproven; the loss claim is falsified ([result](../../next-level/results/turning_point_lev/RESULT.md)) |
| `ndx_gold_mix` | Nasdaq-100 and gold 50/50, reset yearly, plain and at 1.3 times | Hunt note, simple mixes | Nasdaq Composite and gold from the 1970s | Tier B at the cap, unproven: smaller falls, less money ([result](../../next-level/results/ndx_gold_mix/RESULT.md)) |
| `season_sectors` | Cyclical sectors November to April, defensive sectors May to October | Jacobsen, Visaltanachoti 2009 | Industries from 1926 | Tier C: ahead up to 2018, not from 2019 ([result](../../next-level/results/season_sectors/RESULT.md)) |
| `dip_overlay` | Nasdaq-100 held always, extra exposure on the days the 15:40 reversal rule signals (second version of the desk's best rule) | Parent `meanrev_etf_opt_1540` | Next-day form on index data from 1972 | Tier C: ahead of constant leverage, within chance ([result](../../next-level/results/dip_overlay/RESULT.md)) |

## Wave 2: stock rules

| Id | Rule in one line | Source | Longest history | Status at the end of 23 Dec |
|---|---|---|---|---|
| `ndx_leaders` | The owner's leaders board: ten Nasdaq-100 names by own move against the index, watch list of 25, also in four tranches | Panels of 23 Dec; parent `mom_rot_ndx100` | S&P 500 members from 2001, five other countries | Tier C: half the trading of plain momentum, no proven edge over the index ([result](../../next-level/results/ndx_leaders/RESULT.md)) |
| `learned_weights` | Learned weights on five dashboard metrics against their equal-weight mix | Panel of 23 Dec; Gu, Kelly, Xiu 2020 | Five other countries | stopped at its first check, no return read ([result](../../next-level/results/learned_weights/RESULT.md)) |
| `same_month_stocks` | Stocks that did best in the coming calendar month in past years; also as a filter on momentum | Heston, Sadka 2008; Keloharju et al. 2016 | Published portfolios on the complete US history | Tier C: falsified in development; 2019 on unread ([result](../../next-level/results/same_month_stocks/RESULT.md)) |
| `earn_reaction` | Buy stocks with an unusually strong price and volume reaction to earnings, hold 5 to 60 sessions | Brandt et al. 2008; Garfinkel, Sokobin 2006 | Published announcement-return portfolios | Tier C: no drift from 2019; behind the same stocks at equal weight ([result](../../next-level/results/earn_reaction/RESULT.md)) |
| `learned_weights_v2` | Second version of `learned_weights`: the signs are learned from the data | Parent `learned_weights` | Five other countries | Tier C: falsified in the locked years and abroad ([result](../../next-level/results/learned_weights_v2/RESULT.md)) |
| `reversal_lowturn` | Industry-relative one-month reversal in low-turnover stocks, leaving out earnings months | Dai, Medhat, Novy-Marx, Rizova 2024 | Published portfolios | Tested in wave 3. Tier C, falsified: no difference from the same quiet stocks at double cost ([result](../../next-level/results/reversal_lowturn/RESULT.md)) |
| `ath_trend` | Buy a stock at a new all-time high, hold with a very wide trailing stop | Zarattini, Pagani, Wilcox 2025; Wilcox, Crittenden 2005 | Stocks from 2000 only | Tested in wave 3. Tier C, falsified: random entries did better from 2019 ([result](../../next-level/results/ath_trend/RESULT.md)) |
| `pre_announce` | Hold stocks in the weeks they are expected to report earnings | Frazzini, Lamont 2007 | Published portfolios | Tested in wave 3. Tier C: behind the same stocks at equal weight ([result](../../next-level/results/pre_announce/RESULT.md)) |

## Wave 3: the search notes' own ranking, with what was tested on 23 Dec

Three further tests of the wave are the rows of wave 2 above that were still queued. A row without a result is not
started.

| Rule | Source note | Status |
|---|---|---|
| Momentum above the index's 200-day average, the reversal rule below it | second versions | `state_switch`. Tier C: beat T-bills below the average, not the five momentum names held throughout ([result](../../next-level/results/state_switch/RESULT.md)) |
| Reversal rule on 24 equity funds, entered at the next open | second versions | `reversal_open_funds`. Tier C: lost money from 2022, all three falsifiers fired ([result](../../next-level/results/reversal_open_funds/RESULT.md)) |
| Slow crypto trend at double size | second versions | `crypto_trend_slow` (tested without the double size as headline). Tier C: less than half the cost of its parent, not shown to earn more; no falsifier fired ([result](../../next-level/results/crypto_trend_slow/RESULT.md)) |
| A pair of sector funds chosen each December from past data only | simple mixes | |
| January's three best sectors held for twelve months | simple mixes | |
| The ten largest Nasdaq-100 stocks at equal weight, refreshed yearly | simple mixes | |
| Technology with staples, health care or utilities, reset yearly | simple mixes | |
| Trend factor from many moving averages, plain and with ridge | trend systems | `trend_factor`. Tier C, falsified: the score did not rank stocks from 2019 ([result](../../next-level/results/trend_factor/RESULT.md)) |
| Growth screen from filings near the 52-week high (first use of earnings data) | trend systems | |
| Absolute strength: 11-month return above its own historical 90th percentile, else cash | trend systems | |
| Regression-slope ranking with risk-based sizes and an index filter | trend systems | `slope_rank`. Tier C by its own falsifier (B by the nine criteria): behind SPY with T-bills from 2019 ([result](../../next-level/results/slope_rank/RESULT.md)) |
| Momentum decile, smoothest 50 paths, quarterly | trend systems | |
| Earnings-season stocks: predicted reporters with a strong usual quarter | seasonality | |
| Same-month rotation among sector funds | seasonality | |
| Dividend-month large stocks | seasonality | |
| Confirmed surprise: earnings and revenue surprise with a streak, after the filing | events | |
| Held gap against faded gap on the announcement day | events | |
| Index leavers, bought 20 sessions after deletion | events | |
| Dividend starters and raisers | events | |
| Slow-traded composite of four short-term signals | recent papers | `short_term_mix`. Tier C, falsified: no ranking, behind the equal weight ([result](../../next-level/results/short_term_mix/RESULT.md)) |
| One-month continuation in high-turnover stocks | recent papers | `turnover_continuation`. Tier C, falsified: not ahead of the same heavily traded stocks ([result](../../next-level/results/turnover_continuation/RESULT.md)) |
| Factor-momentum tilt on ten characteristics | recent papers | |
| Path-shape learner on twelve cumulative monthly returns | recent papers | `path_shape`. Tier C, falsified abroad; nothing shown in the US ([result](../../next-level/results/path_shape/RESULT.md)) |
| Noise-band intraday trend on SPY and QQQ (needs the 1-minute bars) | recent papers | `intraday_band`. Tier C: passed its three falsifiers, lead within chance; advice hold ([result](../../next-level/results/intraday_band/RESULT.md)) |

Day and night momentum (the intraday-signal form) is not in the queue: the paper's own figures, now read, show the intraday-signal winners
earning less than plain momentum winners in large stocks (0.26% against 0.50% a month).

## Wave 4: minute bars of Nasdaq-100 stocks (23-24 Dec)

| Id | Rule in one line | Status |
|---|---|---|
| `orb_in_play` | Opening-range breakout on the members busiest at the open, gone by the close | Published. Tier C ([result](../../next-level/results/orb_in_play/RESULT.md)) |
| `band_stocks` | The noise-band intraday rule on each member stock | Published. Tier C, two falsifiers fired ([result](../../next-level/results/band_stocks/RESULT.md)) |
| `earn_react_intraday` | The earnings reaction book bought during the following day instead of at its close | Published. Tier C: within chance of waiting for the close ([result](../../next-level/results/earn_react_intraday/RESULT.md)) |
| `mom_fill` | Measurement: when the five-name momentum book is filled | Published. No difference beyond chance ([result](../../next-level/results/mom_fill/RESULT.md)) |
| `night_day` | Momentum winners held only overnight | Published. Tier C: holding all day is better ([result](../../next-level/results/night_day/RESULT.md)) |

Named second version, **named, not started, owner decides**: `orb_in_play` with resting stop orders and a stated
slippage on every fill, the stop also checked inside the entry minute.

## Data added for the long histories

Added on 23 Dec under `data/store/ext/long_history` (sheet: `docs/research/next-level/data/long_history.md`): gold from 1968, long US monthly data from 1871, long German index series, a 10-year Treasury return
from yields, longer index histories. Out of reach without Bloomberg: prices of delisted US stocks before 2011,
Nasdaq-100 members before 2007, single-stock intraday bars (on 23 Dec bought from Databento for May 2018 on, Nasdaq-100
stocks; see wave 4).
