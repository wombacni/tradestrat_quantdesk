# ndx_leaders: half the trading of plain momentum, no proven edge over the Nasdaq-100 (Tier C)

**The leaders board earned more a year than the Nasdaq-100 in both periods but with deeper falls (per unit of risk level since 2019), neither provably beat nor lagged plain 12-month momentum, traded about half as much thanks to the watch-list band, and ran a beta about 0.1 above the stated one.**

Rule: ten Nasdaq-100 names ranked by their own move against QQQ (126 and 252 sessions, in units of the stock's own noise), bought in the best 10, sold outside the best 25, 10% each, decided at month end, filled at the next close, 5 bp a side. "Board" is the mean of a single-date form and a four-tranche form.

## Figures

Each cell: return a year % / excess Sharpe / largest loss %.

| Book | Development 2013-18 | Locked 2019-26 | Survivors 2007-12 (biased up) | S&P 500 members 2002-26 | Five countries 2008-26 |
|---|---|---|---|---|---|
| Single date | 20.8/1.05/-27 | 24.0/0.77/-38 | 8.1/0.39/-53 | 9.1/0.41/-66 | 12.4/0.81/-37 |
| Four tranches | 21.7/1.07/-28 | 22.6/0.73/-40 | 10.1/0.46/-52 | 9.0/0.41/-67 | 11.2/0.74/-35 |
| **Board (mean)** | **21.3/1.06/-27** | **23.3/0.75/-39** | **9.1/0.42/-53** | **9.1/0.41/-66** | **11.8/0.78/-36** |
| QQQ (S&P set: SPY) | 16.2/0.98/-23 | 20.4/0.77/-35 | 8.5/0.41/-53 | 9.6/0.49/-55 | none |
| Index at the book's beta | 16.9/0.97/-24 | 21.1/0.77/-37 | 8.4/0.41/-53 | 9.3/0.49/-53 | none |
| Plain 12-1, ten names | 24.4/1.08/-30 | 19.5/0.58/-53 | 7.8/0.37/-56 | 10.1/0.41/-64 | 12.3/0.72/-35 |
| Parent, five names | 30.0/1.17/-28 | 37.7/0.90/-45 | 10.0/0.43/-52 | none | none |
| Equal weight | 13.6/0.86/-20 | 15.8/0.64/-32 | 8.5/0.40/-56 | 10.6/0.51/-58 | 9.5/0.64/-36 |

Index at beta: 1.05 frozen from development; own-period beta for the last two sets. Five countries: foreign books in local currency, scored against each index's members.

S&P set by period (board against SPY, return a year): 2002-12 2.3 against 4.2; 2013-18 13.5 against 12.0; 2019-26 15.6 against 15.6, all with a lower Sharpe than SPY.

## What the band and the beta delivered

| | Development | Locked |
|---|---|---|
| Turnover a year, board / plain momentum | 3.6 / 6.8 | 3.9 / 7.3 |
| Trading cost a year, board / plain | 0.2% / 0.3% | 0.2% / 0.4% |
| Beta forecast / realised, board | 0.98 / 1.09 | 0.98 / 1.10 |
| Mean absolute beta error, board / plain | 0.14 / 0.17 | 0.19 / 0.29 |
| Share of contributions from the five largest: board / plain / parent | 44 / 48 / 64% | 41 / 45 / 56% |

The lower turnover is certain (monthly difference far from zero) but worth only 0.1 to 0.2 points a year at this cost. The beta error is smaller than plain momentum's, clearly so since 2019 (difference -0.10, -0.20 to -0.03), but the forecast was too low in both periods.

**The day of the month matters a lot.** Since 2019 the four fill days gave Sharpe 0.56 to 0.90 and 16 to 30% a year (development 0.98 to 1.14). With ten names, part of any one record is timing luck.

**The published cousin** (not this score): the top tenth of residual momentum beat the market by 3.5 points a year after 1% cost in 1930-2009 (the paper's own years) and lagged it by 1.4 points 2010-2025 (t -0.9); against plain momentum's top tenth it lagged by 2.1 points over the whole span, with lower volatility (19% against 24%).

## The nine criteria

Passed 1 (reader's judgement), 2 (Sharpe 1.06, 0.36 to 1.79), 4 (deflated Sharpe 0.97 on 18 own trials, 0.95 with the parent's 36 added; 0.19 against all trials of the programme), 5 (locked 0.75 against 1.06), 7, 8 (whole shares 1.05). **Failed 3:** alpha t 1.03 against QQQ, 3.0 needed. **6 not met:** the two US sets cannot count; the five countries beat their equal weight with t 1.03 (1.5 needed); the OSAP portfolio since 2010 is negative. **9 not shown** (no blind re-implementation). **Tier C.** Confirmatory p 0.15.

## Falsifiers fixed in advance

1. **Turnover not below plain momentum: not met.** Lower in development (3.6 against 6.8) and locked (3.9 against 7.3).
2. **Return difference to plain momentum below zero: not met.** Board minus plain, both periods, double cost: -1.0 points a year, 95% interval -6.4 to +4.2. Development -2.9, locked +0.5; neither decides anything.

Against the parent the board earned less; since 2019 by 15 points a year (interval -32 to -0.1), with a smaller worst fall.

## Review and limits

- No bug found. The single-date development path recomputed outside the engine: identical.
- **Not blind.** The desk had read momentum on these members to 2026.
- Before 2013 only survivors can be scored.
- The delisted-stock set is of doubtful origin and has no delisting returns (with 0% in place of -30% the locked board earns 24.5 a year). A few real 2-for-1 days (CERN, COG, DISCA/DISCK) stay unrepaired; no board held them, the equal weight did.
- Eligible names in development (67 to 96) are below the pre-registration's count.
- Whole shares were computed on dividend-adjusted price levels, so share counts are approximate.
- No dashboard display of the board is built yet.

## What a second version could change

One weakness is clear in the numbers: the spread between fill days, which says ten names are too few for a stable result. More names (the pre-registration names 15) is the single change that addresses it; it may lower turnover luck and the worst fall, and nothing here says it adds return over QQQ. The beta stated on a display should be raised by about 0.1, or a QQQ sleeve used to reach a stated exposure. All periods read here are now seen data, so a second version needs its own pre-registration with this one as parent and the forward paper test. So the case for the board is less trading and a better-known beta, not a higher return.

Files: `result.json`, `locked.json`, `replication_*.json`, `result_locked.json`, `result_replication.json`, `result_tier.json`, `whole_shares.json`, `SITE_ENTRIES.md`. Code `scripts/nl/tests_ndx_leaders` (`finish_reader.py` added after the reads). Daily paths in `data/store/nl_results/ndx_leaders/`, not in git.
