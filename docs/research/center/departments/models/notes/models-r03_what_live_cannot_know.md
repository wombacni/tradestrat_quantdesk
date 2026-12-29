# models-r03: what the tables of the read knew and a live run cannot

29 December 2026, from the code of the rule (`week_rank_v2`), for the depot's builder. *Large, small* are my judgement, not measured, unless a figure stands there.

| What | In the read | Live | Weight |
|---|---|---|---|
| **End of a coin** | "never trades again" is known from the end of the tables: closed in the first hour after the last trade, at triple cost | known only when silence has lasted. Say after how many hours the depot closes, and at which price | matters for shorts; 5 days of silence start a new coin in the tables |
| **Jump** (more than threefold after a pause of an hour or more) | the coin ends before the pause, a new one begins | seen when trading resumes; the position has been held through it. The read booked such jumps once more in a second run | rare, large when it happens |
| **Holes** (20 or more contracts without a bar, trading on spot) | filled, because they trade again later | the depot cannot tell a hole from an end while it lasts | rare |
| **Fill** | no trade in the bar that starts an hour after the decision: the part is not entered in that coin | known only after the hour; the size of the others must not be reckoned anew | small |
| **Funding** | true rates, from monthly files | the month's file comes on the 1st of the next month. Until then the rates must come from elsewhere; a zero is wrong, for the inputs and for the money | large if missed: five inputs and the short side's income |
| **Half-spread** | 30 days of 5-minute bars to the row before the fill | the same, once the day's file is there | none, if the 5-minute files are loaded |
| **Positioning** (open interest, ratios) | day files, held for a while when missing | a day behind | small |
| **Time of the decision** | reckoned with the bar that ends at the decision | the archive comes a day later, up to 11:17 UTC. The decision is made after its fill was already past | none for the figure, but **the forecasts are not stored before the outcome.** Store them the moment they are made, with the time |
| **Files corrected later** | read as corrected | read as first published | unknown; the look compares the picks |
| **Which coins exist** | the list of 25 December 2026: the exchange's shares and metals taken out by hand | new listings need the archive's list and the same rules (`config/crypto_archive.yaml`); a new product the rules miss gets in | grows with time |
| **Coins with 5-minute values** | chosen with the volume of all years | only by the volume so far | small: eligibility is decided day by day |
| **Equal scores** | drawn in one call on one table of all decisions | another table draws otherwise | small: one coin at the edge of a fifth |
| **Number of coins** | never below 29 | below 20 nothing is opened, parts run out | the count fell from 90 to 40 in a year (median) |

**Not in the read and not in the depot either:** the exchange closes at its mark price and earlier when margins are raised; contracts that may only be reduced before a delisting; the smallest order. At 10,000 dollars about half of the orders lie below it.
