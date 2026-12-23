# reversal_lowturn: site entries (entered by the reader, 23 December 2026)

## config/audit_verdicts.yaml

```yaml
  reversal_lowturn: {verdict: retire, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: Tier C, buying last month's losers among quiet large stocks did not beat holding those quiet stocks since 2019 at double cost, and the signal barely ranked them."}
```

## site/assets/strategy-notes.js, inside NOTES

```js
  reversal_lowturn: {
    summary: "S&P 500 stocks that traded little and fell most against their industry last month, with the days around results filings left out.",
    steps: [
      "Each month end: take the stocks with the lowest share turnover over three months, one fifth and two fifths of them.",
      "Score each on its last month's return against its industry, minus its move around a results filing; buy the weakest fifth.",
      "Equal weights, filled at the next close and renewed each month; 5 bp a side.",
      "Compared with the equal weight of the same quiet stocks, all eligible stocks, a plain reversal book and SPY.",
      "Large-loser portfolios of French and of Open Source Asset Pricing are read beside it.",
      "Full result: docs/research/next-level/results/reversal_lowturn/RESULT.md.",
    ],
    why: "Forced sellers push a quiet stock below its value and the price comes back slowly (Dai, Medhat, Novy-Marx, Rizova).",
    risks: "Much trading for no shown edge over the quiet stocks themselves. The published effect for quiet stocks is mostly long and short together, on all listed stocks. Not a blind test.",
  },
```

Record: `history/snapshots/local-2026-12-23/reversal_lowturn/`, verdict lags_benchmark, stage retired. Knowledge-base
entry `reversal_lowturn`.
