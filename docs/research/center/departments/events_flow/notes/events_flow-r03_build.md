# events_flow-r03: how the screen was built

30 December 2026, quant. Program `scripts/research/center/events_flow/deal_pins.py`, tests `deal_pins_test.py`, settings `config/research/ef_deal_pins.yaml`. **Everything down to "The run" was written before any return was computed.**

## Readings chosen before the run

1. **Purchase.** A session counts as "trading" if somebody traded and the share is on an exchange (data sheet: no purchase off the exchanges). Looked at: t+1 to t+5, then dropped. An order that finds no place on the day it can be bought is dropped; it does not wait. On one day the older signal goes first, then the larger median of dollars.
2. **Place and money of a sale** at the 250th session are free from the next session, as after an ending (the more careful reading; the skeptic counted places the same way). No trade on that day: the next session with trade.
3. **Purchase at the last price on file** is allowed (nobody knew it was the last) and gets the booked ending; the number of such cases is printed.
4. **Endings.** Headline: strict table, payment to 5% either way, exactly 5% is inside. "To 30%" is the strict table as on file. `sharadar_reason_v1` keeps the 5% limit, so that one thing changes at a time. "Last price paid" sets takeovers to zero and leaves all other endings on the strict table (sentence of point 5).
5. **The end of the data.** Lines still trading on 31 December 2009, or whose ending would be booked in 2010, stand open at their last close.
6. **On invested money:** each day the return of the positions weighted by value, less that day's costs (cost of a purchase falls on the first day held); compounded over the days of a month with a position; mean over months.
7. **Pairs.** Loan on the value of the short at the close before, a 252nd of 0.5% a day. Second line: the bill rate on the proceeds at the sale instead of nothing, the loan paid as before, which is "bills less 0.5%". Both legs need a trade on the day of purchase. Target and partner with the same last close: the target ends, and a payment above the partner's close still counts against us. Invested share: what the pair is worth, not the sum of both legs.
8. **Form C.** "A company once": of two signals of one company within 250 sessions the first counts, placed or not; on one day the pin. *Alive* as in `r03_count2.py`: out for good once a tenth below its best close since the signal. "Once in 20 sessions" counts from the last second stake wanted, not from falls alone, for they get nothing (the count's code let them block). A second stake is wanted only for a pin the book holds at that close.
9. **Calm shares.** 75 returns on file; the pin is ranked with them; a share that does not trade on the pin's day of purchase is left out of the five. If it ends before the pin its money lies in bills. Run in the places of form A for the same units, and case by case with an error by month of purchase.
10. **Rule of `ev01`:** 60 returns before the jump on file and "no new jump" kept as in form A; closes of d to d+3 measured on total returns, as for the pins.
11. **Without the ten best:** the ten with the largest part of the account keep their place and earn bills; nobody else moves up.
12. **All pins at equal stakes:** one over the number held, so fully invested; bills on days without a pin.
13. **Error and t** are of the 132 monthly means, plain; the lines use Newey and West. The Sharpe ratio's interval is drawn from blocks of three months.
14. **Neighbours** use 0.333 for the third, as the count did.

## Tests

45 on made-up shares, all green: every case of point 13, among them an altered future (prices, dollars, marks, `primary`, endings: signals of A, B and `ev01`, joint falls and the three books to that day unchanged), the loader refusing 2010, a market without gain (result = minus the costs) and one with 3% planted in the payment (comes out within a tenth of its size). The whole report was run once on a made-up market, so that it cannot stop half way.

## The counts, found again (`deal_pins.py count`)

997 pins, 326 pairs, 401 falls of which 90 together in 31 weeks, 1999 to 2009: each as planned. With the data cut at the end of 2004 the pins and pairs to then are the same. 3,019 sessions, the same as in French's table; no gap inside a line, every line that stops has its ending on file, on the day of its last price.

**Known before the run, bills:** French's daily table gives them rounded to a whole basis point a day. Against his monthly table that is +0.003% a month over the eleven years (+0.001% from 2002), so nothing for the headline; in single years more: 1999 +0.04, 2002 +0.08, 2003 -0.09 (bills 0.0% instead of 1.0% a year). The plan names the daily table; it stays, single years are read with this in mind.

## The run

Once, 30 December 2026, about a minute; print in [`final_print`](events_flow-r03_final_print.txt), daily series and case tables in the store, `nl_results/center/ef_deal_pins/`. Nothing in program or settings was changed after it.

**No fault of the code found.** Checked afterwards, no variant:
- All 994 bought pins of form A computed again from the panel alone (own few lines): every gain equal.
- 679 pins placed, as the skeptic counted.
- One placed pin holds a price that came back the next day (+203%, -69%); its whole gain is 1.1%, so it adds nothing to the mean. *Corrected by the lead after the skeptic: it lies across a month end and does add to the swing; carried flat t is 2.30 instead of 1.84 and the Sharpe ratio 0.69 instead of 0.55.* One was bought at its last price on file.
- Eight of the ten best cases are no takeovers (sold after 250 sessions or still open), and so are all ten worst; one is a removal booked at -100%.
- The two worst pairs lost 6.5 and 2.2 times their stake: false partners that rose sixfold and doubled over 250 sessions, by many days of at most 26%, no bad print. A number of shares that never changes has no floor on the short side.

**To know when reading the print.** Bills of 2003 and 2009 stand at 0.0% by rounding (above): "over bills" is about 0.06 points a month too high in 2003. "Signals" of form C counts pins, pairs and wanted second stakes together. In the taken-over table "gain" is after costs, "sum of the account" adds up parts of the account over eleven years without compounding.
