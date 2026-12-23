# season_sectors: cyclical sectors in winter, defensive sectors in summer

**The seasonal switch beat holding the same funds all year and the S&P 500 from 1999 to 2018, did neither from 2019,
and in the paper's own industry lists the effect has been close to zero since its sample ended in 2006.**

Tier C (capped at B: not blind). Two of the three falsifiers are met. Reader: `reader-season-sectors`, 23 Dec 2026;
pre-registration `prereg/season_sectors.md` (hash `dea15d77...`), locked and replication sets read once.

**The rule.** XLI, XLB, XLY from November to April (also one month earlier, and without XLY: four cells, averaged);
XLP, XLV, XLU from May to October. Two switches a year, always invested, 5 bp a side, lag 1.
"Mix" is half in each list all year. "Spread" is the rule minus the reverse rule (the lists swapped).

## The periods

| | Funds, development 1999-2018 | Funds, locked 2019-2026 | Industries 1926-2006 | Industries 2007-2026 | Global funds 2006-2026 |
|---|---|---|---|---|---|
| Return a year: rule | 10.1% | 11.2% | 13.5% | 10.3% | 9.0% |
| Return a year: mix | 7.4% | 11.9% | 11.6% | 10.7% | 7.7% |
| Return a year: SPY (industries: US market) | 5.7% | 16.1% | 10.2% | 10.9% | 10.8% |
| Excess Sharpe: rule / mix / market | 0.53 / 0.41 / 0.29 | 0.52 / 0.58 / 0.72 | 0.55 / 0.46 / 0.42 | 0.52 / 0.59 / 0.64 | 0.46 / 0.42 / 0.54 |
| Sharpe, rule minus mix (95%) | +0.12 (-0.02 to 0.27) | -0.06 (-0.27 to 0.16) | +0.09 (-0.03 to 0.22) | -0.07 (-0.32 to 0.19) | +0.05 (-0.09 to 0.18) |
| Sharpe, rule minus market (95%) | +0.24 (0.05 to 0.46) | -0.20 (-0.57 to 0.18) | +0.13 (-0.02 to 0.34) | -0.12 (-0.46 to 0.22) | -0.07 (-0.26 to 0.09) |
| Season spread a year (t) | +5.8% (2.10) | -0.5% (-0.11) | +3.8% (2.01) | +0.5% (0.10) | +3.2% (1.22) |
| Largest loss: rule / market | -51% / -55% | -38% / -34% | -82% / -84% | -50% / -50% | -50% / -55% |

"Industries" are the French 49 industries with the paper's own lists, monthly. Within the paper's sample the spread
was 0.5% a year from 1926 to 1989 (t 0.27) and 16.1% from 1990 to 2006 (t 3.63): most of the effect is in those 17 years.

The second industry set (the paper's six sectors in the 17-industry file, daily) is kinder: spread 4.0% a year to 2006
(t 3.04) and **4.6% from 2007 (t 1.19)**; return 13.3% against 11.4% for its mix and 11.0% for the market from 2007,
all within chance (Sharpe minus mix +0.03, -0.16 to 0.23). So the sign after 2006 is positive on all three sets and
beyond chance on none.

**Reproduction.** For July 1926 to December 2006 we get 1.32% a month (standard deviation 5.93%); the paper says
1.08% (5.71%). The gap is about the same in winter and summer, so the winter-summer difference agrees (0.56 against
0.52 points a month). Its cause is not established.

## Placebo, start months, other rows

- **Reverse rule.** Development: Sharpe 0.21 against the rule's 0.53. Locked: 0.55 against 0.52, so the reverse was
  at least as good.
- **Twelve start months** (six-fund lists, rank of the November and October starts by Sharpe): 1st and 2nd in
  development, **8th and 11th of 12 locked**. Industries over the whole century: 1st and 5th (49), 1st and 3rd (17);
  global funds: 1st and 4th.
- **Winter list minus summer list** (per half-year, November timing): in winter +4.2% development, +1.8% locked; in
  summer -2.5% development, +1.1% locked (the cyclical funds also led in summer).
- **All four cells** are positive in both periods (Sharpe 0.47 to 0.56; 0.45 to 0.55); 0.52 and 0.51 at double cost.
- **Other rows:** plain Halloween on SPY made 5.7% a year against SPY's 5.7% in development and 8.5% against 16.1%
  locked; same-month rotation trailed the nine funds equally weighted in both periods.

## The bar

| | Criterion | Result |
|---|---|---|
| 1 | Published evidence | not judged (a person's declaration) |
| 2 | Sharpe interval above zero, also at double cost | passed: 0.53 (0.17 to 0.98) |
| 3 | Alpha t at least 2.0 | **missed**: 2.66 against SPY, 1.89 against the mix (the weaker counts) |
| 4 | Deflated Sharpe at least 0.95 | **missed**: 0.92 |
| 5 | Locked Sharpe at least half of development | passed: 0.52 against 0.53 (but below mix and SPY) |
| 6 | Replicates on unused data (on the spread) | **missed**: t 0.10, 1.19, 1.22 |
| 7 | Plateau, no single year, without best 10 days | passed |
| 8 | Tradable on Alpaca | not judged; no whole-share run |
| 9 | Independent re-implementation | none (the reader rebuilt the development cells: correlation 1.00; not blind) |

Conditions of the pre-registration: beats the mix in both periods, **not held**; spread positive after 2006, held
(by the sign only). Confirmatory p-value 0.030 (alpha against the mix, development).

## Falsifiers

1. **Met.** Rule minus mix, Sharpe: +0.12 in development, -0.06 locked.
2. **Not met**, barely: the 49-industry spread from 2007 to October 2026 is +0.47% a year, t 0.10 (238 months).
3. **Met.** Rule minus reverse, Sharpe: +0.32 in development, -0.04 locked.

## Limits

Not blind: the desk had read these funds to 2026, and 1999 to 2006 lies inside the paper's sample. EU retail clients
cannot buy US sector funds; UCITS sector funds are the untested live route. A German investor realises all gains twice
a year, a tax not in the figures. The monthly set runs at lag 0 (lead's ruling: the signal is the calendar) with its
mix reset monthly; published portfolios are gross and cannot be bought.

## What a second version could change (protocol A13)

The pre-registration names lists chosen from past data only, XLK in the winter list, or a 1.3 times winter leg.
None repairs the missing effect since 2006. A further version is capped at Tier B and needs data no version has read
(sector indices of other markets, which the store lacks) or a forward paper test. **Advice: hold.**

Files: `result.json`, `locked.json`, `replication_<set>.json`, `result_locked.json`, `result_replication.json`,
`result_tier.json`.
