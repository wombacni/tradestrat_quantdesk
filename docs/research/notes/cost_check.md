# Quoted half-spreads against the desk's cost assumptions (`cost_check`)

**Status: full run, 24 Dec 2026. 28,680 of 28,680 planned readings were made; 28,030 of them found a valid quote**
(the other 650, left out, probably include wide ones). Exploratory: no strategy result, no
locked read. Knowledge base: `x_cost_check`.

**Higher or lower?** Lower would be defensible for most assumptions. The exception is intraday trading in single index
stocks at 2 bp: higher for S&P 500 names and early in the day. All figures are half-spreads a side, in bp.

## Method (fixed before the pilot)

`scripts/research/cost_check.py`, settings and the drawn lists in `config/research/cost_check.yaml`.

- Half-spread = (ask - bid) / (2 x mid), bp. NBBO of Alpaca's free historical quotes: the last valid quote
  (bid > 0, ask > bid, spread under 5%) in the 30 s before T, else in the 300 s before T.
- T = 09:35, 10:00, 12:00, 15:40, 15:50 New York. 54 full sessions, 6 a year 2018-2026, seeded.
- Funds: the 34 ETFs in `config/paper.yaml` and `config/strategies.yaml`.
- Stocks: per year 40 S&P 500 / Nasdaq-100 members of that year (14 of the 20 largest, 13 middle, 13 smallest
  quintile; size = median daily dollar volume of the year before).
- Small stocks: per year 30 stocks of the store's universe, not index members, median daily dollar volume USD 5M to
  100M and price at least USD 5 in the year before.
- Event mornings: 150 events drawn from the earnings book's eligible events (`earn_reaction`, ticker and day only),
  quoted on the session after the reaction day at 09:35, 10:00, 12:00, 15:40.
- Verdict per assumption: too low if the median half-spread alone exceeds the assumed all-in cost per side; about
  right from 30% to 100% of it; too high below 30%.

## What a quoted half-spread does not include

Market impact, fees and commissions, partial fills, retail price improvement (which can make the real cost lower),
and the move between signal and fill. Orders in the opening or closing auction do not pay the continuous spread at
all; the auction has no spread but has impact. Quote sizes are not used.

## Limits of the sample

Stocks and small stocks are drawn only where the daily store has a series, so most delisted names are missing from
the draw (survivorship: spreads of names that failed are wider). The small-stock list is not the earnings book's
own trades. Six days a year do not sample crisis days well.

## Assumptions and where they are set

| assumption, bp a side | where |
|---|---|
| 5 (double 10): daily and monthly rules | `config/strategies.yaml:13`; `config/paper.yaml:50,88,110,131,150`; `config/research/momentum_rotation.yaml:8` |
| 2 SPY, QQQ, DIA and 4 IWM: reversal funds | `config/paper.yaml:65`; `config/strategies.yaml:363`; `config/research/meanrev_ext.yaml:39` |
| 1: big index funds intraday | `intraday_band.yaml:6`; `orb_in_play.yaml:17`; `band_stocks.yaml:11`; prereg `intraday_band.md:29` |
| 2: single stocks intraday | `orb_in_play.yaml:16`, `band_stocks.yaml:6`; prereg `orb_in_play.md:28`, `band_stocks.md:26` |
| 15 (double 30): small stocks at the close | prereg `earn_reaction.md:33,89` |
| 30 / 20 / 15 / 15 at 09:35 / 10:00 / 12:00 / 15:40 | `config/research/earn_react_intraday.yaml:7` |
| 5 (10): `mom_fill`, every fill | `config/research/mom_fill.yaml:12`; prereg `mom_fill.md:18` |

## Result: assumption against measurement

| assumption | assumed | median | 75th | n | verdict | what follows |
|---|---|---|---|---|---|---|
| daily/monthly stock rules, 5 bp, at the close | 5 | 1.51 | 2.63 | 4236 | about right | Keep 5 bp (only just above the 30% line). |
| paper reversal book SPY/QQQ/DIA, 2 bp, at the close | 2 | 0.19 | 0.29 | 324 | too high | The book is charged about ten times the quoted half-spread. |
| paper reversal book IWM, 4 bp, at the close | 4 | 0.28 | 0.32 | 108 | too high | Conservative; nothing needs to change. |
| ETF rotation books, 5 bp, at the close (funds but the big four) | 5 | 0.82 | 1.26 | 3236 | too high | Conservative for the funds in these books. |
| intraday rules, big index funds, 1 bp | 1 | 0.25 | 0.36 | 1080 | too high | Conservative. |
| intraday rules, Nasdaq-100 stocks, 2 bp | 2 | 1.62 | 3.27 | 3575 | about right | The all-day median is covered, the 75th percentile and the first half hour are not. |
| intraday rules, S&P 500 / Nasdaq-100 draw, 2 bp | 2 | 2.36 | 5.08 | 10589 | too low | A new intraday rule on S&P 500 stocks should not assume 2 bp. |
| small stocks at the close, 15 bp | 15 | 4.43 | 7.82 | 3074 | too high | Conservative at the close (only just below the 30% line), not in the morning. |
| earnings book, mornings after, 15 bp at 15:40 (parent) | 15 | 5.15 | 8.7 | 150 | about right | Keep 15 bp. |
| earn_react_intraday 09:35, 30 bp | 30 | 26.68 | 49.44 | 150 | about right | The median is close to the assumption and the 75th percentile is far above it. |
| earn_react_intraday 10:00, 20 bp | 20 | 15.22 | 24.26 | 150 | about right | As at 09:35, less so. |
| earn_react_intraday 12:00, 15 bp | 15 | 8.66 | 13.49 | 150 | about right | Keep; the 90th percentile is above it. |

Recomputed from `full.jsonl` as a check: the S&P 500 / Nasdaq-100 draw (median 2.36, 75th 5.08) and small stocks
at the close (4.43, 7.82) match the summary.

### By group

| | read/planned | median | 75th | 90th |
|---|---|---|---|---|
| event_morning | 600/600 | 11.03 | 22.24 | 44.97 |
| funds | 9170/9180 | 0.86 | 1.47 | 2.36 |
| small | 7671/8100 | 8.06 | 18.39 | 40.85 |
| stocks | 10589/10800 | 2.36 | 5.08 | 11.18 |
| stocks, Nasdaq-100 only | 3575/3630 | 1.62 | 3.27 | 6.32 |

### By period

| | read/planned | median | 75th | 90th |
|---|---|---|---|---|
| event_morning, 2018-2020 | 164/164 | 8.32 | 16.23 | 27.18 |
| event_morning, 2021-2023 | 248/248 | 12.97 | 22.56 | 44.09 |
| event_morning, 2024-2026 | 188/188 | 10.74 | 27.69 | 54.87 |
| funds, 2018-2020 | 3050/3060 | 0.98 | 1.72 | 2.45 |
| funds, 2021-2023 | 3060/3060 | 0.76 | 1.38 | 2.16 |
| funds, 2024-2026 | 3060/3060 | 0.8 | 1.32 | 2.5 |
| small, 2018-2020 | 2425/2700 | 7.15 | 15.27 | 33.23 |
| small, 2021-2023 | 2607/2700 | 7.98 | 18.23 | 37.98 |
| small, 2024-2026 | 2639/2700 | 9.11 | 21.92 | 52.18 |
| stocks, 2018-2020 | 3474/3600 | 2.13 | 4.07 | 8.82 |
| stocks, 2021-2023 | 3515/3600 | 2.31 | 4.64 | 9.97 |
| stocks, 2024-2026 | 3600/3600 | 2.81 | 6.6 | 15.66 |

### By stock size

| | read/planned | median | 75th | 90th |
|---|---|---|---|---|
| large | 3725/3780 | 1.32 | 2.5 | 4.18 |
| middle | 3390/3510 | 2.84 | 6.2 | 12.78 |
| small_quintile | 3474/3510 | 3.69 | 8.17 | 17.09 |

### By time of day

| | read/planned | median | 75th | 90th |
|---|---|---|---|---|
| event_morning, 09:35 | 150/150 | 26.68 | 49.44 | 70.62 |
| event_morning, 10:00 | 150/150 | 15.22 | 24.26 | 49.62 |
| event_morning, 12:00 | 150/150 | 8.66 | 13.49 | 22.19 |
| event_morning, 15:40 | 150/150 | 5.15 | 8.7 | 13.17 |
| funds, 09:35 | 1834/1836 | 1.2 | 2.13 | 4.13 |
| funds, 10:00 | 1834/1836 | 1.04 | 1.84 | 3.61 |
| funds, 12:00 | 1834/1836 | 0.79 | 1.3 | 1.97 |
| funds, 15:40 | 1834/1836 | 0.72 | 1.16 | 1.74 |
| funds, 15:50 | 1834/1836 | 0.75 | 1.23 | 1.83 |
| small, 09:35 | 1530/1620 | 29.48 | 52.02 | 87.33 |
| small, 10:00 | 1534/1620 | 14.04 | 24.48 | 42.91 |
| small, 12:00 | 1533/1620 | 6.91 | 11.7 | 18.47 |
| small, 15:40 | 1537/1620 | 4.4 | 7.66 | 12.87 |
| small, 15:50 | 1537/1620 | 4.47 | 8.01 | 14.23 |
| stocks, 09:35 | 2118/2160 | 6.37 | 13.85 | 27.47 |
| stocks, 10:00 | 2117/2160 | 3.79 | 7.47 | 12.89 |
| stocks, 12:00 | 2118/2160 | 2.13 | 3.78 | 6.28 |
| stocks, 15:40 | 2118/2160 | 1.47 | 2.53 | 3.86 |
| stocks, 15:50 | 2118/2160 | 1.55 | 2.74 | 4.46 |

## What this changes and what it does not

**No frozen pre-registration and no record is changed.** The quoted half-spread excludes market impact, fees and the
move between signal and fill, and auction orders pay no continuous spread. So "too high" means "conservative", not
"wrong".

**The one assumption measured as too low** is 2 bp intraday on the S&P 500 / Nasdaq-100 draw (median 2.36, 75th
5.08). `orb_in_play` and `band_stocks` charge 2 bp on single stocks, but traded Nasdaq-100 members only: there the
all-day median is 1.62 (about right), the 75th percentile 3.27, and the median by time (from `full.jsonl`) 3.3 at
09:35, 2.4 at 10:00, 1.5 at 12:00. Their verdicts cannot improve; both were already Tier C:

- `orb_in_play` buys early in the day. From 2023: +2.3% a year over T-bills at 2 bp, -0.2% at 4 bp (break-even
  3.9 bp). A higher cost only makes it worse. Its busy-at-the-open names were not measured separately.
- `band_stocks` lost about 17% a year at 2 bp (break-even 0.24 bp). A higher cost only deepens the loss.

**Spreads have widened**, 2018-2020 to 2024-2026 (median; 90th percentile): stocks 2.13 to 2.81 (8.82 to 15.66), small
stocks 7.15 to 9.11 (33.23 to 52.18), event mornings 8.32 to 10.74 (27.18 to 54.87; median highest in 2021-2023,
12.97). Funds (0.98, 0.80) and the Nasdaq-100 names alone (about 1.8, 1.5, 1.6) did not. Each period holds different
names and only 18 days, so this is no trend estimate; for forward costs, lean on the recent years.

**Survivorship:** most delisted names are missing from the draw, so spreads of the full historical universe were
probably wider, most for small stocks.

## Recommendation for the owner (a proposal; it changes nothing by itself)

Base assumptions, bp a side, for **new** tests only. Double cost stays as the second figure.

| new test | proposed | measured figure behind it |
|---|---|---|
| index stocks at the close, daily or monthly | keep 5 | median 1.51, 90th 4.17 |
| funds at the close | keep 5 (2 would be defensible) | rotation funds: median 0.82, 90th 1.85 |
| big index funds, intraday | keep 1 | median 0.25, 90th 0.57 |
| single index stocks, intraday | at least the 75th percentile: 5 (Nasdaq-100 only: 3.5) | 5.08; 3.27 |
| the same, orders before 10:00 | by time of day: 14 at 09:35, 7.5 at 10:00 | 75th 13.85 and 7.47 |
| small stocks at the close | keep 15; below USD 15M a day 20 | 75th / 90th by size, below |
| small stocks, intraday | by size: 26 / 16 / 13 | all-day 75th by size, below |
| earnings events, mornings after | 50 at 09:35, 25 at 10:00, 15 at 12:00 and 15:40 | 75th 49.44, 24.26, 13.49, 8.70 |

Small stocks by size (median daily dollar volume of the year before), split after the run from `full.jsonl`:

| small stocks | at the close: median / 75th / 90th | all times: median / 75th / 90th |
|---|---|---|
| USD 5M to 15M | 6.20 / 11.04 / 19.42 | 11.16 / 25.87 / 51.24 |
| USD 15M to 40M | 3.77 / 6.61 / 11.01 | 7.43 / 15.76 / 34.58 |
| USD 40M to 100M | 3.06 / 5.81 / 8.91 | 5.93 / 13.13 / 29.30 |

Adopting any of this is the owner's decision; lower figures would not by themselves reopen a past result.
