# D1: data check and counts for `trend_restart`

22 December 2026. **No return after a signal, no strategy return and no Sharpe ratio was computed.** Exits were not counted either, because how a position ends tells its outcome.
Code: `scripts/restart/` (`markets.py`, `pattern.py`, `counts.py`, `power.py`, `oil.py`, 22 tests). Tables: `../data/`. Full run about two minutes.

## 1. What is unread?

| Data | Read before by | Usable here |
|---|---|---|
| 46 futures from 2008, 19 futures 1984 to 2006 | `xa_trend` (trend rules, a channel breakout among them) | development and locked, **not blind** |
| 36 futures from 1990 | `xs_premia` (12-month momentum, long and short) | same markets |
| **Futures before July 1984**, 25 distinct markets; 20 after leaving out GOLD, US10, US20 (read by `rb_core` and `tsy_eom` from 1979), SP500 (starts in September 1982) and OJ (cost) | nobody; `xa_trend` used 1983 and 1984 as warm-up of its signals | **replication 1, really unread, other decade** |
| **Futures never loaded**: 64 candidates after the cost rule, 43 that are not copies of a known market | nobody | **replication 2, unread markets, but the same years** |
| 24 country indices 1995 to 2026 | `ind_trend`, channel breakouts | no |
| Indices before 1995 (Nikkei 1965, Nasdaq 1971, FTSE 1984) | nobody here, heavily used in the literature | not buyable, no dividends or interest; not used |
| Currency fixings (ECB, FRED) | nobody | same moves as the currency futures, without the interest difference; not used |
| 31 funds of `xa_trend` | `xa_trend` and others | tradable form only, no evidence |
| US single stocks | `pullback_stocks_st` and `qm_breakout` tested pullbacks and breakouts, both failed | no |
| `intl_stocks` | being read by `tech_momentum` | not touched, not even counted |

**An honest replication set exists, with limits.** The early years are new but small (20 markets, 12.5 years, mostly farm goods, inflation decade). The fresh markets are more numerous but half are share indices and their years are those of the locked period.
After March 2024 there is no futures data at all; only the funds reach December 2026.

## 2. Is the data good enough?

- 1970 to 1984: no holes over six days, about 252 sessions a year, no unlinkable roll after a market's first row, 1 to 5% of days without a change (CAD 15%). Where the prices come from is not documented by the source, and locked-limit days cannot be recognised.
- **New error found:** SUGAR_WHITE has prices ten times too small on single days from 1989 to 1994 (39 daily "returns" beyond 12%). Left out; after 1995 it copies SUGAR11. The data sheet `futures_proxies.md` does not mention it.
- Unlinkable rolls (counted as return 0) pile up from 2008 in FEEDCOW (103), SOYMEAL (96), SOYOIL (88), RICE (76), REDWHEAT (61), OATIES (43), US30 (43), SILVER (24). Known from `xa_trend`; the developer reports a version without these markets.
- Highs and lows do not exist in the futures file. The rule uses closes only.
- Seven markets cost more than half a daily standard deviation per round trip in the source's table (OMX 3.0, IRS 0.9, CH10 0.9, WHEAT_ICE 0.8, BOVESPA 0.6, SMI-MID 0.6, OJ 0.5) and are left out everywhere. The remaining median is 0.04 (known) and 0.05 (fresh): costs do not decide this test.

## 3. How often does the pattern occur? (mean of the eight cells)

| | Development 1984 to 2012 | Locked 2013 to Mar 2024 | Early 1972 to 1984 | Fresh 2002 to Mar 2024 | Funds 2008 to 2026 |
|---|---|---|---|---|---|
| Markets, market-years | 48, 1,107 | 48, 541 | 20, 191 | 43, 572 | 31, 581 |
| Share of days in a long uptrend | 57% | 48% | 50% | 60% | 60% |
| Valid corrections | 1,255 | 522 | 194 | 680 | 696 |
| **Signals** | **984** | **377** | **143** | **534** | **531** |
| Signals per market and year | 0.9 | 0.7 | 0.7 | 0.9 | 0.9 |
| Corrections that end in a signal | 79% | 73% | 74% | 79% | 76% |
| Sessions from high to signal, median (10 to 90%) | 39 (23 to 68) | 41 (24 to 70) | 41 (24 to 72) | 39 (24 to 68) | 38 (22 to 68) |
| Depth, median | 8.8% or 10 daily deviations | 8.5%, 10 | 15%, 11 | 7%, 10 | 8%, 10 |
| Signals per market: least, median, most | 5, 22, 39 | 4, 8, 15 | 1, 7, 13 | 4, 11, 31 | 5, 17, 30 |

Per cell and per year: `counts.csv`, `per_market_year.csv`. The tightest cell (L 63, k 8, m 5) has about half as many signals as the widest (L 63, k 5, m 3).

**The pattern is common, not special.** Three of four corrections inside an uptrend end in one. A correction of 5 to 8 daily deviations is what a random walk does as well.

## 4. How much do the parts overlap? (development, valid corrections)

- The average crosses up in 91%, a strong day comes in 95%, the level breaks in 81%.
- Of the breaks, 97% also get the cross; on the same day in 66%, within three sessions in 87%.
- Of the signals, 93% also have a strong day near a day on which price is above the level.
- **So the trigger filters almost nothing.** The rule is in effect "buy the first close above the last swing high", and questions about the single parts will mostly compare the same trades a few days apart.

## 5. Cases for question 3

Median signals per market available at the start of 1995: 7; 2003: 12; 2013: 22. A case of 60 days has a noise of 7.7 daily standard deviations. Two settings that differ by 0.6 (half of a normal trend return over 60 days) need (2.8 x 7.7 / 0.6)^2 = about 1,300 cases in **one** market.

## 6. Oil (dates only)

19 to 39 signals in CRUDE_W since 1991, depending on the cell, 19 to 43 in BRENT_W, 9 to 19 in USO: mostly the same events. `oil_dates.csv`.
**State at the close of 21 December 2026**, USO and BNO, every cell: long trend on (12 months); high of 23 and 30 October, 10 to 11 daily deviations above the low since; strong day within ten sessions yes; averages not yet crossed; the level is the swing high of 2 December, 5.5% above that close. **No signal yet.**
This uses the fund with its roll result. On the quoted WTI price the high is that of April and the picture is weaker.

## 7. A mistake found and repaired on the way

The first version took the highest close of the window as "the high" even when it was only the highest of what was left in the window. A long decline then produced a new high every day, and one correction was counted many times: 2,274 signals per cell in development instead of about 1,012. It showed because over 10% of the signals fell on the last possible day. The rule now asks that
the high was the highest close of its own window when it was made; two tests fail on the old version. Nothing about returns was known when it was changed.

A worker rebuilt steps 1 to 6 from the text alone, without seeing the code: 3,357 signals in twelve markets and eight cells, **all dates identical** once equal prices were treated as equal (rounding noise from chaining had moved about 80).

## 8. Power

`power.csv`: the variance of the difference is computed from the signal dates, 60 assumed days per case and the correlation matrix of daily moves over all days alike. Moves are taken as independent from day to day, so the true power is a little lower. Figures are in the pre-registration.
