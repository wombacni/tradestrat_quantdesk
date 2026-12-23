# reversal_open_funds: buying the weak close at the next open does not hold up (Tier C)

**The fill at the next open rescued the rule in 2008 to 2021, but from 2022 it lost money, did worse than waiting for the close and worse than holding the funds. All three ways to fail that were fixed in advance occurred.**

## The rule

24 US-listed equity funds. A fund that closes in the lowest fifth of its day's range is bought at the next open (one eighth of the account, at most 12 funds and gross 1.5) and sold at the open after it closes above the exit level (0.2 or 0.5; the two are averaged). The parents filled at the close: on the same close (not tradable) Sharpe 0.73 and 0.59, at the next close about zero. Expected: 0.4 to 0.6, above the next-close form and above holding the funds.

## Figures

Excess Sharpe, net of cost.

| Book | Development 2008-21 | Locked 2022 to 18 Dec 2026 | Sectors and countries 1999-2007 |
|---|---|---|---|
| Rule, next open | **0.46** (0.05 to 0.88) | **-0.39** (-1.23 to 0.40) | **0.11** (-0.43 to 0.73) |
| Same rule, next close | -0.02 | -0.20 | 0.12 |
| Funds held at the same exposure | 0.45 | 0.34 | 0.40 |
| SPY | 0.59 | not run | not in this set |
| Rule at double cost | 0.07 | -0.94 | -0.48 |

Return a year: 7.8% in development, -2.6% locked, 4.1% in 1999-2007. Largest loss: -39%, -26%, -33%. Both exit levels tell the same story in each period.

## Costs

The rule trades about 170 times the account a year, so cost is 7 to 8% a year. In development it earned 16% a year above cash before costs and kept 8.7%; in the locked years it earned 2.2% before costs and kept -5.6%. Break-even cost fell from about 10 bp a side to 1.3 bp. A quarter of development signals were refused by the caps.

## Falsifiers

1. **Not above the next-close form: fired** (locked, -3.0 points a year, t -0.64; in development it was +9.0, t 2.3).
2. **Not above the funds held, locked: fired** (Sharpe difference -0.74, interval -1.50 to -0.04).
3. **Not above the funds held, 1999-2007: fired** (-1.6 points a year, t -0.62).

## The nine criteria

Passed 1, 2 (by little) and 7. Failed 3 (alpha t 0.30 against SPY), 4 (deflated Sharpe 0.31 on 90 trials of the line), 5 (locked Sharpe negative) and 6 (replication). 8 not shown (no whole-share run), 9 not shown (no blind re-implementation). **Tier C** (cap B).

## The check before reading

The reader's own code reproduced the development headline (0.461), the next-close row (-0.016), the funds held (0.453) and three trades by hand: entry day open to close, exit day previous close to open. Signals use only the bars of day t. The next-close row differs only in the fill. No bug that changes numbers was found in development.

The locked run then stopped at the SPY row on a code fault (the bench refuses registry entries that name no grid cell). The one read had been recorded, so it was not repeated. The rule, the next-close form and the funds held were already saved and decide the verdict. SPY, the smaller slot, the sale at the entry day's close, stale fills and random placements were not run on the locked years.

## What the test does not show

- Whether the stored open is the auction price. It was checked against first-minute bars for SPY and QQQ only (median gap 0 and 1 bp).
- It is not blind: the parents' closing-price results were known to 2026. The locked years alone cannot prove a Sharpe either way; the signs decide.
- Development leans on stress: Sharpe 1.15 in 2008-2009 and 0.15 in 2010-2019. One exit morning, 19 September 2008 (the short-sale ban), added 11% to the account.
- Open-to-close or close-to-open effects in single markets, or intraday decisions, were not tested.

No second version is suggested: the edge before costs has mostly gone, and no single repair follows from the result.

Files: `result.json`, `result_locked.json` (from saved paths), `replication_sectors_countries_1999_2007.json`, `result_tier.json`. Code `scripts/nl/tests_reversal_open_funds` (`finish_reader.py` added after the reads). Daily paths in `data/store/nl_results/reversal_open_funds/`, not in git.
