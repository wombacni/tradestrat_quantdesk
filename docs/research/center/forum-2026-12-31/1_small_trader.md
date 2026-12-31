# 1. The small trader

You keep asking *which coin goes up*. With a small purse I never knew. I asked: *who is in such a hurry that he sells to me at a silly price, and why is nobody bigger standing there?* Because the place is too small, too new or too tedious.

I made one count tonight on the desk's five-minute bars (326 coins with spot and perpetual on Binance, 2020 to 2024, nothing later). **It counts gaps; no gain was computed.**

## Method 1: Bids hung on an outside price

**Idea.** I leave buy orders far below the market in some 200 small contracts, each hung on the price of the *same coin in another market*: when the coin itself falls, my bid moves down with it. It is filled only when one market falls out of step with the other, which is somebody's forced sale and not news; I sell when the two are together again, minutes later. A few fills a day are worth nothing to a big desk, and in the bad minute the computers step back.

**The count.** A case: the contract's low is at least 3% under the lowest spot price of the 15 minutes around it, after their usual difference; a new case only after six quiet hours.

| | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| Perpetual under spot, cases | 105 | 532 | 87 | 325 | 462 |
| on so many days | 49 | 57 | 38 | 98 | 66 |
| at most 20 a day taken | 105 | 260 | 87 | 272 | 257 |
| Spot under perpetual, cases | 198 | 542 | 167 | 149 | 396 |

The gaps had not died out by 2024. But 30% of the perpetual cases fall on five days.

**What is different.** `ef_resting_bid` (shares) hung its bid on the last close, so every true fall filled it: expected gain zero. `ca_night_bids` had three events. `ef_close_limit` could not tell a push from a fall; here the second market tells. `cr_fall_goes_on` acted after the fall.

**25,000 dollars.** 25 stakes of 1,000. My guess: of the 3%, half comes back while I hold, less 0.3% for costs: 1.2% a fill. With 257 fills that is about 3,100 dollars, **12% in a year like 2024, 4% in one like 2022; at half, 6 and 2%**. Spot adds little, because each waiting order there locks its money. On perpetuals 200 bids can wait on a small margin, but a program must pull the rest once 25 are filled, or I hold borrowed positions on the worst day of the year.
Worst: 20 fills that fall another 10% cost 8%; one coin to zero 4%; a failed exchange everything lying there.

**Experiment for one evening.** Take the 3% cases of 2021 to 2024: buy at the limit, sell at the close 5, 15 and 60 minutes later, hurried costs. Fixed beforehand, dead if
- the middle fill earns under 0.4%; or
- nothing is left when **every fill of the five wildest days counts as a loss of 10%** (on those days the exchange answers "busy" and I can neither pull nor sell); or
- buying *spot* at the same minute earns as much: then the fall did the work, not the gap.

**Against it.** A five-minute bar does not know which low came first. My bid follows a price that arrives late, and in the only minutes that count it hangs too high: somebody with a faster line picks me off, and the 3% was never 3%. Only trades by the second settle that. If the evening's figure is good, distrust it here first.

## Method 2: The age of a market as the clock

**Idea.** Every new market is sloppy in its first months: wide prices, a one-sided crowd, few professionals. So do not ask "does this trade work?" but "**up to what age of a market does it work?**", and do the same dull trades (hold both sides of one thing where prices differ, collect what the crowd pays) always in the *youngest* markets, moving on when they grow up. The impatient newcomer pays; the big fund stays away because the place is small and might vanish.

**What is different.** The desk has met this and filed it as death. Binance against Bybit: 10.8% in 2021, then 0.7, 0.5, 4.1 (`x_coin_venues`). Hyperliquid against Binance: a ceiling, knowing the future, of 43, 27, 20, 13% by half-year (`cr_two_venues`). Each was judged on calendar years at one place. **Fading is the pattern, not the refutation.** I found no entry that puts openings side by side with *age* across the top. `cr_new_perp_short` bet on the price of a new coin, not on the sloppiness of a market.

The 3% cases (perpetual under spot) per 1,000 coin-days, coins in their first 90 days in the table against older ones:

| | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| young | 12.2 | 25.4 | 4.2 | 13.9 | 7.0 |
| older | 3.8 | 11.8 | 1.7 | 4.2 | 5.1 |

Two to three times as many until 2023, 1.4 times in 2024, and on the spot side nothing any more (4.0 against 4.5). A new *coin* on a grown-up exchange is hardly a new market now. A new *exchange* may be.

**25,000 dollars.** Half lies at a grown-up exchange as the other side, half in three to five young ones. Say the trades pay 10% on all money (what `cr_two_venues` reckoned for early 2024; 18% for late 2023), and one young place in ten fails in a year (**my guess**; of 40 early Bitcoin exchanges 18 closed, Moore and Christin 2013, search summary). Then 10 less 5 is **5% a year; at half the gain, zero**. Worst: one place shuts, minus 10 to 17%, and the other leg stands naked.

**Experiment for one evening.** One table, no return: the price and funding gap to Binance **after the cost of a 1,000-dollar order**, by month since opening, for Hyperliquid (`cr_hl_state` holds the cost of a real order), Bybit's contracts, Binance's dated futures and USDC contracts. Where that cost is not held, the row stays empty. Dead if fewer than three rows can be filled, or if months 1 to 6 are not at least twice months 13 to 18 in all but one.

**Against it.** There are perhaps ten openings in ten years, and I remember the ones that lived. The places that died with their customers' money left no price files, so the table leans to the sunny side and cannot cure it. And today farmers with programs arrive in week one.

## Method 3: Ten thousand tiny tickets drawn by lot

**Idea.** I learned by putting tiny orders everywhere and writing down what became of each. Let a program do so on paper against live prices: each minute it draws by lot small contracts, a side, a distance, a waiting time and an exit, and records the fill and the price afterwards. After a month the ledger says **where patience is paid**, by whoever crosses a wide spread in a thin market, and nobody needed an idea first.

**What is different.** You are short of years because a case lasts a week. Here it lasts minutes, I make as many as I like, and the lot chooses them, not my taste. The first month chooses, **a second month of fresh tickets judges**, then the money follows the last four weeks' ledger: a rule that adapts itself. `crypto-r06` measured patience for *one ranking's* orders at the best price (4.5 against 6.6 bp). Albers and others (arXiv 2502.18625, abstract and summary read) sent real tiny orders: likely fills are followed by bad prices. But that was Bitcoin, the last place I would stand.

**25,000 dollars.** 40 round trips a day of 1,000 dollars at 5 bp after fees are 20 dollars a day, 29% a year; **at half, 15%**, *if* a paid corner exists. I give that one chance in six; otherwise it earns nothing. Worst: several coins collapse into my bids, minus 15% (guess).

**Experiment for one evening.** Ask first whether a month *can* decide. On the 126 coin-days with every trade (`cr_binance_trades`), draw 60,000 tickets, call one filled only if the price trades *through* it, and print **the scatter only, the mean taken off**, by day. Dead if 30 days cannot show 5 bp in 80 of 100 cases, because all fills of a day are really one bet. Only if it lives: one look at the mean, in twelve cells fixed beforehand.

**Against it.** A paper order stands in no queue and moves nobody. The last word needs real money, which is excluded. And the corner that pays best is probably the one where five dollars trade a day.

## My order

1. **Method 1.** The cases exist, one evening can kill it, the payer has a face.
2. **Method 3.** Least likely to earn, most useful: it makes cases instead of waiting for them.
3. **Method 2.** The way I actually lived, and the hardest to prove.

**Tonight:** the experiment of Method 1.

*Notes.* Count: `crypto_base/dev`, `um_5` and `spot_5`; usual difference = the lower of the ratio two bars before and its six-hour median (the higher for the spot side). Perpetual side at other depths: 2% 2,982 cases, 5% 624, 10% 169. I have seen how often, not how well. Not recomputed by a second person.
