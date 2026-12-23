# season_sectors: ready-to-paste entries (the reader edits no shared file)

`docs/research/lines/high_return/notes/04_record_integration.md` does not exist, so none was followed.
The site record is written: `history/snapshots/local-2026-12-23/season_sectors/`. It carries no audit verdict yet:
after pasting block (b), remove that folder and run
`python scripts/nl/tests_season_sectors/finish_reader.py --record` to copy the verdict in.

## (a) `docs/research/knowledge_base.yaml`, then `python scripts/knowledge_base.py render`

```yaml
- id: season_sectors
  title: Cyclical sectors in winter, defensive sectors in summer
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: calendar
  asset_class: US sector ETFs; French industry portfolios and global sector ETFs as replication
  horizon: months
  idea: Hold industrials, materials and consumer discretionary from November to April and staples, health care and utilities
    from May to October (also one month earlier and without discretionary; four cells averaged), two switches a year.
  reason: The winter premium was strong in US production sectors and almost absent in consumer sectors from 1926 to 2006
    (Jacobsen, Visaltanachoti 2009). No mechanism is established.
  idea_source: 'Seasonality hunt S4 (hunt_seasonality.md), owner''s batch of 23 Dec 2026; Jacobsen, Visaltanachoti 2009, The
    Halloween effect in U.S. sectors, Financial Review 44.'
  data: ext/etf_daily, adjusted closes of the Select Sector SPDR funds, SPY and six iShares global sector funds; ext/french,
    49 industry portfolios (monthly) and 17 industry portfolios (daily)
  period: development 1998-12-22 to 2018-12-31; locked 2019-01-02 to 2026-12-18; French industries 1926-07 to 2026-10;
    global funds 2006-10-02 to 2026-12-18
  data_read:
  - ext/etf_daily, nine sector funds and SPY, daily | 1998-12-22 to 2018-12-31 | development
  - ext/etf_daily, nine sector funds and SPY, daily | 2019-01-02 to 2026-12-18 | locked, read once (earlier sector tests of
    the desk had read these funds to 2026)
  - ext/french 49_industry_portfolios and the market, monthly | 1926-07-31 to 2026-10-31 | replication, first read of this
    file, lag 0 (lead's ruling)
  - ext/french 17_industry_portfolios_daily and the market, daily | 1926-07-01 to 2026-10-30 | replication, first read
  - ext/etf_daily, EXI, MXI, RXI, KXI, IXJ, JXI and SPY, daily | 2006-10-02 to 2026-12-18 | replication
  result: 'Excess Sharpe, net, lag 1: rule, all-year mix of the same funds, SPY: 0.53, 0.41, 0.29 in development; 0.52,
    0.58, 0.72 locked. Return a year 10.1%, 7.4%, 5.7% and 11.2%, 11.9%, 16.1%. Season spread (rule minus reverse rule) a
    year: +5.8% (t 2.1) development, -0.5% (t -0.1) locked. French 49, the paper''s lists: +3.8% (t 2.0) to 2006, of which
    0.5% in 1926-1989 and 16.1% in 1990-2006; +0.5% (t 0.1) from 2007. French 17: +4.0% to 2006, +4.6% (t 1.2) from 2007.
    Global funds: +3.2% (t 1.2). Table 6 of the paper reproduced only in its winter-summer difference (our mean 1.32% a
    month against 1.08%).'
  headline:
    metric: excess Sharpe minus the all-year mix's (locked)
    value: -0.06
    lo: -0.27
    hi: 0.16
  benchmark: SPY, and the all-year mix of the same funds (the weaker alpha counts)
  verdict: 'Tier C (capped at B: not blind). Criteria 3, 4 and 6 missed (alpha t 1.89 against the mix; deflated Sharpe 0.92;
    spread t 0.10 to 1.22 on unused data); 1, 8 and 9 not shown. Falsifiers 1 and 3 met: locked, the rule was below its mix
    and its reverse'
  failure_class: decay
  locked_read: yes, once (23 Dec 2026), with the three replication sets; not blind
  trials: 142
  reopen_if: 'Only on data no version has read (sector indices of other markets) or through a forward paper test. The
    pre-registration names lists chosen from past data, XLK in the winter list and a 1.3 times winter leg; none repairs
    the missing effect since 2006. These periods are read: every version is capped at Tier B.'
  notes: 'The rule beat the mix and SPY up to 2018, partly inside the paper''s own sample. After 2006 the sign stays positive
    on all three replication sets and is beyond chance on none. Confirmatory p 0.030. 27 own trials; the count here is
    register rows (8 development, 46 comparison, 27 locked, 61 replication). The reader rebuilt the four development cells
    from the pre-registration text (correlation 1.00); no blind re-implementation. US sector funds cannot be bought by EU
    retail clients; UCITS sector funds are the untested live route.'
  config: config/research/season_sectors.yaml
  links:
    prereg: docs/research/next-level/prereg/season_sectors.md
    result: docs/research/next-level/results/season_sectors/RESULT.md
    record: history/snapshots/local-2026-12-23/season_sectors
    doc: docs/research/lines/high_return/notes/hunt_seasonality.md
    code: scripts/nl/tests_season_sectors
  sources:
  - docs/research/next-level/results/season_sectors/RESULT.md
  - docs/research/next-level/results/season_sectors/result_locked.json
  - docs/research/next-level/results/season_sectors/result_replication.json
  - docs/research/next-level/results/season_sectors/result_tier.json
  - docs/research/next-level/prereg/season_sectors.md
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

## (b) `config/audit_verdicts.yaml`, under `strategies:`

```yaml
  season_sectors: {verdict: hold, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: Tier C; the switch beat its funds held all year up to 2018 but not from 2019, the effect has not shown beyond chance since 2006, and no named repair addresses that."}
```

Advice: **hold** (reader's recommendation; the lead decides). Not improve: the failure is the effect itself after the
paper's sample, not a repairable part of the rule. Not retire: the sign after 2006 is still positive on three sets.

## (c) `site/assets/strategy-notes.js`

```js
  season_sectors: {
    summary: "Holds industrials, materials and consumer discretionary from November to April, and staples, health care and utilities from May to October. Two switches a year, always invested.",
    steps: [
      "Winter list (XLI, XLB, XLY) filled at the close of the last trading day of October, summer list (XLP, XLV, XLU) at the close of the last trading day of April, in equal weights.",
      "The result shown is the average of four books: switching at those dates or one month earlier, with or without XLY.",
      "The order rests on the calendar only. Costs are 5 bp a side. No borrowing.",
      "Compared with SPY, with half in each list all year, with the lists swapped, and with the ten other start months.",
      "Periods: development December 1998 to 2018, locked 2019 to 18 December 2026 (read once), French's industries from July 1926, and global sector funds from October 2006.",
      "Full result: docs/research/next-level/results/season_sectors/RESULT.md.",
    ],
    why: "From 1926 to 2006 the better winter half of the year showed in production sectors and hardly in consumer sectors (Jacobsen and Visaltanachoti). No cause is established.",
    risks: "Not blind. It trailed its own funds held all year and SPY from 2019, and the effect has not shown beyond chance since 2006. Two taxable switches a year. EU retail clients cannot buy the US sector funds.",
  },
```
