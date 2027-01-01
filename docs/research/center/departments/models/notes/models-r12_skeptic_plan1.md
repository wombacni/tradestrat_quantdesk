# models-r12: the skeptic on the plan of the breaking question (1 January 2027)

No funding, gap or price of any coin was looked at. Programs: `scripts/research/center/models/skeptic/r12_{groups,band,words,zero_kinds,door_break}.py`. Marks: **C** computed by me (counts, volume, file structure, or invented funding), **R** read, **S** suspected or from memory.

## The skeptic

### Must, before the look

**1. The answer is four fifths a comparison of two groups, and the groups are not alike.**
- C: 82% of the spread of the reward lies between payers and non-payers. One point of funding that the two groups differ by for any other reason moves b by 0.08; five points move it by 0.4, which is the distance from "a part" to either end.
- C: the group of zeros changes under the quarters. 17 coins in 2021Q1, 66 in 2024Q4; 21 of its 75 coins are jokes, 0 of them on the list in early 2021 and 21 at the end of 2024. Middle daily trade: nine payers 144 million dollars, jokes 162, old coins with a chain of their own 89, applications 37. Middle age: 892 days against 199, 813 and 531.
- C: if the payers share a level of their own (scatter 5 points, invented), the stated error stays 0.17 while the true scatter is 0.44, and the range misses the truth in 40 to 44 of 100 cases instead of 5.
- What else differs (S): new coins are sold short by receivers of airdrops and early investors, which pushes funding down; jokes draw borrowed buying, which pushes it up; lockers of ATOM, TIA, SOL, INJ and DOT got airdrops on top of the reward, so the true reward is higher than the table says and b comes out too high; BNB holders are paid by the exchange's own programmes.
- **Repair:** (a) main comparison = coins with a chain of their own that pay nobody (BTC BCH BSV LTC DOGE ETC ETHW ZEC XMR XRP XLM KAS KDA RVN SC DGB XVG AR: 9 to 15 a quarter). It costs almost nothing: scatter of b 0.23 instead of 0.21 (C). All zeros become a line beside it. (b) One placebo line, fixed now: the three sorts of zeros (own chain, joke, application) against each other, no reward in it. If two sorts differ by 5 points a year or more, zeros differ by as much as the whole effect, and the word is "cannot be told" whatever b says. (c) The line with a yes/no for "pays" beside the reward stands next to the answer, not under "beside it". Its error is 0.37 to 0.46 (C), so it will rarely decide; then the within-coin look carries the question, and the plan should say so now.

**2. Full pricing in the gap reads as "a part".**
- C: invented market close to the published facts (47% of payments at the fixed part, median gap -0.021%; its mean funding of 10% is lower than the published 15 to 19%). A reward passed **fully** into the gap gives a funding slope of 0.53; passed by half 0.28; passed not at all 0.01. The slope is roughly the share of payments outside the band times what the market passes on. By quarter, full pricing gives 0.44 to 0.70. For funding to fall by the whole reward the gap has to fall by nearly **twice** the reward.
- C: a reward of 10% a year is 0.009% a payment; the band is 0.10% wide.
- So b answers "what does the hedger lose?" and is right for that. It does not answer "does anybody price the reward?" (link 2). True full pricing would be reported as "a part is taken out", half pricing as "nothing" or "cannot be told".
- **Repair, smallest:** keep b, and tie its words to the money only ("the hedger loses all / a part / nothing"). Give link 2 its own slope: the mean gap in per cent **a year** (per payment x 1,095; section 7 now sets a gap in per cent against a reward in per cent a year, so its slope would be a thousand times too small) on the same reward, with the same table of words. Print the share of payments off the fixed part beside both. In the invented market the slope of the gap returns 0.01, 0.52, 0.98 for 0, half, 1.

**3. The words leave holes, and fire too seldom when true.**
- No word for a narrow range wholly below 0 (payers have *higher* funding, which the nine known means and ether against bitcoin already hint at) or wholly above 1. C: 5 to 6 of 100 cases each in a clean world, 22 of 100 if the payers share a level. They would fall under "anything wider", which is false: they are not wide. The five ranges do not overlap.
- C, on the real list of coins with nine payers: "nothing" is said in 66 of 100 cases when nothing is true, "all" in 70 when all is true, "a part" in 50 when half is true; "a part" is also said in 5 to 6 of 100 when the truth is 0 or 1. Section 7 says "none and all are told apart always". That is so for excluding the *opposite* end, not for the words.
- **Repair:** add "payers pay more" (range below 0) and "more than the reward" (range above 1), both with the sentence "another difference between the groups is at work; no statement on link 3". Write the chances above into section 7 in place of 72 and 100. Say beside the word which of 0, 0.5 and 1 is refused.

**4. There are seven payers with a source, not nine.** R: `ml_staking_rates.yaml` and the rates note: DOT and KSM have no node; KAVA's rule before 2022 is unread; ETH starts in September 2022. C: with seven, "nothing" and "all" are said in 53 to 54 of 100 cases when true, "a part" in 30. **Repair:** state the figures for seven; if DOT and KSM are not found, decide before the look whether it runs.

**5. The price table gives closed quarters away.** C, on an invented table: the last price of one learning quarter and the first of the next give the exact return of every closed quarter between two learning quarters (five of five stretches, to four digits). A plain `pct_change` or rolling mean over the rows does it unasked. `hours()` returns levels (`r12_door.py`, `hours`). It does not matter for funding, it does from link 4 on. **Repair:** before any price is opened, the door divides perpetual and spot of a coin by one and the same number, the coin's first spot price in that quarter, and puts an empty row between quarters. Gaps and returns inside a quarter stay exact. Add a test that a return across quarters is empty.

**6. Missing funding stands as zero.** `build_funding` starts from a table of zeros (`tables.py`, `np.zeros`, `place(..., 0.0)`). C: ICP, a payer, was on the list from July 2021 to June 2022 and has **no funding file** for these four quarters; TLM and BNX likewise (11 coin-quarters in all). By the code their funding reads 0% a year in the hottest time. **Repair:** a coin-quarter counts only if the number of non-zero payments fits its interval (at least 95 of 100); the rest is empty, not zero. Older tests that used these three coins' funding should be told.

### Should

**7. Four-hour contracts.** C: none of the exact payers ever paid every four hours; of the zeros 26% in 2024Q1 and 45% in 2024Q4, of the other payers 12 to 34%. R (search summary of Binance's notice of 18 September 2025; page closed to us): the division by 8/N came only then, which corrects the formula in the sources note. If so, a 4-hour contract paid the part outside the band **twice** as often for the same gap before that day: 120% against 61% a year at a gap of 0.10% (C). Its fixed payment is 0.005%, not 0.01% (S), so "payments at exactly the fixed part" counts none of them. The interval is shortened *because* funding was extreme, so do not hold it equal. **Repair:** read the interval from the payment times; fixed part = 0.01% x hours/8; one more line with 8-hour coin-quarters only.

**8. Errors.** C: even in the clean world the stated error is 0.17 and the true scatter 0.21; the range misses in 10 to 12 of 100 cases, not 5. Nine paying coins are few for errors counted by coin. **Repair:** a second range by dealing the paths of reward out anew among the payers (and payers among all coins), 2,000 times; the wider one counts.

**9. Trade held equal.** Trade rises with demand for borrowed money, which is what funding measures. **Repair:** logarithm of the usual trade of the quarter *before*, and the line without it. Quarters as yes/no columns in one regression, not means taken off funding alone; coins enter and leave.

**10. Ether's event is misdated.** Locking ether has paid since 1 December 2020 (S, well known); September 2022 changed rate and printing and came with the fork, for which the short paid heavily (R, S7). So it is no clean start of a reward. **Repair:** strike it as a start; clean starts are HBAR (2022), STRK (26 November 2024, press summary) and Celestia only from its listing, so without a before.

**11. Error in the reward: small with zeros, large without.** C: wrong by 10% of the rate b shrinks by 1%, by 20% 4%, by 30% 9%. Among payers alone 6, 20 and 36%. A *common* error does more: gross instead of net rates (fee about a tenth) make a full pass-through read 0.9. **Repair:** use the rate after the usual fee, or say that "all" means 0.9.

**12. The rate is partly made by what is asked.** Rate = printing divided by the locked share; where a coin is hot, fewer lock, the rate rises and funding rises. C: if a coin hotter by one scatter pays a fifth more, b is 0.07 to 0.08 too low: small. Among payers alone probably worse (S). **Repair:** one line with printing by the rule (share held at the coin's mean) instead of the rate.

### Notes

- 13. "One look" is about 17 numbers: the answer, four lines, eight quarters, gap, share, and what is added here. Count them so against the 60.
- 14. "Without BNB" does nothing: BNB has no rate and is not in the answer.
- 15. 45 days on the list drops coins that die early in a quarter (LUNA, 2022Q2, C). It has no rate, so nothing is lost here; for link 4 it would flatter.
- 16. The gap from hourly last trades is not Binance's premium (bid and ask against an index of several exchanges). Fine for a mean, not for deciding whether a single payment lay in the band: use the payment itself. 50 perpetuals, some of them zeros (BSV, KAS, ETHW, MYRO), have no spot pair here and no gap.
- 17. `pairs()` takes the first spot row where an asset has several; for STRAX, CVC, KEY, QUICK, VIDT that is the coin before its swap.

## The lists in `r12_classes.py`

**Wrong by the file's own definition (must move to unclear, or start at the date):**

| Coin | Stands as | Why |
|---|---|---|
| BTTC | zero | own chain with paid delegation, rates near 6 to 7% quoted (search summary; start about December 2021) |
| SAND | zero | 500,000 SAND a week to lockers on Polygon from February 2022; ended by June 2025 (search summary) |
| SHIB | zero | "bury" since 2021, paid in a second coin until September 2023 (search summary) |
| STRK | pays | only since 26 November 2024; before that nobody was paid |
| HBAR | pays | paid from a treasury, and only from 2022 (S); zero before |
| XEM | pays | nothing is printed, only fees |
| ONT | pays | pays a second coin; VET and NEO were left out for just that |
| DASH, NU, NKN, RUNE | pays | pay for running a machine, not for locking a coin |

**Doubtful, from memory only (should go to unclear unless a page says otherwise):** zeros LRC, MEME, BONK (2024), MASK, CYBER, GMT, BABYDOGE (holders paid from a fee on sales), SLP (prints much, pays no locker), JTO (late 2024); payers BNB (no new coins), ANKR, OMNI, KLAY, WAVES. Doubtful zeros are 16% of the zero rows (C). Payers without a rate do no harm, they fall out. Wrong zeros do: they pull b towards nothing. The remark "errors make the two groups look more alike" is right for that kind.

## The door

- Held: no lot, no funding; the mask at midnight is right, also for the payment stamped 00:00; 2025 is not in the tables.
- Broken: prices across quarters (fault 5).
- By hand only: a file edited to all sixteen quarters opens all sixteen (C); only the test notices. `r12_halves.py` takes any 40 hex digits as "commit". `_raw` gives the whole table, and nothing stops a program that loads `funding.npy` itself. **Repair (should):** `learning()` checks that the file equals `draw(seed)`; the draw asks git that the commit exists and holds the program; a test that no `r12_*` program names `funding.npy`, `close.npy` or the loader of `crypto_base`.
- Trade of closed quarters is open by plan. It says when a coin was hot, hence something about the height of funding, not about payers against others. Accepted.
- **What is really unseen:** the height of funding in all sixteen quarters is known to this desk (`coin_premia`, section 5). Left alone is only how it lies across rewards. A good result of the hedge as a whole on the other half is therefore weak evidence; only the part that comes from the reward is new.

## If the answer is one of the ends

**"All taken out", a believer still tries:** the calm quarters, where funding sits at the fixed part and cannot take anything out; entering only when the perpetual stands above the coin; coins with a long lock and no tradable token; airdrops to lockers, which no rate table shows; dated futures. The first three are open to the data of this round, so "the hedge is dead" is too strong: say "dead as a steady holding of all payers".

**"Nothing taken out", an opponent says:** then nobody trades on the reward, or the band hides it (fault 2); it is the old carry plus a reward on which the coin's own fall is not the question but the money tied twice is; with seven living coins the failures are missing; the intercept, not b, decides whether it beats bills, and the plain trade lost there. b = 0 is no profit.

**Could an outcome make us drop it?** Yes: "all" with the placebo quiet. In the clean world that word comes in 53 to 70 of 100 cases if true. So the look can decide, if the comparison holds.

**Stands with these limits:** faults 1 to 4 and 6 repaired before the look, fault 5 before any price is opened.
