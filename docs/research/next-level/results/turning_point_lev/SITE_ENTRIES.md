# turning_point_lev: ready-to-paste entries for the shared files (written by reader-turning-point, 23 Dec 2026)

`docs/research/lines/high_return/notes/04_record_integration.md` does not exist. After block (b) is in
`config/audit_verdicts.yaml`: delete the uncommitted folder `history/snapshots/local-2026-12-23/turning_point_lev/`
and run `finish_reader.py --record` again (it copies the advice into the record's summary).

## (a) `docs/research/knowledge_base.yaml`, then `python scripts/knowledge_base.py render`

```yaml
- id: turning_point_lev
  title: Turning-point leverage on the index (more after calm rising months, less after falling ones)
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: risk_management
  asset_class: US index ETFs (SPY headline, QQQ beside it); US market, Nasdaq and seven foreign indices as replication
  horizon: months
  idea: At each month end hold 2 times the index when its 12-month and 1-month excess returns are both at least 0, 1 time
    when one is, 0 or 1 time when neither is, at full and half scale; average of the four cells, filled the next session.
  reason: Months after two nonnegative signals were the calmest with no lower return (Goulding, Harvey, Mazzoleni 2023), so
    leverage placed there costs less variance drag than the same average leverage held always. Earning more would be a
    timing claim.
  idea_source: 'Owner''s request of 23 Dec 2026 (high-beta proposal P1). Goulding, Harvey, Mazzoleni 2023, Journal of
    Financial Economics 149(3), 378-406 (definitions read in the 2020 working paper); Gayed, Bilello 2016.'
  data: ext/etf_daily SPY and QQQ total return; ext/french daily market; ext/index_daily ^IXIC, ^NDX, ^N225, ^GSPTSE, ^FTSE,
    ^AORD, ^HSI, ^GDAXI, ^STI (price indices except ^GDAXI); FRED DTB3
  period: development 1994-02 to 2018-12; locked 2019-01-02 to 2026-12-18; replication 1927 to 1999 and before 1995
  data_read:
  - ext/etf_daily SPY and QQQ, daily | 1993-01-29 to 2018-12-31 | development
  - ext/etf_daily SPY and QQQ, daily | 2019-01-02 to 2026-12-18 | locked, read once
  - ext/french daily market | 1926-07-01 to 1968-12-31 | replication, read once
  - ext/index_daily ^IXIC and ^NDX | 1971-02 to 1999-03-09 | replication, read once
  - ext/index_daily, seven foreign indices | 1965-01-05 to 1994-12-30 | replication, read once
  - ext/french daily market | 1969-01-02 to 1992-12-31 | side read, not judged
  result: 'Excess Sharpe of the four-cell average, net: SPY 0.48 development (0.13 to 0.83) against 0.42 index and 0.39
    constant leverage at the same average exposure; 0.68 locked against 0.72 and 0.68; US 1927-1968 0.55 against 0.47 and
    0.43; Nasdaq Composite 1972-1999 0.49 against 0.35 and 0.29; Nasdaq-100 1986-1999 0.71 against 0.82 and 0.78; behind
    constant leverage on FTSE, All Ords, Hang Seng, DAX and Straits. Largest loss on SPY -50% against -68% (development),
    -36% against -45% (locked). Compound growth minus constant leverage +1.6 points a year (-1.4 to 5.0) development, -1.3
    (-5.9 to 3.2) locked, +1.9 (-1.1 to 5.2) US 1927-1968. Both loss readings on 5 of 10 series (6 needed); sign test 12 of
    18 drawdown clusters, one-sided p 0.12.'
  headline:
    metric: compound growth minus constant leverage at equal exposure, SPY development, points a year
    value: 1.6
    lo: -1.4
    hi: 5.0
  benchmark: SPY (criterion 3); constant leverage at the same average exposure and at the same beta, the 200-day rule
  verdict: 'Pre-registered loss claim falsified (5 of 10 series, 6 needed; sign test p 0.12, 0.05 needed). Growth
    undecided. Tier B (the cap) by the mechanics, unproven: criteria 3 (alpha t 1.40) and 4 (deflated Sharpe 0.84)
    missed, 9 not shown; B rests on the reader''s judgement of criterion 1 and the easy form of 6, read strictly it is C.'
  failure_class: low_power
  locked_read: yes, once (23 Dec 2026), with the four replication sets and the side read; not blind (published sample, US
    funds read by earlier work)
  trials: 198
  reopen_if: 'A second version (protocol A13, own pre-registration with this one as parent, one change) could decide weekly,
    the one listed change that addresses the visible cause (2 times held into a sudden fall after a calm rise, October
    1987). Every period read here is then seen data, so it needs unread markets or the forward paper test.'
  notes: 'Loss reduction against constant leverage of equal size is clear in the long US and Nasdaq series, not abroad (all
    five failing series start 1984 or later). At the same beta instead of the same exposure the worst 5% of months is not
    smaller on SPY. Full-scale cells exceed the 1.5-times account limit. 50 own trials; 198 register rows. Confirmatory p
    0.081. Nikkei source data repeats one close 31 March to 28 April 1972.'
  config: config/research/turning_point_lev.yaml
  links:
    prereg: docs/research/next-level/prereg/turning_point_lev.md
    result: docs/research/next-level/results/turning_point_lev/RESULT.md
    record: history/snapshots/local-2026-12-23/turning_point_lev
    code: scripts/nl/tests_turning_point_lev
  sources:
  - docs/research/next-level/results/turning_point_lev/RESULT.md
  - docs/research/next-level/results/turning_point_lev/result_locked.json
  - docs/research/next-level/results/turning_point_lev/result_replication.json
  - docs/research/next-level/results/turning_point_lev/result_tier.json
  - docs/research/next-level/prereg/turning_point_lev.md
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

## (b) `config/audit_verdicts.yaml`, under `strategies:`

Advice **hold**: the record stands as it is; the loss claim fixed in advance failed and no repair is established.

```yaml
  turning_point_lev: {verdict: hold, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: it lost less than constant leverage of the same size on SPY and the long US histories, but the loss claim fixed in advance failed abroad, earning more is undecided and no repair is established."}
```

## (c) `site/assets/strategy-notes.js`, inside `NOTES`

```js
  turning_point_lev: {
    summary: "Holds more of the S&P 500 after calm rising months and less after falling ones, using a loan above 1 times. A published idea tested on the owner's request.",
    steps: [
      "At each month end, look at the index's return above T-bills over the last 12 months and over the last month. Both zero or better: hold 2 times. Only one: hold 1 time. Neither: hold nothing, or 1 time in the second form.",
      "Each form is also run at half strength (1.5 times in the best state). The result shown is the average of these four versions.",
      "The new exposure is filled at the close of the next session and drifts until the next month end.",
      "Costs are 2 bp a side. Borrowed money pays the T-bill rate plus 2.5% a year; money not invested earns the T-bill rate.",
    ],
    why: "Months after two positive signals have been calmer than others, and borrowing in calm months loses less to volatility than borrowing all the time (Goulding, Harvey and Mazzoleni 2023).",
    risks: "It is leverage: bad months are usually worse than holding the index. A monthly decision cannot react to a sudden fall. The advantage over constant leverage did not hold on most foreign indices, and whether it earns more is not known. The full 2 times exceeds the account limit of 1.5.",
  },
```
