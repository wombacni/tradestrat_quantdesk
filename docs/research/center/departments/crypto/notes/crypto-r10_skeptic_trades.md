# crypto-r10, the skeptic on the single trades, before the run (31 December 2026)

Question: what would count as SERVED that in life would not have been? [C] tried on made-up trades, [R] read, [S] suspected. No real trade opened, no served share computed.
"t" = `scripts/research/center/crypto/r10_trades.py`. **The counting of a served order holds. Three mends, all in line (c) and its sale gap.**

## MEND BEFORE THE RUN (the program breaks the words of the request)
1. **Line (c): the served share does nothing to lone falls.** [C] t:114-125. An event keeps its full weight `q` when its winner is hardly ever served. Made-up lone events, half +8%, half -5%, losers all served:
   winners served in 100, 50, 30 of 100 give 1.35, 1.35, 1.35% in the program; thinning the lots gives 1.35, -0.84, -2.15%. The words put the shares on all fills. The error flatters whenever winners are served less often than losers.
   Mend: drop fills from each lot by chance with these shares (fixed seed), then `r.per_event`; show the old number beside it. The table behind "1 of 3" (`r10_after.py`, lines 103 to 106) has the same fault: 2.97, 1.97, 1.24% are too high (by how much: not computed). Line (b) stays as fixed, but say so.
2. **A fill whose sale bar differs from the store stays in the sale gap.** [C] t:132, 140. The request: such a fill "is named and left out". The program looks at `hour_agrees` only and prints counts, no names. Made-up: one bad bar in ten turned a gap of -6% into +3.6%.
   Mend: gap only from fills with `sale_agrees`; name every fill left out, for either reason.
3. **A coin nobody buys for 15 minutes vanishes from the gap.** [C] t:71-74, 132: no such trade gives an empty value, and the mean skips it. Mend: print how many (ended contracts apart); if there is one, say that the gap is too kind.

## ADD ONE COLUMN, since it runs once (changes no line)
4. **The price on arrival against our price.** [R] Binance futures refuse a buy above mark price x an upper factor (example in the documents: 1.15; it differs by contract). A bid that arrives far above a fallen price can be refused, yet counts as served.
   [C] A price 30% under the bid on arrival counts as real. A post-only order is refused there in any case: the order must be a plain limit order. Print the count and how far below.

## SAY BESIDE THE RESULT
5. **Line (a) can hardly fail, and holding it is little news.** [S] The bars are made from the same trades, and a fill in the look already needs a low 0.5% under the bid and 100,000 dollars in the bar. So a high share shows that the bars were read rightly, not that our order was there. Do not write "the fills are real"; write "trades went through the price".
6. **What trades never show:** an order refused or delayed at the full hour, an old bid not cancelled, a sale not taken. The pause test sees only a full stop of all drawn contracts; on 22 February 2021 trades ran while customers could not open or close (Binance's notice). In lone hours the "standstill" is the quiet of one coin.
7. **Five seconds is a guess.** Give the number served within 60 seconds of arrival: these hang on it. **Served before the fill bar** [C] counts as real with the look's result, though the sale would then come up to 55 minutes earlier: give the number. Both follow from the saved table, no second run.
8. The other way round: real orders are also filled by falls of under 0.5% below the bid, which the look leaves out (125 and 181 touches). The draw cannot speak about them.

## HOLDS
- **Queue** [R]: a seller cannot trade under our price while our order stands; 1,000 dollars would do, 10,000 is strict. Trades at our price count nothing. **Side** [R]: buyer is maker = a seller hit a resting buyer; read rightly.
- **Forced closings** [R]: forced orders that go through the book are true sales into bids. Insurance fund and deleveraging trades are not in aggregated trades by Binance's documents (written for the interface; for the files [S]).
- **Grid** [C]: prices are kept in full precision; a step guessed too coarse puts the order lower, so it is stricter. **Aggregated trades** [R]: same price and side within 100 ms; nothing against 5 seconds. **Times** [R]: milliseconds, start and end of the order right.

**Verdict: stands with these limits; run after mends 1 to 3.**
