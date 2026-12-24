# earn_react_intraday: entries for the shared files (reader, 24 Dec 2026; already applied)

## (a) `docs/research/knowledge_base.yaml`, then `python scripts/knowledge_base.py render`

```yaml
- id: earn_react_intraday
  title: Earnings-reaction book bought during the day after the reaction instead of at its close
  group: followups
  status: preregistered
  tested_on: 2026-12-24
  family: factor_themes
  asset_class: US stocks, 5M to 100M USD traded a day
  horizon: weeks
  idea: Same events, signal and exit as earn_reaction; buy at 09:35, 10:00, 12:00 or 15:40 of the day after the reaction
    instead of at its closing auction.
  reason: A drift during that session would make an earlier entry cheaper after the wider intraday spread; none shows
    beyond chance.
  idea_source: 'Wave 4, owner''s order of 23 Dec 2026; second version of earn_reaction. Brandt et al. 2008; Garfinkel,
    Sokobin 2006; against: Martineau 2022.'
  data: Databento 1-minute Nasdaq bars of the event windows (licence internal use) and of SPY; data/store and
    ext/us_stocks_delisted raw daily closes
  period: development 2018-05-01 to 2022-12-30; locked 2023-01-03 to 2026-10-02
  data_read:
  - ext/databento event windows and SPY minutes | 2018-05-01 to 2022-12-30 | development
  - the same | 2023-01-03 to 2026-10-02 | locked, read once
  result: 'Difference per event after cost against the closing fill, against SPY, average of four entry times: -4.5 bp
    (-15.5 to 6.3) in development (1,903 events), 6.2 bp (-3.4 to 15.6) locked (1,632); before cost 0.5 and 11.2 bp;
    at double cost -9.5 and 1.2 bp. Locked by time: -14.0, 16.4, 18.8, 3.5 bp.'
  headline:
    metric: difference in net return per event against the closing fill, locked, grid average
    value: 0.00062
    lo: -0.00034
    hi: 0.00157
  benchmark: the parent's closing-auction fill on the same events; SPY over the same minutes
  verdict: 'Tier C. No falsifier fired; criteria failed: 2, 3, 4, 5 and 7; 6, 8 and 9 not shown.'
  failure_class: low_power
  locked_read: yes, once (24 Dec 2026); not blind, the parent had read these years, only the day-1 minute path was new
  trials: 12
  reopen_if: Measured spreads and a different signal known inside the reaction day, with bars for all releases, under
    its own pre-registration; 2023 to 2026 counts as seen. Another entry time on day 1 is not a reason to retest.
  notes: 'First stopped on 23 Dec for Nasdaq-100 names (11 bought events). The 12:00 cell (18.8 bp, interval above zero
    from 2023) was -4.7 bp in development and was not the deciding figure. Spreads assumed; Nasdaq prints only.'
  config: config/research/earn_react_intraday.yaml
  links:
    prereg: docs/research/next-level/prereg/earn_react_intraday.md
    result: docs/research/next-level/results/earn_react_intraday/RESULT.md
    record: history/snapshots/local-2026-12-23/earn_react_intraday
    code: scripts/nl/tests_earn_react_intraday
  sources:
  - docs/research/next-level/results/earn_react_intraday/RESULT.md
  - docs/research/next-level/results/earn_react_intraday/result.json
  - docs/research/next-level/results/earn_react_intraday/result_locked.json
  - docs/research/next-level/results/earn_react_intraday/result_tier.json
  - docs/research/next-level/prereg/earn_react_intraday.md
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

## (b) `config/audit_verdicts.yaml`, under `strategies:`

```yaml
  earn_react_intraday: {verdict: retire, by: lead, date: "2026-12-24", reason: "Lead's advice after the test, not the audit's: Tier C, an earlier entry than the close of the following day could not be told apart from waiting, and the parent book is retired."}
```

## (c) `site/assets/strategy-notes.js`, inside `NOTES`

```js
  earn_react_intraday: {
    summary: "The stocks of the earnings reaction book, bought during the day after the reaction instead of at that day's close, to see whether the earlier price is better.",
    steps: [
      "Events, signal and exit are those of the earnings reaction book; only the time of the purchase changes: 9:35, 10:00, 12:00 or 15:40 New York time.",
      "Entry cost assumed at 30, 20, 15 and 15 bp a side (no quotes), the closing fill at 15 bp; also at double cost.",
      "Decided on the difference per trade against the closing fill, after taking out SPY over the same minutes, averaged over the four times. The page's book figures are only shown.",
      "Development on May 2018 to 2022, then the years from 2023 with the rule frozen. No second data set: minute bars cover only these events.",
      "Full result: docs/research/next-level/results/earn_react_intraday/RESULT.md.",
    ],
    why: "If prices keep rising during the session after a strong earnings reaction, an earlier purchase is cheaper (Brandt and others 2008; Garfinkel and Sokobin 2006; against: Martineau 2022).",
    risks: "Spreads are assumed, not measured; Nasdaq prints only. Not blind: the parent had read these years. A drift of a few basis points cannot be told from zero.",
  },
```
