# ndx_leaders: ready-to-paste entries for the shared files (written by reader-ndx-leaders, 23 Dec 2026)

After block (b) is in `config/audit_verdicts.yaml`: delete the uncommitted folder
`history/snapshots/local-2026-12-23/ndx_leaders/` and run
`python scripts/nl/tests_ndx_leaders/finish_reader.py --record` again (it copies the advice into the record's
summary; it reads saved paths only).

## (a) `docs/research/knowledge_base.yaml`, then `python scripts/knowledge_base.py render`

```yaml
- id: ndx_leaders
  title: Nasdaq-100 leaders board, ten names ranked by their own move against the index, with a 10/25 watch-list band
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: momentum
  asset_class: US large-cap stocks
  horizon: months
  idea: Each month hold ten Nasdaq-100 members with the strongest own move against QQQ (126 and 252 sessions in units of
    residual volatility), buy from the best 10, sell outside the best 25; a single-date and a four-tranche form.
  reason: Prices react slowly to company news; removing the index's move and dividing by the stock's noise ranks steady
    company runs, and the band trades less. Claimed were lower turnover and a truer beta, not more return.
  idea_source: 'Owner''s idea (leaders board, 23 Dec 2026). Jegadeesh, Titman 1993; Blitz, Huij, Martens 2011; Chaves
    2016; Novy-Marx, Velikov 2016; Hoffstein, Faber, Braun 2020.'
  data: Local store daily closes of Nasdaq-100 and S&P 500 members with ext/us_stocks_delisted; QQQ, SPY; ext/intl_stocks;
    ext/osap residual momentum portfolios
  period: development 2013-02-01 to 2018-12-31; locked 2019-01-02 to 2026-12-11; replication 1930 to 2026
  data_read:
  - data/store members and ext/us_stocks_delisted, Nasdaq-100, daily | 2013-02-01 to 2018-12-31 | development
  - the same, daily | 2019-01-02 to 2026-12-11 | locked, read once
  - Nasdaq-100 survivors, daily | 2007-03-01 to 2013-01-31 | replication, read once
  - S&P 500 members and ext/us_stocks_delisted, daily | 2002-02-01 to 2026-12-11 | replication, read once
  - ext/intl_stocks, five indices, daily | 2008-02-01 to 2026-12-18 | replication, read once
  - ext/osap ResidualMomentum and Mom12m top deciles, monthly | 1930-06-30 to 2025-12-31 | replication, read once
  result: 'Excess Sharpe, net, lag 1, mean of the two forms: 1.06 (0.36 to 1.79) in development, 0.75 (0.17 to 1.38)
    locked; QQQ 0.98 and 0.77; plain 12-1 with ten names 1.08 and 0.58. Return a year 21.3% and 23.3% (QQQ 16.2% and
    20.4%), largest loss -27% and -39% (-23% and -35%). Turnover 3.6 and 3.9 a year against 6.8 and 7.3 for plain
    momentum. Beta forecast 0.98, realised 1.09 and 1.10. Return minus plain momentum, double cost, both periods: -1.0
    points a year (-6.4 to 4.2). Survivors 2007-2012 0.42 (QQQ 0.41); S&P 500 2002-2026 0.41 (SPY 0.49); five countries
    0.78 (equal weight 0.64, plain 0.72). Published residual-momentum top decile minus market 2010-2025: -1.4 points a
    year.'
  headline:
    metric: excess Sharpe minus QQQ's (locked)
    value: -0.02
    lo: -0.38
    hi: 0.33
  benchmark: QQQ (SPY in the S&P set); beside it QQQ at the book's beta, plain 12-1 momentum with ten names, the parent
    mom_rot_ndx100 and the equal weight
  verdict: 'Tier C. Criteria missed: 3 (alpha t 1.03 against QQQ, needed 3.0) and 6 (no set that can count passes); 9
    not shown. No falsifier met: turnover is about half of plain momentum''s and the return difference to it is within
    chance.'
  failure_class: low_power
  locked_read: yes, once (23 Dec 2026), with four replication sets; not blind (momentum on these members read before)
  trials: 18
  reopen_if: 'A second version (own pre-registration with this one as parent, one change): more names (15), because the
    four fill days spread from Sharpe 0.56 to 0.90 since 2019; or a stated beta raised by the measured 0.1. All periods
    read here are seen data; it needs the forward paper test.'
  notes: 'The band and the score did what was claimed (less trading, smaller beta error), not more. Cost saved is only
    0.1 to 0.2 points a year at 5 bp. The parent five-name book earned 15 points a year more since 2019, with a larger
    loss. Survivors-only before 2013; delisted-stock set of doubtful origin, no delisting returns, a few unrepaired
    split days not held by the board. Whole-share run on adjusted price levels.'
  config: config/research/ndx_leaders.yaml
  links:
    prereg: docs/research/next-level/prereg/ndx_leaders.md
    result: docs/research/next-level/results/ndx_leaders/RESULT.md
    record: history/snapshots/local-2026-12-23/ndx_leaders
    code: scripts/nl/tests_ndx_leaders
  sources:
  - docs/research/next-level/results/ndx_leaders/RESULT.md
  - docs/research/next-level/results/ndx_leaders/result_locked.json
  - docs/research/next-level/results/ndx_leaders/result_replication.json
  - docs/research/next-level/results/ndx_leaders/result_tier.json
  - docs/research/next-level/prereg/ndx_leaders.md
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

## (b) `config/audit_verdicts.yaml`, under `strategies:`

Advice **hold**: keep it as a measured display of the owner's board, not as a money book; it trades less and its beta
is better known than plain momentum's, but no edge over the Nasdaq-100 is shown.

```yaml
  ndx_leaders: {verdict: hold, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: Tier C, it halves plain momentum's trading and states its beta better, but shows no edge over the Nasdaq-100 per unit of risk since 2019."}
```

## (c) `site/assets/strategy-notes.js`, inside `NOTES`

```js
  ndx_leaders: {
    summary: "Ten Nasdaq-100 members whose own price move, after taking out the index, has been strongest. A leaders board with a watch list, tested on the owner's idea.",
    steps: [
      "Each member is scored on its move against QQQ over about six and twelve months, divided by the stock's own noise.",
      "Ten names at 10% each. A held name stays while it ranks in the best 25; free places go to the best-ranked names not held.",
      "Decided on the close before the fill day, filled at the next close; 5 bp a side. The result is the mean of a monthly book and a book split over four fill days.",
      "Compared with QQQ, QQQ at the book's beta, plain 12-month momentum with ten names, the five-name momentum book and the equal weight of all members.",
      "Also run on S&P 500 members, on five non-US indices and beside a published residual-momentum portfolio.",
      "Full result: docs/research/next-level/results/ndx_leaders/RESULT.md.",
    ],
    why: "Prices react slowly to company news (Jegadeesh and Titman 1993; residual momentum, Blitz, Huij and Martens 2011). This score is a variation and has no published test of its own.",
    risks: "No proven edge over the index. Only ten names, so the result depends on the day of the month it trades; the real beta ran above the forecast; falls were deeper than the Nasdaq-100's. Not a blind test.",
  },
```
