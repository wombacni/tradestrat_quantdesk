# models-r07: two clocks

Stage: `scouting`, handed in on 30 December 2026. Question of the head: the week-ahead ranking of coins trades anyway; can the sharper day-ahead ranking choose the moment of those trades, and what is that worth?
**No return of a timed book has been computed.** All gains below are arithmetic from published spreads (marked); prices were used once, for the swing of waits drawn by lot, and only standard deviations were printed.

## What I change after the last feedback

1. **The arithmetic decides before a plan is written.** The head's line stands first: under about 2 points a year at the strength of 2024 the round stops.
2. **The arithmetic is kind where I had to assume** (first four hours, ageing of the week's picks). It was not kind in the choice of settings: the skeptic found laxer ones that score higher, see section 3.
3. **The comparison that hurts is part of the count:** what waits drawn by lot earn too (saved trading) is not credited to the ranking.

## Searches in the desk's memory

`timing`, `horizon`, `wait`, `delay`, `reversal`, `aim`, `staggered`, `two clocks`, `Garleanu`, `entry`: nothing on two horizons of one ranking. Nearest: `ml_coin_day_rank` (a day-old forecast keeps 43%), `ml_decay_weighted_speeds` (rejected on size), `ml_band_or_learned_cost`, `N29` (bands on the three coin rankers, never run), `cr_patient_orders`.
Source: Garleanu and Pedersen 2013, *Journal of Finance* 68(6): from memory and from the abstracts only. It says to trade part of the way towards an aim in which slowly fading signals weigh more. For us: the fast signal gets little weight unless trading is free, and here it is free only for the trades made anyway.

## 1. What the two rankings share (2022 to 2024, six decisions a day)

"Against" = the day ranking puts the coin in the other half of the list; "far against" = in the opposite fifth.

| Day ranking | Link by rank, mean; 2022, 2023, 2024 | Best fifth of the week: against; far | Worst fifth: against; far | Still against after 4 h, 1 day, 3 days |
|---|---|---|---|---|
| **trees, 24 h, fitted yearly** (28 bp a day on perpetuals) | 0.43; 0.27, 0.54, 0.47 | 25%; 8% | 23%; 6% | 65%, 51%, 47% |
| mix of three, 24 h, yearly (25 bp) | 0.72; 0.60, 0.79, 0.77 | 9%; 1% | 8%; 1% | 59%, 44%, 39% |
| trees, 24 h, monthly (30 bp) | 0.41; 0.30, 0.45, 0.47 | 26%; 8% | 24%; 6% | 65%, 51%, 47% |

- They agree more than they differ, and more in 2023 and 2024 than in 2022. A coin that the trees put far against its week side is still against it a day later in 61 of 100 cases.
- The mix, whose day and week versions share all learners, says almost nothing new inside the week's fifths. **Only the trees are a second clock.** They were the best of three learners by figures already seen; that flatters them.

## 2. The trades that could wait

| | 2022 | 2023 | 2024 | All |
|---|---|---|---|---|
| Traded a day, share of the money | 0.171 | 0.169 | 0.158 | **0.166** |
| Orders a day; coins | 306; 73 | 267; 63 | 486; 114 | 353; 84 |
| Share of the traded money the trees are against | 39% | 31% | 34% | **35%** |
| ... far against | 15% | 11% | 12% | 12% |

So on a fully paid 100 dollars the week book trades 17 dollars a day, 6 of them against the day ranking, 2 far against it.
*Check:* the week book rebuilt for this gives its published 18.37% a year.

## 3. The ceiling, by arithmetic

**How.** Every four hours each coin whose position differs from the week book's is credited with what the published spreads say it earns next, given both ranks. The two spreads are taken apart (the link of 0.43 is counted once), scaled to each year, and what the forgone week forecast would have earned is taken off.
A 24-hour forecast is taken to earn 23% of its worth in the first four hours, renewed at every decision. That is kind: the published loss after four hours, and the trees fitted for four hours, point to about 17% or less.

Points a year for the fully paid book, before costs; trees, yearly fits:

| Longest wait | Waits when | 2022 | 2023 | **2024** | All | **Half of 2024** |
|---|---|---|---|---|---|---|
| 1 day | trees against at all | 1.3 | 1.5 | **0.8** | 1.2 | 0.3 |
| 1 day | clearly against (rank beyond 0.4) | 1.0 | 1.0 | **0.5** | 0.8 | 0.2 |
| 3 days | against at all | 2.4 | 2.4 | **1.4** | 2.0 | 0.6 |
| 3 days | clearly against | 1.5 | 1.3 | **0.8** | 1.2 | 0.4 |
| 7 days | against at all | 2.9 | 2.7 | **1.8** | 2.5 | 0.8 |
| **Headline: average of nine (1, 2, 3 days; rank 0, 0.2, 0.4)** | | 1.6 | 1.6 | **0.9** | 1.3 | **0.4** |
| the same, first four hours 17% instead of 23% | | 1.1 | 1.1 | **0.6** | 0.9 | 0.3 |

- **Beside it, not the ranking's merit:** waiting changes cancel each other, trading falls from 0.166 to 0.156 a day and 0.24 points a year are saved (0.1 to 0.4 by setting). Waits by lot save the same.
- **Monthly fits:** headline 1.0 in 2024. **Mix:** 0.6.
- **Known exits brought forward as well** (one to three days): up to 2.1 points before costs in 2024, but it trades 0.18 to 0.22 a day. Best of 12 settings after costs: 1.2 at 6.6 bp a trade, 1.5 at 4.5 bp (skeptic), below zero at half strength. Its swing was not measured.
- **The scaling by year is an assumption.** The spread of 2024 on perpetuals is not on record; I put the spot years' proportions on it (18.9 bp a day). Had perpetuals kept the spot figure of 23.5, the headline would be 1.1 instead of 0.9.
- **Idle money:** 2.4% of the account on average stands otherwise than in the week book. **Funding** is inside the published spreads.

**The laxer rule, found by the skeptic and run again by me:** a trade waits not only while the day ranking is against it, but *until the day ranking agrees* (rank toward the trade above 0.4). Points a year:

| Longest wait | 2024 | the same, first four hours 17% | Half of 2024 | Saved trading at 6.6 bp; by lot | Swing | Seen in 23 months: 2024; half |
|---|---|---|---|---|---|---|
| 3 days | **1.7** | 1.1 | 0.7 | 0.6; 0.6 | 2.5 | 25; 10 of 100 |
| 7 days | **2.7** | 1.8 | 1.2 | 0.7; 0.6 | 3.6 | 27; 12 |
| no limit | 3.5 | 2.5 | 1.6 | 0.8; 0.6 | 3.9 | 34; 14 |

**So forms above 2 points exist; my first draft said there were none.** They need waits of a week or more, and the kind assumption or no limit at all. By then the rule no longer times the week book, it holds another one: 11 to 13% of the account stands elsewhere.
What ageing costs there is open. Fills a day later took 13% off the published week spread, which by the skeptic's rough sum would cost the week form 1.4 points and the headline 0.3; in 2025 and 2026 a day's delay cost nothing. The arithmetic charges nothing for it.

**Answer.** The form as asked, waits of one to three days: **0.9 points a year at the strength of 2024 (0.6 to 1.1 by assumption), 1.7 for the best setting anyone found; at half of it 0.4 and 0.7.** Under the line of 2. A wait of a week can pass the line by the kind reading.
**What carries the stop is section 5:** of the waiting rules whose swing was measured, none would be seen in 23 months in more than 39 of 100 cases at the strength of 2024, and none in more than 16 at half of it.
**Why so little:** the edge is sharp but the money it may steer is small. 6 dollars of 100 a day can wait, and each earns a few hundredths of a percent by waiting.

## 4. The comparisons inside the rule, had it gone on

| Waits | What it would take away |
|---|---|
| by lot, same number and length | the saved trading, 0.24 points |
| by yesterday's price move alone | little: on record 4.7 bp a day between the fifths against 38 for the trees (`recheck/simple.csv`) |
| by the best simple signals on record | much: top traders against all accounts 19.4 bp, few accounts long 18.7. Half the spread leaves about 0.4 of 0.9 points, so the learning would have to show itself on the other 0.5. This is the rival that hurts |
| by the week ranking's own newest forecast | not worked out; the week book's trades already follow it |

**The strongest rival is not a timing rule** (skeptic): choose the week's fifths by the week rank plus half the day rank and hold seven days. By the same arithmetic about 2.5 points after its extra trading in 2024, 0.1 at half strength. It is a third version of the ranking, which the charter bars on 2022 to 2026: closed by rule, not by arithmetic.

*The one form:* trees, 24 hours, yearly fits; a change of a coin's net position waits while the trees rank it against the change, at most 1, 2 or 3 days, beyond 0, 0.2 or 0.4; the headline is the average of the nine; after the longest wait it trades at the next fill; a coin that leaves the list or loses its stake trades at once; stop for shorts as in the week book; 6.6 and 4.5 bp.

## 5. The chances

Swing of the difference, from ten sets of waits by lot on the real book: **1.0 point a year** for the headline (0.75 to 1.55 for single settings), 0.9 against other lots.

| | Gain seen in 80 of 100 cases | Chance at the three years' strength (1.3) | at 2024's (0.9) | at half of it (0.4) |
|---|---|---|---|---|
| 2022 to 2024 | 1.5 points | 74 | 44 | 16 |
| **23 months of 2025 and 2026** | **1.8 points** | 57 | **33** | **13** |

The head was right that so small a swing shows small gains. The gain is smaller still, and the laxer forms swing in step with their gain: 25 to 39 of 100 at 2024's strength, 10 to 16 at half. The handbook asks for a reason below 50; I have none.
**A17:** P1 excludes a variant of a record listed beside it, so the timed book could not be Passed next to the week book; it could only take its place, as the second version did with the first. Its return in 2025 and 2026 would be the week book's known 21.9% plus or minus a point or so, which is not blind. Only the difference could be claimed.

## 6. What a read would have needed

- *Trees and ridge, 24 hours:* on the processor. Not timed in the first read; its build note puts them at two minutes. **The form above needs no graphics chip.**
- *The mix* would need the networks: 0.6 hours for January 2025 and 1.0 for January 2026 on the chip, by the times that read left in its `fits.csv`.
- *Inputs:* the tables of that read lie in the store. All of it after the January fit.

## 7. Card and advice

[`ml_two_clocks`](../../../ideas/ml_two_clocks.yaml). **Advice: reject, no test, 2025 and 2026 stay unread for the day ranking.** Not because no form reaches 2 points, but because the short waits do not, the long ones do so only by kind assumptions, half the strength leaves next to nothing, and no read could tell.
*By the way, no proposal:* waits by lot save 0.2 to 0.6 points a year of trading in the week book. That is a change of a confirmed rule and belongs to nobody now.

## The skeptic

[Note](../notes/models-r07_skeptic.md): **the NO stands after named repairs.** He was asked to look for a ceiling that is too low, and found one: the laxer rule. His second route to my figures gives 0.73 and 1.35 where I have 0.75 and 1.38. Code, lots, swing and chances hold; small coins and the short side do not concentrate the waiting trades.
- *Taken in:* laxer rule, three false sentences, ageing, range of the yearly scaling, strongest rival, 4.5 bp, simple signals, A17.
- *Not taken:* he calls 0.6 and 1.0 hours an estimate; they are the sum of the seconds in the read's `fits.csv` (2,171 and 3,661).
- *Open between us:* his cost of ageing. He calls it rough himself, and a second measure in his own program finds the week book not given up at all. The stop does not rest on it.
- About 65 further shapes were tried by arithmetic only; none may be picked from them.

## Feedback of the head

**Verdict, 30 December 2026: useful negative.** Closed at the ceiling; no return of a timed book, nothing of 2025 or 2026 opened.

- *Good:* the ceiling was reckoned two ways by two people, the skeptic found laxer rules that come nearer to the line, and the lead put them on the page and took back his first word instead of defending it.
- *What stands:* the trees are the only second clock; three quarters of the week's picks have their agreement already, so there is little left to time. Two learned rankings of the same inputs are nearly one.
- *Where next:* rest until the January fit.
- *Where not:* a third version of the week ranking under another name (both ranks joined), other waits.
