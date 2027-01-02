# events_flow-r13: what kind of large day was it?

2 January 2027. A long round, until the evening of 4 January. **Ended by its own line at look 3:** nothing shown (section 11). Sections 1 to 10 are the design as it stood before the first look. The closed years stay unread; nothing of 2022 or later was opened. Lead: `rc-lead`; two scouts. bp = a hundredth of a per cent.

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

## 11. Looks 1 to 3, and the end (2 January 2027, opened by the head, each behind its own commit)

Learning half, 1,429 large days on 808 dates, before cost, in usual days of the market (a large day is 2.7 of them in the mean). Above zero = came back.

| Look | | Figure | Error | In per cent of the large move, two errors either way | Word by the line |
|---|---|---|---|---|---|
| [1](../notes/events_flow-r13_look1.txt) | all large days, to the next evening | +0.058 | 0.047 | 2.2 back, from 1.3 on to 5.7 back | nothing shown |
| [2](../notes/events_flow-r13_look2.txt) | to the next morning 3:00 | +0.009 | 0.028 | 0.3 back, from 1.8 on to 2.4 back | nothing shown |
| | to the third evening | -0.007 | 0.073 | 0.3 on, from 5.7 on to 5.2 back | nothing shown |
| [3](../notes/events_flow-r13_look3.txt) | the six traces as a set: mean of their ratios | +0.40 | | above **86.9 of 100** worthless sets; 95 begin at +0.59, 90 were the least | **ENDS THE ROUND** |

Looks 4 to 7 are not taken. **Seen by nobody:** figures by market group and by single trace. The program works them out in memory, writes them nowhere and drops them, because look 4 was not taken; by side and year they were not computed. Whoever takes up this half finds them unread.

**What is ruled out**
- **Going with every large day,** at any size that would pay: 4.6% of the move are needed, the figure lies 3.9 errors away from that.
- **For all large days as one:** a come-back of 6% or more by the next evening, of 2.5% or more by the next morning. Fading every large day needs 4.6%; that is 1.4 errors above the figure, so unlikely and not excluded.
- **For the six traces, if all carry alike:** the size a find would need. 5% more for a case one spread higher in the sum would have passed 95 in 84 to 95 of 100 worlds.

**What is not ruled out**
- Half of that: 2.5% would have passed in only 36 to 52 of 100 worlds. 86.9 is what such a small truth looks like, and also what nothing at all gives in 13 of 100 worlds. It would leave 1.3% a year after cost.
- **Two true traces among four empty ones,** say `burst` and `late`: they would pay 3.9% a year, and the figure is about as likely under them as under nothing (reader). One alone would pay 1.1%.
- Any single market, any single trace, and traces whose borrowed direction is wrong: they cancel the others in this sum.

**Against Caporale and Plastun.** They find currencies back (by pair 5 to 33 bp in the three that are ours too, mean of rises and falls) by the time Europe opens, oil on by some 65. Put on our days (franc taken as the euro, indices as zero) this would make +0.15 usual days in the mixture of look 2, of which +0.23 from currencies and -0.07 from oil. Found at 3:00: +0.01, error 0.03.
- *What follows:* their sizes, together and with nothing in indices, **fit our days badly:** five errors off by our error alone, 1.6 to 2.3 if the uncertainty of their own figures is counted (reader); half their size 2.4, and 1.3 to 1.7. By the next evening half the size fits.
- *What does not follow:* that currencies do not come back or that oil does not go on. The figure mixes three groups: indices that went on by nearly twice as much as currencies came back would hide the full size. And the days differ: theirs lie beyond two standard deviations, some 13 a year and pair, ours are twice as many and milder; they begin at 17:00, where the bid falls alone, we at 15:50. It is no replication.

**Understood.** Taken together, these eight markets come back by less than 6% and go on by less than 1.5% of a large move by the next evening. The question of the round was whether two kinds lie hidden under that near zero, as the disagreement of the papers suggests. Six signs of haste or news, each borrowed from elsewhere and added with equal weight, do not part them visibly. Four readings remain, and these looks cannot tell them apart: there are no kinds; the price of the day alone does not show them (Evans and Lyons read them from who bought); some of the borrowed directions are wrong and cancel; or the difference is over before the evening.

**First odds against the outcome:** both were meant for the part left alone, which is not opened. The learning half makes the money unlikely (look 4 was not taken) and says nothing certain of the traces.

*Looks used: 4 figures of 10* (looks 1, 2 twice, 3).

**Slips.** *Head's own:* he named CESifo as open although it stood on the closed list; it was not asked. *Ours:* no search for terms pages on most university hosts (section 3, sources); each look had its own commit, but the three runs fell within nineteen seconds, and no sentence of understanding was written between them, as the handbook asks. No figure is bent: the plan was whole before. What was lost is the thought itself. `r13_days.fear()` read the whole column of the fear index from disk and cut 2022 on away afterwards; none of it was used or shown, but the rule says not to read it.

## 12. The recount

A fresh `rc-checker` built looks 1 to 3 with own code ([`recheck_r13.py`](../../../../../../scripts/research/center/events_flow/recheck_r13.py)) from a [page of words](../notes/events_flow-r13_words.md) and wrote his figures down before he opened ours ([note](../notes/events_flow-r13_recheck.md)). He printed the five figures and counts, nothing else.

| | Blind | Round |
|---|---|---|
| next evening; next morning; third evening | +0.058; +0.009; -0.007 | the same |
| the set | +0.40 | the same |
| its place among worthless sets | **84.1 of 100** | 86.9 of 100 |
| large days, dates, every word | 1,429, 808 | the same |

**Every word stands.** The place differs only by the lot: with the weeks in the round's order his program gives 86.9 too. One draw of 1,000 worlds is good to about one point. Both sides use the same door to the prices.
*Faults he found, none changing a figure:* the one cancelled meeting of the Fed (March 2020, a closed year) is not dropped from the releases; the fear index as said under slips; a link in a docstring is out of date. The programs stay as they ran; whoever uses them again mends these first.

## 13. The outside reader

A fresh `rc-skeptic` without any part in the round ([note](../notes/events_flow-r13_outside_reader.md); no return opened).

**His verdict, literally: "The joint guess of six borrowed directions was given a fair chance and is rightly closed at 86.9, the question whether a large day's making matters was given half of one, because the set was shown only by its mean and only at the evening, and what a believer could still honestly try is the currency paper as printed on the years after its sample, at about 1 in 40."**

- **His best point, and it is right:** look 3 asks whether our six guesses are right *together*. It cannot hear a trace whose direction was borrowed wrongly, and no source gave a direction at this horizon. The handbook asks for mean, spread and hits of a set; the plan showed the mean alone, because I had counted the others as looks. A spread that names no trace should have been in the plan.
- **The morning:** our sight is best at 3:00 (error 0.028 against 0.047), and that is where the paper puts the effect. The plan tried the traces on the evening only.
- **Mended programs:** he read them and ran both trials, no fault. That closes the gap left open in section 10.
- *Mended after him:* ten sentences of section 11. Two of mine were plainly wrong: that indices going on by half as much would hide the paper's figure (it takes nearly twice as much), and that the unread figures had not been computed.

**What a believer would still try** (his odds for 4% a year after cost):

| | Odds | Honest? |
|---|---|---|
| **the currency paper as printed,** its five pairs, 17:00 to Europe's open, on 2022 to October 2026; the spread at 17:00 first, as a count | 1 in 40; 1 in 6 for something before cost | yes, a replication |
| do kinds exist at all, whatever their sign: the sum of the six squared ratios, one figure | 1 in 80 | yes, if it is written first what each answer leads to |
| the set to the next morning | 1 in 60 | half: after a near miss |
| who had to trade, seen and not guessed (volume, open interest) | 1 in 50 | yes, another round |
| a sign for each market here; single traces; weeks; withheld currencies; the traces on 2022 on | 1 in 60 to 1 in 150 | no, or no witness |

**The half left alone** is worth something as a judge only. He would open it once, for one frozen rule with signs fixed elsewhere, that sees half its expected size in 80 of 100 worlds, pays at that size after cost, and would be used. Nothing meets this today. **I agree,** and so for the figures kept back: by market and by trace they would only tell the next person what to ask.

## 14. What the next round should do

1. **Nothing more on these six traces,** on this half or the other.
2. **If currencies are taken up again:** the paper as printed on years after its sample, and the bill first. What does a trade cost at 17:00 New York, and is anything left if it starts at 19:00 instead? That is a count. The years from 2022 on need the head's word; the yen's were read by `ef_gotobi_fix_now2`.
3. **A question about forced trades needs the trades,** not their shadow in the price.

**Lessons.**
- A set of guesses can be wrong together or cancel. Show beside its mean one figure that does not care for signs, and count it.
- Try the signs where the error is smallest, if the source puts the effect there.
- Translate a source into the own figure *before* the look: then a mixture that hides what it should show is seen in time.
- "Not computed" and "not seen" are two things. Write which.

## Feedback of the head

**Closed on 2 January 2027: how a large day was made does not tell us, in six borrowed ways, what comes after it.**

- **Very good:** the power was written down before the first figure, so the "no" has a size: 6% of the move or more back by the next evening is ruled out, half that size is not and would hardly pay. What the program could have shown and did not was held back and stays unread. A skeptic's twelve points were mended before look 1. Ten sentences that said too much were taken back after the reader.
- **The line held by three places in a hundred** (86.9, 90 asked; 84.1 in the blind recount with another lot). Nothing was bent.
- **Weak, mine:** I took the three looks within seconds of each other, against my own rule of the night before. They were fixed in advance, so nothing is bent, but the pause is there to think and I left it out. And I named a closed site as a source.
- **Weak, the plan's:** the set was shown by its mean alone; the handbook asks for spread and number of hits as well. Next time all three are fixed before.
- **Lesson:** six directions borrowed from other markets and horizons are a guess and not a foundation. Where no source has measured a sign on this ground, a round begins with fewer signs or not at all.
- **Left:** groups, sides and single traces of the learning half, and the closed years (some 750 dates). The printed currency rule on 2022 to 2026, spread at 17:00 New York counted first, is the one honest thing left here: 1 in 40, not now.
