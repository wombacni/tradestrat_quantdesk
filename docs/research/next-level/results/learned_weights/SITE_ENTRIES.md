# learned_weights: ready-to-paste entries for the shared files (written by the developer, 23 Dec 2026)

The test stopped before any return was read, so there is **no return path: no site record and no Method note**
(`site/assets/strategy-notes.js`) are needed, and none is written. Two blocks follow. The earlier idea entry
`idea_hr_learned_weights` stays as the record of the proposal; its `verdict` should point to the test (block c).

## (a) `docs/research/knowledge_base.yaml` (beside `ndx_gold_mix`), then `python scripts/knowledge_base.py render`

```yaml
- id: learned_weights
  title: Learned weights on five of the dashboard's price metrics, against their equal-weight mix
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: machine_learning
  asset_class: US stocks (S&P 500 members)
  horizon: months
  idea: Rank S&P 500 members each month on five dashboard metrics with fixed published signs (12-1 return, nearness
    to the 52-week high, distance to the 200-day average, 126-session own move against SPY, low volatility) and learn
    their weights by a ridge regression shrunk towards equal weights, refitted each year; test whether the learned
    forecast ranks stocks better than the equal-weight mix of the same five.
  reason: Slow reaction to news, anchoring on a past high or average and overpaying for volatile stocks are the
    published reasons for the five signs. Learning can add only if the five carry different information in stable
    proportions; the published gain of learning over a simple linear model on the long side is about zero (Gu, Kelly,
    Xiu 2020).
  idea_source: 'High-return line, candidate A2 (panel of 23 Dec 2026; the owner''s preferred direction). Jegadeesh,
    Titman 1993; George, Hwang 2004; Avramov, Kaplanski, Subrahmanyam 2021; Blitz, Huij, Martens 2011; Ang, Hodrick,
    Xing, Zhang 2006 (each read for sign and definition before the freeze).'
  data: data/store daily stocks with meta/sp500_membership.csv; ext/us_stocks_delisted for member intervals without a
    store file (from 2011); SPY from ext/etf_daily
  period: fits on month ends from 2001-07-31; development forecasts 2006-01-03 to 2018-12-31; locked 2019-01-02 to
    2026-12-11 (unread)
  data_read:
  - data/store daily stocks, S&P 500 members, and ext/us_stocks_delisted | 2000-01-03 to 2018-12-31 | development,
    features, forward 63-session returns as fit targets, forecasts; no return of a forecast or book
  - the same, locked period | 2019-01-02 to 2026-12-11 | not read (stopped)
  - ext/intl_stocks, five foreign indices | 2009-01-05 to 2026-12-18 | not read (stopped)
  - ext/osap value-weighted deciles of Mom12m, High52, ResidualMomentum, RealizedVol | 1930-06 to 2025-12 | not read
    (stopped)
  result: 'Stopped at the first falsifier before any return of a forecast or book was read. Mean rank correlation
    between the learned forecast and the equal-weight composite over 155 development months: 0.985 for the least-shrunk
    cell (limit 0.9), 0.994 and 0.999 for the other two. In 13 of 14 yearly fits the equal-weight sum of the five
    signed ranks had no positive relation to the 63-session forward return in the training months, so the registered
    clause set the weights to equal and the forecast was the composite itself. Only the fit of 31 Dec 2008 learned
    weights (12-1 return 0.61, low volatility 0.37, own move 0.02, the other two 0); in its twelve months the
    correlation is 0.82.'
  headline:
    metric: mean rank correlation of the least-shrunk learned forecast with the equal-weight composite (stop above 0.9)
    value: 0.985
  benchmark: the equal-weight composite of the same five ranks (nested baseline); 12-1 momentum alone, the equal weight
    of all eligible members and SPY were registered and not run
  verdict: 'Stopped at the first falsifier: registered outcome "learning changes nothing". No tier (no return path).
    The stop came from the fallback clause of the estimator, not from learned weights that matched equal weights, so
    the question whether learning helps is still open.'
  failure_class: none
  locked_read: no. Stopped in development; the locked period and both replication sets are unread by this test. Not
    blind (the US stock years were read by earlier tests)
  trials: 3
  reopen_if: 'A second version is specified (protocol A13, own pre-registration learned_weights_v2 with this test as
    parent, one change): signs learned from the data (ridge shrunk towards zero, no sign constraint, no fallback), with
    the fixed-sign composite and 12-1 momentum as baselines, and a stop rule that no clause can trigger. More features
    (5- and 21-session own moves, relative volume, volatility ratio) only in a later version. The fit inputs of the
    development years were looked at, so the judge is the locked period.'
  notes: 'The fit inputs in result.json (each signed metric''s mean rank correlation with the forward return over the
    training months) were looked at: distance to the 200-day average pointed the wrong way in all 14 fits, the 52-week
    high and low volatility in 13, the own move in 11, the 12-1 return in 10. Not a tested result: overlapping windows
    and a panel of survivors before 2011. Data findings: delisted-set names are eligible in only 43 of 210 months
    (nulled closes on 11 dates against the full-window rule); false moves of about -50% remain in CERN, COG, DISCA and
    DISCK; the foreign set was coded with one common fill day for the five countries. Confirmatory p-value 1 (stopped
    early). Leaders board: stays at equal weights.'
  config: config/research/learned_weights.yaml
  links:
    prereg: docs/research/next-level/prereg/learned_weights.md
    result: docs/research/next-level/results/learned_weights/RESULT.md
    doc: docs/research/lines/high_return/PROPOSAL.md
    code: scripts/nl/tests_learned_weights
  sources:
  - docs/research/next-level/results/learned_weights/RESULT.md
  - docs/research/next-level/results/learned_weights/result.json
  - docs/research/next-level/results/learned_weights/stop_reading.json
  - docs/research/next-level/results/learned_weights/DEV_NOTES.md
  - docs/research/next-level/prereg/learned_weights.md
  - docs/research/next-level/registry.csv
```

`failure_class: none` because the test did not answer its question (section 7 of the guide: "a question still
open"). If the lead prefers a failure class, the nearest is `data_or_cost_assumption` (the training panel holds
survivors only before 2011).

## (b) `config/audit_verdicts.yaml`, under `strategies:`

Advice **improve**: the stop came from a clause of the estimator, the owner's question is unanswered, and a second
version is specified.

```yaml
  learned_weights: {verdict: improve, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: it stopped before any return was read because the model fell back to equal weights in 13 of 14 yearly fits, so whether learned weights rank stocks better than equal weights is still open and a second version with learned signs is specified."}
```

## (c) `docs/research/knowledge_base.yaml`, existing entry `idea_hr_learned_weights`: replace two lines

```yaml
  verdict: tested on 23 Dec 2026 as learned_weights (stopped at the first falsifier, see that entry); this entry keeps the proposal (literature only)
  reopen_if: 'n/a: see learned_weights. A wider version (boosted trees on 1,000 liquid stocks) needs a survivor-free panel.'
```
