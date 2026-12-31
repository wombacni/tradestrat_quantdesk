---
id: mo_results_auction_short_later
title: "Shares down on bad results with heavy trading before the bell, sold short in the opening auction, bought back in the closing auction: the years 2022 to 2026"
team: "research center, department momentum, round momentum-r10; on the owner's order of 31 December 2026"
published_evidence:
  - "Own look on 2017 to 2021, mo_results_auction_short (momentum-r08): 32.4 bp a case and 26.5 a day after cost, stopped by its own bar"
  - "Against: Dubach, arXiv 2611.39750, Nov 2026 (abstract read by the lead, text by a scout): on average over all results nothing goes on after the official opening, S&P 1500, 2016 to 2026"
role: alpha
universe: "members of the day of the S&P 500, Nasdaq-100, S&P 400 and S&P 600, dead companies in, last close from 5 dollars, median turnover from 5 million dollars"
dataset: "ext/alpaca_minutes, ext/us_panel, ext/sharadar (bought opening), ext/databento crosses (Nasdaq-100 auctions), ext/sec_fundamentals (results)"
dev_start: 2017-02-01
dev_end: 2021-12-31
locked_start: 2022-01-03
locked_end: 2026-12-11
replication: []
benchmark: "like shares over the same auctions for the lead; T-bills for the account (it holds nothing over night); SPY beside it"
factors: []
headline: grid_average
grid: {}
costs: {bps: 3.5, borrow_bps: 0, financing_spread: 0.0}
cash: zero
sizing: "account of 25,000 dollars, fully paid, a place = the account over the larger of ten and the day's number of cases"
lag: 0
ppy: 252
max_tier: B
falsified_if:
  - "AGAINST if the lead over like shares after cost and deduction is zero or below in both ways of counting, or if the account ends at or below its start"
  - "not CONFIRMED unless that lead is above zero at a one-sided 5% in both ways of counting"
---
# mo_results_auction_short_later: the rule of round 8 on the years nobody has read

**Status.** Written 31 December 2026. No price after an opening of 2022 or later has been set against another price for this rule, by anybody; cases and sources of those years were counted. Whether and at which commit it is frozen stands in `frozen.csv`.

**Why it is run.** Round 8 stopped the rule on 2017 to 2021 by its own bar (26.5 a day against 29), and the head had closed the later years. **The owner's order, given after that result, lifts this:** 11.9% a year with a largest loss of 29% is worth a further test. The years before chose the rule; these did not.

**Question.** Do shares that fall on bad results with heavy trading before the bell go on falling from the opening to the closing auction, by enough for a private short seller, in years that had no part in finding it? And is it worth a depot on paper?

## 1. The rule, unchanged

As in round 8 ([page](../../center/departments/momentum/rounds/momentum-r08.md), "second form"), all shares:

- **By 9:27 of the day:** member of the lists; last close from 5 dollars; usual day (median of 20) from 5 million dollars; no ex-day of a split, spin-off, special dividend or a dividend over 0.1%. Last price before the bell at least 0.75 daily swings (60 days) under the last close; over 2% of a usual day's dollars traded before the bell; results out; no fall of 10% on the day before.
- **Trade:** sold short in the opening auction, bought back in the closing auction of the same day.
- **Cost:** the larger of 7 bp and 1 + 50 x root(place in percent of a usual day), there and back.
- **Account:** 25,000 dollars, fully paid, a place = the account over the larger of ten and the day's cases.

**Mended before the read, all shown on made-up data** (`tests/test_mo_results_auction_short_later.py`):

| Fault named by the checker of round 8 | Now |
|---|---|
| Results matched by today's letters: renamed companies lost them, reused letters took another's | By company number. The number of the index list, if that company reports under the symbol the share then had; else the company that did report under it (the lists often name a predecessor) |
| Amended filings counted | Never |
| Bought prices matched by letters | By company number or letters, and only if the raw close of the day before is within 2% of ours |

Effect on 2017 to 2021, official auctions: one case more (1,702), lead 32.1 and 26.5 instead of 32.4 and 26.5, account 11.8% a year instead of 11.9%, largest loss -28.6% as before. The program first repeats round 8 to the digit, else it stops.

## 2. The price of the opening is the weak point

Official auctions of 2022 and later are in the store for the Nasdaq-100 only. Order of the prices, for cases and like shares alike, never by size: **official auction, bought opening, first minute bar.** Closing: official closing auction where it is there, else the raw daily close (on 2017 to 2021 the same, 0.00 bp).

**How far the stand-ins flatter us**, cases of 2017 to 2021 that have no official auction of the kind the later years have (the truth is known for all of them; exchange as the bought data name it today, as it must be used later):

| Price | Cases | Cases equal (error) | Days equal (error) | Upper end, the larger | **Taken off** |
|---|---|---|---|---|---|
| Bought opening, NYSE | 934 | 13.6 (3.1) | 13.7 (3.6) | 19.6 | **20** |
| Bought opening, Nasdaq | 514 | 6.7 (2.1) | 6.8 (2.1) | 10.2 | **11** |
| First bar, NYSE | 935 | 12.2 (3.3) | 11.7 (4.0) | 18.3 | 19 |
| First bar, Nasdaq | 514 | 8.5 (2.1) | 8.9 (2.2) | 12.5 | 13 |
| Official auction | 249 | 0.0 | 0.0 | 0.0 | 0 |

- **20 instead of the 12 of round 8.** Round 8 had matched 899 NYSE cases by today's letters. The 938 of now hold 89 that were not in that set (matched by company number, or listed on another exchange then); they lean 71 bp, the 849 in both 7. The ten largest were looked at: late openings whose first trades stood far from the auction, the bought opening and the first bar mostly the same, no wrong company. Without the three largest of all 938 the lean is 11. Same recipe as before (mean plus 1.645 errors, the larger of both ways, rounded up).
- Openings from 9:32 on the NYSE lean 29 bp, on time 9. Which opening was late cannot be told in the later years from these prices, so every NYSE case pays the 20.
- Like shares lean 0.1 bp and pay nothing.
- **Later years, counted:** 2,981 cases on 859 days: 638 with the official auction, 1,659 NYSE and 684 Nasdaq cases with the bought opening, none left to the first bar, none without a match. The mean deduction will be about 14 bp.
- **What stays open, and in which direction it errs:** the lean was measured before 2022; trading before the bell has doubled since. **If the lean has grown, the read shows a profit that is not there.** With the old lean the headline is about 4 bp too low, at 1.5 times the lean 1 too good, at twice 5, at three times 14 (skeptic). The 638 official cases show the bought opening against the true one of those years; that is a hint for the Nasdaq-100, not for the NYSE.
- One figure for all lists: on the NYSE the S&P 500 leans 5, the S&P 400 20, the S&P 600 39. For the whole it holds at the later mix (15 and 9). A row that leaves small companies out pays too much by it, about 6 bp.

**Rehearsal** of all this on 2017 to 2021 ([output](../../center/departments/momentum/notes/momentum-r10_rehearsal.txt)): without the deduction the stand-ins would have shown 41.1 and 34.8 where 32.1 and 26.5 are true; with it 26.8 and 20.3, 9.8% a year, largest loss 31.3%. **So if the later years are like the earlier ones, the read will show about 27 and 21, not 32 and 26.**

## 3. The claim and its words

**Headline:** mean lead a case over like shares (same day, list and third of swing; no signal, no results), after cost and deduction, in two ways of counting: cases equal with errors by day, and days equal. Errors as in round 8.

First that applies:

| Word | When |
|---|---|
| **AGAINST** | the lead is zero or below in both ways, **or** the account ends at or below its start |
| **CONFIRMED** | the lead is above 1.645 errors in both ways |
| **NOT SHOWN** | everything else |

Sentences fixed now. CONFIRMED: "The fall after bad results went on in the years that had no part in finding it. The figure rests on stand-in prices for four cases in five; how much of it a private seller could borrow and fill is not known." NOT SHOWN: "The estimate is x and y bp (errors a, b). It neither shows nor refutes the rule." AGAINST: "The rule does not carry over to 2022 to 2026" (lead), or "The account lost money" (account), whichever it is, or both.

**Is it worth a depot?** Beside the word, giving no verdict: the conditions of A17 a figure can answer. Later ratio above T-bills at least 0.75; at least 0.5 at twice the cost; at least half of the earlier (0.97, official auctions, mended); ahead of its yardstick in both spans. **The yardstick is printed twice:** T-bills, as ordered, which asks nothing beyond a ratio above zero; and SPY, because A17 grants T-bills to books with as much long as short, and this one is only short (gain beyond beta above zero, ratio not below SPY's; earlier years 0.97 against 0.92). **SPY counts (head, 31 December 2026, before the freeze): that is A17 by its letter.** On that reading P4 asks for a ratio not below SPY's in both spans; the earlier one passes narrowly at official auctions and fails at stand-in prices (0.80 against 0.92). The ratio is the strict one: no interest on the idle cash and the T-bill taken off; the other stands beside it. The head answers P1, P5 and P6; AGAINST refutes (P6). Loan and real fills are weak points whatever comes out. A depot needs the owner's yes.

## 4. What the read can show

[Odds](../../center/departments/momentum/notes/momentum-r10_counts.txt): errors drawn from the cases of 2017 to 2021 onto the real numbers of cases a day of the later years, stretched by the shares' own swing (1.12). Expected errors 11 to 11.5 by cases, 14.5 to 15.4 by days.

| True lead after cost and deduction, bp, by cases / by days | CONFIRMED | NOT SHOWN | AGAINST | Ratio at least 0.75 | Middle account: a year, largest loss |
|---|---|---|---|---|---|
| 0 / 0 | 3 | 38 | 59 | 2 | -1%, -34% |
| 10 / 10 | 13 | 61 | 26 | 9 | 5%, -26% |
| **14 / 11 (half)** | 17 | 67 | 16 | 16 | 7%, -24% |
| 21 / 21 | 38 | 56 | 6 | 31 | 11%, -21% |
| **28 / 21 (as large as it was)** | 42 | 57 | 1 | 55 | 16%, -19% |
| 28 / 28 | 57 | 42 | 1 | 55 | 16%, -19% |
| 38 / 38 | 81 | 19 | 0 | 83 | 23%, -17% |

**NOT SHOWN is the likeliest word even if the effect is as large as it was;** at half its size the read confirms it about once in six. The same bp bring more money than before, because there are 600 cases a year instead of 350.

## 5. Shown always, chosen from never

Cases without a price; before cost; without the deduction; twice the cost; plain gain without like shares; without the ten best days; each year; NYSE and Nasdaq; the bought opening against the official one on the 638 cases that have both (the difference of the two prices, not their gain); SPY's years; beta to SPY.
**No second line for doubtful loans (head, before the freeze).** Two thirds of its cases would be large companies, and so are all 638 cases with an official auction: a gain printed for either would answer the question the owner has put off and spend these years for it. That the loan of the shares is unknown stands among the weak points instead.

**Not printed and not computed: the lists.** The large companies alone are kept back by the owner's word; a row for them would spend these years for that question. No other hours, thresholds or exits, not the long side.

## 6. What is settled before anybody has seen a figure

- **The list of cases is fixed:** 2,981 cases on 859 days, sum over date and label `187b6e18ebefc197` (settings). The program rebuilds it and stops before it loads a price if it differs, or if the earlier ratio is not 0.97.
- **The read is done once,** by an `rc-checker` who had no part in rounds 8 and 10, on the head's written word: `r10_read.py --read <commit>`. The lock (`r10_lock.py`) opens only if the plan is frozen as it stands, the commit is released in the committed `released.csv`, every file of the run is in it and equals it, nothing untracked lies among them, and the read is entered in the committed `locked_reads.csv`.
- The lock guards these programs by the date of the prices they ask for. It does not guard the store: the saved list and the panel hold what anybody could divide by hand. That nobody of rounds 8 and 10 does so is a promise, not a program.
- A start mark is written before the first price is loaded, and all figures are saved before one is on the screen. A mark without figures is removed only by the head, in writing. If the program stops before a figure was printed, only what stopped it may be mended, and the head writes fault, change and commit down. After a figure nothing is changed; a fault found then is reported with both figures.
- A second person recomputes it with own code. If his word is another one, the weaker word stands until the difference is explained (order: AGAINST, NOT SHOWN, CONFIRMED).
- After CONFIRMED: attack by a skeptic, then the owner, with a log of what the broker lends on such mornings as the first step. After NOT SHOWN with the A17 figures met: the owner is told both, in that order. After AGAINST: closed; no other form on these years.

## 7. Weak points, said beforehand

- The rule was the best of about 55 looks and its cut by results came after the first figure; round 8 stopped it. The order to go on came after that result.
- The opening price of 2,343 of 2,981 cases is a stand-in, and its deduction comes from earlier years.
- Whether the shares could be borrowed is unknown for every morning, most of all beyond 10% down; nothing is charged for it.
- The lists of the S&P 400 and 600 end on 30 June 2026 and are carried on; the calendar of results is thin in the last months of 2026, where 8-K filings stand in.
- About 7% of results are in no source in time; those cases are missing.
- `ef_results_fall_short` found that a seller who has to wait loses half. In the opening auction he need not wait, but how a small market order fills there in a falling share is not measured.
- 2022 to 2026 were read by other rules on these shares; the market's course in them is known to all.

Settings: `config/research/mo_results_auction_short_later.yaml`. Programs: `scripts/research/center/momentum/r10_build.py`, `r10_read.py`, `r10_lock.py`, with `r08_build.py`, `r08_cases.py`, `r08_frame.py`, `r08_look.py`, `r08_prices.py`.
