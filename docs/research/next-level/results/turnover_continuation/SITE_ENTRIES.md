# turnover_continuation: site entries (entered by the reader, 23 December 2026)

## config/audit_verdicts.yaml

```yaml
  turnover_continuation: {verdict: retire, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: Tier C, buying last month's winners among heavily traded large stocks did not beat holding those heavily traded stocks since 2019, and last month's return ranked them no better than it ranked quiet stocks."}
```

## site/assets/strategy-notes.js, inside NOTES

```js
  turnover_continuation: {
    summary: "S&P 500 stocks that traded heavily last month and rose the most: a test of whether their move continues.",
    steps: [
      "Each month end: take the stocks with the highest share turnover over one month, one fifth and two fifths of them.",
      "Buy the fifth of each group with the highest return over the last month.",
      "Equal weights, filled at the next close and renewed each month; 5 bp a side.",
      "Compared with the equal weight of the same heavily traded stocks, the same sort without the turnover cut, momentum and SPY.",
      "French's portfolio of large past winners is read beside it (no turnover cut).",
      "Full result: docs/research/next-level/results/turnover_continuation/RESULT.md.",
    ],
    why: "Heavy trading marks disagreement about real information, so prices underreact and the move goes on (Medhat, Schmeling).",
    risks: "The whole book is replaced about monthly, in volatile names, with no shown edge over holding them all. Only the paper's abstract was read. Not a blind test.",
  },
```

Record: `history/snapshots/local-2026-12-23/turnover_continuation/`, verdict lags_benchmark, stage retired.
Knowledge-base entry `turnover_continuation`.
