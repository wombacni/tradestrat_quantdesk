# pre_announce: entries for the shared files (written by reader-sonnet-pre_announce, 23 Dec 2026)

All three blocks are already in the shared files.

## (a) `docs/research/knowledge_base.yaml`

```yaml
- id: pre_announce
  title: Stocks due to report earnings where trading bunches around reports, held for the month
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: factor_themes
  asset_class: US stocks, 5M to 100M USD traded a day
  horizon: weeks
  idea: At each month end buy the stocks expected to report in the coming month that sit in the top fifth by share of
    volume in reporting months; at most 40 at 1/40; hold one month.
  reason: Buyers of stocks in the news and few short sellers lift prices before scheduled reports, most where reports draw
    the most trading (Frazzini and Lamont).
  idea_source: 'Owner''s request of 23 Dec 2026. Frazzini, Lamont 2007; Barber and others 2013; Savor, Wilson 2016; against:
    Gutierrez, Pfiffer 2024.'
  data: data/store daily stocks, ext/us_stocks_delisted, ext/sec_fundamentals earnings calendar, 8-K items and security
    master
  period: development 2012-07-02 to 2018-12-31; locked 2019-01-02 to 2026-10-30; large-company band in the same years
  data_read:
  - data/store, ext/us_stocks_delisted, ext/sec_fundamentals, daily | 2012-07-02 to 2018-12-31 | development
  - the same, daily | 2019-01-02 to 2026-10-30 | locked, read once
  - the same, companies trading USD 100M and more, daily | 2019-01-02 to 2026-10-30 | replication, read once
  result: 'Expected reporters minus the month''s other stocks, pooled: development 0.11% a month (t 0.7), locked 0.29%
    (t 1.6), large companies 0.42% (t 1.5); inside the top fifth by volume bunching -0.05%, 0.06%, 0.35%. Book excess Sharpe,
    mean of two cells: 0.32, 0.25 locked; equal weight at the same exposure 0.69 and 0.44; SPY 0.91 and 0.76. Return a year
    3.9% and 6.1% (equal weight 8.1% and 10.5%). Book minus equal weight locked -1.4, -3.5, -6.5 points a year at 5, 15,
    30 bp; large companies +0.9 at 15 bp (t 0.4). Release in the predicted month: 88% and 87%.'
  headline:
    metric: mean return a year minus the equal-weight baseline, locked, 15 bp a side
    value: -0.035
    lo: -0.094
    hi: 0.025
  benchmark: equal weight of the universe at the book's daily exposure, and SPY
  verdict: 'Tier C. Falsifiers 2 and 3 met, 1 and 4 not. Criteria failed: 2, 3 (alpha t -2.06), 4 (deflated Sharpe 0.38)
    and 7; 9 not run.'
  failure_class: no_better_than_simpler
  locked_read: yes, once (23 Dec 2026), with the large-company set; not blind (earn_reaction read these prices and calendar)
  trials: 22
  reopen_if: Only with expected dates that companies confirm in advance, or a market or period that no test has read, under
    a new pre-registration. A change of holding window or band on 2019 to 2026 would not be blind.
  notes: 'In the 12-month cell three delisted symbols later reused by others stayed frozen and booked a jump (shared
    series code with earn_reaction); rough effect at most 0.5 points a year, no verdict depends on it, nothing rerun.
    Development events exist only in survivors.'
  config: config/research/pre_announce.yaml
  links:
    prereg: docs/research/next-level/prereg/pre_announce.md
    result: docs/research/next-level/results/pre_announce/RESULT.md
    record: history/snapshots/local-2026-12-23/pre_announce
    code: scripts/nl/tests_pre_announce
  sources:
  - docs/research/next-level/results/pre_announce/RESULT.md
  - docs/research/next-level/results/pre_announce/result_locked.json
  - docs/research/next-level/results/pre_announce/result_replication.json
  - docs/research/next-level/results/pre_announce/result_tier.json
  - docs/research/next-level/prereg/pre_announce.md
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

## (b) `config/audit_verdicts.yaml`, under `strategies:`

```yaml
  pre_announce: {verdict: retire, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: Tier C, the book of expected reporters earned less than the equal weight of the same stocks from 2019 and the volume condition added nothing."}
```

## (c) `site/assets/strategy-notes.js`, inside `NOTES`

```js
  pre_announce: {
    summary: "Mid-sized US stocks that are due to report earnings in the coming month, where trading has bunched around their reports, held for that month.",
    steps: [
      "A company with four releases in the past year is expected in the month that lies 364 days after one of them, unless it has just reported.",
      "At each month end the expected companies in the top fifth by share of volume in reporting months are bought, at most 40 of 1/40 each, and sold a month later. Two window lengths are averaged.",
      "15 bp a side, also at double cost. Compared with the equal weight of the same stocks at the same exposure, SPY, all expected reporters and non-reporters.",
      "Development on 2012 to 2018, then the years from 2019 with the rule frozen; large companies in the same years beside it.",
      "Full result: docs/research/next-level/results/pre_announce/RESULT.md.",
    ],
    why: "Investors may buy what will be in the news and seldom sell short, so a scheduled report can lift the price (Frazzini and Lamont 2007).",
    risks: "The book lagged simply holding the stocks and the volume condition added nothing. Early years hold surviving companies only; the delisted-stock data are of doubtful origin and a reused ticker left a few positions frozen.",
  },
```
