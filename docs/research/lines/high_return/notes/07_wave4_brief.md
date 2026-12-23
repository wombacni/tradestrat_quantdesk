# Wave 4: five tests on minute bars of Nasdaq-100 stocks (owner's order of 23 Dec 2026, evening)

Read `03_test_brief.md` (two phases), `05_wave3_brief.md` (the general rules of a wave: they all apply, including
the hand-back lengths) and the result of `intraday_band` (`docs/research/next-level/results/intraday_band/`,
code in `scripts/nl/tests_intraday_band/`: fill simulator, look-ahead probes, cost rows; import, do not rebuild).

## The new data (bought with Databento credit on 23 Dec 2026)

- 1-minute bars with volume, 1 May 2018 to 22 Dec 2026, for the 180 stocks that were in the Nasdaq-100 at any
  time since May 2018 plus seven old ticker names (Nasdaq prints only: prices are good, volume is the Nasdaq
  share of the tape, roughly a fifth to a half; it includes pre-market and after-hours bars), and for SPY, QQQ,
  IWM, DIA from NYSE Arca. Opening and closing cross prices of each stock (Nasdaq) and fund (Arca).
- Prices are raw. The prepared panel is split-adjusted against the daily store, cut to the dates on which the
  ticker meant the company (META before 9 June 2022 was another fund), and served by a loader:
  `quantdesk/minute_store.py` (being built; its docstring is the contract; `docs/DATA.md` section "Databento").
- No quotes. Costs stay an assumption: state them first, base not below 2 bp a side for a single stock
  (1 bp for the four funds), double as the second headline row, the break-even cost as a reading.
- Raw bars never enter git (licence: internal use). Result files hold statistics and daily strategy returns only.

## Rules of this wave

- Timing: a decision uses bars stamped up to minute t and fills at the close of the bar of minute t+1. An order
  for the closing cross must be decided by 15:49 (in by 15:50 ET). An order for the opening cross must be decided
  before 9:28 from data of the day before.
- Periods for a new rule: development May 2018 to Dec 2022, locked Jan 2023 to Dec 2026, read once.
  Membership is point in time (`ndx100_membership.csv`); delisted members are in the data.
- A second version or a measurement on a book whose locked years are spent says so, is capped at Tier B
  (amendment A13) and names the one reading that decides.
- Replication set: the four funds where the rule makes sense on a fund; otherwise say that none exists.
- Eight years and about 100 names: state the power (what Sharpe the locked period can tell from zero).
- The engine refuses registry rows on a locked panel whose params lack the grid keys or whose purpose is
  "robustness"; `--check` does not catch it. Give every row the grid keys and a purpose from the allowed list.

## The five

| Id | Rule | Source | Parent or closest record |
|---|---|---|---|
| `orb_in_play` | Opening-range breakout on the Nasdaq-100 members with unusually high volume in the first five minutes (against their own 14-day average for those minutes): enter in the direction of the first five-minute bar on a break of its range, stop at a tenth of the 14-day average true range, flat at the close; at most 20 names a day | Zarattini, Barbon, Aziz 2024, "A profitable day trading strategy for the U.S. equity market" (find and read; if the full text is closed, say what the design rests on) | `open_us_orb`, `intraday_band`; `docs/STRATEGIES.md` on stocks in play |
| `band_stocks` | The noise-band intraday trend rule of `intraday_band` on each member stock, the book taking the strongest signals of the day | second version of `intraday_band` (A13) | `intraday_band` |
| `earn_react_intraday` | The earnings reaction book with the entry moved from the next close into the reaction day (candidates: the opening cross, 10:00, 15:40 against the parent's fill), Nasdaq-100 names only | second version of `earn_reaction` (A13); its caveat on reused tickers applies | `earn_reaction` |
| `mom_fill` | Measurement, no new rule: the five-name Nasdaq-100 momentum book (`mom_rot_ndx100`) filled (a) at the close with the signal of the day before (today's headline), (b) at the closing cross with a signal from the 15:40 price of the same day, (c) at the next opening cross; the reading is the difference in yearly return with its interval and the gap between the daily store's close and the cross price | `docs/RESULTS.md` "Execution lag" | `mom_rot_ndx100`, `ndx_leaders` |
| `night_day` | The overnight (closing cross to opening cross) and session parts of the returns of Nasdaq-100 members sorted on 12-1 momentum; then one rule fixed before the run: the top names held only for the part development favours, against holding them all day, net of two extra fills a day | Lou, Polk, Skouras 2019 "A tug of war"; knowledge base `x_overnight_only`, `idea_a2` | `mom_rot_ndx100`, `x_overnight_only` |

Notes: `orb_in_play` publishes long and short; the headline is the form a German retail margin account can
trade (say which and why), the other is a row. `band_stocks` and `orb_in_play` open positions in many names a
day: whole-share and minimum-ticket effects at 100,000 USD are a row. `mom_fill` and `night_day` need the cross
prices: check their coverage first and say what replaces a missing one. `earn_react_intraday` has few events on
100 names in eight years: count them before anything else, and stop with a note if fewer than 300.
