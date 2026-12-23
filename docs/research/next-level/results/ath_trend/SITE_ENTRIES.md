# ath_trend: entries in the shared files (written by reader-sonnet-ath_trend, 23 Dec 2026)

All three are already in place; the record is `history/snapshots/local-2026-12-23/ath_trend/`
(written by `scripts/nl/tests_ath_trend/finish_reader.py --record`).

## (a) `docs/research/knowledge_base.yaml`

```yaml
- id: ath_trend
  title: Buy an S&P 500 member at a new all-time high and hold it until a wide trailing stop
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: momentum
  asset_class: US large-cap stocks
  horizon: months to years
  idea: A member that closes at the highest price in the data is bought at the next close at 1/40 of the account and sold
    only after a close below a trailing stop of 8, 10 or 12 average daily ranges. No leverage.
  reason: Holders sell at the old high; a few stocks become very large winners; the stop removes the rest.
  idea_source: 'Chosen by the owner, 23 Dec 2026. Wilcox, Crittenden 2005 (Blackstar); Zarattini, Pagani, Wilcox 2025
    (SSRN 5084316).'
  data: data/store daily bars with S&P 500 membership; ext/us_stocks_delisted from 2011; SPY; ext/intl_stocks as replication
  period: development 2005-01-03 to 2018-12-31; locked 2019-01-02 to 2026-12-11; abroad 2011-03 to 2026-12
  data_read:
  - data/store and ext/us_stocks_delisted, S&P 500 members, daily | 2000-01-03 to 2018-12-31 | development
  - the same, daily | 2019-01-02 to 2026-12-11 | locked, read once
  - ext/intl_stocks, five indices, daily | 2006 to 2026-12-18 | replication, read once
  result: 'Excess Sharpe, net, lag 1, mean of the three stops: 0.59 (0.06 to 1.12) in development (before 2016 survivors
    only), 0.36 (-0.21 to 1.00) locked; SPY 0.41 and 0.70. Return a year 8.6% and 7.6% (SPY 7.5% and 15.6%). Same book
    with random entries and the same stop: 0.47 and 0.60; 0 of 30 draws beaten since 2019. A 3-range stop: 0.45 and 0.00.
    Abroad 7.2% a year against 7.8% for the same members held at the same exposure; Sharpe 0.66 against 0.63.'
  headline:
    metric: excess Sharpe minus SPY's (locked)
    value: -0.35
    lo: -0.84
    hi: 0.14
  benchmark: SPY; beside it SPY and T-bills at the book's exposure, random entry with the same stop, equal weight, plain
    momentum and a 3-range stop
  verdict: 'Tier C. Falsifiers 1, 3 and 4 met, 2 not. Criteria failed: 3 and 4; 6, 8, 9 not shown.'
  failure_class: no_better_than_simpler
  locked_read: yes, once (23 Dec 2026), with the foreign set; not blind
  trials: 50
  reopen_if: 'Only on data that hold small stocks with delistings and years before 2005, where the papers find the effect.
    No second version is proposed: idle cash was only 4% of the account.'
  notes: 'The wide stop beat the 3-range stop in all three samples; the new-high entry did not beat random members. Cash,
    not the 40 slots, limits the book at about 33 to 35 positions. The high is the high since 2000. Delisted-stock set of
    doubtful origin. No blind re-implementation (the reader rebuilt the development books), no whole-share run.'
  config: config/research/ath_trend.yaml
  links:
    prereg: docs/research/next-level/prereg/ath_trend.md
    result: docs/research/next-level/results/ath_trend/RESULT.md
    record: history/snapshots/local-2026-12-23/ath_trend
    code: scripts/nl/tests_ath_trend
  sources:
  - docs/research/next-level/results/ath_trend/RESULT.md
  - docs/research/next-level/results/ath_trend/result_locked.json
  - docs/research/next-level/results/ath_trend/result_replication.json
  - docs/research/next-level/results/ath_trend/result_tier.json
  - docs/research/next-level/prereg/ath_trend.md
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

## (b) `config/audit_verdicts.yaml`, under `strategies:`

Advice **retire**.

```yaml
  ath_trend: {verdict: retire, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: Tier C, since 2019 buying at a new high earned far less than SPY and random members with the same stop did better, so the entry it was built on adds nothing."}
```

## (c) `site/assets/strategy-notes.js`, inside `NOTES`

```js
  ath_trend: {
    summary: "Buys S&P 500 members at a new all-time high and holds them until they fall far from it. A published trend rule, tested on the owner's choice.",
    steps: [
      "A member that closes at the highest price in the data is bought at the next close, at one fortieth of the account.",
      "It is sold at the next close after it falls below a trailing stop measured in average daily ranges; three widths are averaged. No leverage; idle cash earns the T-bill rate.",
      "Trading costs of 5 bp a side, also at double cost.",
      "Compared with SPY, the same book with random entries and a tight stop, the equal weight of members and plain momentum.",
      "Periods: development 2005 to 2018, then 2019 to 2026, and five foreign indices.",
      "Full result: docs/research/next-level/results/ath_trend/RESULT.md.",
    ],
    why: "Holders sell at the old high, and a few stocks become very large winners (Wilcox and Crittenden 2005; Zarattini, Pagani and Wilcox 2025).",
    risks: "No benefit of the new-high entry over random entry shown. Early years hold surviving companies only. The high is only the high since 2000. Not a blind test.",
  },
```
