# orb_in_play: entries for the shared files (reader orb_in_play, Sonnet, 23 Dec 2026)

All three are already in the files named.

## (a) `docs/research/knowledge_base.yaml`

```yaml
- id: orb_in_play
  title: Opening-range breakout on the Nasdaq-100 members busiest at the open, long and flat, gone by the close
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: opening_range
  asset_class: US large-cap stocks
  horizon: intraday
  idea: Each day take the 10 or 20 members with the highest opening-volume ratio, buy the first break of the 9:30 to
    9:35 range if that range closed up, stop 0.10 ATR, sell at the closing cross.
  reason: News brings an order imbalance that takes longer than minutes to absorb; opening volume marks it.
  idea_source: 'Wave 4, owner''s order of 23 Dec 2026. Zarattini, Barbon, Aziz 2024 (SSRN 4729284, abstract only read).'
  data: Databento 1-minute bars with volume and cross prices (licensed, internal use) of Nasdaq-100 members; IWM and DIA
  period: development 2018-05-21 to 2022-12-30; locked 2023-01-03 to 2026-12-22; funds 2018-05-21 to 2026-12-22
  data_read:
  - minute store, Nasdaq-100 members, 1-minute | 2018-05-01 to 2022-12-30 | development
  - the same | 2023-01-03 to 2026-12-22 | locked, read once
  - minute store, IWM and DIA, 1-minute | 2018-05-01 to 2026-12-22 | replication, read once
  result: 'Net excess return a year, grid average, 2 bp a side: -2.5% (-4.8 to -0.2), Sharpe -1.02, in 2018 to 2022;
    +2.3% (-0.4 to 5.2), Sharpe 0.79, from 2023, of which 2023 and 2024 were negative; -0.2% at 4 bp. SPY +14.2% over
    T-bills from 2023. IWM and DIA -0.6% (-2.4 to 1.2). Before cost 0.0% and +4.8% a year. Result per trade before cost
    in initial risks: -0.01 and +0.13 with a next-minute fill, +0.20 and +0.33 with resting stop orders (no slippage
    charged; upper bound).'
  headline:
    metric: net excess return a year, locked, percent
    value: 2.3
    lo: -0.4
    hi: 5.2
  benchmark: SPY; beside it the members at equal weight, a book of the same exposure and the same rule on the least busy names
  verdict: 'Tier C (cap B). Criteria missed: 2, 3, 4, 5, 6, 7, 8; 9 not shown. No falsifier fired on the locked period.'
  failure_class: data_or_cost_assumption
  locked_read: yes, once (23 Dec 2026), with the fund set; not blind
  trials: 38
  reopen_if: 'One second version, own pre-registration with this as parent: resting stop orders with a stated slippage
    per fill and the stop checked inside the entry bar. 2023 to 2026 is then seen data; it needs the forward paper test.'
  notes: 'Without the 10 best days from 2023 the excess return is negative; five names are two thirds of it. Break-even
    3.9 bp a side from 2023, near zero before. Longs and shorts together earned nothing. No quotes.'
  config: config/research/orb_in_play.yaml
  links:
    prereg: docs/research/next-level/prereg/orb_in_play.md
    result: docs/research/next-level/results/orb_in_play/RESULT.md
    record: history/snapshots/local-2026-12-23/orb_in_play
    code: scripts/nl/tests_orb_in_play
  sources:
  - docs/research/next-level/results/orb_in_play/RESULT.md
  - docs/research/next-level/results/orb_in_play/result.json
  - docs/research/next-level/results/orb_in_play/result_locked.json
  - docs/research/next-level/results/orb_in_play/replication_funds_iwm_dia.json
  - docs/research/next-level/results/orb_in_play/result_tier.json
  - docs/research/next-level/prereg/orb_in_play.md
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

## (b) `config/audit_verdicts.yaml`, under `strategies:`

```yaml
  orb_in_play: {verdict: hold, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: Tier C, the opening-range breakout lost money in 2018 to 2022, earned only a little over T-bills from 2023 and nothing at double cost, and the result depends on how the order is filled."}
```

## (c) `site/assets/strategy-notes.js`, inside `NOTES`

```js
  orb_in_play: {
    summary: "Buys Nasdaq-100 members with unusually busy openings when they first break above the range of the first five minutes, and sells by the close. A published rule, tested on the owner's order.",
    steps: [
      "At 9:35 each member's opening volume is compared with its usual opening volume; the busiest 10 or 20 get a slot.",
      "Longs only: bought after the first break of the opening range, filled a minute later; stop 0.10 average true ranges below; sold at the closing cross at the latest.",
      "Costs 2 bp a side. Compared with SPY, the members, a book with the same exposure, the least busy names, and resting stop orders.",
      "Periods: development 2018 to 2022, then 2023 to 2026, and the same rule on the funds IWM and DIA.",
      "Full result: docs/research/next-level/results/orb_in_play/RESULT.md.",
    ],
    why: "News brings more orders than can be filled within minutes; opening volume marks it (Zarattini, Barbon, Aziz 2024, on a far wider stock list).",
    risks: "Small gains per trade against cost. The result depends on how orders are filled; there are no quotes. Few stocks compared with the published study. Not a blind test.",
  },
```
