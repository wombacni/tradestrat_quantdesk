# Quoted half-spreads against the desk's cost assumptions (`cost_check`)

**Status: template. Only the pilot has run; every number below marked "pilot" comes from 5 symbols a day on 3 days
and 1 event (79 readings) and says nothing final.** Exploratory measurement: no strategy result, no locked read, no
pre-registration is changed. No knowledge-base entry yet (it comes with the full result).

## Method (fixed before the pilot)

`scripts/research/cost_check.py`, settings and the drawn lists in `config/research/cost_check.yaml`.

- Half-spread = (ask - bid) / (2 x mid), bp. NBBO of Alpaca's free historical quotes: the last valid quote
  (bid > 0, ask > bid, spread under 5%) in the 30 s before T, else in the 300 s before T.
- T = 09:35, 10:00, 12:00, 15:40, 15:50 New York. 54 full sessions, 6 a year 2018-2026, seeded.
- Funds: the 34 ETFs in `config/paper.yaml` and `config/strategies.yaml`.
- Stocks: per year 40 S&P 500 / Nasdaq-100 members of that year (14 of the 20 largest, 13 middle, 13 smallest
  quintile; size = median daily dollar volume of the year before).
- Small stocks: per year 30 stocks of the store's universe, not index members, median daily dollar volume USD 5M to
  100M and price at least USD 5 in the year before. (The earnings-event file first meant for this draw was gone.)
- Event mornings: 150 events drawn from the earnings book's eligible events (`earn_reaction`, ticker and day only),
  quoted on the session after the reaction day at 09:35, 10:00, 12:00, 15:40.
- Verdict per assumption: too low if the median half-spread alone exceeds the assumed all-in cost per side; about
  right from 30% to 100% of it; too high below 30%.

## What a quoted half-spread does not include

Market impact, fees and commissions, partial fills, retail price improvement (which can make the real cost lower),
and the move between signal and fill. Orders in the opening or closing auction do not pay the continuous spread at
all; the auction has no spread but has impact. The quote sizes are not used: an order larger than the size shown
pays more. So "too high" is not proof that the all-in cost is too high.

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

## Pilot numbers (not the result)

| group, all times (pilot) | n | median | 75th | 90th |
|---|---|---|---|---|
| funds (SPY, IWM) | 30 | 0.23 | 0.32 | 0.43 |
| stocks (1 large and 1 smallest-quintile a day) | 30 | 1.42 | 5.55 | 9.19 |
| of these the large ones | 15 | 0.60 | 1.13 | 1.19 |
| of these the smallest quintile | 15 | 6.20 | 8.43 | 22.78 |
| small stocks | 15 | 4.55 | 4.78 | 7.52 |
| event mornings (1 event) | 4 | 1.27 | 2.54 | 4.08 |

Stocks by time, median (pilot): 09:35 4.6, 10:00 2.4, 12:00 2.0, 15:40 1.1, 15:50 1.0.

## Result

_To be filled from the full run: paste the tables of `cost_check.py report`, then say per assumption what the
numbers imply for future assumptions. Do not rerun strategies and do not change pre-registrations._
