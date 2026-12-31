# crypto-r10, the skeptic on plan and program (31 December 2026, before any result)

[C] computed (counts, dollars, made-up data; no price after a fill, nothing of 2025 or 2026). [R] read. [S] suspected. "r10" = `scripts/research/center/crypto/r10_look.py`. No look-ahead found. The order's fixed points are not attacked. 16 tests pass.

## MUST MEND before the run (worst first; neither changes a fill or a dead line)

1. **Half 2 is not tied to the program of half 1.** [R] r10:479-484, 502; `frozen` r10:371-384. Half 2 accepts any commit that holds the files as they are now.
   So program, settings or tests can be changed after half 1, committed and run. `look1.json` keeps no commit and no checksums. The input sums are printed, never compared.
   The plan says "with the same program". Size: all of the trust in half 2.
   Mend: store commit, sha of program, settings and tests, and input sums in `look1.json`; half 2 refuses if any differs.
2. **The printed stress figure is half of what can happen.** [C] r10:451-455 puts the worst hour on half the account and prints "another 40%: -20%".
   One lot holds all 25 places at once: in every one of 500 draws in 2021-22; median 24 in 2023-24 (25 in 36% of draws). In the largest hour a lot catches 19 and 21 fills.
   Mend: keep the ordered half; add the whole account (worst hour x 100%, another 40% down = -40%).

## SHOULD SAY in the plan

3. **The figure is not the money.** [C] r10:161-170; plan, "The figure". Shares for 2021-22 / 2023-24:
   | events | weight in the figure | share of one lot's fills |
   |---|---|---|
   | 1 to 3 market fills | 31% / 35% | 4% / 5% |
   | over 50 market fills | 27% / 31% | 79% / 86% |

   So "passed" can stand beside a losing account, and "dead" beside a winning one. "What a player of this lot meets" is wrong: he is paid by the fill.
   Mend: print the lot's mean net per fill next to the figure. If its sign differs, say so in the first line.
4. **The power counts line 1 only** (lesson 50). [C, made-up values on the real lot weights, 8% swing] Chance to pass both halves:
   | true mean | line 1 (the plan) | lines 1 and 2, even tails | lines 1 and 2, long right tail |
   |---|---|---|---|
   | 1.5% | 47% | 29% | 14% |
   | 2.0% | 69% | 51% | 38% |

   Line 3 comes on top. So "hangs on five events" is no proof of luck: a true 2% often fails there. Say it in the words.
5. **2021 can carry half 1.** [C] 2021 has 72% of the weight and 79% of one lot's fills; 2022 has 11 events. The line stays.
   Words for a pass: give 2022 alone in the same sentence; if it is under 1%, say "carried by 2021".
6. **19 May 2021 is a standstill the flag does not see.** [C] 250 of 1,725 market fills lie between 11:00 and 13:59 UTC that day. Bitcoin bars trade, so `still` is silent.
   [R, press, not the exchange] Binance futures had faults from about 12:40 to 15:00 (cryptoslate.com, fortune.com).
   [S] Resting bids were probably served; new bids at 13:00 and 14:00 may not have been taken; most sales fall after 15:00. It is one event of about 40.
   Mend: name it; show the figure without fills of 12:00 to 14:59; take these hours into the step on single trades.
7. **Line 3 is a low bar.** [R] r10:217-234. Raw returns, no beta. Small coins usually rebound more than Bitcoin after a crash [S].
   Passing it does not show that the thrown-away coin was the one to buy. Say so.
8. **The bills are missing from the program.** [R] The order (point 6) and the plan ask for them; r10:447-449 prints none. Put 0.05%, 2%, 5%, 5% in the text or the output.
9. **The two parts are before cost and do not add up to the figure.** [R] r10:226, 432. "From that close to the sale" is also the simple rule "buy after the fall":
   without cost it looks better than it can be traded. Say "before cost".
10. **The years are not unseen.** [R] 2021 to 2024 were read by many coin tests, and the crashes that fill them are common knowledge. A pass is a check, not a test.
11. Small. [R] r10:277: if lines 2 and 3 both fail, the words drop Bitcoin. [C] A Bitcoin bar without a trade at a fill would turn line 3 into "Bitcoin did as well"
    (the figure becomes nan). On the real fills there is none, so nothing happens now.

## CHECKED AND SOUND (attacks that failed)

- **Times** [R]: bar i starts at i x 5 minutes in the desk's table, the added files and spot; the funding rows fit. Reference is the bar ending H-5; the bid starts at H.
- **Lot** [R, tests]: uses only volume and price to the reference bar; a ticket for every contract; a held one gets none; never over 25; freed only after the sale.
- **Events** [R]: made from all fill hours. They touch neither fills nor the lot.
- **Crowd and spot split** [R]: known at the end of the fill bar.
- **Fill conditions** [C]: standstill 0, contract stood still 0, thin bar 1 and 0. They cannot select. Mere touches (125, 181) are left out: against the rule.
- **Missing contracts** [C]: none that could be drawn is missing from table plus 29 added. No hour with hourly dollars and no five-minute bar; 9 contract-hours differ by over 5%.
  The SETTLED copies share no traded bar with their plain names.
- **Standstills** [C]: of 8 bars where over 20% of live contracts stopped, 6 are flagged; the other 2 are the known holes of 2022. A hole can make no fill.
- **Ended contracts** [R]: total loss (LUNA, ANC, one event). Late sales: none.
- **Selling** [C]: 25 places are 25 coins of 1,000 dollars each. The sale bar is under 10,000 dollars in 0.5% of cases at most. 1% extra in crowds is a fair guess [S].
- **Line 2** [R]: taking out the five largest sums is the hardest choice for a test of the sign.
- **Path** [C]: `describe` and `report` run through on made-up prices. No test calls them.

**Verdict: stands with these limits** (mend 1 and 2 first).
