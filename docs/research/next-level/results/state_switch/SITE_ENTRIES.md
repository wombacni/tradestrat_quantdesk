# state_switch: entries for the shared files (written by reader-sonnet-state_switch, 23 Dec 2026)

All three are already in the shared files; kept here as the source.

## (a) `docs/research/knowledge_base.yaml`, then `python scripts/knowledge_base.py render`

```yaml
- id: state_switch
  title: Five Nasdaq-100 momentum names above the 200-day average, 15:40 dip buying in SPY and QQQ below it
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: momentum
  asset_class: US large-cap stocks and index ETFs
  horizon: days to months
  idea: Hold the five strongest Nasdaq-100 members while QQQ is above its 200-day average; below it, instead of T-bills,
    hold SPY and QQQ while they have closed weak in the day's range.
  reason: Momentum crashes come in rebounds, and buying from forced sellers pays most when volatility is high. The
    combination is the desk's own.
  idea_source: 'Wave 3 on the owner''s choice of 23 Dec 2026; second version (A13) of mom_rot_ndx100 with its trend filter.
    Daniel, Moskowitz 2016; Nagel 2012; Baltussen, van Bekkum, Da 2019.'
  data: Joined Nasdaq-100 member panel; adjusted daily closes and 1-minute bars of SPY and QQQ; ext/french winner decile
    and ^GSPC for 1972 to 2007
  period: development 2016-01-04 to 2018-12-31; locked 2019-01-02 to 2026-12-11; replication 1972 to 2015
  data_read:
  - data/store members, SPY, QQQ, daily and 1-minute | 2016-01-04 to 2018-12-31 | development
  - the same | 2019-01-02 to 2026-12-11 | locked, read once
  - data/store members and ext/etf_daily SPY, QQQ, daily | 2008-01-02 to 2015-12-31 | replication, read once
  - ext/french prior 12-2 top decile and ext/index_daily ^GSPC, daily | 1972-01-03 to 2007-12-31 | replication, read once
  result: 'Net, grid average. Development: 20.0% a year, excess Sharpe 0.87 (-0.21 to 2.00). Locked: 32.1%, 0.85 (0.21
    to 1.52), largest loss -47%; momentum names always 37.7%, 0.90, -45%; same names with T-bills below 23.9%, 0.69, -44%;
    QQQ 20.4%, 0.77, -35%. Minus the filter +6.8 points a year (1.9 to 11.8), +2.3 without 2020 and 2022. Minus momentum
    -6.0 (-17.5 to 5.6). Replication 2008-2015 0.58 against filter 0.49; 1972-2007 0.64 against 0.60.'
  headline:
    metric: excess Sharpe minus the momentum names always held (locked)
    value: -0.05
    lo: -0.34
    hi: 0.22
  benchmark: QQQ; the momentum names always held; the same names with T-bills below the average
  verdict: 'Tier C (capped at B: not blind). Criteria 2, 3, 4 and 7 missed; 6, 8, 9 not shown. Falsifiers fired: largest
    loss not smaller and Sharpe not higher than momentum alone. The reversal did add to the plain filter.'
  failure_class: no_better_than_simpler
  locked_read: yes, once (23 Dec 2026), with both replication sets; the run stopped at the first comparison row, the two
    deciding books were rebuilt from saved paths, the other rows were not run
  trials: 20
  reopen_if: 'A rule that reduces the losses of the momentum book while the index is above its average, which this switch
    cannot reach. All periods read here are seen data.'
  notes: 'The gain over T-bills below the average rests mostly on 2020 and 2022 and on ten days. The registry holds the
    20 development runs twice.'
  config: config/research/state_switch.yaml
  links:
    prereg: docs/research/next-level/prereg/state_switch.md
    result: docs/research/next-level/results/state_switch/RESULT.md
    record: history/snapshots/local-2026-12-23/state_switch
    code: scripts/nl/tests_state_switch
  sources:
  - docs/research/next-level/results/state_switch/RESULT.md
  - docs/research/next-level/results/state_switch/result_locked.json
  - docs/research/next-level/results/state_switch/replication_survivor_years_2008_2015.json
  - docs/research/next-level/results/state_switch/replication_published_winners_1972_2007.json
  - docs/research/next-level/results/state_switch/result_tier.json
  - docs/research/next-level/prereg/state_switch.md
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

## (b) `config/audit_verdicts.yaml`, under `strategies:`

```yaml
  state_switch: {verdict: hold, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: Tier C, dip buying below the 200-day average beat T-bills from 2019, mostly in 2020 and 2022, but the book did not beat simply holding the five momentum names in Sharpe or largest loss."}
```

## (c) `site/assets/strategy-notes.js`, inside `NOTES`

```js
  state_switch: {
    summary: "Five Nasdaq-100 momentum names while QQQ is above its 200-day average; below it, the desk's 15:40 dip-buying rule on SPY and QQQ instead of cash.",
    steps: [
      "State: QQQ above or below the mean of its last 200 closes, traded at the next close (one or two closes to confirm; the result is the mean of the two).",
      "Above: the five strongest members over about six months, 20% each, chosen at each month end.",
      "Below: SPY and QQQ, 50% each, only while the fund has closed weak in its day's range; signal at 15:40, market-on-close.",
      "Costs: 5 bp a side on stocks, 2 bp on the funds, also doubled.",
      "Compared with QQQ, the momentum names always held, the same names with T-bills below the average, and the dip rule alone.",
      "Periods: development 2016 to 2018, locked period from 2019; older survivor and published-portfolio sets beside it.",
      "Full result: docs/research/next-level/results/state_switch/RESULT.md.",
    ],
    why: "Momentum can crash in rebounds (Daniel and Moskowitz 2016); buying from forced sellers has paid most when volatility is high (Nagel 2012). The combination is the desk's own.",
    risks: "Five names and a loss of nearly half. The falls came mostly while QQQ was above its average, where the switch does nothing. The gain over T-bills rests largely on two years. Not a blind test.",
  },
```
