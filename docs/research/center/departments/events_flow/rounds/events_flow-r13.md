# events_flow-r13: what kind of large day was it?

2 January 2027. A long round, until the evening of 4 January. Stage `scouting`: foundation and design, mended after the skeptic (section 10). **No return after a large day was computed in any year; nothing of 2022 or later was opened.** Lead: `rc-lead`; two scouts. bp = a hundredth of a per cent.

## 1. What I change after the last feedback

- **Learning and judging years lie apart from the start,** by the lot of `momentum-r12`; here no second half was ever shared out of the same quarter.
- **The set of traces is judged as a set,** not by the best of them; the last round chose one rule among 89 looks.
- **Cost after a wild day is measured before the first look,** not assumed: last time hurried cost ate the gain.
- **Ten looks, each behind a commit of its own and the committed result of the one before.** The program refuses otherwise.

## 2. The question

After a day twice as large as usual a currency, an index or oil has moved 99, 200 or 305 bp (middle case, evening to evening as defined below). A trade costs 1 to 6. Does the move come back or go on in the next day, and can the minutes of the large day tell which?

Memory searched with 18 wordings (large day, overreaction, reversal, jump, shock, stop orders, round number, capitulation, news day and others). Asked before: reversals of US funds and single shares (all lost or not proven), nothing on currencies, foreign indices or oil after a large day. `r12_w3_hurry.py` was written for it and never run.

## 3. Foundation

40 sources, 11 read from first to last page and a twelfth nearly so; five of them found nothing or found it gone ([sources](../notes/events_flow-r13_sources.md), [scout A](../notes/events_flow-r13_scout_a.md), [scout B](../notes/events_flow-r13_scout_b.md)).

- **Currencies come back the day after,** by the one source with a size: 7 to 42 bp a trade in 2008 to 2018, all of it before Europe opens; hour chosen afterwards, no cost. Another finds nothing in euro and yen until 2012.
- **Oil goes on** (60 to 70 bp, same authors, 2009 to 2020). **Indices: mostly nothing.**
- So what was told apart so far are **markets,** not ways of being made.
- **Nobody has measured any of our traces at four hours to three days in these markets.** Each direction is borrowed: from single shares, from minutes, from trends, from an abstract. This is exploration, not replication.

**The chain and its evidence.** (a) New news stays: for single shares yes, for our markets not measured; the franc's shock of January 2015 gave back over 60% within 20 minutes. (b) Forced trades push further and come back: within minutes yes (five minutes after a burst a quarter is back, futures 2012 to 2017); after stops 11 of 12 of Osler's figures at one and two days are below zero, without significance. (c) The trace tells which: **no source.** (d) Pay for standing against it, more in fear: yes in shares to 2010; in the S&P by night gone since 2021; in carry trades nothing in the week after.
**On the other side** would be who has to get out that day. What keeps others from taking it: holding a falling market over night. That is a weak wall for a trade that costs 2 bp.

## 4. What is left unread here

| Ground | What was read before | For large days |
|---|---|---|
| **Learning half:** euro, franc, Australian, Canadian dollar; Nikkei, Australia, Euro Stoxx; Brent. 2004, 07, 09, 11, 13, 14, 16, 18, 21 (indices and oil from 2011) | 96 looks at fixed hours and 26 of a skeptic, over **all** days. Near to our question: the day of an index against the night before (3 looks, all sizes); the last half hour with the day, oil after the larger half of moves and back after the settlement; euro and franc on wild days and after a rise or fall of the night. Sizes and dates of large days (`momentum-r13`) | **what follows a large day was never computed** |
| **The same names, closed years** 2005, 06, 08, 10, 12, 15, 17, 19, 20 | one read: five of these years, six legs at fixed hours on **all** days, among them the indices sold by day, which lies inside our next evening's stretch; euro and franc 11:00 to 14:15 in all years. Brent's last half hour after larger moves | the hours are read in part; **what follows a large day is unread** |
| **Names withheld:** pound, New Zealand dollar, Norwegian crown | 11:00 to 14:15 only; the pound 3:00 to 9:55 Tokyo to 2014 (`ef_gotobi_fix`) | unread. **In learning years no second witness:** they move with the euro on the same dates. Only their closed years count, and there they add cases, hardly dates |
| Gold (to 2018), Czech crown, rand | 11:00 to 14:15 for the crown | unread; gold outside the three groups, the others too dear |
| **Daily closes of all of them** | read here over weeks and months to 2021 by trend rules; known to the world | the next day after a large one: not by us. **By the papers yes:** euro, Canadian and Australian dollar 2008 to 2018, oil 2009 to 2020 |

**Is enough left for a check? Yes, in currencies; in indices and oil it is thin** ([count](../notes/events_flow-r13_unread.txt), from the times of the bars, days with 40 behind them, at the learning half's rate): about **880 cases in currencies, 220 in indices, 120 in oil, on some 750 separate dates;** the learning half has 807. The withheld currencies would add 630 cases. Missing: Canada before 2008, the Australian dollar in 2012, Euro Stoxx in 2019 and 2020.
*Two limits:* for "currencies come back" and "oil goes on" a yes there would repeat a printed result on years the printers used; for the traces it would be new. And none of it says anything about 2022 and later.

## 5. The day, and the six traces

[`r13_days.py`](../../../../../../scripts/research/center/events_flow/r13_days.py), settings [`ef_large_day_kind.yaml`](../../../../../../config/research/ef_large_day_kind.yaml).

**The day** runs from 15:40 to 15:40 New York, the last moment at which all eight trade: Australia, Euro Stoxx and oil fall silent between 16:00 and 17:00 until the next morning. So "four hours later" exists for currencies only. Decision 15:40, fill 15:50, no price between 16:45 and 19:00. Large = more than twice the market's own mean move of the last 60 days. Mondays hold the weekend; a day after a hole of more than four days begins anew; nothing reaches from a learning into a closed year. So nearly every January and February is missing (36 of 1,429 cases): a year here has ten months.
**Exits:** the next evening 15:50 (headline: one night, no overlap, all markets open); beside it the next morning 3:00 (Europe opens; where the currency paper sees the end of it) and the third evening.

Each trace says +1 comes back (forced), -1 goes on (news) or 0:

| Trace | Formula | Why this way | What speaks against it | Example |
|---|---|---|---|---|
| `burst` | best half hour made 0.4 of the day's move or more: +1, else -1 | forced trades come in one piece; bursts give back within minutes (Christensen and others) | in US shares falls spread over two hours came back *more* than those of 20 minutes (Zawadowski); news is a burst too | euro +150 bp, 70 of them from 11:00 to 11:30: +1 |
| `news` | a quarter or more in the hour after a scheduled release (US prices, jobs, sales, output, the Fed; the European Central Bank's word and its press conference; for oil the Wednesday report): -1, else 0 | news stays; end users go on buying for days (Evans and Lyons, abstract) | the jump may hold all of it at once. Not on the list: Canada, Australia, Japan, China, Britain, the US surveys at 10:00, so a burst on them counts as forced. Hardly ever said in indices (4 in 100) | euro +120 bp, 40 between 8:30 and 9:30 on jobs day: -1 |
| `late` | 0.15 or more after 12:30 New York, its share of the clock being 0.13: +1, else -1 | thin hours, hedgers before the close; "reverts over the next days" (Baltussen and others, abstract); stops weigh more in the New York afternoon (Osler) | the overnight pay for it is gone since 2021; a late move may also be unfinished | Nikkei contract -250 bp, 60 of them after 12:30: +1 |
| `alone` | **moved otherwise than its group:** two or more relatives moved on average less than half as far, each in its own usual days: +1, else -1; fewer relatives, or oil: 0 | one party's order moves one thing; coins that rose alone fell back (`ef_linked_coins`, learning quarters) | a country's own news does the same; of the pound's fall of 2016 the first 2% stayed. A third of these cases fall on days when shares or oil moved strongly, so "alone" is meant within the group only. The yen is no relative, because it rises when the others fall in a fright | franc +2.5 usual days, the others +0.5: +1 |
| `with` | a **strong** trend of the 20 days before, 1.4 spreads of a random walk or more: the day went with it +1, against it -1; else 0 (78 in 100) | strong trends turn, weak ones go on (Safari and Schmidhuber, 24 futures, tiny); shocks after moves of the same sign turn later (Kudryavtsev, shares, months) | trend followers would say the opposite | Brent fell 9 usual days in a month, falls again: +1 |
| `fear` | fear index of the day before above its own mean of a year: +1, else -1 | who stands against the crowd is paid more (Nagel, summary) | carry trades: nothing the week after; half of its swing lies between years, so it has few separate cases | May 2010: +1 |

**Bounds were set on counts,** so that `burst`, `late` and `alone` split the cases evenly; the bound of `with` is the source's (the first one, lowered for an even split, had turned the source's meaning round; the skeptic saw it). **Left out, with the reason:** *beyond the evenings of 20 days* (linked 0.45 with `with`, and Osler's figures at one and two days are not significant); *round figures* (a currency crosses one on nearly every large day); *the last half hour itself* (its evening differs by market; `late` holds part of it); *held until the evening or half given back* (no source in these markets); *up or down* and *size* (sources contradict each other).
`check` tries nine invented days, and that nothing after the evening changes a word.

## 6. The breaking questions ([counts](../notes/events_flow-r13_counts.txt), learning half)

| | Currencies | Indices | Oil | All |
|---|---|---|---|---|
| large days among 100 | 12 to 13 | 11 to 13 | 12 | |
| cases, separate dates a year | 105, 68 | 57, 43 | 24, 24 | **108 dates from 2013 on** |
| middle size, one in twenty above, bp | 99, 202 | 200, 514 | 305, 569 | |

- **Cases are not dates:** on 46 of 100 dates two or more markets are large. A quarter of the cases follow another large day of the same market within three days.
- **How often the words fall,** comes back and goes on, in 100: `burst` 41, 59; `news` 0, 16; `late` 38, 62; `alone` 36, 49; `with` 10, 12; `fear` 45, 55.
- **They hardly hang together:** no link above 0.13 but `burst` and `news` (-0.30). So they are six things, if they are anything.
- **Sum of the six:** +1 and more in 24 of 100 cases, -3 and less in 19, between them 57. The rule trades the two ends, 613 cases on 442 dates.
- **The joint rule is a book of few, wide dates:** 72 of 100 dates hold one market, and 56 of the 442 are oil alone with the whole account. Oil makes 44 in 100 of the squared swing, currencies and indices 28 each; the widest tenth of dates makes 44. So it is not "currencies, indices and oil" in equal parts (look 5 gives the stakes by usual day).
- **Faults of the files:** a large day made by one step over a hole in trading: oil 1 in 100, indices 4.
- **Cost after wild days** ([spread](../notes/events_flow-r13_spread.txt)): ticks reach only the yen, six months in learning years, **18 large days.** Until 2013 the house quoted a fixed spread and shows nothing. From 2014 on 0.43 bp after large days against 0.37 (15:50), 0.37 against 0.34 (next morning), 0.42 against 0.38 (next evening). By month the ratio runs from 0.8 to 1.3, so "a tenth wider" is not contradicted, and not shown. Reckoned with a quarter more, and twice as the hard line. *Not measured:* any other pair, index or oil.
- **Indices are traded at night:** 15:50 New York is 5:50 in Tokyo and 21:50 in Frankfurt. So their round trip is multiplied by the desk's factor for thin hours (2.0 to 3.5) as well. That it holds at just this minute is assumed.
- **"After cost" means today's cost on old moves.** In 2011 the yen cost 2.8 bp and not 0.8.
- **Interest over night** is the house's surcharge, 0.3 bp a night in currencies, 1 in indices and oil; none in a small future. Not in it: the difference in interest between two currencies, which nearly cancels over both sides.
- **Account of 25,000 dollars, fully paid:** the joint rule needs one place on 75 of 100 dates, two on 19. So two places of 12,500. Contracts of a broker have any size; of small futures one currency contract about fits a place, others only in part (from memory, not read).

## 7. The sums ([output](../notes/events_flow-r13_sums.txt))

A case costs 1.5 bp in currencies, 5.0 in oil (1.6% of its own move each) and 6.8 in indices (3.4%). For 4 points a year above bills after cost, learning years from 2013 on:

| | Trades a year | Must come back or go on, of the move, before cost |
|---|---|---|
| every large day, whole account on each date | 190 on 108 dates | 4.6% |
| joint rule, whole account on each date | 76 on 57 dates | **6.5%** |
| joint rule, two fixed places | | 8.5% |
| joint rule, four fixed places | | 14.8% |
| joint rule, one place for each market | | 27.4% |

The one source with a size has one sixth in currencies, chosen afterwards; halved, 8%. **So cost is no wall here, and the size asked for is not out of reach. The question is whether anything is there.**

**What the looks can see** (invented next days on the true dates, markets linked as they are; first figure with a swing 1.5 times that of ordinary days, second with the ordinary one; the truth is not known):

| In 100 worlds | Look 3: set above 95 | Joint rule after cost, % a year | Point 8 met | Learning half **and** check passed |
|---|---|---|---|---|
| nothing there | **5, 7** | -1.5 | 0 | 0 |
| a case one spread higher in the sum gives back 2.5% more of its move | 36, 52 | 1.3 | 4, 6 | 0 |
| 5% more | 84, 95 | 4.1 | 25, 50 | **6, 25** |
| 10% more | 100 | 9.7 | 84, 98 | 70, 96 |
| only `burst` is true (10% of the move between its two words) | 22, 33 | 1.1 | 4, 5 | 0 |
| only `burst` and `late` | 57, 78 | 3.9 | 23, 45 | 5, 19 |
| `burst`, `late` and `alone` | 90, 98 | 5.7 | 40, 76 | 16, 59 |

Look 1 sees a tenth of every move in 99 of 100 worlds, a twentieth in 59 to 88, a fortieth in 16 to 40.
**Read:** a false find is not the danger, a real thing that is too small to be told is. If three of six traces are right, a find has an even chance at best; if two, one in five to one in twenty. The last column takes the closed years to be as rich as the learning half (750 dates against 807), which flatters it a little.

## 8. Ten looks, their order, the lines

Learning half, before the check. [`r13_looks.py`](../../../../../../scripts/research/center/events_flow/r13_looks.py) holds looks 1 to 4.

| Look | Figures | What | Line |
|---|---|---|---|
| 1 | 1 | **all large days together,** to the next evening | a fact, no gate: two errors from zero = *comes back* or *goes on* |
| 2 | 2 | the next morning; the third evening | the same; the headline stays the evening whatever comes |
| 3 | 1 | **the six traces as a set:** mean of their six ratios, beside 1,000 worthless sets (signs of whole weeks dealt by lot) | **above 95 of 100: the traces say something.** 90 to 95: a hint. Under 90: **the round ends,** looks 4 to 7 are not taken |
| 4 | 1 | **the joint rule:** against the day from +1 on, with it from -3 down; after cost | 4 points a year, a ratio of 0.7 and above zero on the hard line: a check may be planned. Else none |
| 5 | 3 | *description, no gate:* every day turned round; stakes by usual day, so that oil does not weigh four times a currency; the rule without its best trace | stated. Nearly every worthless rule that gets this far would beat all three (38 to 41 of 43, skeptic) |
| 6 | 1 | the account: two fixed places, both cost lines, largest loss | stated |
| 7 | 1 | **the check,** once, closed years | point 8: 4 points, ratio 0.7, two of three groups; and the set above 95 of 100 |

- **The gates are looks 3, 4 and 7.** What misses them leaves the closed years unread, and what the learning half showed is called a hint of the learning half.
- **The check, settled now:** headline with ten names, the eight and, in their closed years, pound and New Zealand dollar, which share the account of a date like the others; beside it the eight alone. The Norwegian crown is shown and not traded (5.3 bp a round trip). Relatives stay the four of the learning half. Looks 5 to 7 are written after look 4, each behind its own plan; a skeptic reads the plan of the check.
- **Shown is what is counted.** Groups, sides and single traces are written to a file of their own with look 4 and used for no choice. *Said now:* **a sign for each market** ("currencies back, oil on") would repeat Caporale and Plastun on their own years and is no find of this round.
- **Nothing is turned round,** no trace dropped or added, no bound moved after look 1.
- **The lock** asks for the full name of a commit in this branch, for programs and settings as they stood at look 1 (only this page may move on), and for the earlier results, committed once. A mark and a row in `trials.csv` are written before the sum. Tried in a throwaway repository on invented prices: thirteen ways round it, twelve refused. The last stays open: who deletes mark, result and log by hand can run again.

## 9. First odds, before any figure

| | Head | Lead, first | Skeptic | Lead, after him |
|---|---|---|---|---|
| the traces as a set say something on the part left alone | 1 in 6 | 1 in 12 | 1 in 15 | **1 in 14** |
| point 8 is met there | 1 in 15 | 1 in 40 | 1 in 60 | **1 in 60** |

Why lower: no source for any trace at this horizon; the published split is by market; what trend followers earned on large days went in 2009 without turning into its opposite; the wall is weak; and to be seen at least three traces must be right. What speaks for it: cost takes 2 to 3% of the move, the words hardly overlap, and the set is judged fairly.

## 10. The skeptic on the design, and what was mended

A fresh `rc-skeptic` (Opus; [note](../notes/events_flow-r13_skeptic_design.md), own code; no return after a large day, no closed price). **Verdict, literally: "The design stands with these limits: open look 1 only after points 1 to 4 and 11 are decided and the words of 5 and 12 corrected, look 3 only after 7 and 9, look 4 only after 6, 8 and 10."** All twelve are done before look 1:

| | Found | Mended |
|---|---|---|
| 1 | `with` said the opposite of its source in 72 of 100 words | only strong trends speak, at the source's strength |
| 2 | four ways round the lock | section 8; tried again |
| 3 | `alone` is often not alone; the yen turns 17 in 100 currency words | words narrowed, yen out, two relatives at least, the pound against it |
| 4 | five figures counted, 27 printed | groups, sides and single traces kept back until look 4 |
| 5 | fewer cases left than said (880, 220, 120, not 1,000, 360, 150) | section 4, counted anew |
| 6 | index cost at night 6.8 bp, not 3.2 | thin-hours factor; words on today's cost |
| 7 | "5% is just enough" was wrong | section 7 with one, two and three true traces; look 4 asks for the ratio too |
| 8 | look 5 is toothless | description, no gate; the lot repeated look 3 and is out |
| 9 | the check was not defined | section 8 |
| 10 | a book of few wide dates | section 6; stakes by usual day are a counted look |
| 11 | the ECB's press conference was missing | added; the rest named |
| 12 | January and February missing | section 5 |

*After his points the sum had to be balanced again:* the rule goes with the day from -3 down instead of -2, chosen on counts and invented returns.
*Attacked in vain:* look-ahead and clock, a rebuild of all 1,429 cases and words (he had read the program first), the worthless sets of look 3 (4 to 5 of 100 pass 95, also with fat tails and clustered swings), the year-bound `fear`, the cut at five, luck through the gates (0.3 to 1.7 of 100), closed prices. He read the design before the mending; **the mended programs were checked by me and by the invented days, not by him again.**
