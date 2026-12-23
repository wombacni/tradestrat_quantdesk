# night_day: entries for the shared files (written by reader night_day, 23 Dec 2026; already pasted in)

## (a) `docs/research/knowledge_base.yaml`, then `python scripts/knowledge_base.py render`

```yaml
- id: night_day
  title: Nasdaq-100 momentum winners held only overnight (night or session, chosen in development)
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: sessions
  asset_class: US large-cap stocks
  horizon: days
  idea: Each month take the best 5, 10 and 20 Nasdaq-100 members by 12-1 momentum and hold them only from the closing
    auction to the next opening auction (or only in the session); development picks the part.
  reason: Buyers of winners trade near the open and institutions lean against momentum later in the day, so the
    premium would be earned overnight.
  idea_source: 'Wave 4, owner''s order of 23 Dec 2026. Lou, Polk, Skouras 2019, A tug of war, JFE 134.'
  data: Nasdaq auction prices and 1-minute bars (licensed, internal use) of Nasdaq-100 members; daily store; QQQ
  period: development 2018-06-01 to 2022-12-30; locked 2023-01-03 to 2026-12-11; replication 2008-03-03 to 2018-05-31
  data_read:
  - minute store and daily store, Nasdaq-100 members | 2018-06-01 to 2022-12-30 | development
  - the same | 2023-01-03 to 2026-12-11 | locked, read once
  - data/store daily open and close, Nasdaq-100 survivors | 2008-03-03 to 2018-05-31 | replication, read once
  result: 'Return over T-bills a year, night only, 2 bp a side: 9.9% (-9.7 to 31.9), 15.0% (-6.3 to 36.6) and 9.3%
    (-0.5 to 18.4) in development, locked and replication; the same names held all day 17.4%, 26.1% and 22.4%; session
    only -12.2%, -8.9% and -6.6%. Night minus all day -7.5, -11.2 (-36.5 to 13.8) and -13.1 (-21.3 to -4.3) points.
    Winners minus members, night part minus session part, gross: +18.9, +24.4 (5.2 to 44.7) and +19.1.'
  headline:
    metric: night only minus the same names held all day, locked, points of return a year
    value: -11.2
    lo: -36.5
    hi: 13.8
  benchmark: the same lists held all day (QQQ beside it)
  verdict: 'Tier C (cap B). Criteria missed: 2, 3, 4, 7; 6 and 9 not shown. No falsifier fired on the locked period;
    not shown that the night beats holding all day.'
  failure_class: no_better_than_simpler
  locked_read: yes, once (23 Dec 2026), with one replication set; not blind (momentum on these members read before)
  trials: 17
  reopen_if: 'A second version (own pre-registration with this one as parent): rank on last month''s overnight return.
    All periods here are seen data; it needs the forward paper test.'
  notes: 'The night effect itself shows in all three periods, but trading twice a day costs about 10% a year and in the
    locked period and the replication the night lagged even before cost. No quotes. Replication on daily opens,
    survivors only.'
  config: config/research/night_day.yaml
  links:
    prereg: docs/research/next-level/prereg/night_day.md
    result: docs/research/next-level/results/night_day/RESULT.md
    record: history/snapshots/local-2026-12-23/night_day
    code: scripts/nl/tests_night_day
  sources:
  - docs/research/next-level/results/night_day/RESULT.md
  - docs/research/next-level/results/night_day/result_locked.json
  - docs/research/next-level/results/night_day/replication_ndx_daily_opens_2008_2018.json
  - docs/research/next-level/results/night_day/result_tier.json
  - docs/research/next-level/prereg/night_day.md
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

## (b) `config/audit_verdicts.yaml`, under `strategies:`

Advice **retire**: hold momentum winners all day.

```yaml
  night_day: {verdict: retire, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: Tier C, holding the momentum winners only overnight earned less than holding the same stocks all day in all three periods, so hold them all day."}
```

## (c) `site/assets/strategy-notes.js`, inside `NOTES`

```js
  night_day: {
    summary: "Nasdaq-100 momentum winners held only overnight, bought at each closing auction and sold at the next opening auction. Tested on the owner's order.",
    steps: [
      "Each month the best 5, 10 and 20 members by 12-month momentum without the latest month; the result is their average.",
      "Night or trading session: the development years chose the night, and that choice was fixed before the later years were read.",
      "Two trades a day at 2 bp a side, orders sized on the 15:48 price.",
      "Compared with the same names held all day, the other part of the day, all members, QQQ and whole shares.",
      "Periods: development 2018 to 2022, then 2023 to 2026, and the same rule on daily opening prices from 2008 to 2018.",
      "Full result: docs/research/next-level/results/night_day/RESULT.md.",
    ],
    why: "Published work finds that momentum is earned overnight (Lou, Polk and Skouras 2019).",
    risks: "Trades twice a day, so the result rests on an assumed cost with no quotes. Earned less than holding the same stocks all day. The early check covers surviving companies only. Not a blind test.",
  },
```
