# reversal_open_funds: entries for the shared files (written by reader-sonnet-reversal_open_funds, 23 Dec 2026)

All three are already applied in this worktree. The record is in `history/snapshots/local-2026-12-23/reversal_open_funds/`
(no daily file: positions opened at the open fail the disclosure check).

## (a) `docs/research/knowledge_base.yaml`, then `python scripts/knowledge_base.py render`

```yaml
- id: reversal_open_funds
  title: Next-day reversal in 24 equity funds, filled at the next open
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: index_reversal
  asset_class: US-listed equity index, sector and country funds
  horizon: days
  idea: Buy a fund at the next open when it closed in the lowest fifth of its day's range and sell at the open after it
    closes above 0.2 or 0.5 (averaged); second version of meanrev_etf_fresh and meanrev_etf_book under amendment A13,
    the one change being the fill at the next open instead of the next close.
  reason: Whoever must sell into a weak close pays for liquidity; a next-close fill misses the session that follows.
  idea_source: 'Owner''s choice of 23 Dec 2026; x_reversal_next_open_entry. Baltussen, van Bekkum, Da 2019; Nagel 2012;
    Hameed, Kang, Viswanathan 2010.'
  data: ext/etf_daily daily open, high, low, close and adjusted prices of 24 funds; FRED DTB3; minute bars of SPY and QQQ
    for the open check
  period: development 2008-01-02 to 2021-12-31; locked 2022-01-03 to 2026-12-18; replication 1999-01-04 to 2007-12-31
  data_read:
  - ext/etf_daily, 24 funds, daily | 2008-01-02 to 2021-12-31 | development
  - ext/etf_daily, 24 funds, daily | 2022-01-03 to 2026-12-18 | locked, read once (not blind; the run stopped after the
    rule, next-close and held-funds rows)
  - ext/etf_daily, nine sector and seven country funds | 1999-01-04 to 2007-12-31 | replication, read once
  result: 'Excess Sharpe, net: rule 0.46 (0.05 to 0.88) in 2008-2021, -0.39 (-1.23 to 0.40) from 2022, 0.11 (-0.43 to
    0.73) in 1999-2007. Next-close form -0.02, -0.20, 0.12. Funds held at the same exposure 0.45, 0.34, 0.40. SPY 0.59
    in development. At double cost 0.07, -0.94, -0.48. Before costs 16% a year above cash in development, 2.2% locked;
    cost 7 to 8% a year.'
  headline:
    metric: excess Sharpe minus that of the funds held at the frozen exposure (locked)
    value: -0.74
    lo: -1.5
    hi: -0.04
  benchmark: SPY; decisive were the next-close form and the funds held at the same exposure
  verdict: 'Tier C: all three falsifiers fired; criteria 3, 4, 5 and 6 missed, 8 and 9 not shown.'
  failure_class: decay
  locked_read: yes, once (23 Dec 2026), with the replication set; not blind (closing-price results were read to 2026)
  trials: 16
  reopen_if: 'No second version from this result. Only a new mechanism or a much cheaper way to trade with a price
    before costs well above 8% a year in unread data.'
  notes: 'Development leans on 2008-2009 (Sharpe 1.15; 0.15 in 2010-2019). Opens checked against minute bars for SPY and
    QQQ only. The locked run stopped at the SPY row (bench refused params without a grid cell) after the read was
    recorded; rows 3 to 7 were not run on the locked years. A quarter of development signals were refused by the caps.'
  config: config/research/reversal_open_funds.yaml
  links:
    prereg: docs/research/next-level/prereg/reversal_open_funds.md
    result: docs/research/next-level/results/reversal_open_funds/RESULT.md
    record: history/snapshots/local-2026-12-23/reversal_open_funds
    code: scripts/nl/tests_reversal_open_funds
  sources:
  - docs/research/next-level/results/reversal_open_funds/RESULT.md
  - docs/research/next-level/results/reversal_open_funds/result_locked.json
  - docs/research/next-level/results/reversal_open_funds/replication_sectors_countries_1999_2007.json
  - docs/research/next-level/results/reversal_open_funds/result_tier.json
  - docs/research/next-level/prereg/reversal_open_funds.md
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

## (b) `config/audit_verdicts.yaml`, under `strategies:`

```yaml
  reversal_open_funds: {verdict: retire, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: Tier C, the next-open fill worked in 2008 to 2021 but from 2022 it lost money and trailed both the next-close fill and holding the funds."}
```

## (c) `site/assets/strategy-notes.js`, inside `NOTES`

```js
  reversal_open_funds: {
    summary: "Buys equity funds that close near the low of their day, at the next open. A second version of the closing-price reversal rules, tested on the owner's choice.",
    steps: [
      "24 US-listed index, sector and country funds. A fund closing in the lowest fifth of its day's range is bought at the next open.",
      "One eighth of the account a fund, at most 12 funds and gross 1.5. It is sold at the open after it closes above the exit level; two exit levels are averaged.",
      "Trading costs of 2 or 5 bp a side, financing above the account, and double cost beside them.",
      "Compared with the same rule filled at the next close, the funds simply held at the same exposure, and SPY.",
      "Periods: development 2008 to 2021, then 2022 to 2026, and the sector and country funds in 1999 to 2007.",
      "Full result: docs/research/next-level/results/reversal_open_funds/RESULT.md.",
    ],
    why: "Whoever must sell into a weak close pays for liquidity (Nagel 2012; Baltussen, van Bekkum, Da 2019).",
    risks: "Very high trading, so cost decides. The later years and the earlier years both failed. The stored open may differ from the auction price. Not a blind test.",
  },
```
