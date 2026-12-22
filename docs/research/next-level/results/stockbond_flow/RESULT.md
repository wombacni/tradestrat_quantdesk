# stockbond_flow: Tier C, falsified

**Trading ahead of 60/40 rebalancing: no usable return after costs. The rule barely made money in 2002 to 2023, all of that came from 2008, and nothing is left once plain
short-term reversal is taken out. The locked years are slightly negative.** The same rule did work on UK futures. That is worth knowing, but it does not rescue the candidate.

Sharpe ratios on excess returns, net, signal through yesterday's close, average of all cells, 95% bootstrap intervals:

| Period | Sharpe | at double cost | t of the mean |
|---|---|---|---|
| Development, Aug 2002 to Mar 2023 | 0.15 (-0.24 to 0.50) | -0.10 | 0.80 |
| Locked, Mar 2023 to Dec 2026 | -0.05 (-1.13 to 0.95) | -0.45 | -0.09 |
| UK futures, 1985 to Mar 2024 | 0.48 (0.17 to 0.76) | 0.34 | 3.20 |
| Germany and Japan, Dec 2006 to Mar 2024 | 0.09 (-0.40 to 0.51) | -0.04 | 0.40 |
| All three countries pooled | 0.40 (0.12 to 0.69) | 0.24 | 2.67 |

## What falsified it

| Falsifier | Result |
|---|---|
| 1. Pooled replication Sharpe at or below 0, or t below 1.5 | not met: 0.40, t 2.67 |
| 2. Development interval includes zero | **met** |
| 3. Alpha t below 2 against SPY, IEF and a five-day reversal | **met**: -1.6% a year, t -1.08 |
| Ruling: locked period at or below zero | **met** (its public result was known, so it could only count against the rule) |

- **It is mostly short-term reversal.** The reversal factor has a t of 11.7 in the regression. Alpha against SPY alone is 0.2% a year (t 0.14).
- **Costs take over half.** Mean of the six cells, a year: price profit 4.1%, trading cost 2.3%, uncredited interest on short proceeds 0.3%, borrow 0.1%, left 1.3% (turnover 81 times a year).
- **Concentration.** 2008 supplies 130% of the total. Without the ten best days the total goes from +21% to -32%. Sharpe by thirds of the period: 0.49, 0.02, -0.20.
- **One day later is too late.** With the fill at the signal's own close, which nobody can trade, the Sharpe is 0.43 (0.05 to 0.74). A large part of the published effect sits in that one day.

## The nine criteria

Tier C under both verdicts of amendment A4 (the overfitting gate does not apply below 8 cells).

| | Criterion | Result |
|---|---|---|
| 1 | Reason and older evidence | yes |
| 2 | Interval above zero, double cost | **no** |
| 3 | Adds something | **no**: alpha t 0.14 against SPY, -1.08 against the factors |
| 4 | Trial count | **no**: deflated Sharpe 0.19 on 13 own trials |
| 5 | Locked period | **no** |
| 6 | Replication | yes, in one of two sets (UK) |
| 7 | Plateau, concentration | **no**: 5 of 6 cells positive, but 2008 and the best ten days carry it |
| 8 | Tradable | yes: 100,000 USD in whole shares gives 0.16, tracking error 0.02% a year |
| 9 | Re-implementation | yes: daily correlation 0.99994, Sharpe gap 0.003 |

Confirmatory p-value (A9): 0.44. Smallest Sharpe the development sample could detect: 0.53 to 0.62, so a small true effect cannot be excluded; a useful one can.

Cells in development (locked): threshold IEF 0.02 (-0.77), threshold TLT 0.14 (-0.22), calendar IEF -0.02 (-0.18), calendar TLT 0.26 (0.73), both IEF 0.03 (-0.45), both TLT 0.28 (0.47).
The good-looking TLT cells are not picked: the headline was fixed as the average.

Correlation with the paper books, development / locked: `meanrev_etf_opt` 0.45 / 0.23, the others 0.15 to 0.22 / -0.04 to 0.05; SPY 0.24 / 0.01, IEF -0.06 / 0.11.

## The UK result

The UK set passes on its own (t 3.2) and was never loaded in this project before. Looked at afterwards, on the saved path, deciding nothing: against FTSE, gilts and the local five-day reversal the alpha is
1.0% a year with t 1.87, so most of it is reversal too. Germany is weakly positive (0.12), Japan negative (-0.10). One good market of three, plus the home market failing, does not support a
UK version; and these futures cannot be traded on Alpaca.

## Limits

- The futures prices are the last intraday sample of a day, not settlements, and end in March 2024. Before Nov 2007 the pooled set is the UK alone.
- The end-of-data probe for Germany and Japan stopped at its first cut, before Japanese data exist. The main look-ahead probe passed on all dates. For the UK calendar leg the probe warns on one day
  in May 1993: local holidays come from the data's own dates, which is calendar knowledge, not price knowledge.
- The re-implementation read Cal(F-4) after the 2012 storm closure on the planned instead of the actual sessions; effect on the headline below 0.003.

No bug was found in the rule. Files: `dev.json`, `locked.json`, `replication.json`, `probe.json`, `result.json`. Code: `scripts/nl/tests_stockbond_flow`, `scripts/nl/reimpl_stockbond_flow`,
`scripts/nl/finish_t5`. Daily paths: `data/store/nl_results/stockbond_flow/`.
