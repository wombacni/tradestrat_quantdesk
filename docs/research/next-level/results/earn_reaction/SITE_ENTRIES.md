# earn_reaction: ready-to-paste entries for the shared files (written by reader-earn-reaction, 23 Dec 2026)

Block (a) replaces the `in_progress` entry `earn_reaction`. After block (b) is in `config/audit_verdicts.yaml`: delete
the uncommitted folder `history/snapshots/local-2026-12-23/earn_reaction/` and run
`python scripts/nl/tests_earn_reaction/finish_reader.py --record` again (it copies the advice into the record's summary
and sets the stage to retired; it reads saved paths only).

## (a) `docs/research/knowledge_base.yaml`, then `python scripts/knowledge_base.py render`

```yaml
- id: earn_reaction
  title: Earnings-reaction book, the strongest price reactions to earnings on heavy volume, bought a day later
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: factor_themes
  asset_class: US stocks, 5M to 100M USD traded a day
  horizon: weeks
  idea: Buy, at the close of the day after the reaction, stocks whose earnings reaction is in the top tenth of the past
    year's releases on above-median volume; hold 5, 20 or 60 sessions; up to 30 positions.
  reason: The reaction carries the whole release and holders who act slowly leave a drift; recent evidence says it is gone
    outside the smallest stocks, and the locked years agree.
  idea_source: 'Owner''s request of 23 Dec 2026. Brandt, Kishore, Santa-Clara, Venkatachalam 2008 (summary); Garfinkel,
    Sokobin 2006; Chan, Jegadeesh, Lakonishok 1996 via Chen and Zimmermann; against: Martineau 2022.'
  data: data/store daily stocks, ext/us_stocks_delisted, ext/sec_fundamentals earnings calendar, 8-K items and security
    master; ext/osap AnnouncementReturn and EarningsSurprise deciles
  period: development 2012-01-03 to 2018-12-31; locked 2019-01-02 to 2026-12-11; replication 1971-09 to 2025-12
  data_read:
  - data/store, ext/us_stocks_delisted, ext/sec_fundamentals, daily | 2012-01-03 to 2018-12-31 | development
  - the same, daily | 2019-01-02 to 2026-12-11 | locked, read once
  - ext/osap AnnouncementReturn and EarningsSurprise deciles, daily and monthly | 1971-09 to 2025-12 | replication, read once
  result: 'Mean return per event over the universe at 5, 20, 60 sessions: development +0.04%, +0.29%, +0.88% (t 0.4, 1.6,
    2.7), locked -0.04%, +0.04%, +0.02% (t -0.3, 0.2, 0.0; 3,900 events). Book excess Sharpe, grid average: 0.75 in
    development (survivors), 0.01 (-0.57 to 0.66) locked; equal weight of the universe at the same exposure 0.85 and 0.23;
    SPY 0.95 and 0.70. Return a year 6.9% and 1.9% (equal weight 7.8% and 5.4%). Book minus equal weight locked: -1.8,
    -3.5, -5.9 points a year at 5, 15, 30 bp. Published announcement-return top tenth minus average, before cost: 5.4% a
    year 1971-1992, 5.4% 1993-2010, 1.0% 2011-2025.'
  headline:
    metric: mean return a year minus the equal-weight baseline, locked, 15 bp a side
    value: -0.035
    lo: -0.069
    hi: -0.001
  benchmark: equal weight of the universe at the book's daily exposure, and SPY; IWM beside them
  verdict: 'Tier C. Criteria failed: 3 (alpha t -0.45), 4 (deflated Sharpe 0.51), 5 (locked 0.01 against 0.75) and 7;
    9 not run. Falsifier 2 met: the book is below the equal weight at double cost.'
  failure_class: decay
  locked_read: yes, once (23 Dec 2026), with the replication set; not blind for the prices (desk stock tests read these
    years), the calendar and the delisted set unread before
  trials: 33
  reopen_if: A different input than the price reaction, such as a surprise against expectations from a live source, with
    its own pre-registration; 2019 to 2026 counts as seen. A change of holding period, slots, costs or entry day is not a
    reason to retest.
  notes: 'Development events existed only in survivors. A stopped series continues only on a ticker that appears in the
    release calendar (departure from the pre-registration; no development number changes). The pre-registered bridge at raw
    closes ignores reverse splits and should not be reused. Delisted-stock set of doubtful origin, no delisting returns.'
  config: config/research/earn_reaction.yaml
  links:
    prereg: docs/research/next-level/prereg/earn_reaction.md
    result: docs/research/next-level/results/earn_reaction/RESULT.md
    record: history/snapshots/local-2026-12-23/earn_reaction
    code: scripts/nl/tests_earn_reaction
  sources:
  - docs/research/next-level/results/earn_reaction/RESULT.md
  - docs/research/next-level/results/earn_reaction/result_locked.json
  - docs/research/next-level/results/earn_reaction/result_replication.json
  - docs/research/next-level/results/earn_reaction/result_tier.json
  - docs/research/next-level/prereg/earn_reaction.md
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

## (b) `config/audit_verdicts.yaml`, under `strategies:`

Advice **retire**: since 2019 the events earned what the universe earned, so there is nothing for a book to collect.

```yaml
  earn_reaction: {verdict: retire, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: Tier C, no drift after strong earnings reactions since 2019, and the book earned less than the equal weight of the same stocks."}
```

## (c) `site/assets/strategy-notes.js`, inside `NOTES`

```js
  earn_reaction: {
    summary: "Mid-sized US stocks bought a day after an unusually strong price reaction to their earnings release on heavy volume, to see whether the move goes on.",
    steps: [
      "The reaction day's move, after the market's share is taken out, is measured against the stock's own noise; it must be in the top tenth of the past year's releases, on above-median volume.",
      "Bought at the close of the following day, held for a fixed 5, 20 or 60 sessions; 30 slots, no stop, no leverage. The headline is the mean of the three holding periods.",
      "15 bp a side, also at double cost. Compared with the equal weight of the same stocks at the same exposure, SPY and IWM.",
      "Development on 2012 to 2018, then the years from 2019 with the rule frozen; published announcement-return portfolios from 1971 beside it.",
      "Full result: docs/research/next-level/results/earn_reaction/RESULT.md.",
    ],
    why: "Holders who react slowly to news could leave a drift (Brandt and others 2008; Garfinkel and Sokobin 2006). Martineau 2022 finds it gone outside the smallest stocks.",
    risks: "No drift found in the later years and the book lagged simply holding the stocks. Early years hold surviving companies only; the delisted-stock data are of doubtful origin; daily prices only.",
  },
```
