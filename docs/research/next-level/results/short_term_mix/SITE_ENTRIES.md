# short_term_mix: site entries (entered by the reader, 23 December 2026)

## config/audit_verdicts.yaml

```yaml
  short_term_mix: {verdict: retire, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: Tier C, the score of four short-term signals did not rank S&P 500 stocks since 2019 and its book earned less than holding them all equally."}
```

## site/assets/strategy-notes.js, inside NOTES

```js
  short_term_mix: {
    summary: "S&P 500 stocks ranked on one score of four short-term signals, bought in the top tenth and held until they leave the top half.",
    steps: [
      "Each month end: rank on one-month reversal against the industry (results days taken out), the industry's last month, the same calendar month of past years, and low own risk.",
      "Buy the top tenth of the average rank; keep a stock while it stays in the top half.",
      "Equal weights, filled at the next close and reset each month; 5 bp a side.",
      "Compared with the equal weight of all eligible stocks, SPY, each signal alone and a book replaced in full each month.",
      "The parts are also read on published portfolios, US and other developed markets.",
      "Full result: docs/research/next-level/results/short_term_mix/RESULT.md.",
    ],
    why: "Small, nearly unrelated short-term signals can add up, and a holding band saves trading (Blitz, Hanauer and others).",
    risks: "Much trading around calm stocks without a shown ranking among large US stocks. The published result is long and short together, on a wider world universe. Not a blind test.",
  },
```

Record: `history/snapshots/local-2026-12-23/short_term_mix/`, verdict lags_benchmark, stage retired. Knowledge-base
entry `short_term_mix`.
