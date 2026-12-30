# cross_asset-r04: definitions for the recount (preferred shares of one issuer)

Written for a second person who has not seen the first person's code. Source: `ext/sharadar/clean/{tickers,stocks,actions}.parquet`. No day after 31 Dec 2021 is read; **the gap is described to 31 Dec 2018 only**; no signal, no return of a rule.

1. **Lines.** Rows of `tickers` with table `stocks` and a category that contains "Preferred" (domestic, ADR, Canadian). Issuer = the CIK in `secfilings`; lines without one are out. At least 63 days of prices.
2. **Dividends.** `actions`, action `dividend`, amount a share as paid. Two sets: (F) only what is on file; (R) the table `r04_dividends.parquet` in the scratch folder (on file, plus found by the price's falls, plus filled holes).
3. **On the list at the close of day t**, all known at that close:
   price as traded (`closeunadj`) from 10 to 35 dollars; middle of dollars traded (`close` x `volume`) over the last 63 sessions, at least 21, not under 100,000; the last dividend at most 100 calendar days ago (so at least one was paid);
   dividends steady: leave out the first one ever, take the middle of all others so far (if there is only one, that one); more than 2% away from it: none may be if there are fewer than four of them, one if there are four or more.
4. **Usable issuer on day t:** two or more of its lines on the list. Counted from 2015 on.
5. **Value of a line:** running sum of ln((price as traded + dividend of the day) / price as traded of the day before). A dividend belongs to the first session on or after its date.
6. **Gap of two sisters:** difference of their values. For h in 1, 2, 3, 5, 10, 21, 42, 63, 126, 250 sessions (rows both lines share): square of the change over h, cut at 50% before squaring, taken where both lines are on the list at both ends; 1 Jan 2015 to 31 Dec 2018; a pair needs 40 such days. Sum over all pairs of an issuer, divide by the number: one figure an issuer and h. Reported: the root of the middle issuer's figure, in %.
7. **The same with the middle of the day's range,** (high + low) / 2 scaled to the price as traded, instead of the last price (dividends as before).

First person's figures, to be compared only after own ones stand: `cross_asset-r04_list.txt`, `cross_asset-r04_cost2.txt`, `cross_asset-r04_repair.txt`.
