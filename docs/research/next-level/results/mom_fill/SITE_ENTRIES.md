# mom_fill: entries for the shared files (written by reader mom_fill, 23 Dec 2026; already pasted in)

## (a) `docs/research/knowledge_base.yaml`, then `python scripts/knowledge_base.py render`

```yaml
- id: mom_fill
  title: 'Measurement: when the Nasdaq-100 momentum book is filled (decision day, next open, or a day later)'
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: momentum
  asset_class: US large-cap stocks
  horizon: months
  idea: The parent book (6-1 month score, top five, month end) filled with the ranking of t-1 or of t at the closing
    auction of t, at the opening auction of t+1, or at 15:41.
  reason: The record uses a one-day signal lag although the score skips the last 21 sessions; the question is whether
    the yearly result changes with the fill a person could get.
  idea_source: 'Wave 4, owner''s order of 23 Dec 2026; measurement under amendment A13, parent mom_rot_ndx100.'
  data: data/store daily bars of Nasdaq-100 members and QQQ; Nasdaq auction prices and 1-minute bars (licensed, internal use)
  period: 2018-05-31 to 2026-12-11 (one read of the whole span)
  data_read:
  - data/store and minute store, Nasdaq-100, daily and 1-minute | 2018-05-31 to 2022-12-30 | development
  - the same | 2018-05-31 to 2026-12-11 | locked, read once
  result: 'Difference in compound net return a year, May 2018 to Dec 2026, 5 bp a side: same-day ranking minus day-before
    +5.0 points (-2.8 to 13.6), next open minus day-before +4.0 (-3.6 to 12.6), next open minus same-day close -0.9
    (-3.4 to 1.6). Levels a year: 31.3%, 36.3% and 35.3%, QQQ 17.6%. One year (2020) carries the difference; 2023 to
    2026 it is 0.6. Moving the ranking window by one to four further sessions moves the result by -0.2 to +6.6 points.'
  headline:
    metric: same-day ranking minus day-before ranking, points of return a year
    value: 5.0
    lo: -2.8
    hi: 13.6
  benchmark: the book filled a day after its ranking (QQQ beside it)
  verdict: 'Not decided: no fill differs beyond chance; the falsifier of "timing does not matter" did not fire. No change
    to the paper account. No tier (measurement), cap B.'
  failure_class: none
  locked_read: yes, once (23 Dec 2026), whole span; not blind
  trials: 20
  reopen_if: 'n/a: a measurement. A retest needs much more data: the interval is about 8 points wide on each side.'
  notes: 'The 6-1 score skips 21 sessions, so the selection of day t is known before the close and lag 0 is tradable for
    this book; the "Execution lag" text of docs/RESULTS.md should say so. Daily store ends 11 Dec 2026. Survivors levels.'
  config: config/research/mom_fill.yaml
  links:
    prereg: docs/research/next-level/prereg/mom_fill.md
    result: docs/research/next-level/results/mom_fill/RESULT.md
    record: history/snapshots/local-2026-12-23/mom_fill
    code: scripts/nl/tests_mom_fill
  sources:
  - docs/research/next-level/results/mom_fill/RESULT.md
  - docs/research/next-level/results/mom_fill/result_locked.json
  - docs/research/next-level/prereg/mom_fill.md
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

## (b) `config/audit_verdicts.yaml`, under `strategies:`

Advice **hold**: keep the paper book's orders as they are.

```yaml
  mom_fill: {verdict: hold, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: a measurement, no difference between the fills can be told from chance, so the paper book keeps its market orders near the close."}
```

## (c) `site/assets/strategy-notes.js`, inside `NOTES`

```js
  mom_fill: {
    summary: "The five-name Nasdaq-100 momentum book, filled at different times. A measurement of the fill, not a new strategy.",
    steps: [
      "Ranking on the return from six months to one month before, five names at 20%, changed at month end.",
      "Shown here: the ranking of the day before, filled at the closing auction, 5 bp a side.",
      "Compared with the same day's ranking at that auction, with the next opening auction and with a price at 15:41, on the same rebalance dates.",
      "Full result: docs/research/next-level/results/mom_fill/RESULT.md.",
    ],
    why: "The score leaves out the latest month, so the choice is known before the close; the question is whether the time of the fill changes the result.",
    risks: "A measurement without a claim of an edge. History already read by the desk, almost no delisted stocks, one year drives most of the differences. Not a blind test.",
  },
```
