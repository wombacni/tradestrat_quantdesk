# trend_factor: entries of the shared files (written by reader-sonnet-trend_factor, 23 Dec 2026)

## (a) docs/research/knowledge_base.yaml

```yaml
- id: trend_factor
  title: Trend factor on moving averages of 3 to 1,000 days among S&P 500 members
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: machine_learning
  asset_class: US stocks (S&P 500 members)
  horizon: months
  idea: Each month forecast stock returns from eleven moving averages (3 to 1,000 days) divided by the price, with coefficients
    from a monthly cross-sectional regression averaged over 12 months and from a ridge regression on all months; hold the
    best 50.
  reason: Investors anchored on different horizons under-react; the paper claims far more than 12-1 momentum from combining
    short reversal, momentum and long reversal.
  idea_source: 'Chosen by the owner for wave 3 of 23 Dec 2026. Han, Zhou, Zhu, A trend factor (working paper 2013; JFE 2016);
    the 3 to 1,000 day lag set is second hand.'
  data: data/store daily stocks with S&P 500 membership; ext/us_stocks_delisted from 2011; SPY; ext/intl_stocks and ext/osap
    TrendFactor as replication
  period: development 2005-01-03 to 2018-12-31; locked 2019-01-02 to 2026-12-11; abroad 2010 to 2026; OSAP 2015 to 2025
  data_read:
  - data/store and ext/us_stocks_delisted, S&P 500 members, daily | 2000-01-03 to 2018-12-31 | development
  - the same, daily | 2019-01-02 to 2026-12-11 | locked, read on 23 Dec 2026 (one technical re-read, amendment A14)
  - ext/intl_stocks, five indices, daily | 2006 to 2026-12-18 | replication, read on 23 Dec 2026
  - ext/osap TrendFactor deciles and size-screened quintiles, monthly | 2015-01-31 to 2025-12-31 | replication, read on
    23 Dec 2026
  result: 'Falsified in the locked period. Mean monthly rank correlation with the next month''s return, 95 locked months:
    forecast -0.011 (t -1.2), 12-1 momentum -0.002, forecast minus momentum -0.009 (-0.043 to 0.026), after momentum -0.011.
    Development +0.013 (t 1.4). Five foreign indices with US coefficients +0.002 (t 0.2). OSAP best decile minus mean of
    ten 2015 to 2025 +0.19% a month (t 0.57, gross). Book of 50, net, locked: excess Sharpe 0.42 (momentum 0.53, equal weight
    0.57, SPY 0.70), 10.6% a year, largest loss -46%, turnover 8.8 a year.'
  headline:
    metric: locked mean monthly rank correlation of the forecast
    value: -0.011
    lo: -0.031
    hi: 0.008
  benchmark: plain 12-1 momentum, top 50; beside it the equal weight of all eligible and SPY
  verdict: 'Tier C. Falsifiers 1, 2 and 3 met, 4 and 5 not. Criteria failed: 2, 3, 4; 6, 8, 9 not shown. Confirmatory p
    0.08 (development).'
  failure_class: no_gross_edge
  locked_read: yes, on 23 Dec 2026, with both replication sets; the first read stopped on a software fault and was repeated
    once; not blind
  trials: 7
  reopen_if: 'The pre-registration says the line stops if the locked rank correlation is not positive. A retest would need
    complete data including small stocks, where the paper''s effect sits.'
  notes: 'The ridge cell is mostly short-term reversal with high turnover; the regression''s single coefficients are unstable.
    The engine''s real-data grid check is skipped on made-up data, so the runner''s fault was not found by --check. No independent
    re-implementation, no whole-share run.'
  config: config/research/trend_factor.yaml
  links:
    prereg: docs/research/next-level/prereg/trend_factor.md
    result: docs/research/next-level/results/trend_factor/RESULT.md
    record: history/snapshots/local-2026-12-23/trend_factor
    code: scripts/nl/tests_trend_factor
  sources:
  - docs/research/next-level/results/trend_factor/RESULT.md
  - docs/research/next-level/results/trend_factor/result_locked.json
  - docs/research/next-level/results/trend_factor/result_replication.json
  - docs/research/next-level/results/trend_factor/result_tier.json
  - docs/research/next-level/prereg/trend_factor.md
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

## (b) config/audit_verdicts.yaml, under strategies

```yaml
  trend_factor: {verdict: retire, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: Tier C, the score from eleven price averages did not rank large US stocks since 2019, did no better than plain momentum and its book earned less than the equal weight of the same stocks."}
```

## (c) site/assets/strategy-notes.js, inside NOTES

```js
  trend_factor: {
    summary: "S&P 500 members ranked by one score built from moving averages of their price over 3 to 1,000 days.",
    steps: [
      "Each month, on the second-to-last session: eleven price averages, each divided by the latest price.",
      "Two estimators, fitted only on earlier months, set how much each average counts: a monthly regression averaged over a year, and a ridge regression on all months.",
      "The best 50 by forecast are held at equal weight and renewed each month.",
      "Filled at the next close, the last session of the month; 5 bp a side.",
      "Compared with plain momentum, the equal weight of all members and SPY; the US coefficients are also applied to five foreign indices.",
      "Full result: docs/research/next-level/results/trend_factor/RESULT.md.",
    ],
    why: "Investors who anchor on different horizons may react slowly; the published trend factor combines short reversal, momentum and long reversal.",
    risks: "Much trading. The published effect is mostly in small stocks. The fitted coefficients are unstable, and the training years miss failed companies.",
  },
```
