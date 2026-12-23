# dip_overlay: ready-to-paste entries for the shared files (written by reader-dip-overlay, 23 Dec 2026)

After block (b) is in `config/audit_verdicts.yaml`: delete the uncommitted folder
`history/snapshots/local-2026-12-23/dip_overlay/` and run `finish_reader.py --record` again (it copies the advice into
the record's summary).

## (a) `docs/research/knowledge_base.yaml` (beside `tech_energy_barbell`), then `python scripts/knowledge_base.py render`

```yaml
- id: dip_overlay
  title: Nasdaq-100 held always, extra exposure on the days the 15:40 reversal signal is on
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: index_reversal
  asset_class: US index ETFs (QQQ, SPY); index bars as replication
  horizon: days
  idea: Hold QQQ at 100% always and add 25% or 50% in SPY and QQQ (at most 50%) while the 15:40 reversal signal (IBS below
    0.15, off above 0.5) is on; a second version of meanrev_etf_opt_1540 under amendment A13.
  reason: Closing pressure from hedgers, leveraged funds and index products reverts; the parent held T-bills four days in
    five, so its positions are laid over an index holding instead.
  idea_source: 'Owner''s request of 23 Dec 2026; parent record. Baltussen, van Bekkum, Da 2019; Baltussen, Da, Lammers,
    Martens 2021; Nagel 2012; Pagonidis 2014.'
  data: 1-minute bars of SPY and QQQ (signal) and their daily adjusted closes; ext/etf_daily and ext/index_daily (^GSPC,
    ^NDX) daily bars for the next-day form; FRED DTB3
  period: development 2016-01-04 to 2021-12-31; locked 2022-01-03 to 2026-12-11; replication 1999-03-10 to 2015-12-31 and
    1972-01-03 to 1999-03-09
  data_read:
  - data/store, SPY and QQQ, 1-minute and daily | 2016-01-04 to 2021-12-31 | development
  - data/store, the same | 2022-01-03 to 2026-12-11 | locked, read once here (the parent had read these years before)
  - ext/etf_daily, SPY and QQQ daily bars | 1999-03-10 to 2015-12-31 | replication, read once (not unused)
  - ext/index_daily, ^GSPC and ^NDX daily bars | 1972-01-03 to 1999-03-09 | replication, read once
  result: 'Overlay minus constant leverage on QQQ of the same average exposure, net, points a year: +2.0 (-1.1 to 5.1) in
    development, +3.2 (-0.5 to 6.9) locked, +0.9 (-1.1 to 3.0) without 2020 and 2022. Return a year 29.0% against 26.7%
    and 13.9% against 10.9%; largest loss -29% against -31%, -36% against -38%. Next-day form against its constant: -0.0
    in development, +2.7 locked, +2.1 (t 1.6) funds 1999 to 2015, +1.0 (t 1.7) index bars 1972 to 1999. Above 99% and
    92% of random placements in development.'
  headline:
    metric: overlay minus constant leverage, return a year in points (locked)
    value: 3.23
    lo: -0.46
    hi: 6.91
  benchmark: QQQ; constant leverage on QQQ at the same average exposure (decisive); the parent beside T-bills
  verdict: 'Tier C: every sign positive and no falsifier met, but criteria 2, 3 and 7 missed; 2020 supplies 77% of the
    development difference and without its ten best days it is negative.'
  failure_class: low_power
  locked_read: yes, once (23 Dec 2026), with both replication sets; not blind (the parent's holdout had been read)
  trials: 44
  reopen_if: 'Forward (paper) results that add unread days. A second version (protocol A13, own pre-registration with this
    one as parent, one change at a time) could use more instruments for more signal days, the next-open entry, a larger
    overlay under another cap or a different core; none adds unread years for these funds.'
  notes: 'The 15:40 form exists only from 2016. The long history tests the next-day form, which earned nothing over its
    constant in 2016 to 2021. Deflated Sharpe 0.98 on the line''s 88 trials is on the book''s own return, mostly QQQ''s
    premium. No whole-share run, no blind re-implementation. US funds cannot be bought by EU retail clients.'
  config: config/research/dip_overlay.yaml
  links:
    prereg: docs/research/next-level/prereg/dip_overlay.md
    result: docs/research/next-level/results/dip_overlay/RESULT.md
    record: history/snapshots/local-2026-12-23/dip_overlay
    code: scripts/nl/tests_dip_overlay
  sources:
  - docs/research/next-level/results/dip_overlay/RESULT.md
  - docs/research/next-level/results/dip_overlay/result_locked.json
  - docs/research/next-level/results/dip_overlay/result_replication.json
  - docs/research/next-level/results/dip_overlay/result_tier.json
  - docs/research/next-level/prereg/dip_overlay.md
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

## (b) `config/audit_verdicts.yaml`, under `strategies:`

Advice **hold**: the signs agree in every sample and nothing was falsified, but nothing separates the gain from chance,
so no tuning on periods already read; only forward days can decide.

```yaml
  dip_overlay: {verdict: hold, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: Tier C, ahead of constant leverage in every sample but within chance and much of it from 2020, so wait for unread days rather than tune on read ones."}
```

## (c) `site/assets/strategy-notes.js`, inside `NOTES`

```js
  dip_overlay: {
    summary: "Holds the Nasdaq-100 fund (QQQ) at all times and adds more SPY and QQQ while the desk's reversal signal is on. A second version of the 15:40 reversal rule.",
    steps: [
      "At 15:40 New York time (12:40 on short days) each fund's price is placed between the day's low and high so far. The signal turns on below 0.15 and off above 0.5.",
      "QQQ is always 100%. On top comes 25% or 50% of the account in each fund whose signal is on, at most 50% in total. Orders are market-on-close, only on days on which a signal changes.",
      "Costs are 2 bp a side. Exposure above 100% pays the T-bill rate plus 2.5% a year. The result shown is the average of the two sizes.",
      "Compared with QQQ and with QQQ held at a constant leverage of the same average size. Older years were tested with the signal from the official daily bar, filled a day later.",
      "Full result: docs/research/next-level/results/dip_overlay/RESULT.md.",
    ],
    why: "Forced selling into a weak close, by option hedgers, leveraged funds and index products, tends to reverse (Baltussen and co-authors; Nagel 2012).",
    risks: "Exposure is highest just after falls, so a second bad day hurts more. The gain over constant leverage is within chance and rests on a few days. The 15:40 form can be tested only from 2016. US-listed funds cannot be bought by EU retail clients.",
  },
```
