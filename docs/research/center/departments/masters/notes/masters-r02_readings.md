# masters-r02: places in the plan ma_gmx_follow that can be read two ways

Checker, before the freeze. Plan, settings and data sheet read; no program of the department opened; no gain of any account or book computed; no file of 2025 or 2026. "Move": how far the choice could change a figure that decides.

| No | Place | Readings possible | I take | Move |
|---|---|---|---|---|
| 1 | 2.9 markets.csv | the file is not in the repository or beside the data | cannot be programmed: write it and freeze it with the plan (market, contract, factor, renames MATIC/POL, RNDR/RENDER and later ones, the 5 unknown markets) | much |
| 2 | 3.3 "for this account alone with a stake of 1" | (a) 1 per position; (b) 1 for the account, split into its places; with or without the 25,000 cap and the 100-dollar rule (literal: 100 dollars blocks every order) | (b), no cap, no order minimum | much |
| 3 | 2.5 places inside score and y | places of the choice month for the whole look-back; places as of each past month; none | places of the month being scored or chosen, applied to the whole look-back | some |
| 4 | 2.5 "followed trades of the 183 days" | follower's entries (after same-bar, halving) or account's openings; with or without places left out before; "open" counts the new one; none in window | follower's entries with unlimited places, opened in the window; count of open ones (also older) including the new; median rounded up; none: 1 place | some |
| 5 | 2.5 places change month to month | old positions occupy new places or not; account may exceed 1,250 | old ones occupy; new one needs free place and account stakes in use within 1,250 | little |
| 6 | 2.5/2.6 several entries on one bar (9.8% of openings share account and bar) | order by block, size, score rank | exits first; then by block, then score rank, then market address | some |
| 7 | 2.5, 2.6 left out (no place, no room, no bar) | entered later when room frees, or never | never, until the account has closed it | some |
| 8 | 2.6 "stakes in use" | entry stakes or marked value; positions of earlier months count | entry stakes; all open ones count | little |
| 9 | 2.2 several rows of one group in one block (1,210 cases, 104 with both kinds) | file order (a text id); net per block; increases first. A decrease first is floored and leaves a ghost position | increases before decreases, then evaluate after the block | little |
| 10 | 2.2 running sum | plan: running sum. Data sheet: take sizeInUsd. 2,979 full closes leave the sum at 1 dollar or more (position never closes) | sizeInUsd after the block; if the plan keeps the sum, say so (two collaterals are then one position) | little |
| 11 | 2.1/2.3 "bar ends" | end = open + 300 s, or close_time (…299.999) | open + 300 s; end >= block time + 60 | little |
| 12 | 2.4 "below half of its largest" | largest since the account opened or since our entry; dollars of the chain | since the account opened; strictly below; checked after each block | little |
| 13 | 2.4 re-entry | only halving is named; 30-day exit and 1.9 stop not named | no re-entry after any exit until the account has closed | some |
| 14 | 2.4 30 days | from account's block, entry bar; calendar | 720 h after the entry bar's end, filled at that bar | little |
| 15 | 2.4 increase again after halving, before our exit fill | cancel or keep the exit | exit stands | little |
| 16 | 2.8 short at 1.9 | filled at that same close or with delay | that close, costs as usual | little |
| 17 | 2.9 "no bar" | flat zero-volume bars after delisting (MATIC last trade 4 Sep, bars to 11 Sep; RNDR 16 to 30 Jul 2024) count or not; exit with no bar | bars after the last trade are no bars; a held position closes at the last traded close. No inner gaps seen | little |
| 18 | 2.7 net orders | net in coins (stake / entry) or in stake dollars; threshold in current value | coins; order = target - held, valued at the close; P&L from held coins | some |
| 19 | 2.7 100-dollar rule | checked only on bars with an event, or every bar as prices move; with many places a stake is under 100 | every bar; below 100 waits, target zero always traded | some |
| 20 | 6 positions opened before 1 January, netted book | net orders and the 100-dollar rule cannot be split by position | cannot be programmed as written. Proposal: old positions keep places and room; the read book's P&L and weights are built from new ones only | some |
| 21 | 6 usual weights of January "look back into December" | December weights include the development positions, the January book does not | follow the sentence: December as held | little |
| 22 | costs, funding price | mark price (not held) or bar close; stamps carry up to 15 ms; 4 h and 8 h contracts | stamp rounded to the minute; close of the bar ending there; position held before that bar's orders; every stamp in the file | little |
| 23 | 3.3, 4, 5, 6 usual weights: what | marked value or stake dollars; one reading a day (00:00) or mean over the day's bars | marked value held, mean over the day's 288 bars, divided by the capital | some |
| 24 | 3.3 weights: days without book, first 28 days | zero, or mean over days that exist; data start 1 Aug 2023, book 1 Oct | always 28 in the divisor, missing days zero | some |
| 25 | 3.3, 5 first days of history and of the book | zero weights give the raw market move as lead (Aug 2023 in scores, Oct 2023 in step B) | keep them, as written; the head may instead start counting after 28 days | some |
| 26 | 3.3 "day's change of the coins" vs 6 "changes and funding" | usual weights pay funding or not in score, y, step B | funding in all of them, as in 6 | some |
| 27 | 3.3 daily lead | day = 00:00 to 00:00 UTC by bar ends; open positions marked, no exit cost; positions opened before the look-back count | yes to all | little |
| 28 | 3.4 days that enter x | position or nonzero usual weights; every calendar day | days with a position held at any time or nonzero usual weights | some |
| 29 | 3.4 s² | pooled over account-days that enter x; over all calendar days (zeros in) | pooled over the days that enter x, per choice month and look-back | much |
| 30 | 3.4 look-backs at the start | Oct and Nov 2023: 2, 4, 6 are the same or partly the same | cut to data, mean of three all the same | little |
| 31 | 3 "rows whose bar has ended" | by block time < 00:00, or trades whose follower fill is <= 00:00 | rows with block time < 00:00; follower fills at closes <= 00:00 | little |
| 32 | 3.1 busy | "traded" = increases plus decreases, or increases only | both | little |
| 33 | 3.2 holds long enough | account's flat-to-flat or follower's trades; closed in window or opened in window; never closed | account's, closed in the six calendar months, life from opening; open ones out | some |
| 34 | 3.5 ties; negative scores | tie order; fill 50 with scores below zero | ties by account number; take 50 whatever the sign; fewer only if the list ends | little |
| 35 | 3.5 same person | half of its openings near one chosen account, or near any chosen pooled; "at least 5" = 5 matched or 5 openings | one chosen account at a time; matched >= half and matched >= 5; |dt| <= 60 s; openings from zero | some |
| 36 | 3.6 "opened inside the month" | account's block time or follower's fill (opening at 23:59) | account's block time; open at 00:00 already: not followed | little |
| 37 | 4 y when a position runs past the month | usual weights "of that month's days" only, while the result runs up to 30 days longer; or weights to the end | literal: the month's days. Say that the tail is then unhedged by the benchmark | some |
| 38 | 4 whose usual weights in y | the follower of this account, rule as in 3.3 (all positions, updating daily) | yes; an idle account gets minus that | little |
| 39 | 4 positions open at end of 2024 | close at last bar with cost, or mark | y and step B: closed at the last bar of 31 Dec 2024 with cost; read book runs on from the unclosed state | little |
| 40 | 4 rank correlation and fifths | Spearman or Kendall; fifths pooled or by month | Spearman, mean ranks for ties; fifths by score within month, five near-equal parts; mean of 15 monthly means | some |
| 41 | 4 "the same without the costs of both sides" | without fee and spread; without also funding; long and short apart | without fee and half-spread, funding kept | little |
| 42 | 5 step B lead | definition of 6, or of 3.3 | that of 6, mean over all days Oct 2023 to Dec 2024 | little |
| 43 | 6 weekly sums | 30 Nov 2026 is a Monday and drops; 1 to 5 Jan 2025 drop (99 weeks) | sign, p and verdict all on the 99 weeks | little |
| 44 | 6 Newey-West | Bartlett or flat weights; small-sample factor | Bartlett 1 - l/5, no factor, t with 98 degrees of freedom | little |
| 45 | 6 "made money", "10% a year" | sum of dollars over 25,000, or compounded; over 699 days or 99 weeks | all days 1 Jan 2025 to 30 Nov 2026, sum / 25,000 x 365 / days, after fee, spread, funding | little |
| 46 | 6 rows to load for 2025 on | history for Jan 2025 score and places needs 2024 rows; same 1 in 32 left out; markets new after the list | same loader and filter; markets.csv frozen now | little |
| 47 | 7 largest loss | on cumulative sum / 25,000 or on a compounded path; daily or 5-minute | daily equity 25,000 + cumulative P&L, peak to trough over 25,000 | little |
| 48 | 7 best account, month, coin | best by dollars or by lead; rerun without it (next one moves up) or only remove its P&L | by dollar result; account and coin: rerun without; month: drop its days | little |
| 49 | 7 25 and 100 accounts, one hour, costs twice | stake and capital unchanged; hour also in score; double costs also in score and choice | 1,250 and 25,000 unchanged; choice kept as main, only the book changes | little |
| 50 | 7 loan | capital fixed or current; "positions held" marked; go on after closing; other limits doubled | equity <= 5% of marked gross, checked each bar: all closed, no restart | little |
