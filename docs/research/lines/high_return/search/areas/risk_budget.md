# Area `risk_budget`: the loss-limited books at the loss a holder accepts anyway

State: 27 Dec 2026, first agent. **Screened, in-sample.** Development only (funds, stocks, indices to 2021, coins to 2024); no locked year opened. No new rule: the
books are those of the other areas, unchanged. The plan (`params.yaml`: books, scales, loan rates, episodes, forward figures, reading) was written before the first figure.
849 rows in `trials.csv`, nearly all of them the same few books at other scales, routes and periods. Part 6 of the code was added after the rest was seen.

**The question, turned round.** The search keeps finding books with about the index's return and half its loss. If such a book is scaled up until its largest loss
equals the index's, how much more does it return, after the cost of scaling?

**The answer.**

1. **In development, a lot on paper. At the sceptics' forward figures, little or nothing.** Portfolio A and the momentum books are not better than the index at equal loss once their
   expected return is the forward one.
2. **The reading fixed beforehand is not met.** It asked for an interval above zero on the long history, the same sign in 27 countries, and the same sign at the forward figures. The gated
   index misses the first (+3.2 points a year, -0.3 to 6.7). The winners pass it (+7.9, 2.7 to 13.4) and fail the forward figures.
3. **The gate does make borrowing survivable in long falls. It does nothing in fast ones.** At 1.5 times: 1973-74 -29% with the gate, -66% without. October to December 1987: -33% with, -35% without.
4. **What is left is modest:** the gated index at 1.5 times, expected 0.3 to 0.9 points a year more than the index, nothing if stocks earn half of their history, and less than the index if the gate
   goes on costing what it has cost since 2013. That is not a find. Section "The proposal" writes it out so that the owner can look at it.

## All ideas

| Id | Book, scaled | Status | Headline |
|---|---|---|---|
| RB01 | US index behind the mix of trend and turning point | interesting, not proven | 1928-2021 at 1.5 times 11.2% a year, loss -73%; index 9.5%, -84%; 1963-2021 12.3%, -43% against 10.9%, -55% (+1.4 points, -1.1 to 4.1) |
| RB02 | Published winners behind the turning point | dropped for leverage | equal loss at 1.67 times: +7.9 points (2.7 to 13.4); since 2000 +2.2 (-5.2 to 9.7); below the index at forward figures |
| RB03 | Desk momentum, filtered | dropped for leverage | equal loss at 1.67 times: +19 points (4 to 38) in 14 years; forward 3.1 against 5.4 above bills |
| RB04 | Portfolio A | interesting as it is; scaling adds no advantage | equal loss needs **3.1 times**; forward the same growth as SPY (5.3 against 5.4) |
| RB05 | Two-part books | dropped for leverage | equal loss needs 2.8 (1963-2021) and 3.5 times (2008-2018) |
| RB06 | Five coins with trend and volatility control | dropped for leverage | equal loss needs 2.8 times: 58% against 30% a year, interval -34 to +143 points |

## What I learned about this area (read this first)

1. **The scale is itself a finding.** To reach the index's loss, portfolio A needs 3.1 times, the two-part book 3.5, the coins 2.8. These numbers exist only because the book's worst loss is known
   afterwards. The plan had ruled out anything above 2.
2. **Equal loss is hindsight; equal swings are safer.** At equal volatility the scale is 1.3 to 1.6 for the calmer books and below 1 for momentum, and the gain shrinks to less than half.
3. **Do not resample finished returns to judge the size of a gate's loss.** Here the rule was also run again on resampled markets.
4. **A lower loss at the same Sharpe ratio is no gain for a borrower.** What counts is expected return over squared volatility. At the forward figures the filtered momentum books are too volatile
   to borrow for at all: the best scale is about 1.
5. **A plain 60/40 mix with a loan does about as much** (forward, at equal risk: +1.1 points against SPY 2008-2021, +0.4 against the market 1963-2021). A complicated book must beat that first.
6. **Forced sales are not the main danger at 1.5 times, provided the scale is reset every month.** At 2 times they are.

## 1. Return at equal loss

After costs, with the scale restored daily and a loan at the T-bill rate plus 1.5 points (coins: plus 3), charged only when more than the whole money is at risk. "Difference" is in points of return
a year against the benchmark; interval: months drawn in blocks of six (coins three), 10,000 times, scale held fixed.

| Book, benchmark, years | At 1x: return, loss | **Scale for equal loss** | Return there, benchmark | **Difference (95%)** | Scale for equal volatility | Difference (95%) |
|---|---|---|---|---|---|---|
| **Gated index (mix)**, US market 1928-2021 | 9.2%, -56% | **2.0** | 12.7%, 9.5% | **+3.2 (-0.3 to 6.7)** | 1.39 | +1.3 (-1.0 to 3.7) |
| trend alone | 8.6%, -49% | 2.2 | 12.0%, 9.5% | +2.5 (-2.1 to 7.1) | 1.44 | +0.7 (-2.4 to 3.9) |
| turning point alone | 9.7%, -62% | 1.7 | 12.4%, 9.5% | +2.9 (0.1 to 5.7) | 1.27 | +1.3 (-0.5 to 3.2) |
| **Winners, filtered**, US market 1928-2021 | 13.5%, -63% | **1.7** | 17.3%, 9.4% | **+7.9 (2.7 to 13.4)** | 0.87 | +2.9 (0.3 to 5.6) |
| **Two parts, long** (half winners, half Treasuries), 1963-2021 | 11.4%, -19% | **2.8** | 18.6%, 10.9% | **+7.7 (1.7 to 14.1)** | 1.59 | +3.3 (-0.1 to 6.9) |
| **Desk momentum, filtered**, SPY 2008-2021 | 21.2%, -34% | **1.7** | 31.2%, 11.8% | **+19 (4 to 38)** | 0.82 | +5.9 (-1.2 to 13.6) |
| the same against QQQ | | 1.6 | 30.1%, 18.5% | +12 (-4 to 29) | 0.89 | +0.5 (-8.4 to 9.6) |
| **Portfolio A**, SPY 2008-2021 | 14.5%, -19% | **3.1** | 39.4%, 11.8% | **+28 (10 to 49)** | 1.48 | +9.2 (2.5 to 16.3) |
| **Two-part book**, SPY 2008-2018 | 10.6%, -16% | **3.5** | 26.5%, 8.2% | **+18 (-1 to 43)** | 1.60 | +7.2 (-0.4 to 15.4) |
| *Coins, five largest*, Bitcoin 2018-2024 | 30.3%, -38% | **2.8** | 58%, 30% | **+28 (-34 to 143)** | 2.17 | +24 (-32 to 98) |
| *for comparison:* 60/40, SPY 2008-2021 | 9.1%, -32% | 1.75 | 13.7%, 11.8% | +1.9 (-0.5 to 4.3) | 1.85 | +2.4 (0.0 to 4.9) |
| 60/40, US market 1963-2021 | 9.4%, -32% | 1.74 | 11.3%, 10.9% | +0.4 (-1.2 to 2.0) | 1.64 | +0.2 (-1.3 to 1.7) |
| Winners without a filter, 1928-2021 | 12.9%, -85% | 0.98 | 12.7%, 9.4% | +3.3 (0.8 to 5.8) | 0.74 | +1.4 (-0.6 to 3.4) |

- **If the scale is solved again in every resampled history** the intervals are wider and mostly include zero: gated index +1.7 in the middle (-1.5 to 7.1, scale 1.1 to 2.3), winners +5.3 (0.4 to 11.5),
  long two parts +5.0 (-0.6 to 13.0), desk momentum +12 (-4 to 36), A +16 (0.5 to 41, scale 1.1 to 3.6), two-part book +10 (-2 to 34).
- The books of 2008 on hold one long fall and were picked from about 250 ideas on the same years. No interval here knows about that.
- **Where the index gate's gain sits:** at 1.5 times against the index it made +2.2 points a year in 1928-45, +1.9 in 1946-62, +0.4 in 1963-81, +0.5 in 1982-99, +3.6 in 2000-12, +1.8 in 2013-21.
  Against an index held at the *same average size* (1.2 to 1.4 times) it is +1.1 for all years (-1.5 to 3.9) and **-3.2 since 2013** (-8.4 to 1.1).
- **A scale carried over from another period.** Set on 1928-74 and used in 1975-2021 the mix's scale fits almost exactly (2.0 in both; loss -55%, index -55%). In thirds it runs from 1.7 to 2.2, and the middle
  third (1960-90) had no gain at any of them (-0.2 to -0.3).

### 27 countries (gated national index, local money, mix)

| Scale | Mean return, loss (held 9.3%, -61%) | Growth less holding, points a year (95%) | Without 2007-09 | 2013-06 on | Ahead in |
|---|---|---|---|---|---|
| 1.0 | 9.8%, -35% | +0.6 (-2.4 to 4.4) | -0.7 | -3.2 | 16 |
| **1.5** | 10.9%, -51% | **+1.5 (-1.3 to 5.0)** | +0.3 | **-2.9** | 20 |
| 2.0 (the US scale) | 11.3%, -65% | +1.9 (-2.2 to 6.0) | +0.5 | -3.2 | 20; loss deeper than holding in 16 |
| each country's own equal-loss scale (1.0 to 3.5) | 11.5%, -61% | +2.1 (-1.7 to 6.1) | +0.8 | -3.2 | 21 |

Fixed on the first half of each country's history and used in the second, the scale gave **-0.4 points a year** on average, ahead in 13 of 27, with a deeper loss than the index in 14. The sign abroad is right over the
whole span, it leans on 2007-09, and it has been wrong since 2013.

## 2. What the scale costs

Loan spread above T-bills, difference to the benchmark at the equal-loss scale:

| | 0 | 0.8 | 1.5 | 3.0 |
|---|---|---|---|---|
| Gated index (2.0) | +4.3 | +3.7 | +3.2 | +2.0 |
| Winners, filtered (1.7) | +8.9 | +8.4 | +7.9 | +7.0 |
| Portfolio A (3.1) | +30 | +29 | +28 | +25 |
| 60/40 since 1963 (1.7) | +1.6 | +0.9 | +0.4 | -0.8 |

**Portfolio A hardly needs a loan up to 1.5 times**, because about a third of it sits in T-bills: the mean loan is 7% of the money, the spread costs 0.1 points a year.

**By route,** gated index, simulated day by day, scale reset at month ends:

| Route | 1.5 times, 1961-2021 (index 10.8%, -55%) | 1.5 times, 1928-2021 (index 9.5%, -84%) | 2 times, 1961-2021 | What it needs |
|---|---|---|---|---|
| Margin loan, bill + 1.5 | 12.4%, -44% | 11.3%, -73% | 13.9%, -57% | a broker with that rate; can sell by force |
| Margin loan, bill + 3 | 11.8%, -44% | 10.8%, -73% | 12.7%, -58% | the same |
| Futures, 0.8 on the whole notional | 11.9%, -44% | 10.8%, -73% | 13.7%, -57% | cash for the daily settlement, whole contracts, a roll every quarter. **Restricted for private investors in Germany since 2023** (`lines/high_beta`, search excerpt only) |
| **Fund with 2x the daily move, beside the plain fund** | 12.0%, -43% | 10.9%, -72% | 13.1%, -55% | nothing special; loss limited to the money put in |

- Rolling the *whole* position in futures costs the spread on all of it, not only on the borrowed part. On these figures futures are not cheaper than a loan at bill + 1.5.
- **The 2x fund's real cost was measured:** SSO trailed twice SPY less the bill by 1.75 points a year (2006-2021; 2.1 in the first half, 1.4 in the second), fee included. The European fund (DBPG) trailed SSO by another 0.7
  (`executable_eu.md`), so 2.45 is used here. It is charged on the 2x fund only: half the money at 1.5 times.
- **Daily reset, held through a fall:**

| Path | Index | 2x fund |
|---|---|---|
| Sept 1929 to July 1932 | -84% | **-98.5%** |
| 1973-74 | -48% | -78% |
| 2000-02 | -49% | -81% |
| Oct 2007 to March 2009 | -54% | -84% |
| Sept 1929 to 1954 | +312% | +114% |
| Oct 2007 to 2013 | +42% | +17% |

  After both crashes the index was well ahead of the 2x fund years later. A 2x fund held without a gate is not a way to more return through such a path.

**Worst day and worst five sessions**

| Book | 1x | 1.5x | Equal-loss scale |
|---|---|---|---|
| Gated index | -17%, -24% (Oct 1987) | -26%, -36% | -35%, -46% |
| Winners, filtered | -19% (1987), -33% (July 1933) | -29%, -46% | -32%, -50% |
| Desk momentum, filtered | -10%, -15% (2020, 2021) | -15%, -23% | -17%, -25% |
| Portfolio A | -5% (2020), -10% (Aug 2011) | -8%, -15% | -16%, -30% |
| Two-part book | -4%, -8% (Aug 2011) | -6%, -12% | -13%, -27% |
| Coins | -10%, -21% (Nov 2022) | -15%, -30% | -28%, -50% |

**Forced sales** (loan account, daily closes, scale restored at month ends; the broker sells when equity falls under 30% of the holdings):

| Chance in ten resampled years | 1.25 | 1.5 | 2.0 |
|---|---|---|---|
| Gated index | 0% | 0% | 9% |
| Index without a gate | 0% | 0% | 26% |
| Winners, filtered | 0% | 0%; 10% if the broker asks for 50% | 18% |
| Portfolio A, desk momentum (from 14 years without a 1987) | 0% | 0% | 0%, not to be believed |

- History itself: at 2 times the gated index was sold once (29 Oct 1929, equity 26% of holdings) and stood at 31.5% on 19 Oct 1987, a hair above the line. Without the gate three times. In 27 countries at 2 times: 1 of 27 with the
  gate, 20 of 27 without; at 1.5 times none.
- "0%" is a statement about closes and monthly resets, not a promise. Prices within the day were lower, brokers raise their requirements in a crisis, and ten single stocks can gap on their own.
  Whoever never resets a loan taken at 1.5 times reaches the 30% line after a fall of 52%.

## 3. Why a gate matters to a borrower

| Long falls | 1929-32 | 1937-38 | 1973-74 | 2000-02 | 2007-09 |
|---|---|---|---|---|---|
| Index | -84% | -51% | -48% | -49% | -54% |
| Index at 1.5 | -95% | -67% | -66% | -68% | -72% |
| Index at 1.2 (same average size as the next line) | -89% | -58% | -55% | -57% | -62% |
| **Gated index at 1.5** | **-63%** | **-38%** | **-29%** | **-37%** | **-23%** |
| Winners at 1.3, filtered / not | -70 / -89% | -36 / -63% | -29 / -55% | -49 / -63% | -31 / -65% |

| Whipsaw years | 2011 | 2015-16 | 2018 |
|---|---|---|---|
| Index | +1% | +14% | -4% |
| Index at 1.5 | -2% | +17% | -9% |
| **Gated index at 1.5** | **-6%** | **+6%** | **-5%** |
| Portfolio A at 1.5 | -8% | +36% | -10% |

So in slow falls the gate turns a ruinous loan into a bearable one, and in sideways years it costs 4 to 11 points against the same loan without it (2018: 5 points better).

**October 1987, day by day.** The gate was fully in. At 1.5 times, from Monday 5 October: -7% by the 9th, -19% by Friday the 16th (that Friday alone -8%), **-28% on Monday the 19th, -42% in total**; the index
-28%. The first quarter of the book left at the close of 21 October, after an 8.6% rebound, so the gate missed the crash and part of the recovery. At 2 times it stood at -55% on the 19th. By year end: index -23%, gated -22%, gated at 1.5 -33%,
index at 1.5 -35%. The gate saved nothing that mattered.

**February to April 2020.** The index peaked on 19 February. The first eighth of the book left after 28 February (at 1.5 times already -18%), the second after 6 March, the next quarter after 13 March: half was
still in for the 12% fall of 16 March. Low on 23 March: index -34%, gated at 1.5 **-35%**, at 2 -45%. Then the rebound came with a quarter and later an eighth of the money in, and nothing from 8 April. At the end of April: index -13%,
**gated at 1.5 -30%**, index at 1.5 -22%. Here the gate made the loan *worse*. Portfolio A at 1.5: -27% at the low, -18% at the end of April.

## 4. Uncertainty

**At the sceptics' forward figures.** Each book keeps its days, swings and falls; only its average return is set to the forward one (stocks 7.3 points above T-bills; the gates' and winners' timing worth
nothing beyond the time invested; A 4.83). Growth above T-bills, points a year:

| Book (index on the same days) | 1x | 1.25 | 1.5 | 2.0 | **Equal loss** | Equal bad decade | Scale of most growth |
|---|---|---|---|---|---|---|---|
| **Gated index 1928-2021 (6.2)** | 5.3 | 6.1 | **6.8** | 7.8 | 7.7 at 1.9 | 7.4 at 1.8 | 2.75 |
| Gated index 1963-2021 (6.5) | 5.6 | 6.5 | **7.3** | 8.6 | 8.6 at 2.0 | 7.9 at 1.7 | 3.05 |
| Winners, filtered 1928-2021 (6.2) | 4.5 | 4.7 | 4.5 | 3.3 | 4.6 at 1.4 | 4.6 at 1.1 | 1.25 |
| Two parts, long 1963-2021 (6.5) | 4.1 | 4.6 | 5.0 | 5.6 | 5.8 at 2.6 | 5.5 at 1.9 | 2.65 |
| Desk momentum, filtered (5.4) | 3.6 | 3.2 | 2.3 | -0.7 | 3.1 at 1.3 | 3.6 at 0.9 | 1.0 |
| **Portfolio A (5.4)** | 4.0 | 4.7 | **5.1** | 5.5 | **5.3 at 2.3** | 5.4 at 1.7 | 2.0 |
| 60/40 2008-2021 (5.4) | 4.8 | 5.4 | 5.9 | 6.7 | 6.4 at 1.7 | 6.4 at 1.8 | 2.85 |

**If every expected return is half of that** the whole table collapses: the index grows by 1.6 to 2.5 points, the gated index by 2.2 to 2.5 at every scale up to 1.5 and less above, portfolio A by at most 1.5, the filtered
momentum books by 1.3 or less with a best scale of 0.55 to 0.8. **The scale of most growth halves too** (gated index 1.2 to 1.3, A 1.2). Somebody who does not know which of the two worlds he lives in should not go above about 1.3 to 1.5.

**Chance of losing more than half within ten years** (blocks of 12 months, expected figures; in brackets at half):

| | 1x | 1.25 | 1.5 | 2.0 | Scale of most growth |
|---|---|---|---|---|---|
| Gated index, from 1928 on | 1% (4) | 7% (17) | 22% (36) | 56% (71) | 85% (13) |
| the same, rule run again on resampled markets | 2% (3) | 9% (13) | **28% (33)** | 59% (64) | |
| Index held, from 1928 on | **27 to 29%** (34 to 37) | | | | |
| Gated index, from 1963 on (index 11%) | 0% | 1% | 4% (12) | 28% (44) | 80% (4) |
| Winners, filtered | 23% (35) | 51% | 74% | 96% | 51% (13) |
| Portfolio A (SPY 34%) | 2% (6) | 8% (19) | 20% (37) | 52% (69) | 52% (16) |

- **The scale of most growth is no advice:** it means a chance of 50 to 85% of losing half the money on the way.
- **Rule run again, 1.5 times:** ahead of the index in 58% of the decades (half: 50%), ahead *and* no deeper loss in 36%. Mean gain 0.6 points a year (half: 0.0).

**How wrong is the loss estimate itself?** The order said that the next 30 years are usually worse than the last 30. **The history does not show that as a rule.**
- US halves: index -84% (1928-74), then -55%; gated index -56%, then -30%. Second half worse in 7 of 27 countries for the index, in 12 of 27 for the gated one.
- Moving windows, split years 1958 to 1992: worse in 25 of 35 for the index, 18 of 35 for the gated one, but these windows overlap almost completely and say little. The next loss was between 0.5 and 1.5 times the last.
- **What is true:** the last 30 years were kind to the gate. The gated index lost at most 25% from 1992 to 2021; in 30-year histories drawn from all years since 1928, 85% lose more, the middle one 36%, one in twenty 54%.
  At 1.5 times: 39% seen, 52% in the middle, 71% in the bad case. (Blocks of three years break the longest trends, so this errs on the dark side.) **Plan with 1.5 times the loss seen.**
- A book that was *chosen* for its small loss, such as A, should be expected to disappoint more than this.

## Entries

### RB01: gated index with a moderate loan            status: interesting, not proven
- Group:        market timing, leverage
- Thesis:       a gate that keeps the money out of long falls leaves room for a loan in the other years.
- Edge:         the stock premium on more money, and the known trend premium. No skill. It stops when falls are fast and recoveries quick (1987, 2020) or when markets go sideways.
- Evidence:     `portfolio.md` (gates in 27 countries), EA03, `turning_point_lev` (a near relative: 1 to 2 times by the state of the market; its loss claim **failed** in 5 of 10 series, its locked read 2019 to 2026 is done), Gayed and Bilello 2016 (as noted in `lines/high_beta`).
- Instruments:  S&P 500 fund, a fund with twice its daily move, a T-bill fund; signals on four dates a month, about 11 sessions with gate orders a year plus the monthly reset; any size above a few thousand dollars. Germany: below.
- Data:         French daily market 1926-2021; 27 national indices (`gates_abroad.py`), cut at 2021.
- Screen:       sections 1 to 4. At 1.5 times: Sharpe as at 1x less the loan (0.54 before it), swings 18.5% a year (index 17.2%), costs 10 bp a unit moved, loan at bill + 1.5.
- Reading:      market exposure with a brake, and a loan on top.
- Verdict:      interesting, not proven; not a source of return one can count on.
- Next step:    no test on US history can settle it (below). Only a forward run, and it would test execution.

### RB02, RB03: momentum with a loan            status: dropped for leverage
- Screen:       best development figures of all, and the worst case for a loan: swings of 20 to 25% before it. Since 2000 the published form gained +2.2 points at equal loss (-5.2 to 9.7).
- Reading:      the gain is the old momentum premium, not the gate or the scale. If the winners earn only the market's return, which is the forward figure, the loan makes things worse from the first dollar for the desk's book.
- Verdict:      do not borrow for ten stocks. The books themselves are judged in `portfolio.md`.

### RB04: portfolio A at a higher scale            status: interesting as it is, scaling adds no advantage
- Screen:       1.5 times, 2008-2021: 21.2%, loss -28% (SPY 11.8%, -51%). Forward at 1.5: 5.1 points above bills against SPY's 5.4, loss in a middle decade -40% (SPY -45%), in a bad one -62% (-67%).
- Reading:      scaled to SPY's risk, A is expected to be SPY with more work. At 1x it is what the draft says: less loss, less return. Its idle T-bills make 1.25 to 1.5 times cheap, which is worth knowing if A is ever held.
- Verdict:      no reason to scale it for more return than holding. Its small loss comes from 14 years with one long fall.

### RB05, RB06: two-part books, coins            status: dropped for leverage
- Two parts:    needs 2.8 to 3.5 times. That is mostly borrowed Treasuries, with 1963-2021 as the friendliest period on record for them. Forward below the index (5.8 against 6.5).
- Coins:        three times five coins, with a loan nobody was found to give, on seven years and two falls. Worst day -28%, worst five days -50%. No.

## The proposal: one modest form to look at, and my reading of it

**My answer to the question is no: scaling the loss-limited books is not a proven way to more return.** If the owner still wants more than 1 times the market, this is the least bad form the desk has seen.

| | |
|---|---|
| **Book** | The S&P 500 behind the mix of two gates: half follows the 10-month trend, half leaves only when the index lost over 12 months and over the last month. Four decision dates a month, a quarter each |
| **Scale** | **1.5 times when fully in**, about 1.2 on average, nothing when out. Not 2: there the chance of losing half within ten years doubles from about 28% to about 59% |
| **How** | Half the money in an S&P 500 fund, half in a fund with twice its daily move, put back to half each at month ends; T-bill fund when out. No loan account, no forced sale |
| **From Germany** (`executable_eu.md`) | SXR8, DBPG and IB01, filled at the next Xetra close. Whether leveraged funds are open to him, he must check with his broker (often a knowledge test). Taxes, the dollar and spreads are not in the figures. No advice |
| **Expected against holding the index** | **About +0.3 to +0.5 points a year** with this fund's cost, +0.6 to +0.9 with a loan at bill + 1.5. If stocks earn half of their history: about zero or slightly less |
| **Worst case** | Similar to the index's own, not better: -73% against -84% since 1928, -43% against -55% since 1963; in resampled bad decades about -61% against -68% |

**What could kill it**

1. **The gate only has to cost 0.2 to 0.6 points a year** (at 1x, against the same average size held) for the advantage to be gone. Since June 2013 the two gates cost 0.6 to 2.4 points a year abroad.
2. **A crash within days.** 1987 and 2020 hit it with 1.5 times the force, and in 2020 it stayed out of the recovery.
3. **Sideways years:** 2015-16 made 6% instead of 14%.
4. **Costs:** the 2x fund takes about 2.5 points a year on its half of the money. A loan at bill + 3 would leave little.
5. **Simply holding the index at the same average size** (1.2 times since 1928, 1.4 since 2013) made only 1.1 points a year less since 1928 (interval includes zero), and 3 points *more* since 2013, with deeper losses.

**What a paper run would have to show**, within 12 to 18 months: the 2x fund costs no more than 2.5 points a year against twice the index less the bill; the monthly reset and the four dates are filled as simulated, within 5 bp a side;
no missed gate order. **It cannot show that the book beats the index:** the two differ by about 10 points a year in either direction, so an advantage of 0.6 points would need about 1,000 years to prove and the 1.7 points of the
development period about 150. The nearest relative's locked years are already read, so no unseen US history is left to ask.

**What would need the owner's word:** any paper book of this kind (it would be a new record, and `turning_point_lev` was its test in another dress). I do not recommend starting it as a "strategy that beats the market".

## Checks and limits

- The gated index at 1.5 times was computed a second time with separate plain code (no code of the areas): holdings identical on every day, 11.2% and -73% again. Look-ahead check passed. The coin book equals the stored series of
  its area; portfolio A, momentum and the two-part book reproduce their areas' figures (14.5%, -19%; 21%, -34%; 10.6%, -16%), and A's forward figure is the draft's (4.0).
- In the two-part book the trend sleeve counts as fully invested, so its loan cost is on the high side. The published winners are charged 1% a year for their own trading.
- Daily closes only: losses within the day were larger. The national indices are price indices plus 2.5% a year for dividends. Early US index returns could not be bought at these costs.
- Nothing on taxes, currency, or a broker's right to change terms. Loan rates, the futures roll and the German rules are quoted from `lines/high_beta`, partly from search excerpts.
- The forward figures are assumptions of the sceptics, not estimates with an error bar.

## For the next agent

1. Do not search for a better scale rule: `pf_vol_size`, `pf_lt03`, EA02 and `turning_point_lev` have been there.
2. A new book only profits from a loan if its *forward* return over squared volatility beats the index's. Compute that first (`s4_forward.py`); it takes a minute and would have dropped four of the six books here.
3. Always put a 60/40 mix at the same scale beside it.
4. Code: `scripts/research/search/risk_budget/`, run with `sh run.sh <file>`: `rb.py` (books), `coins.py`, `s1_equal.py`, `s2_countries.py`, `s3_routes.py`, `s4_forward.py`, `s5_margin.py`, `s6_extra.py`. All together about three minutes on one thread.
