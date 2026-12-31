# ma_week_a_year_ago: plan of the one look

Third form, 31 December 2026, after the skeptic ([his note](masters-r08_skeptic_plan.md)) and before any return. First form: round page. Settings: `config/research/ma_week_a_year_ago.yaml`. The five conditions of the first form stay, one is made stricter; what is new is marked **(new)**.

**Claim.** The tenth of US shares with the lowest return in the same five sessions a year ago leads like shares over the next five sessions, bought and sold at official closes.
**Known beforehand.** +18.7 bp, 30 December 2016 to 2018, 25 months (t 3.9; the row says "April 2016", its signal needs a year of prices first), +17.2, 2019 to June 2020 (t 1.6), chosen from 1,620 rules; the 21-session sister was halved from July 2020 to 2021 and gave nothing inside its sector. Same-month season in shares had the other sign to 2011 and none since.

## Data
Panel `ext/sharadar/panel` for all years **(new: also for 2020 and 2021, so that one program and one yardstick serve both spans)**. Statistics only leave the program: no names, no prices, no list of cases.

- **Step 0 (new), months already seen:** signals 30 December 2016 to 31 December 2018, the 25 months of the saved row. The rule with the new yardstick must lead by more than 9 bp, else stop: A and B are not opened. It prints L, its error and pass or fail, nothing else: no other week, no industry, no cell, no year. **A pass is no evidence:** these are the months the rule was picked on. After a miss the program may be corrected only for a fault that is shown on made-up data; the yardstick stays.
- **1 April to 29 December 2016** was never read for this rule. It stays closed here; the head may give it a use later.
- **A:** signals 3 January 2012 to 31 March 2016. **B:** 1 July 2020 to 31 December 2021. Exits inside the span. Nothing after 31 December 2021 is read.

## Rule
1. **Eligible at the close of t:** common share, no unit, no blank-cheque company, the company's line in force (`primary`), on an exchange, traded that day; price as traded from 5 dollars; middle dollars traded of 63 sessions (at least 40) from 3 million; swing of 63 sessions known.
2. **Signal:** total return of the five sessions t-250 to t-246 (the row's own definition: close 246 sessions ago over close 251 ago), all five on file. It is 252 sessions before the five sessions held, t+2 to t+6. No signal if one of the five days, or the day before them, carries the mark `spike`, `huge` or `no_volume` (all known for a year).
3. **Cell:** third by dollars traded times third by swing, among the eligible of the day with a signal; at least 20 names. **Bought:** the lowest tenth of the cell, that is (place + 0.5) / number in the cell below 0.10, place counted from 0; ties by a fixed random number per line.
4. **Trade:** bought at the close of t+1, sold at the close of t+6, dividends and splits in the return. No purchase if nobody traded or the line is off the exchanges on t+1. If the line ends on the way: the panel's ending by reason (`sharadar_reason_v1`; `strict` beside), then cash.
5. **Like shares:** mean of all shares of the same cell that could be bought on t+1, chosen ones included, same treatment.
6. **Lead of a day:** mean over its cases (at least five) of the return less like shares. **Main figure L:** mean over all days of A and B together, each day once.
7. **Error:** months drawn in blocks of one and of three inside each span, 2,000 draws, the larger; as in the area `discovery`.

## Conditions, all needed; equality counts as missed
1. L more than 9 bp before costs, and t more than 2.
2. L less 7 bp above zero.
3. L above zero in A and in B.
4. **Other old weeks:** the same rule with the five sessions 35 and 20 sessions nearer and 10 and 25 sessions further back (weeks 45, 48, 54, 57), each less like shares: same eligible shares, own cells, same days as L. For this condition a day counts only if all five weeks have it, L included. C = mean of the four, D = mean of weeks 54 and 57 alone **(new: D)**. L - C more than half of L, and L - D more than half of L. Without D plain long-term reversal would pass, because the two nearer weeks (momentum) cancel the two further ones.
5. **Inside the industry:** each case less like shares, less the mean of the same difference over the other eligible shares of its industry (first two digits of the SIC code, at least five others that day; cases without are left out and counted). More than 9 bp.

One miss: dropped, no other week, share, holding time or yardstick. All met: the head decides on 2022 to 2026.

## Chances (errors carried from the saved rows: A 4.8, B 8.1, both 4.1 bp; the skeptic's own draws agree)

| True lead | All conditions, the industry takes nothing | the industry takes 25 to 38% of it, as of the 21-session sister | errors 1.3 times as large |
|---|---|---|---|
| 18 | 97 | 72 to 89 | 87 |
| 9 | 37 to 39 | **16 to 23** | 30 |
| 0 | 0.5 to 1.2 | under 0.5 | 1 |

**A true half passes in about 16 to 23 of 100 cases, 39 at best: under the 40 the head asked about.** Conditions 1 and 5 cost most, equally: a bar of 9 for a truth of 9 is a coin toss. Condition 2 can never fail once condition 1 holds. So the look can find the full size and refute it; it cannot find half of it. If it passes, L will read too high (about 13 at a true 9). With the lead's odds of one in eight it ends in "dropped" in about nine of ten cases or more. A miss shows that the lead is not of the size once seen, not that it is zero.

**What it cannot say:** whether the reason is the report of the same week or the week dropping out of the twelve-month window; both happen at week 52 only. Only 8 to 9% of the chosen report in both weeks, so reports would have to pay about 100 bp each for a mean of 9: the card's reason carries little.

## Shown, chosen from never
After 7, 14 and 3.2 bp; A, B, each year; each old week; the highest tenth; the nine cells; without the ten best days; cases whose purchase or sale falls on a day marked `spike` left out; strict endings; lead without the industry rule for the same cases; cases that reported results (8-K item 2.02) in t+2 to t+6 against the others, and those whose signal week held a report; ex-dividend days in the holding week, chosen against like shares; L without signals of 20 February to 30 April 2021, which rank by the crash weeks of 2020; account of ten places, two new a session drawn by lot, 200 draws: middle return a year, largest loss, beside the market.

## Order
Tests on made-up data (planted lead found, none found without; endings, ex-days, gaps, look-ahead). Hand-in to the head, freeze, push, his word. Then step 0, then A and B, once. Recomputed by a checker with own code from this text.
