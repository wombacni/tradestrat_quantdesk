# Reruns on better data, wave 1: four momentum records with the companies that disappeared

24 December 2026. Plan: `docs/research/next-level/prereg/reruns_wave1.md`, frozen before the first run.
Numbers: `result.json` in this folder.

## Answer

> **Note of 31 December 2026.** This holds for the window to December 2026. Cut at 2021 the same paths show `mom_div` 1.2 points a year lower (-2.0 to -0.4). The years before 2016 were asked by [`reruns_wave3`](../reruns_wave3/RESULT.md).

**The missing companies did not flatter these four records in the years tested.** Three are **unchanged**
(`mom_rot_ndx100`, `mom_rot_sp500`, `mom_div`). The fourth, `ndx_leaders`, is **better** with the main table of
delisting payments (what a holder gets when a stock stops trading), but only **unchanged** with the two other tables.
The plan says such a record is **open**: here, open between "better" and "unchanged", never "flattered". The gain is
also within chance. The claim "missing dead names flattered the record" is falsified for all four, from 2016, 2017 or
2018 (by record) to December 2026.

This says nothing about earlier years. Far more index members were missing a price then, and those years stay
untested. A rerun is not blind (these years had been read before). No tier changes (protocol amendment A16).

## The four reruns

B is the old data, run again today. C is the same rule with the added companies. All returns are after costs.
"Excess Sharpe" is return above T-bills per unit of swing. "Information ratio" is the same measure for the
difference to the index fund (QQQ for the Nasdaq-100 books, SPY for the S&P 500 books).

| Rerun | Window | Return a year B / C | Excess Sharpe B / C | Information ratio B / C | C minus B, points a year [95% interval] | Reading |
|---|---|---|---|---|---|---|
| `mom_rot_ndx100_d1` | 1 Aug 2016 to 11 Dec 2026 | 33.4% / 34.3% | 0.87 / 0.89 | 0.62 / 0.65 | +0.5 [-1.7, +2.8] | unchanged |
| `mom_rot_sp500_d1` | 1 Aug 2016 to 11 Dec 2026 | 19.8% / 20.5% | 0.61 / 0.63 | 0.36 / 0.36 | +0.0 [-4.1, +4.0] | unchanged |
| `mom_div_d1` | 2 Feb 2017 to 11 Dec 2026 | 12.2% / 11.7% | 0.52 / 0.50 | -0.08 / -0.12 | -0.4 [-1.1, +0.2] | unchanged |
| `ndx_leaders_d1` | 2 Feb 2018 to 11 Dec 2026 | 19.6% / 21.6% | 0.66 / 0.72 | 0.25 / 0.35 | +1.6 [-0.4, +3.7] | open: better, within chance (unchanged under the other tables) |

"C minus B" compares the average daily return, scaled to a year. It is not the gap between the two compound returns
in the third column.

The words were fixed before the run. "Flattered" needs at least 1.0 point a year lower and an excess Sharpe ratio
at least 0.05 lower. "Better" needs the same amounts higher. Anything else is "unchanged".

## Each rerun

The three delisting tables: `by_reason_v1` (the main one: what a deal paid, -55% for a failure), `strict_v1` (the
doubtful cases at the worst) and `flat_30` (-30% on every series that ends).

**`mom_rot_ndx100_d1`**
- Old code against today's: path A (the record) and B agree (33.4% both). Path A matches the published file on 1,241 days.
- 13 added companies were held, in 19 spells, 5.8% of name-days (one stock held for one day). One ended while held:
  no deal on file, price still moving.
- `flat_30` and `strict_v1` give the same figures: 33.5% a year, excess Sharpe 0.87, C minus B -0.0 [-2.7, +2.5].
- Leads QQQ (18.8% a year) on B and on C.

**`mom_rot_sp500_d1`**
- A and B agree (19.8% both). A matches the published file on 1,241 days.
- 27 added companies were held, in 36 spells, 9.8% of name-days. Two ended while held: one looked like a deal about
  to close, one had no deal on file and a moving price.
- `flat_30`: 18.0% a year, excess Sharpe 0.57, C minus B -1.9 [-7.4, +3.0]. `strict_v1`: 19.6%, 0.61,
  -0.7 [-5.1, +3.4]. Neither meets both conditions for "flattered".
- Leads SPY (13.8% a year) on B and on C.

**`mom_div_d1`**
- A is 12.3% a year, B 12.2% (mean return 0.1 points lower; Sharpe ratio 0.52 both).
- 80 added companies were held, in 219 spells, 5.9% of name-days. 34 ended while held: 9 stock mergers, 8 cash
  mergers, 9 that looked like a deal about to close, 8 with no deal on file and a moving price. No failure.
- `flat_30`: 11.1% a year, excess Sharpe 0.48, C minus B **-0.9 [-1.6, -0.2]**. This interval is below zero. The
  cause is the -30% charge on every ended series. The panel's evidence says most of those ends were takeovers, so
  this charge is very likely too harsh. It is still short of 1.0 point. `strict_v1`: 11.6%, 0.49, -0.5 [-1.2, +0.1].
- Against equal weight of its eligible names: B 12.2% a year against 12.2%, C 11.7% against 11.7%. On average daily
  return it leads by 0.6 points on both. Its Sharpe ratio is lower on both (0.52 against 0.57, 0.50 against 0.55).
- Against SPY (13.9% a year) the information ratio is negative on both paths. It still trails.

**`ndx_leaders_d1`**
- A is 19.8% a year. The old data run from 2013, as the parent did, gives the same figure (no day differs). B starts
  with empty lists in February 2018 and gives 19.6%.
- 10 added companies were held, in 12 spells, 4.5% of name-days. Only one of them had no price at all before. Five
  ended while held: 2 stock mergers, 1 cash merger, 1 deal pattern, 1 with no deal on file and a moving price.
- `flat_30`: 19.8% a year, excess Sharpe 0.67, C minus B +0.2 [-1.7, +2.1]. `strict_v1`: 21.2%, 0.71,
  +1.2 [-0.9, +3.4], with the Sharpe ratio up by just under 0.05. Both read "unchanged".
- Leads QQQ (17.1% a year) on B and on C.

## Data coverage

A "member day without a price" is one day of one index member for which the desk had no price.

| | S&P 500 (`mom_rot_sp500`) | Nasdaq-100 (`mom_rot_ndx100`) |
|---|---|---|
| Member days without a price, 2016 to 11 Dec 2026, before | 119,704 | 28,452 |
| After adding the panel | 4,879 | 1,566 |
| Companies added | 118 | 30 |
| Gaps confirmed by fund lists and returns / returns only / lists only | 80 / 1 / 37 | 25 / 1 / 5 |

`mom_div` differs by ten member days (119,714 before, 4,889 after). `ndx_leaders` uses one share class per company:
27,040 before, 1,450 after, 28 added.

Left out, S&P 500: AABA, AGN, BHGE, INFO, MON and PSKY are not in the panel. ANDV was not on the fund lists of its
time. Nasdaq-100: SHPG and VOD are not in the panel; LMCA and LMCK do not cover their months of 2016.

The membership files hold a symbol and no company name. A panel series was used only if it carried the symbol, was
the only one covering the member days, and was confirmed either by the quarterly fund lists of those years or by
daily returns that agree with a second source. The second route was added after the first coverage count, before any
rule ran. A look-ahead probe on the real data (a test that a signal does not use later prices) found nothing on 13 paths.

## Limits

- Ten years at most. Years before each window stay untested, and there the share of missing members was larger.
- Some member days still have no price, most of them before 2020.
- For 37 gaps (S&P 500) and 5 (Nasdaq-100) no second price source exists. Symbol and fund lists carry the identity.
- Membership, T-bill, funds and the old price store are unchanged, their faults included.
- The delisting tables are assumptions where no payment is on file, mostly before July 2020.
- The parents' other tests (comparison books, replication sets, whole shares) were not repeated.
- `ndx_leaders` mostly measures a change of price source and delisting treatment: 22 of its 28 added names had a
  price before (count from the plan).
- Single years swing both ways. For `mom_rot_ndx100` the gap (C minus B, average daily return scaled to a year) runs
  from -7.1 points in 2018 to +9.1 in 2025, computed from the stored daily paths. One added name can move a
  five-name book a lot.

## What follows

- The four records stand for these years. No tier changes.
- A note goes to each parent's line in the knowledge base (`<parent>_d1`), counting as one trial each.
- Nothing changes in the paper books.
