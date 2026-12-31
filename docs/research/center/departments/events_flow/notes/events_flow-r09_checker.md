# events_flow-r09: recomputation from the page alone

Code: `scripts/research/center/events_flow/check_r09.py`. No later return computed, 2025 and 2026 not
opened, one fit. Own figures were saved before the quant's code, figures or notes were opened.
Fit months run to midnight 1 Aug 2024, last months to 1 Jan 2025.

## Own figures, then the quant's

| Fit / last months | Own | Quant |
|---|---|---|
| Coin-days (days 272 / 153, coins 17 / 24) | 2,534 / 2,148 | 2,535 / 2,151 |
| Two halves, plain; rest (all days) | 0.868; 0.789 | 0.868; 0.788 |
| Learner, coin left out (lines 0.5 / 0.4) | **0.238 / 0.245** | **0.228 / 0.293** |
| Crude formula, half-life 20 | 0.392 / 0.408 | 0.343 / 0.395 |
| Crude formula, half-life 60 | 0.314 / 0.423 | 0.330 / 0.446 |
| State measure (coin's level off first) | 0.363 / 0.274 | 0.312 / 0.291 |

**Verdict agrees: DEAD.** Both lines are missed; crude beats learner. Raw check of 3 coin-days: equal.

## Gaps and their causes

- Target: shares correlate 0.9999, buyers differ by 2 at most. The quant keeps an entry price over
  a full close, so a position that returns without an increase row (a break in the chain) counts at
  the old price; I drop it. 818 of 1.66 million position-midnights, 4 coin-days (OP).
- Scoring is the same: mine on the quant's guesses and crude columns gives its figures within 0.003.
- Crude: definition. Quant: value traded, daily closes, 250 days, today's volume left out. Mine:
  coin volume, hourly, 10 half-lives, today in.
- Learner: guesses correlate 0.87; rests by day 0.80 and 0.73; daily scores 0.76 and 0.69. The 0.99
  aim is not reached. 29 of 47 inputs correlate 0.99 or more; 18 differ by definition (up-share,
  swing, highs and lows, crude, history needed). The quant also takes the day's mean off the return
  ranks before the teaching line, which fits the score better than my pooled line. The gap is not
  split among these: that needs further fits.

## Readings the page leaves open (mine; the quant's differ where named above)

- Entry: dollar size and execution price; a decrease leaves it; an unseen earlier part takes the
  first increase's price. Ranks for "rest": among the coins judged that day.
- Teaching line with intercept and teaching weights; day mean and line without the left-out coin.
  No early stopping, seeds 0 to 4. Rank among perpetuals with a close that day and 28 days before.
- Swing: daily log returns. Highs, lows: hourly. Ledger starts at the first day's mean price.
- **"Share of the last 28 and 90 days that closed higher":** quant counts past closes above today's
  close, I counted up days (correlation -0.4 and -0.3). No later data in it. The page should say.

## Leaks and faults (`r09_state.py`, `r09_inputs.py`, `r09_learn.py`)

- No leak found. Teaching mean and line use only the rows handed in, so nothing of the left-out
  coin's people enters. A row after midnight 1 Aug 2024 stops the fit. Inputs are trailing windows
  and ranks within one day. The one full-period number is each market's power of ten (a unit).
- Page: "8 of them never in the fit" is 7; one of the 8 teaches with 20 to 39 buyers. The quant's
  own file beside the run says 7.
