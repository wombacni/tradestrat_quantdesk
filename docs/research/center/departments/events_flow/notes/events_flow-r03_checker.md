# events_flow-r03: independent recomputation of form A (rc-checker)

Code `scripts/research/center/events_flow/check_deal_pins.py`, written from the plan and `signals()`. No day after 2009.
Daily series: store, `nl_results/center/ef_deal_pins_check/`.

## Readings where the plan is open (chosen before seeing the quant's work)
"Company" for the block: the line, as `signals()` does. "At most five sessions": t+1 to t+5, none off the exchanges. No
place or cash on the first trading day: gone. Sales before purchases of one close, cash and place free at once. "A third":
1/3. Newey and West without a small-sample factor. "Every takeover at the last price": paid and terms-unknown at 0, the rest
strict. Calm shares: ranks with the pin, sum of the two rank gaps, no jump t-74 to t, held to the pin's booking session.

## Own figures, saved 2026-12-30 14:35 CET, before opening the quant's
997 pins, 673 places; 0.372% a month over bills (error 0.233, Sharpe 0.48); double cost 0.336% (0.43); intercept 0.368%
(0.153); 100,000 became 214,761; largest loss -14.33%; takeovers at the last price 0.325%; believed to 30% / reason_v1 / all
endings at 0: 0.319 / 0.336 / 0.348%; 2002 to 2009 0.322%; 17 neighbours 0.501% (10/15/20 sessions 0.678/0.519/0.310);
calm, pin less calm a case: 0.07% (all), 0.17% (placed).

## Comparison, saved 2026-12-30 14:48 CET
**Verdict: agrees, once one point the plan leaves open is read the quant's way.** Signals 997 and the same list; the gain of
all 651 cases placed in both is equal to 1e-6. Cause of the gap: a sale at the 250th session. Mine frees place and money at
that close, the quant at the next session. Switched (`next_day=True`, added after the comparison), the two daily series are
equal: correlation 1.000000, largest gap 9e-16.

| Form A | Quant | Own, quant's reading | Own, first reading |
|---|---|---|---|
| Places filled | 679 | 679 | 673 (22 only mine, 28 only theirs) |
| Mean over bills / Sharpe | 0.420% / 0.55 | 0.420% / 0.55 | 0.372% / 0.48 |
| Daily / monthly correlation with the quant | - | 1.000 / 1.000 | 0.985 / 0.987 |
| Double cost | 0.384% | 0.384% | 0.336% |
| Intercept / its error | 0.416% / 0.151 | 0.416% / 0.149 | 0.368% / 0.153 |
| End of 100,000 / largest loss | 229,177 / -13.1% | 229,177 / -13.1% | 214,761 / -14.3% |
| Every takeover at the last price | 0.375% | 0.375% | 0.325% |
| 2002 to 2009 | 0.397% | 0.397% | 0.322% |
| Mean of 17 neighbours | 0.534% | 0.534% | 0.501% |
| Pin less calm a case, all 994 | 0.01% | 0.07% | 0.07% |
| Pin less calm a case, placed | 0.30% | 0.34% | 0.17% |

**Causes of the other gaps**
- Error of the intercept: the quant multiplies by n/(n-k), I do not. The plan names neither.
- Single neighbours with "a third": 1/3 (mine) against 0.333 (quant), up to 0.024 a month, e.g. 0.676 against 0.652. A few
  signals (at most 5 of a setting, none at the headline) sit on a boundary of float width, up to 0.009.
- Calm, all signals, 0.07 to 0.01; the difference after each switch: calm share held to the pin's last close, not booking day
  (0.10), idle money in bills and not at zero (0.00), 75 returns on file asked (0.01), five chosen first and then those
  that cannot be bought dropped (0.015, printed 0.01; 17 pins with fewer than five). All four are open in the plan.
  Placed: 0.34 to 0.30 by the same steps. The error is about 0.6, so nothing follows either way.
- Side line `sharadar_reason_v1`: 0.436 with the 5% limit (quant), 0.384 without (mine). Both reproduced; plan open.
- "Last price paid": the quant zeroes takeovers only; the config's table `last_price` zeroes every ending (mine 0.398%
  under the quant's sale reading).

**Who is right.** Neither departs from the plan's text. The quant's reading is the better one: written down before the run,
more careful, and it gives the plan's own 679 places (point 11). But no rule in the plan fixes it, and **the headline moves
by 0.05 points a month and 0.07 in Sharpe ratio on it**, only through which cases find a place (first come first served).
Read it as 0.37 to 0.42. All five drop conditions hold and 0.75 is missed under both readings.

**Plan unclear** also in: "company" against line (no case, 0 pins affected); "at most five sessions" (no case bought later).
**Sources.** 60 held cases against `clean/stocks.parquet`: return, price and dollars agree to 1e-7. Both runs use the same
panel, so a fault of the panel or of the vendor would be in both.
