# intraday_band: entries for the shared files (written by reader-sonnet-intraday_band, 23 Dec 2026)

All three are already applied in this worktree. The record is in `history/snapshots/local-2026-12-23/intraday_band/`
(statistics only, no daily file).

## (a) `docs/research/knowledge_base.yaml`, then `python scripts/knowledge_base.py render`

```yaml
- id: intraday_band
  title: Noise-band intraday trend on SPY and QQQ, long and flat, gone by the close
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: sessions
  asset_class: US equity index funds; German index CFD as replication
  horizon: intraday
  idea: Every half hour hold the fund only if its price is above the usual move by that time (14 earlier sessions) and
    above the day's average traded price; fill at the next minute's open, flat at the close, size by volatility up to 1.5.
  reason: An unusually large move shows an order imbalance that continues, helped by dealers' hedging.
  idea_source: 'Owner''s choice of 23 Dec 2026. Zarattini, Aziz, Barbon 2024 (SSRN 4824172); replications by Paz Serpa,
    curupira.dev and giovannibrusco (2026).'
  data: Local store 1-minute trade bars of SPY and QQQ; ext/etf_daily; FRED DTB3; Dukascopy Germany 40 CFD minute bid bars
  period: development 2016-01-04 to 2021-12-31; locked 2022-01-03 to 2026-12-11; replication 2013-10-01 to 2026-12-11
  data_read:
  - SPY and QQQ minute bars, daily closes | 2016-01-04 to 2021-12-31 | development
  - SPY and QQQ minute bars, daily closes | 2022-01-03 to 2026-12-11 | locked, read once (not blind)
  - Germany 40 CFD minute bid bars (_iGDAXI) | 2013-10-01 to 2026-12-11 | replication, read once
  result: 'Excess Sharpe, net of 1 bp a side, lag one minute: 0.59 (-0.14 to 1.27) in 2016-2021, 0.83 (-0.06 to 1.61)
    from 2022, 0.03 on the German index. Funds held at the same exposure 1.11, 0.39, 0.41. At double cost -0.09, 0.30,
    -0.62. Excess return a year 2.9%, 5.0%, 0.2%; before cost 6.2%, 8.2%, 4.6%. Break-even cost a side 1.9, 2.6 and 1.1
    bp. From May 2024 Sharpe -0.24.'
  headline:
    metric: excess return a year minus that of the funds held at the same average exposure (locked)
    value: 0.034
    lo: -0.013
    hi: 0.085
  benchmark: SPY; decisive were the funds held at the rule's time-weighted exposure
  verdict: 'Tier C: none of the three locked falsifiers fired, but criteria 2, 3, 4, 6 and 7 missed, 8 not shown, 9 not
    claimed.'
  failure_class: low_power
  locked_read: yes, once (23 Dec 2026), with the replication set; not blind (bars read to 2026 by other rules)
  trials: 14
  reopen_if: 'Quote data showing fills well below 1 bp a side, or more unseen months that keep the lead over the held
    funds. No second version from this result.'
  notes: 'The reader''s own simulator matched every decision and fill. One year gives 56% of the development gain and
    without the best 10 days it is negative. In development falsifiers 1 and 2 would have fired. QQQ 1.10 against SPY 0.36
    from 2022.'
  config: config/research/intraday_band.yaml
  links:
    prereg: docs/research/next-level/prereg/intraday_band.md
    result: docs/research/next-level/results/intraday_band/RESULT.md
    record: history/snapshots/local-2026-12-23/intraday_band
    code: scripts/nl/tests_intraday_band
  sources:
  - docs/research/next-level/results/intraday_band/RESULT.md
  - docs/research/next-level/results/intraday_band/result_locked.json
  - docs/research/next-level/results/intraday_band/replication_dax_cfd_2013_2026.json
  - docs/research/next-level/results/intraday_band/result_tier.json
  - docs/research/next-level/prereg/intraday_band.md
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

## (b) `config/audit_verdicts.yaml`, under `strategies:`

```yaml
  intraday_band: {verdict: hold, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: Tier C, it passed the three checks fixed for 2022 to 2026 but the lead over holding the funds is within chance, was gone from May 2024 and did not appear on the German index."}
```

## (c) `site/assets/strategy-notes.js`, inside `NOTES`

```js
  intraday_band: {
    summary: "Holds SPY or QQQ only while the day's move is unusually large and rising, and sells by the close. A published rule, tested on the owner's choice.",
    steps: [
      "Every 30 minutes each fund's price is compared with its usual move by that time over the 14 earlier days and with the day's average traded price.",
      "Above both, it is bought at the next minute's open, otherwise it is not held. Everything is sold at the close. The size follows the fund's recent volatility, at most 1.5 times the account.",
      "Trading costs of 1 bp a side, and double cost beside them.",
      "Compared with the funds held all the time at the same average amount, buy and hold, and the version that also sells short.",
      "Periods: development 2016 to 2021, then 2022 to 2026, and the same rule on a German index CFD from 2013.",
      "Full result: docs/research/next-level/results/intraday_band/RESULT.md.",
    ],
    why: "An unusually large move shows an imbalance of orders that may continue (Zarattini, Aziz, Barbon 2024).",
    risks: "Trades very often, so cost decides. Fills are assumed without quoted spreads. Not a blind test.",
  },
```
