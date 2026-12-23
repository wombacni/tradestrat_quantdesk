# slope_rank: entries in the shared files (written by reader-sonnet-slope_rank, 23 Dec 2026)

All are already in place.

## (a) `docs/research/knowledge_base.yaml`

```yaml
- id: slope_rank
  title: Stocks on the Move, S&P 500 names ranked by regression slope times R-squared, sized by average true range, bought
    only in an up market
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: momentum
  asset_class: US stocks (S&P 500 members)
  horizon: weeks
  idea: Each week rank members by the annualised slope of an exponential regression over 90 closes times R-squared, buy from
    the top fifth while the S&P 500 is above its 200-day mean, size each name by 0.1% risk per 20-day average true range,
    sell when out of the top fifth, below the 100-day mean or out of the index.
  reason: A steady rise is noticed more slowly than a jumpy one; range sizing keeps volatile names small.
  idea_source: 'Clenow 2015, Stocks on the Move (book not read; rules from teddykoker.com and TuringTrader).'
  data: data/store daily high, low and close of S&P 500 members with ext/us_stocks_delisted; ^GSPC, SPY; ext/intl_stocks
    and ext/french 49 industries as replication
  period: development 2002-01-02 to 2018-12-31; locked 2019-01-02 to 2026-12-11; replication 1927 to 2026
  data_read:
  - data/store members and ext/us_stocks_delisted, S&P 500, daily | 2002-01-02 to 2018-12-31 | development
  - the same, daily | 2019-01-02 to 2026-12-11 | locked, read once
  - ext/intl_stocks, five indices, daily | 2008-01-02 to 2026-12-18 | replication, read once
  - ext/french 49_industry_portfolios_daily | 1927-07-01 to 1999-12-31 | replication, read once
  result: 'Net, lag 1, mean of the two resize phases. Since 2019: 11.1% a year, excess Sharpe 0.53 (0.50 at double cost),
    largest loss -20%; SPY with T-bills at the frozen 77% exposure 12.9%, 0.70; SPY 15.6%, 0.70; equal weights on the same
    names 12.4%, 0.57; no index filter 9.7%, 0.43; plain 12-1 momentum 11.1%, 0.44. Development (not counted): 0.56 against
    SPY 0.37. Five foreign indices (survivors) 0.45, index basket at exposure 0.53. US industries 1927-1999: 0.82 against
    0.48 for the market at exposure.'
  headline:
    metric: locked mean return a year minus SPY with T-bills at the frozen exposure, double cost
    value: -0.0176
    lo: -0.0901
    hi: 0.062
  benchmark: SPY, and SPY with T-bills at the average exposure; beside it equal weights, no index filter, plain 12-1
  verdict: 'Tier C by its own falsifier (by the nine criteria B, cap B). Falsifier 1 met, falsifier 2 not. Criteria 3 (alpha
    t 1.92) and 4 (deflated Sharpe 0.91) failed, 9 not shown.'
  failure_class: no_better_than_simpler
  locked_read: yes, once (23 Dec 2026), with both replication sets; not blind
  trials: 21
  reopen_if: 'Only on the owner''s order, as a second version with its own pre-registration: equal weights in place of range
    sizing (one change). It would not be blind.'
  notes: 'Range sizing did not beat equal weights on the stocks (it did on industries) and put up to 29% of the account into
    a stock pinned by a takeover offer (Cerner, 2022). The index filter lowered the largest loss, within chance. Survivors
    only before 2011; delisted-stock set of doubtful origin, -30% on an ending also for takeovers. The reader fixed a
    registry-params fault before the reads.'
  config: config/research/slope_rank.yaml
  links:
    prereg: docs/research/next-level/prereg/slope_rank.md
    result: docs/research/next-level/results/slope_rank/RESULT.md
    record: history/snapshots/local-2026-12-23/slope_rank
    code: scripts/nl/tests_slope_rank
  sources:
  - docs/research/next-level/results/slope_rank/RESULT.md
  - docs/research/next-level/results/slope_rank/locked.json
  - docs/research/next-level/results/slope_rank/result_tier.json
  - docs/research/next-level/prereg/slope_rank.md
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

## (b) `config/audit_verdicts.yaml`, under `strategies:`

```yaml
  slope_rank: {verdict: retire, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: Tier C, since 2019 the published weekly rule earned less than SPY with T-bills at the same stock share, and its range sizing did not beat equal weights."}
```

## (c) `site/assets/strategy-notes.js`, inside `NOTES`

```js
  slope_rank: {
    summary: "Clenow's published Stocks on the Move rule: S&P 500 stocks with the steadiest rise, more money in calm names, new buys only in a rising market.",
    steps: [
      "Each week members are ranked by the slope of their price over about four months, weighted by how steady the rise was.",
      "Buys come from the best fifth while the S&P 500 is above its long average; each position is sized by the stock's daily range.",
      "Sold when it leaves the best fifth, falls below its own average or leaves the index; sizes are reset every second week.",
      "Decided on the day before, filled at the next close; 5 bp a side. The result is the mean of two resize weeks.",
      "Compared with SPY, SPY with T-bills at the same stock share, equal weights, no index filter and plain 12-month momentum.",
      "Also run on five foreign indices and on US industry portfolios since the 1920s.",
      "Full result: docs/research/next-level/results/slope_rank/RESULT.md.",
    ],
    why: "A steady rise is noticed more slowly than a jumpy one (Clenow, Stocks on the Move; the book itself was not read, the rules come from two web pages).",
    risks: "No shown edge over the index. A stock pinned by a takeover offer can get a very large weight. Much trading. Not a blind test.",
  },```
