# learned_weights_v2: ready-to-paste entries for the shared files (written by reader-learned-v2, 23 Dec 2026)

After block (b) is in `config/audit_verdicts.yaml`: delete the uncommitted folder
`history/snapshots/local-2026-12-23/learned_weights_v2/` and run
`python scripts/nl/tests_learned_weights_v2/finish_reader.py --record` again (it copies the advice into the record's
summary and reads saved outputs only). Until then `tests/test_site_records.py::test_audit_verdicts` fails for this id.

## (a) `docs/research/knowledge_base.yaml`, replaces the `in_progress` entry, then `python scripts/knowledge_base.py render`

```yaml
- id: learned_weights_v2
  title: Learned weights on five price metrics, signs learned from the data (second version)
  parent: learned_weights
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: machine_learning
  asset_class: US stocks (S&P 500 members)
  horizon: months
  idea: Rank S&P 500 members each month on five dashboard metrics (12-1 return, nearness to the 52-week high, distance to
    the 200-day average, 126-session own move against SPY, volatility) with weights and signs learned by a ridge
    regression shrunk towards zero, refitted each year; compare with the fixed-sign equal-weight mix of the same five.
  reason: The parent stopped on its fallback clause, so whether learned weights rank stocks better than equal weights was
    not answered. Learning adds only if the relations are stable in sign and size.
  idea_source: 'Owner''s ruling of 23 Dec 2026 that an idea is not closed after one run (amendment A13); parent
    learned_weights. Jegadeesh, Titman 1993; George, Hwang 2004; Avramov, Kaplanski, Subrahmanyam 2021; Blitz, Huij,
    Martens 2011; Ang, Hodrick, Xing, Zhang 2006; Gu, Kelly, Xiu 2020.'
  data: data/store daily stocks with S&P 500 membership; ext/us_stocks_delisted from 2011; SPY; ext/intl_stocks and
    ext/osap deciles as replication
  period: development 2006-01-03 to 2018-12-31; locked 2019-01-02 to 2026-12-11; abroad 2009 to 2026
  data_read:
  - data/store and ext/us_stocks_delisted, S&P 500 members, daily | 2000-01-03 to 2018-12-31 | development (also seen by
    the parent)
  - the same, daily | 2019-01-02 to 2026-12-11 | locked, read on 23 Dec 2026
  - ext/intl_stocks, five indices, daily | 2009-01-05 to 2026-12-18 | replication, read on 23 Dec 2026
  - ext/osap value-weighted deciles of Mom12m, High52, ResidualMomentum, RealizedVol, monthly | 1930-06-30 to
    2025-12-31 | replication (context), read on 23 Dec 2026
  result: 'Falsified in the locked period and abroad. Free to choose, the model reversed the published sign of the
    200-day distance in all 21 yearly fits, of the 52-week high in 20 and of low volatility in 17, and bought fallen,
    volatile stocks. Mean monthly rank correlation with the next month''s return, 96 locked months: learned -0.005
    (t -0.3), equal-weight mix -0.003, plain 12-1 momentum -0.001, learned minus mix -0.001 (-0.072 to 0.071). Five
    foreign indices with the US weights: learned -0.021, mix +0.013. Nothing is left after momentum. Book of 30 names,
    net, locked: excess Sharpe 0.32 (mix 0.35, momentum 0.47, equal weight 0.57, SPY 0.70), 8.2% a year, largest loss
    -50%.'
  headline:
    metric: locked mean monthly rank correlation, learned minus equal-weight mix
    value: -0.001
    lo: -0.072
    hi: 0.071
  benchmark: the fixed-sign equal-weight composite of the same five ranks; beside it 12-1 momentum, equal weight and SPY
  verdict: 'Tier C. Falsifiers 2 (locked difference and own correlation not positive), 3 (nothing after momentum) and 4
    (abroad) met; the stop (1) was not. Criteria failed: 1, 2, 3, 4, 7; 6, 8, 9 not shown. Confirmatory p 0.83.'
  failure_class: no_gross_edge
  locked_read: yes, on 23 Dec 2026, with both replication sets; not blind
  trials: 32
  reopen_if: 'A further version needs training data with failed companies from well before 2011 (the main repair), one
    change at a time, with signs fixed where a long complete history supports them. Adding more free-sign features on
    the present panel (the v3 named in the pre-registration) is not advised. Longer shrinkage towards zero does not
    change signs; a rolling window would follow each flip faster.'
  notes: 'Published long sides on the complete US history barely worked in 2006 to 2018, so the reversed signs cannot
    be pinned on survivorship alone. Rule R2 rescaled a few very probably real falls of March 2020 and one move of
    March 2023 (too small to change an answer; repair before reuse). The frozen constants took the wrong end of the
    OSAP volatility sort; corrected after the read, registry rows marked invalid, no criterion affected; the parent''s
    config still holds the wrong entry. 32 trials counts the whole line. No independent re-implementation, no
    whole-share run.'
  config: config/research/learned_weights_v2.yaml
  links:
    prereg: docs/research/next-level/prereg/learned_weights_v2.md
    result: docs/research/next-level/results/learned_weights_v2/RESULT.md
    record: history/snapshots/local-2026-12-23/learned_weights_v2
    code: scripts/nl/tests_learned_weights_v2
  sources:
  - docs/research/next-level/results/learned_weights_v2/RESULT.md
  - docs/research/next-level/results/learned_weights_v2/result_locked.json
  - docs/research/next-level/results/learned_weights_v2/result_replication.json
  - docs/research/next-level/results/learned_weights_v2/result_tier.json
  - docs/research/next-level/prereg/learned_weights_v2.md
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

## (b) `config/audit_verdicts.yaml`, under `strategies:`

Advice **retire**: this version is finished; the wider question of learned models stays open and needs better training
data.

```yaml
  learned_weights_v2: {verdict: retire, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: with free signs the model bought fallen, volatile stocks and ranked them no better than the plain equal-weight mix in the locked years, and worse than it abroad."}
```

## (c) `site/assets/strategy-notes.js`, inside `NOTES`

```js
  learned_weights_v2: {
    summary: "S&P 500 members ranked by a model that learns each year how much each of five price measures should count, and in which direction.",
    steps: [
      "Five measures at each month end: 12-month return without the last month, distance below the 52-week high, distance to the 200-day average, six-month move not explained by the index, and volatility.",
      "Each year a ridge regression on all earlier months learns the weight and sign of each; no sign is fixed in advance.",
      "The best 30 by forecast are held at equal weight; a name is sold when it drops out of the best 90.",
      "Decided on the month-end close, filled at the next close; 5 bp a side.",
      "Compared with the fixed-sign equal-weight mix of the same measures, plain momentum, the equal weight of all members and SPY; the US weights are also applied to five foreign indices.",
      "Full result: docs/research/next-level/results/learned_weights_v2/RESULT.md.",
    ],
    why: "The five measures have published reasons to predict returns; a learner could weigh them better than equal weights if those relations were stable.",
    risks: "The model learns mostly from years in which failed companies are missing, which teaches it to buy stocks that have fallen. The book is volatile, has had deep falls, and no edge over the simple mix is shown.",
  },
```
