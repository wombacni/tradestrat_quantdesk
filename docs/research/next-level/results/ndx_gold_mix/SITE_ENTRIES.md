# ndx_gold_mix: ready-to-paste entries for the shared files (written by reader-ndx-gold, 23 Dec 2026)

`docs/research/lines/high_return/notes/04_record_integration.md` does not exist. After block (b) is in
`config/audit_verdicts.yaml`: delete the uncommitted folder `history/snapshots/local-2026-12-23/ndx_gold_mix/`
and run `finish_reader.py --record` again (it copies the advice into the record's summary).

## (a) `docs/research/knowledge_base.yaml` (beside `tech_energy_barbell`), then `python scripts/knowledge_base.py render`

```yaml
- id: ndx_gold_mix
  title: Nasdaq-100 and gold, 50/50, reset once a year, plain and at 1.3 times
  group: followups
  status: preregistered
  tested_on: 2026-12-23
  family: risk_premia_mix
  asset_class: US ETFs (QQQ, GLD); Nasdaq and market series with gold as replication
  horizon: years
  idea: Hold half Nasdaq-100 and half gold and reset to 50/50 once a year, plain and at 1.3 times with a loan; twelve
    reset months averaged.
  reason: Gold moves almost independently of growth stocks, so the mix should have less risk per unit of return, and a
    yearly reset of two volatile, weakly correlated parts compounds faster than their average (Booth, Fama 1992). Nobody
    pays a premium for holding gold, so a lead is expected in risk, not in return.
  idea_source: 'Owner''s request of 23 Dec 2026 for simple strategies (strategy S2 of hunt_simple_mixes.md). Booth, Fama
    1992; Portfolio Charts 2022; Return Stacked; PortfoliosLab and AquaVis figures (excerpts, unchecked).'
  data: ext/etf_daily, adjusted closes of QQQ, GLD, SPY, TLT, XLK, XLE; ext/index_daily ^IXIC and ^NDX; ext/french monthly
    market; gold from ext/long_history (Frankfurt fixing) and ext/futures_proxies
  period: development 2004-11-18 to 2018-12-31; locked 2019-01-02 to 2026-12-18; long sets 1971-08 to 2004-10, monthly
  data_read:
  - ext/etf_daily, QQQ, GLD, SPY, TLT, XLK, XLE, daily | 2004-11-18 to 2018-12-31 | development
  - ext/etf_daily, the same funds, daily | 2019-01-02 to 2026-12-18 | locked, read once
  - ext/index_daily ^IXIC and ^NDX, Frankfurt gold, GOLD futures, monthly | 1971-08-31 to 2004-10-31 | replication, read once
  - ext/french market and the same gold series, monthly | 1971-08-31 to 2004-10-31 | replication, read once
  result: 'Excess Sharpe, net, lag 1, average of twelve reset months: 0.68 (0.22 to 1.18) in development, 0.93 (0.34 to
    1.59) locked, 0.37 (0.01 to 0.73) Nasdaq and gold 1971 to 2004, 0.36 (0.00 to 0.69) market and gold. Minus the index:
    +0.12 (-0.27 to 0.43), +0.13 (-0.27 to 0.53), +0.06 (-0.29 to 0.43), -0.01 (-0.43 to 0.39). Return a year 10.1%
    against 11.3% for QQQ, 18.0% against 21.2%, 11.4% against 11.3%; largest loss -34% against -53%, -24% against -35%,
    -48% against -81%. At 1.3 times: 11.7% and 21.3% a year, largest loss -44% and -32%. Reset gain against never reset:
    +0.6, -0.7 (+0.2 against a book bought in 2019), +1.6 and +0.8 points a year. From 1975 the mix is behind the Nasdaq
    series (-0.13, -4.6 points a year).'
  headline:
    metric: excess Sharpe minus QQQ's (locked)
    value: 0.13
    lo: -0.27
    hi: 0.53
  benchmark: QQQ (the Nasdaq series or the market in the long sets); beside it SPY, GLD, QQQ with T-bills at equal
    volatility, the mix never reset, 60/40, XLK with XLE and GLD, tech_energy_barbell and rb_core
  verdict: 'Tier B (capped at B: not blind), unproven. Criterion 3 missed (alpha t 1.52 against QQQ, needed 2.0); 9 not
    shown (no blind re-implementation). B rests on the reader''s judgement of criterion 1 and on criterion 6 in its easy
    form (mean excess return t 2.0); read strictly it is C. No falsifier met.'
  failure_class: low_power
  locked_read: yes, once (23 Dec 2026), with both replication sets; not blind (public fund histories, QQQ and GLD read by
    earlier work)
  trials: 128
  reopen_if: 'No specific defect to repair. A second version (protocol A13, own pre-registration with this one as parent,
    one change at a time) could use a band reset, long Treasuries as a third leg, inverse-volatility weights or exposure
    1.5; none adds unread evidence. Better: the same rule on unread data (euros, another market) or the forward paper test.'
  notes: 'Answers the question whether the mix beat the Nasdaq-100: per unit of risk in sign only, in money no in the fund
    years. Its value is the smaller fall. The long lead comes from 1971 to 1979, gold''s repricing; 1980 to 2001 the mix
    was behind (0.15 against 0.45). Confirmatory p 0.065. 35 own trials; the count here is register rows. Deflated Sharpe
    0.97 on own trials, 0.00 on all trials of the programme. The reader recomputed development independently (exact); no
    blind re-implementation. US funds cannot be bought by EU retail clients; UCITS Nasdaq-100 fund and Xetra-Gold are the
    untested live route.'
  config: config/research/ndx_gold_mix.yaml
  links:
    prereg: docs/research/next-level/prereg/ndx_gold_mix.md
    result: docs/research/next-level/results/ndx_gold_mix/RESULT.md
    record: history/snapshots/local-2026-12-23/ndx_gold_mix
    doc: docs/research/lines/high_return/notes/hunt_simple_mixes.md
    code: scripts/nl/tests_ndx_gold_mix
  sources:
  - docs/research/next-level/results/ndx_gold_mix/RESULT.md
  - docs/research/next-level/results/ndx_gold_mix/result_locked.json
  - docs/research/next-level/results/ndx_gold_mix/result_replication.json
  - docs/research/next-level/results/ndx_gold_mix/result_tier.json
  - docs/research/next-level/prereg/ndx_gold_mix.md
  - docs/research/next-level/locked_reads.csv
  - docs/research/next-level/registry.csv
```

## (b) `config/audit_verdicts.yaml`, under `strategies:`

Advice **improve**: Tier B, a smaller fall than the Nasdaq-100 in every sample, and nothing falsified, so it is worth
watching; the work worth doing is unread data or the paper test, not tuning the weights on periods already read.

```yaml
  ndx_gold_mix: {verdict: improve, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: Tier B and unproven, with a much smaller worst fall than the Nasdaq-100 but a lower return in the fund years and a lead per unit of risk within chance, so it needs unread data or a paper test rather than tuning."}
```

## (c) `site/assets/strategy-notes.js`, inside `NOTES`

```js
  ndx_gold_mix: {
    summary: "Holds half Nasdaq-100 (QQQ) and half gold (GLD) and resets to 50/50 once a year. A simple mix tested on the owner's request.",
    steps: [
      "Target: 50% in each fund. It is set on the last trading day before the reset month and filled at the next close. Between resets the weights drift; dividends are reinvested.",
      "The result shown is the average of twelve books, one for each reset month. The reset at the turn of the year is one of them.",
      "Costs are 2 bp a side on the amount traded. No borrowing. A second version with 65% in each fund and a loan at the T-bill rate plus 2.5% was tested beside it.",
      "The same rule was run monthly from 1971 on the Nasdaq indices (without dividends) and on the whole US market, each with gold.",
    ],
    why: "Gold moves almost independently of growth stocks, so a mix falls less than either part, and selling the winner once a year can add a little return (Booth and Fama 1992).",
    risks: "In the fund years the mix earned less than the Nasdaq-100. Its lead per unit of risk is within chance and, before 2004, comes from the 1970s; from 1980 to 2001 it was behind. US-listed funds cannot be bought by EU retail clients.",
  },
```
