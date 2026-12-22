# trend_restart: open questions for the main session, each with a proposal

Nothing has been run beyond counts. Rule on these before the freeze.

1. **Early stop.** The team rules give a falsified candidate its locked read and replication anyway. The two sets here are the last unread futures data. *Proposal:* if falsifier 1 or 3 is met in development, stop: Tier C, locked and replication stay unread for a better idea.
2. **Is it worth freezing the whole programme, or only question 1?** *Proposal:* freeze the file as it is, but run in two steps: first D, the plain trend benchmark and the placebo in development (the eight cells, X5, nothing else). The other extras run only if falsifiers 1 and 3 are not met.
3. **Falsifiers in point values.** With no effect at all, each has about an even chance to pass, all three together perhaps one in seven. *Proposal:* keep, as in the other files; the alpha hurdle of t = 3 and criterion 6 do the real work.
4. **Trigger: short average or strong day?** The evidence for the average is weak and indirect, for the strong day there is none. The owner's idea is the strong day. *Proposal:* average in the headline, strong day as X1. The counts show that it hardly matters.
5. **Long trend: 12-month return or 10-month average?** *Proposal:* 12-month return, one definition, no cell. The average would often switch off during a deep correction, which is the case the owner means.
6. **Level series.** Chained same-contract returns, not quoted prices. For oil this gives another high (October) than the quoted WTI (April). *Proposal:* accept: only this series is free of roll jumps and equals what a holder earned.
7. **Swing high before the low.** In 40% of the signals the last confirmed swing high lies before the low, so the "break" is above a bounce of the decline. The brief says "last confirmed swing high of the correction". *Proposal:* keep. To ask for a high after the low would be another pattern (higher low, then break) and would drop 40% of the signals and move others.
8. **Depth.** 5 and 8 daily deviations are ordinary. Oil now is at 10. *Proposal:* keep the grid; show D also for the third of cases with the deepest correction, as a description without a verdict.
9. **Split at the end of 2012.** `xa_trend` showed that trend earned almost nothing in these markets after mid-2013, so criterion 5 will probably fail for any trend rule. *Proposal:* keep and say so. Another split chosen now would be chosen to avoid a known weak period.
10. **Early years at double cost** because the cost table is of today. *Proposal:* accept.
11. **Fresh markets are half share indices.** *Proposal:* show D per asset class and once with each class weighted equally, as information. The verdict stays on the plain mean.
12. **Where futures and funds disagree.** *Proposal:* a positive futures result with a negative fund result is Tier B at most (condition `funds_positive`).
13. **The looks of 22 December.** Registered as 16 rows (two series, two sizes of move, four conditions, three horizons in one row), without a Sharpe ratio. The brief does not state the exact number of combinations or the source of the Brent series. *Please confirm or correct with a later row.* They count as trials of this candidate.
14. **Number of trials.** 8 cells, 7 extras with 8 cells each, X6 with 3 lines, benchmark, 16 looks: about 85, plus the placebo as one. *Proposal:* use the number actually registered.
15. **Multiple testing table.** *Proposal:* add to the second table (`tech_momentum`, `risk_layer`, `pairs_vecm`), joint figure beside it.
16. **Bench and dates.** The rule runs on each market's own sessions, the bench on one calendar. *Proposal:* signals on own dates; portfolio on all weekdays on which any market of the set has a price; an order fills at the market's next own close. Before 1982 there is no SP500 file, so the usual reference calendar cannot serve.
17. **SUGAR_WHITE** has tenfold price errors from 1989 to 1994. No earlier test used it. *Proposal:* one line in the data sheet `futures_proxies.md`, by whoever owns it.
18. **`registry.csv` is also changed on the branch `research/technical`.** Both only append, so a merge conflict is certain and harmless: keep both blocks.
