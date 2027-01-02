# momentum-r13: the outside reader

2 January 2027, a fresh `rc-skeptic`. No mean after a signal was computed, no year from 2022 (coins 2025) opened. [C] = I computed it, [R] = I read it, [A] = abstract only, [H] = hint from a search summary, [S] = I suspect it. My recount: scratch `mo13/reader/recount.py`; it prints only swings of books of OTHER companies dealt by lot (four books).

## The skeptic, worst first

1. **Rights: "no file" is wrong.** The card says "Open, no file", the table lets row 1 fall at "data". An open data set exists: [Zenodo 18054892](https://zenodo.org/records/18054892), one file of 370 kB, for Verdu, Carchano and Ruiz 2025 (2,583 capital increases, 27 countries [A]). Its column list [R] names, for each issue, **ARR, "net return of the arbitrage strategy"**, country, period, issue price over price, share of new shares, in the main index or not. I read the column list only, not the data.
   *Changes:* the nearest thing to the card's own question can be asked in an hour. *Limits:* no spreads, no size in euros, no exact day, and "net" and "arbitrage" (is the share sold short?) are not explained there. *Settle:* read how ARR is built first, then the figures, in a round that may read returns.
2. **Silence: the count is not the source's rule.** Hong and Li call everybody silent who does not sell in the third year's month, 67% of their cases [R]. `r13_silence_count.py` (lines 93 to 101, 147) also throws out whoever sold in the ten months before or filed nothing for 200 days. That keeps **8,332 of 51,893** person-months without a sale, 16% [C]. The card then puts the source's size (3.2%) on this other, smaller group.
   With the source's rule [C]: 29,910 company-months instead of 4,507, about 500 companies held instead of 80, swing by lot **1.6% a year instead of 4.2**. After 0.6 of cost the full size is seen in 95 to 100 of 100, half of it in 27 to 53 (card: 30 to 58, and 8 to 12); the lower figures are for a swing half as large again. A small account cannot hold 500; it would draw some 80 by lot and swing about 4% again, so this helps the test and not the depot.
   *Changes:* "few cases" falls as the reason; 2009 to 2021 can decide the source's rule at full size. *Settle:* choose one definition and give its own count and its own size.
3. **Silence: it cannot pass the bar even if all of it is true.** 3.2 less 0.6 is 2.6 points a year, before any fading since 2013; the order asks for 4. This is the sentence that decides the card, and it is not on it.
4. **Silence: "old factor" is the wrong reason.** The source's 0.26% a month is measured against shares of like size, value and past year; with the momentum factor taken out it is larger, 0.44% [R]. Past losers do not come back within three months as a rule; the tilt costs, it does not flatter [S]. A book matched on the past year by lot swings 4.9%, not 4.2 [C].
5. **Silence: a printed result of the other sign is missing.** Gao, Ma, Ng and Wu, Management Science 2022 [[A](https://ideas.repec.org/a/inm/ormnsc/v68y2022i7p4835-4857.html)]: shares whose insiders are silent do **worse** than those whose insiders sell, because insiders keep still before bad news. Silence there is any silence, not a broken habit, but it turns link 2 round.
6. **Bitcoin: our own page points the other way, and the card does not say so.** `crypto_other.md` line 442 is 13 bp a day (26 to 1, t 2.0); the lead's own sums make that 23.7% a year on two dollars, ratio 1.17, six years to see it (`r13_sums.txt`, block B). The card prints only 0.37 and 59 years. The two do not exclude each other: three years picked after the fact, the 20 busiest coins, a lower end near zero. Both belong on the card.
7. **Property funds: the charts are read rightly, but they are bent against the buyer.** The source takes off a 5% entry charge, which a buyer on the exchange does not pay as such, and the yearly fees once more, though the fund's value is already after fees (text before formula 3.1 [R]). Early buyers are shown some 10 to 13 points too low [S: 5 plus 0.9 a year for 6 to 9 years].

## Card by card

**mo_rights_for_sale: stands weakly.** My odds 1 in 20.
- Memory: only row 39 of `cross_asset-r08`; `cf08` (closed-end funds) is another thing. No earlier test.
- Outside: Verdu and others 2025 find such gaps, weaker or absent in index members [A]; Spain 2024: largest where trading is thin or no short is possible [A]; Imtech 2014, 807% [A]. So it lives where a small account also pays most.
- **Block C does not follow from the paper.** It gives every case a 15% gap (Finland, 1995 to 2002). In the large sample a right stood under the bound on 17% of days, and buying and paying in gained on 12% of days, 5% after cost (pages 22 and 23 [R]): on 19 of 20 days there was nothing after cost. The paper takes the whole spread, block C half. "+31%" and "+43% a year" rest on 60 such cases a year, which no source gives: strike them.
- The card says "so the share was too dear"; the paper says it "may be less accurate to say" the rights were too cheap, from equal weights and a 10% level. Poitras: 360 of 413 is 87%; his 91% fits 376, so his text contradicts itself.
- Strongest argument: on the card (the share falls afterwards). It should stand first: without a short sale this is a three-week bet on a company in need.

**mo_insider_silence: dead for the bar of 4 points; stands weakly as an evening's look.** My odds 1 in 40 for 4 points, 1 in 6 for a true lead over like shares.
- Memory: "only purchases were ever asked" is wrong. Discovery D1 ranked shares by insiders' **sales** of 90 days over market value, 2016 to 2018 (`masters-r08_table.csv` lines 2926 to 2929: +31 bp a month for the largest sellers, t 1.0). Not silence, but a neighbour.
- Look-ahead: none found. Late forms count as silence until they arrive, 0.2% of cases [C].
- Smaller faults [C]: 309 "silent" people had already sold in the first days of the next month and were known to have; 10% sell in the next month after all; in 47% of silent company-months another officer or director of the company sold ("alone" looks only at people with the habit). Double counting of joint filers is small, 1.19 people a company-month.
- Lot books: fair in dollars traded, but the note in the code promises "same industry group" and the code does not do it (line 229).
- The card quotes the size-weighted six months (nothing) and leaves out three months: 0.56% a month, t 2.1, for long and short together. It also mixes counts: 286 to 839 are all cases, 79 held are only the liquid ones that are alone. After a rise, alone and liquid, I get 66 a year, not 90; 15 held is right.
- Kim and others: the price had already risen before the plans ended [R]; the card leaves that out. I did not find the +4.5% (t 2.8) in the text file; it must come from a table, name the page.

**mo_bitcoin_against_the_many: dead.** Rejection is right. My odds 1 in 10 for 4 points a year over bills, 1 in 15 for a ratio of 0.75.
- Memory: `cr_dilution`, `ca_float_growth`, and short books in `coin_neutral` and `cr_new_perp_short`. Never as one trade.
- Outside: no live record found; a published backtest holds the opposite side, long other coins against Bitcoin [H].
- **The step to means is right in kind, soft in size.** Bitcoin's swing of 65% and the link of 0.75 are assumed. With 55 to 75% and 0.65 to 0.85 the gap is 14 to 27 points, the ratio 0.22 to 0.62 and the years 21 to 162 [C]. Write "about 20 points, several decades", not "59 years".
- "272 coins are worth 2.4" says how little the names help, not how long one must wait; the ratio does that.
- Strongest argument: on the card, one bet on two dollars. Missing: funding to 2024 is in the store, and could pay or cost a short several points a year.

**mo_property_fund_discount: dead as a test.** Rejection is right, one reason is too strong. My odds 1 in 6.
- Memory: nothing found. Outside: consumer bodies advise against buying, an exchange comment calls it a long wait [H]; nobody shows a buyer's record.
- Charts: minus 10 to minus 70% holds for purchases to the middle of 2010; by the end of 2010 DEGI International stood at plus 10 to 20 and KanAm near zero. "Won up to 28%" is the line without any further fall in value; for the three funds not yet wound up (CS, KanAm, SEB) a fall of the rest by 50% leaves 2012 to 2014 at zero or below.
- **"The same stage as now" is a guess.** The source says discounts were largest in 2012 to 2014 (26.7% in the mean, up to 60%), when buyers won. Today's 12 to 56% look more like those years than like 2008. What made buyers win was the size of the discount, not the calendar [S].
- Stronger argument, not on the card: distressed funds lost 4.5% of appraised value a year in the mean [R, chapter 4]. Three years of that are 13%, not the 10% of the middle sum.

## In general

(a) **Too fast: row 1,** see point 1. Second, row 2 for "few cases", see point 2. Row 4 is fairly judged: the program `r12_w3_hurry.py` is written and was never run, one evening. Its error (1.6 bp) assumes that the day after a large move swings only 0.4 of it; at twice that, a tenth of the move is still seen in currencies, a twentieth is not [C].
(b) **"No card deserves a long round now" is right.** But "none" is too little: the rights file deserves a short one, an hour for the method and the published figures, with the stop fixed first: issues of index members and of large companies, mean net return under 1% a case, and the card is closed.
(c) **Missing:** claims left over from takeovers and companies being wound up (contingent value rights, liquidation trusts). Funds may not keep them and sell. No hit in the memory. I expect it to fall at data and few cases, 1 in 40 [S]. Tenders under 100 shares are already in `ml_wall_list`.
(d) **Too firm in the table:** row 1 "data"; row 2 "few cases and old factor"; row 3 "20 points apart, not 33"; row 5 "the same stage as now"; row 8 "gone when public". Rows 15, 16, 17 and 19 rest on search summaries and say so; row 12's "evidence points the other way" is Nasdaq 1999 to 2002.
   **The count line is wrong** [C]. By the last column: cost 4, known day 1, bound twice 1, few cases 6 (not 7), loan 1 (not 2), gone 0 as first reason (not 1), old factor 2, no size or direction 3 (not 2), data 2 (not named).

## Sites

osuva.uwasa.fi answers a download with a bot check: for `CLOSED_SITES.md`; a page came, no thesis was read, nothing more was asked. Its terms were not looked for. roderic.uv.es gave no robots.txt: not cleared. Open: ideas.repec.org outside /cgi-bin/ (no terms looked for), zenodo.org/records (terms read, non-military use).

**stands with these limits:** the round's "no yes" holds; rows 1 and 2 and the count line must be mended before hand-in.
