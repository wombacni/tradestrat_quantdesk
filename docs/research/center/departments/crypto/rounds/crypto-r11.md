# crypto-r11

Started 1 January 2027. Lead: `rc-lead`. Stage: bill done, dead by the head's line 1; waits for his word. Question of the head: at the weekend the twins of gold, euro, pound, Australian dollar, lira, real, rand and others trade on against USDT while the real market is shut. Does pressure in one pair open a gap that closes when the real market opens, and is the gap larger than what it costs to take it?

## What I change after the last feedback

- **The bill first, by one program that cannot print a return.** A check that cannot fail is not planned; the program is tried on made-up prices first (bounce only; a plain random walk; a gap put in by hand).
- **Known figures come in the first report:** whatever the desk or a source already knows on these data stands under "Sources read".
- **No rule is chosen after a good picture of the past** (round 10: two good halves of known years were worth nothing). The lines below are written before the first bar is opened.

## Sources read

Searched here (1 January 2027): `weekend`, `gold`, `stablecoin`, `USDT`, `premium`, `lira`, `fiat`, `twin`, `closed`, `bounce`, `currency gap`. Nearest: `co36` and `co03` (weekends of coins themselves), `co08` (dollar demand read from the price of USDT, dropped), `co21` (a mix), `ca_weekend_giveback` (share contracts, resting). Nothing on twins of money.

| Source | How much read | What it says |
|---|---|---|
| BIS Working Paper 1340, March 2026 (IMF WP 26/56 is the same work; imf.org is closed to us) | abstract page only | 2021 to 2025, four dollar coins, 27 currencies, 64 exchanges: price gaps against the currency market are "large and persistent", largest in emerging currencies; 1% more inflow widens them by 0.40%. Nothing on weekends on that page |
| CoinGecko, tokenised gold as a signal, 2026 | search excerpt | 16 weekends, January 2025 to March 2026: gold mostly opened on Monday **in the direction the token had already gone** |
| CoinDesk, 14 April 2024 | search excerpt | PAXG more than 20% above Friday's gold on a weekend of war news; gone within hours |
| bne IntelliNews on the lira, December 2021 | search excerpt | twin and bank rate one lira apart at a weekend, while the central bank stepped in: a street rate, not a gap |
| `cross_asset-r03` notes (share, metal and currency contracts of 2026) | our own notes | gold and euro: the weekend move mostly has the sign of the opening on Monday; middle size of the opening gap: euro 0.24%, gold 0.32%, yen 0.07%; gold's slope 0.77. So about a quarter of a gold move might come back: 0.08% |
| Dao, McGroarty, Urquhart 2016 (in the same notes) | abstract | large weekend gaps of the real currency market tend to turn in the week after; old, not replicated |
| Binance's fee for ordinary accounts | search excerpt of an announcement of October 2024; its pages are closed to us | 0.1% a side, a quarter less if paid in the exchange's own coin |

**What speaks against it.** (1) Most of what is known says the twin is right at the weekend: the real market comes to the twin. (2) The wall is thinner than the chain says: euro, pound, real and lira can be sent between banks and exchanges at the weekend by instant payment (from memory, not looked up); shut is only the market where a maker gets rid of his risk. He asks for a little more, not for anything. (3) The round trip of 0.2% and the spread is as large as a middle weekend move of a big currency. (4) Where the gaps are large (lira, real, rand) the real price itself jumps on weekends.

## What the real market's price is

The store holds no currency and no gold by minute or hour: `databento` is shares, `futures_ext` and `futures_proxies` daily closes, `fx_rates` the central bank's rate once a day. What there is: Kraken by the hour, 2020 to 2024, for EURUSD, GBPUSD, AUDUSD, USDTUSD and PAXGUSD, another exchange that is open at the weekend.
**Enough for the bill and for a trade:** both ends of the trade are trades in the twin itself, so the twin's Friday evening and Monday price decide what is earned. The real price is only needed to say why. Two checks beside it: the twin against the central bank's rate at its hour from Tuesday to Thursday (how close is it while the market is open?), and Binance against Kraken in the same weekend hour (is there a gap of one place at all?).

## The split of a weekend move (written 1 January 2027, 09:28 UTC, before any bar was opened)

Everything is turned to "dollar coins for one unit of the money", in logs. Price of a moment: middle between what hurried buyers and hurried sellers paid on average in the 30 minutes before it, both needed, so that bounce between bid and ask does not count as a move. Friday's price: the same over the last hour before 17:00 New York (daylight saving time by the calendar). **Gap** = price minus Friday's price.

- **(a) USDT itself:** the middle of the gaps of all *other* twins at that moment: all free currencies, gold, and the dollar coins USDC, BUSD and DAI. Not the dollar coins alone: on 11 March 2023 two of the three fell and USDT did not.
- **(b) News:** after (a), the middle of the *other* members of the group, if at least two trade: large money and gold (euro, pound, Australian dollar, PAXG); emerging (lira, real, rand, zloty, leu, Mexican peso, koruna, Colombian peso). This catches news for many. News about one country alone it cannot catch; two signs are written down for the later look: it comes at once (more than half of the own part within ten minutes) and it does not go with Bitcoin. Pressure of people who want in or out of coins builds up and goes with Bitcoin: dearer coins, dearer USDT in lira.
- **(c) Pressure in this pair:** what is left. Taking away the middle of others adds their own noise, so **the part one may act on** is the smaller of "gap minus (a)" and "gap minus (a) minus (b)", and nothing if they differ in sign.

## My reading of the lines of the bill (written before any bar was opened)

- **Round trip** = 0.2% fee and one whole spread, by pair, measured on Saturday and Sunday: buyers' mean price minus sellers' mean price within a minute, middle of all minutes with both. Beside it with 0.15% fee.
- **The gaps:** every full hour from Saturday 00:00 to Sunday 20:00 UTC, all weekends of the pair. "Upper fifth" = the value that one gap in five exceeds (not the mean of the fifth, which would be kinder).
- **Line 1:** that value above twice the round trip in at least four pairs of free money. Judged first on the whole gap: if that fails, dead without further words. Then on the part one may act on: if only this fails, I call it dead too and say that it is my stricter reading. BUSD pairs are the same twin and are not counted as further pairs.
- **Line 2:** at least 150 separate weekends. Counted are weekends with at least one hour in which at least one of the pairs that passed line 1 shows an actionable part above twice its round trip; the weekends merely on file stand beside it.
- **Shown, decides nothing:** by year; the largest hour of a weekend; the same hours from Tuesday evening to Thursday (market open); dollars a minute; share of half hours with too little trade; currencies under control apart. Gold: sizes only, no sign and no level.
- **Before the real bars:** made-up weekends with bounce alone must give gaps under a quarter of the spread in the middle; a gap put in by hand must come back with its size.

My odds before the bill: 1 in 12 that something is left after cost (the head: 1 in 8), 1 in 40 that it carries 25,000 dollars.

## Result of the bill (1 January 2027, 10:23 UTC; no return of a rule was computed)

**Dead at the bill, narrowly, by line 1.** At 0.1% a side only three of twelve pairs of free money have an upper fifth of gaps above twice the round trip: lira, Mexican peso, Colombian peso. Four were needed. Of the part one may act on, one pair passes (Colombian peso). Line 2 is met (171 separate weekends behind the three pairs, 27 behind the one). Notes [`bill`](../notes/crypto-r11_bill.txt), [`beside`](../notes/crypto-r11_beside.txt), [`after`](../notes/crypto-r11_after.txt), [`quality`](../notes/crypto-r11_quality.txt).

Basis points (0.01%); "fifth" = the size one hour in five exceeds; $ = dollars a minute at the weekend, middle and mean.

| Twin | Weekends | Spread | Round trip | Twice | Gap, middle | Gap, fifth | To act on, fifth | $ a minute |
|---|---|---|---|---|---|---|---|---|
| Euro | 259 | 0.9 | 20.9 | 41.9 | 8.9 | 22.9 | 17.7 | 6,622 / 17,587 |
| Pound | 179 | 7.4 | 27.4 | 54.8 | 8.9 | 32.1 | 26.9 | 806 / 7,463 |
| Australian dollar | 143 | 1.4 | 21.4 | 42.8 | 15.7 | 30.7 | 27.1 | 1,653 / 6,680 |
| Gold (PAXG) | 226 | 5.0 | 25.0 | 50.0 | 16.7 | 39.4 | 39.2 | 49 / 1,680 |
| **Lira** | 257 | 2.9 | 22.9 | 45.8 | 17.8 | **49.4** | 44.3 | 19,708 / 34,570 |
| Real | 220 | 1.9 | 21.9 | 43.9 | 19.0 | 40.0 | 34.8 | 2,037 / 5,354 |
| Rand | 109 | 5.5 | 25.5 | 50.9 | 19.4 | 43.5 | 37.3 | 0 / 114 |
| Zloty | 90 | 2.5 | 22.5 | 45.0 | 9.9 | 22.3 | 18.9 | 49 / 550 |
| Leu | 87 | 4.3 | 24.3 | 48.6 | 17.0 | 43.2 | 37.9 | 0 / 141 |
| **Mexican peso** | 38 | 7.7 | 27.7 | 55.4 | 24.2 | **58.6** | 53.5 | 25 / 272 |
| Koruna | 38 | 8.6 | 28.6 | 57.2 | 17.1 | 45.8 | 39.9 | 0 / 81 |
| **Colombian peso** | 30 | 7.2 | 27.2 | 54.3 | 30.3 | **66.2** | **70.9** | 52 / 198 |

Apart, under control: Argentine peso 88 weekends, fifth 87.7 (Tuesday to Thursday 160.7). Hryvnia only 20 weekends of 2020 in that run. The others were not loaded any more, see below.

**What the verdict hangs on: the fee.** With the fee paid in the exchange's own coin (0.075% a side) six pairs pass on the whole gap (lira, real, rand, leu, both pesos), four on the part to act on (lira, real, both pesos), with 221 separate weekends: then both lines would be met. The order fixed 0.1% because no page open to us says otherwise, so the word stays *dead*. Looked at after the figures, and why I would not open it on the cheaper fee:

1. **The years.** In 2022 no pair passes at 0.2% and one at 0.15%. Without 2021 the lira falls out at 0.2%, and at 0.15% only the two pesos pass on the part to act on. They have 38 and 30 weekends, all of 2024.
2. **The money.** The two pesos trade 25 and 52 dollars in the middle minute, 272 and 198 on average. Only lira, euro and real could carry a stake worth the trouble.
3. **How much must come back.** In the widest fifth of the hours the part to act on is on average 0.93% for the lira, 0.60% for the real, 0.81% for gold. To pay one round trip at 0.2%, 25, 36 and 31% of it must come back. The one outside figure we have, gold in 2026, says about 23%.
4. **No sign of a wall.** Binance and Kraken, both open, differ in the same hour by 12.4 (euro), 19.2 (pound), 11.9 (Australian dollar) and 11.6 (gold) at the weekend and by 10.8, 17.1, 11.1 and 11.2 from Tuesday to Thursday (middle; Kraken's bounce is in it). So for these four hardly any pressure of one place appears when the real market shuts. For lira, real and the rest there is no second place in the store.
5. **A weekend is the calm time.** Over as many hours from Tuesday evening to Thursday the gaps are about twice as large (euro 55 against 23, lira 82 against 49). That is news, not pressure, but a gap at the weekend is small beside it.

**Side finding:** the twin of the rand stands about 2.3% from the bank rate in the middle of the week, lira and real about 0.6%. The rand, and partly these two, are street rates; the charter counts them as free.

**Checks.** Made-up prices first, 7 tests: bounce alone opens no gap (under a quarter of the spread), a gap of 0.80% put in by hand comes back as 0.80%, USDT's own move and group news are taken away, later prices change nothing. Gaps again from closing prices alone: 23.7, 48.7, 40.1 against 22.9, 49.4, 40.0 (euro, lira, real). Not recomputed by a second agent. The spread is that of minutes in which both sides traded; in thin pairs the true one is wider, which is kind to the idea. The split is kind to it too: taking away the middle of others adds their noise.

**Not done, because the bill is dead:** weekday nights and holidays (point 6 of the order), the look itself, a plan, a skeptic. The load was stopped at 593 of 1,145 files: what was missing (other currencies under control, BUSD sisters) could not change the decision. No file of 2025 or later was touched, none refused.

## Ideas and decisions

One card, `cr_weekend_twins`. **My odds after the bill: 1 in 25** that something is left after cost (1 in 12 before, the head 1 in 8); 1 in 60 that it carries 25,000 dollars. Advice: reject the card and close the round.

## What the next round should do

Not this again with another anchor hour, a cheaper fee on the same years or only the pairs that passed. Reopen with a measured fee of 0.05% a side or less for lira or real, or a second place for these two that is open at the weekend. Returns on Monday are unread in all years.

## Feedback of the head

**Closed on 1 January 2027, 11:30 German time, at the bill.** The line was mine and stood before the first bar: four pairs, three came. I do not move it for a fee chosen afterwards.

- **Good:** the bill first, a program that cannot print a return, invented prices with bounce alone, the fee named as the hinge of the verdict and the cheaper one shown openly. Binance beside Kraken at the same hour is the best figure of the round: 0.124 against 0.108% for the euro. Where the chain says the wall should show, it hardly does.
- **Weak:** that comparison could have come first; it needs only Kraken's hours, which lay in the store, and one pair. Ask the cheapest question that can break the chain before the full bill.
- **What it does not say:** that weekend gaps stay open. Nobody looked.
- **Where next:** not here. The rand as a street rate (2.3% from the bank) is noted for anybody who uses these twins.
