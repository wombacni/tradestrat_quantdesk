# earn_reaction: no drift after 2018, and the book loses to simply holding the same stocks (Tier C)

**No: from 2019, strong, high-volume earnings reactions did not keep drifting in mid-sized US stocks, and the 30-slot book earned about 3.5 points a year less than the equal weight of the same stocks at the same exposure (6 points less at double cost).**

Rule: a release of US stocks trading USD 5M to 100M a day; the reaction day's move (in the stock's own noise units) in the top tenth of the past year's releases, volume above their median; bought at the close of the next day, held 5, 20 or 60 sessions, 30 slots of 1/30, 15 bp a side.

## Figures

Each cell: return a year % / excess Sharpe / largest loss %.

| | Development 2012-18 (survivors, flattered) | Locked 2019 to Dec 2026 |
|---|---|---|
| **Book, grid average** | **6.9/0.75/-13** | **1.9/0.01/-32** |
| Hold 5 sessions | 0.2/-0.03 | -2.4/-0.45 |
| Hold 20 | 6.1/0.65 | -0.2/-0.11 |
| Hold 60 | 14.3/0.93 | 7.2/0.30 |
| Equal weight, same exposure | 7.8/0.85/-15 | 5.4/0.23/-32 |
| SPY | 12.6/0.95/-19 | 15.6/0.70/-34 |
| IWM | 10.5/0.67/-27 | 10.2/0.40/-41 |

Book minus equal weight, mean a year (95% range):

| Cost a side | Development | Locked |
|---|---|---|
| 5 bp | +0.6 (-1.7 to 2.9) | -1.8 (-5.2 to 1.6) |
| 15 bp | -0.8 (-3.1 to 1.5) | -3.5 (-6.9 to -0.1) |
| 30 bp | -2.9 (-5.3 to -0.5) | -5.9 (-9.4 to -2.5) |

## Return per event over the universe

Every qualifying release, taken or not; t clustered by week.

| Sessions | Development | Locked |
|---|---|---|
| 5 | +0.04% (t 0.4) | -0.04% (t -0.3) |
| 20 | +0.29% (t 1.6) | +0.04% (t 0.2) |
| 60 | +0.88% (t 2.7) | +0.02% (t 0.0) |

Recomputed outside the engine, the development figure at 60 sessions agrees. Entering at the close of day 0, which nobody can trade, gives +0.05% at 60 sessions since 2019 (book Sharpe 0.10): the delay is not the reason. Without the volume condition: +0.15% (t 0.4), Sharpe 0.08.

## The book

| | Development | Locked |
|---|---|---|
| Qualifying events a year | 252 to 469 | 309 to 615 (2026 to September: 302) |
| Slots filled, 5 / 20 / 60 | 6 / 15 / 28 | 8 / 17 / 28 |
| Turnover a year, 5 / 20 / 60 | 22 / 13 / 8 | 27 / 14 / 8 |
| Share of the trade returns from the best ten, 60 sessions | 19% | 43% |

The book trailed the equal weight in six of eight years since 2019.

**Delisting.** No held position stopped in development. Since 2019 one did at 20 sessions and two at 60, all after completed deals (0%). With -55% instead the Sharpe is -0.01 and the return 1.6% a year.

## The published portfolios

Announcement-return top tenth minus the average tenth, mean of equal and value weights, one session later, % a year before / after 1.2% cost.

| 1971-92 | 1993-2010 | 2011-25 |
|---|---|---|
| 5.4 / 4.4 (t 3.7) | 5.4 / 4.4 (t 2.2) | 1.0 / -0.0 (t 0.0) |

(t after cost.) The premium existed and has faded.

## The nine criteria

Passed 1 (reader's judgement), 2 (development Sharpe 0.75, 0.11 to 1.41), 6 (published portfolios 1993-2025: t 1.77, carried by the years to 2010) and 8. **Failed 3** (alpha t -0.45 against the equal weight), **4** (deflated Sharpe 0.51), **5** (locked 0.01 against 0.75) and **7** (67% of cells positive, 70% needed). 9 not run. **Tier C.** Confirmatory p 0.67. Since 2019 the alpha against the six factors is -7.7% a year (t -3.5).

## Falsifiers fixed in advance

1. **Per-event mean positive at fewer than two horizons: not met** by the letter (20 and 60 sessions are positive), but all three are zero within noise.
2. **Book not above the equal weight at 30 bp: met** (-5.9 points a year, t -3.4).
3. **Published top tenth not positive 2011-25 before cost: not met** (+1.0, t 0.6).

## Review and limits

- No fault in timing or look-ahead; the probe passed on all 4,125 series; a constructed delisting case behaved as written.
- **One departure:** a stopped series continues only on a ticker that appears in the release calendar, not on every ticker the company ever had. It changes no development number; its effect since 2019 was not measured. A wider search, as tried on development, would bridge reverse splits at raw closes (+2,500% in one day), a fault of the pre-registered bridging rule itself.
- The stock-series code shared with `pre_announce` has a fault (a delisted ticker later reused by another company is read as a gap); its effect on this record has not been measured, and the verdict, a clear fail, is not expected to change.
- Before 2019 only survivors have prices (51% to 86% of releases; 96% to 97% from 2019).
- The delisted-stock set is of doubtful origin, has missing splits and no delisting returns.
- Daily bars only: no intraday path, no stop. The calendar is a third-party build of SEC filings; its time flags were not compared with the originals. Day -1 volume exceeded day 0's in 0.5% of qualifying development events (not measured after).
- Spreads after earnings were not measured. Whether a German retail account can trade these stocks is unchecked. Each slot makes four or more taxable round trips a year.

## What a second version could change

Nothing here asks for one: since 2019 the events earned what the universe earned, before costs and even from the close of day 0, so holding period, slots, costs, volume condition and entry day are not the fault. A new test would need different information (the surprise against expectations, from a live source) and its own pre-registration; 2019-2026 is no longer unseen.

Numbers: `result_*.json`. Daily paths, trades and event lists: `data/store/nl_results/earn_reaction/`, not in git.
