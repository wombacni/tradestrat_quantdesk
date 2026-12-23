# same_month_stocks: ready-to-paste entries for the shared files (written by reader-same-month, 23 Dec 2026)

The site record is written (`history/snapshots/local-2026-12-23/same_month_stocks/`, stage `retired`, carrying the advice
of block (b)). Until block (b) is in `config/audit_verdicts.yaml`, `tests/test_site_records.py::test_audit_verdicts` fails
for this id. If the lead changes the advice, the record's `audit` and `stage` fields have to change with it.

Also open for the lead: `scripts/nl/tests_same_month_stocks/rule.py` has the cache fix (no `id()` key), not committed;
`registry.csv` (19 new rows), `locked_reads.csv` (2 replication rows) and `replication.json` should be committed.

## (a) `docs/research/knowledge_base.yaml`: REPLACE the existing `same_month_stocks` entry, then `python scripts/knowledge_base.py render`

```yaml
- id: same_month_stocks
  title: Stocks that did well in the same calendar month of past years
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: calendar
  asset_class: US stocks (S&P 500 members); published US portfolios and industries as replication
  horizon: months
  idea: Each month hold the stocks with the best returns in that calendar month of past years, alone (50 names, 5 and
    10 years) and as a filter on momentum (20 of the 40 leaders).
  reason: Published return seasonality, average returns of a calendar month persist across years.
  idea_source: Owner's request of 23 Dec 2026. Keloharju, Linnainmaa, Nyberg 2016; Heston, Sadka 2008; Chen, Zimmermann
    2022.
  data: data/store daily stocks and S&P 500 membership with ext/us_stocks_delisted; ext/osap seasonality deciles;
    ext/french 49 and 17 industries
  period: development 2005-01 to 2018-12; locked 2019-01-02 to 2026-12-11 not read; replication 1931 to 1962; side
    reads 1963 to 2026
  data_read:
  - data/store daily stocks, S&P 500 members, SPY | to 2018-12-31 | development
  - the same with ext/us_stocks_delisted | 2016-01-29 to 2018-12-31 | development, robustness
  - ext/osap MomSeasonShort, MomSeason, MomSeason06YrPlus deciles, monthly | 1932-01-31 to 1962-12-31 | replication,
    read once (file history from 1927 as warm-up)
  - ext/french 49 industries, monthly | 1931-07-31 to 1962-12-31 | replication, read once
  - ext/osap, the same three signals | 1963-01-31 to 2025-12-31 | side read
  - ext/french 49 and 17 industries | 1963-01-31 to 2026-10-31 | side read
  - data/store daily stocks, S&P 500 members | 2019-01-02 to 2026-12-11 | NOT read
  result: 'Development 2005-2018, net, lag 1: rule A excess Sharpe 0.40 (-0.02 to 0.93), 7.9% a year; SPY 0.42, equal
    weight 0.49, off-season book 0.41; rule B 0.21 against plain momentum with 20 names 0.36. Monthly rank correlation
    of the same-month signal -0.003 (t -0.37). Published seasonality deciles, top minus mean, after 0.10% a month:
    +0.37% before 1963 (t 3.9), +0.26% 1963-2011 (t 2.6), -0.20% from 2012 (t -1.3). Industries +0.34% (t 3.2), +0.16%
    (t 1.7), -0.27% (t -1.9).'
  headline:
    metric: monthly rank correlation of the same-month signal with the next month's return (development)
    value: -0.003
    lo: -0.019
    hi: 0.013
  benchmark: SPY and the equal weight of all eligible stocks; off-season book and plain momentum for the falsifiers
  verdict: Tier C, falsified in development, all three registered falsifiers met. The premium existed on long history
    and has been absent since 2012.
  failure_class: decay
  locked_read: no, not read by the lead's ruling (all falsifiers already met in development, each needed both periods;
    kept unread so that a later version of this line has an untouched judge)
  trials: 33
  reopen_if: New published evidence that the premium has returned after 2012, or a different signal with its own economic
    reason. No second version is supported by what was read; 2019 on is still unread for this line.
  notes: 'Survivors only (56% of members priced in 2005, 87% in 2018); turnover about 83% a month. Published portfolios
    are gross of real costs and include small stocks; equal-weighted deciles show zero before cost from 2012. The
    paper''s industry sort reproduces (0.71% against 0.70% published, 1963-2011).'
  config: config/research/same_month_stocks.yaml
  links:
    prereg: docs/research/next-level/prereg/same_month_stocks.md
    result: docs/research/next-level/results/same_month_stocks/RESULT.md
    record: history/snapshots/local-2026-12-23/same_month_stocks
    code: scripts/nl/tests_same_month_stocks
  sources:
  - docs/research/next-level/results/same_month_stocks/RESULT.md
  - docs/research/next-level/results/same_month_stocks/result.json
  - docs/research/next-level/results/same_month_stocks/replication.json
  - docs/research/next-level/prereg/same_month_stocks.md
  - docs/research/next-level/prereg/frozen.csv
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

The interval of the headline is mean plus and minus 1.96 standard errors (standard deviation 0.105, 167 months).

## (b) `config/audit_verdicts.yaml`, under `strategies:`

Advice **retire**: the signal showed nothing among index members and the published premium is gone since 2012.

```yaml
  same_month_stocks: {verdict: retire, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: Tier C, the signal showed nothing among S&P 500 members from 2005 to 2018 and the published premium has been absent since 2012, so there is nothing to build on."}
```

## (c) Method note: `site/assets/strategy-notes.js`, inside `NOTES`

```js
  same_month_stocks: {
    summary: "Each month, the S&P 500 members that did best in the coming calendar month in past years. Tested on the owner's request.",
    steps: [
      "Each member is scored on its average return, against the other members, in the coming calendar month over the past five or ten years.",
      "The 50 best-scored names at equal weight, renewed every month; both look-back lengths are averaged.",
      "Decided on the day before the month ends, filled at the month-end close; 5 bp a side.",
      "Compared with SPY, all eligible stocks at equal weight, a book scored on the other months and plain momentum.",
      "Also run on published seasonality portfolios and industries back to the 1930s.",
      "Full result: docs/research/next-level/results/same_month_stocks/RESULT.md.",
    ],
    why: "Published work found that a stock's good calendar months tend to repeat (Heston and Sadka 2008; Keloharju, Linnainmaa and Nyberg 2016).",
    risks: "Falsified: no signal from 2005 to 2018. Most of the book is traded every month. The years from 2019 were not looked at. The published effect has not been there since 2012.",
  },
```
