# Round cross_asset-r06: who must buy long bonds at the end of the month

31 December 2026. Stage: `closed`. **No return inside the rule's window was computed or printed, in any market.** Figures come from pages already printed, from dates and price steps, and from days outside the window (links and swings only).

## The answer of this stage: hand in now, the charter's stop line on money is crossed by arithmetic, in both its halves

The effect in the US looks real. It is worth too little to this investor, and the unread markets cannot change that.

| At the size that lasted after 2019 | Needed | Comes to |
|---|---|---|
| (a) long bonds for 2 to 5 days a month, else T-bills: ratio | 0.7 | **0.44** in the US; about 0.45 with a pool from abroad beside it |
| (b) long bonds on these days, index on all others: lead over the index | 2 points a year | **about +0.5** |

The Swiss cost was indeed far off (17 against 1 hundredth of a percent a side), but it only ever touched the question "is it there?", not "is it worth money?".

## What I change after the last feedback

- **Arithmetic before the curve again,** this time first of all: the money question of the charter was put before the reason, because it can be answered without a look.
- **No script prints a mean.** `r06_links.py` uses sessions 9 to 13 before the last one, outside the window, and prints links and swings only. No slip happened.
- **Nobody rebuilt the figures of round 5.** Here too: no second person has checked this page. The programs are short and read no return of the rule.

## 1. Memory: what has been read

"For this rule" means the last sessions of the month.

| Market (first day in the store) | For this rule | For something else |
|---|---|---|
| US 10 and 20 years; funds IEF, TLT | `tsy_eom`: 1979 to 1989, 2002 to 2026; `ev20` 2009 to 2021 | nearly everything |
| Britain, Canada, Japan, Switzerland | `tsy_eom` to March 2024 | `xa_trend`, `xs_premia`, `rb_core` and `stockbond_flow` (Britain, Japan) |
| Germany 10 years (Dec 2006) | **unread** | `xa_trend`, `xs_premia`, `stockbond_flow`, all to March 2024 (`locked_reads.csv`). `stockbond_flow` trades the same days of the month with DAX and Bund: 0.12 |
| Italy (2010), France (2012), Spain (2016), Germany 30 years (Dec 2015), Korea (2014); short ones: 2 and 5 years Germany, 3 years Italy and Korea | **unread** | carry, trend and mixed books of the strategy search, to 2021 (`p2_plan.yaml`; `neutral.yaml` without Spain, 30 years and Italy's short one) |
| Computed German bonds (Aug 1997) | second half of the month against the first: `ev20`. 1990 to 2008 nothing (t -0.4 and 0.5), 2009 to 2021 t 1.7 and 2.6 | links, `cross_asset-r01` |

So six long markets are unread for this rule, none of them for its years. Australia is not in the store.

## 2. Sources: for and against

- **For.** Hartley and Schwarz 2019 (text read in part, tables not): US 10 years, last 3 days +0.25% a month, 1990 to 2018. Soebhag, Verwijmeren, Martinetti 2026 (search summary only, SSRN is closed): bond futures earn on the last trading day alone 47% of the month. New York Fed 2024 ([post](https://libertystreeteconomics.newyorkfed.org/2024/09/end-of-month-liquidity-in-the-treasury-market/), through a fetch summary): the crowding of *trading volume* into the last day began about 2015 and grows; it says nothing about returns since.
- **By country.** One source: Butler, Butler, Zawadzki, November 2026 ([arXiv](https://arxiv.org/abs/2611.15657), read in part; its plots by country could not be read, that part is taken from the parent's plan): a rise at the month's end in Canada and Britain, none in Japan. Their day-of-month book makes 0.75 before costs and **-0.50 after**, 1995 to 2026; it trades every day, so this is not our rule. No study of Italy, France, Spain or Korea found, and no size by country after 2015.
- **It fades?** The best figures are the desk's own: 0.71 before 2019, 0.44 after, 2026 at -1.75%. The interval after 2019 runs from -0.15 to 1.04, so a fade is likely and not proven.
- **Against the reason, and new here:** by the charter nothing should be there where the index is changed daily. Canada's main bond index is ("Rebalancing: Daily", FTSE factsheet, search extract), and Canada was the **strongest** of the parent's markets abroad (t 4.9). Either world indices with a monthly change carry it, or the Canadian bond only follows the American one (link 0.78). Then a gain abroad would say little about buyers at home. The Swiss index is changed monthly (SIX, search extract); for Britain, Japan, Korea and the euro area no page of the index house was read.

## 3. Data (`notes/cross_asset-r06_coverage.txt`)

**Rule for a fit market, written before any return, but with the counts below already in view:** a bond of 8 years or more; at least 96 months to December 2021 after the first 252 returns; a hole in at most 5 of 100 windows; at most 5 of 100 days without a price change; every contract change inside the window can be booked on one and the same contract.

| | Germany | Italy | France | Korea | Germany 30 years | Spain |
|---|---|---|---|---|---|---|
| Months usable to 2021, about | 169 | 130 | 100 | 81 | 61 | 58 |
| Windows with a hole | 4 | 3 | 3 | 4 | 0 | 1 |
| Contract changes, of these inside the window | 60, 5 | 47, 4 | 37, 3 | 31, 1 | 24, 1 | 23, 0 |
| Fit | yes | yes | yes | too short | too short | too short |

- **The feared trap, a contract change near the month's end, is not in the unread markets.** It is in the read ones: in Britain 147 of 155 changes and in the US nearly all fall into the window. The parent books returns on one contract, so no false gain; it does not charge the extra trade (a hundredth of a percent).
- Closes: last sample of the day, mostly late evening; Britain and part of Italy and Spain late afternoon. No settlement prices. Euro and won: a future needs only margin in that money, a fund would carry the currency.

## 4. Cost rule: one price step a side plus the fee

This is no invention: the protocol says so since the start (section 3, "futures 1 tick plus fee"). `tsy_eom` used the source's spread table instead.

- **The table checked against itself:** in 13 of the 17 bond futures looked at its charge is half to 0.7 of a step a side, the two Korean ones are 1.0 and 1.3 of the steps seen in the file. Two stand out: Spain with 4.7 steps and **Switzerland with 25**.
- A second source uses one step for each bond future (Butler et al., appendix B).

| Hundredths of a percent a side | Britain | Canada | Japan | **Switzerland** | Germany | Germany 30 y | Italy | France | Spain | Korea |
|---|---|---|---|---|---|---|---|---|---|---|
| This rule | 0.9 | 1.0 | 0.7 | **1.0** | 0.8 | 1.2 | 0.9 | 0.8 | 0.8 | 0.8 |
| Parent's table | 0.4 | 0.7 | 0.4 | **17.4** | 0.5 | 0.6 | 0.6 | 0.6 | 3.3 | 0.5 |

**The Swiss contract costs 1.0 by this rule, one seventeenth of what it was charged;** all others but Spain cost 1.3 to 2 times the table's charge. Whether the thin Swiss contract can really be traded at one step stays open: Eurex shows no value for the largest spread allowed, and no figure for its volume was found. The parent's verdict is not recomputed here and stands.

## 5. Chances and money (`notes/cross_asset-r06_links.txt`, `_arithmetic.txt`)

**How many markets are there really?** Links of the euro bonds 0.66 to 0.92 since 2016 (Italy with Germany only 0.29 since 2010, the crisis years included). All six unread markets together are worth **1.3** separate ones, the five euro ones 1.2. The pool moves with US bonds (0.58) and with British ones (0.70), and both are read for these very months. (Measured on five sessions outside the window, 2006 to 2021; inside it the links may differ.)

| Chance in 100 that the pool shows a t of 2, before costs | Futures 2007 to 2021 | to March 2024 | German curve 1998 to 2021 |
|---|---|---|---|
| Size of the four read markets (ratio 0.66) | 69 | 75 | 89 |
| Half of it | 23 | 26 | 35 |
| Size after 2019 (0.41) | 32 | 37 | 50 |
| **Nothing of its own, only the pull of the US months already known** | **32** | | |

The last line is the trap: a pass comes in one of three cases without any buyer at home. So a pass would prove little, and a miss would not refute.

**Money,** whole account in TLT, average of the four windows, no window picked. Gains by the parent's ratios and the swing that `ev20` printed for the last five sessions.

| Size | (a) above T-bills a year | (a) largest loss in 10 years, middle case; 1 in 10 | (b) lead over the index a year | (b) ahead after 1, 5, 10 years |
|---|---|---|---|---|
| 2002 to 2018 | 4.3% | -9%; -14% | +2.6 | 61, 74, 82 |
| **2019 to 2026** | **2.2%** | **-11%; -19%** | **+0.5** | 52, 55, 58 |
| Half of it | 1.1% | -13%; -23% | -0.5 | 48, 45, 42 |
| *All 24 years, for information* | *3.6%* | *-9%; -15%* | *+1.9* | *58, 68, 75* |

- On 125,000 dollars after 2019: (a) 2,700 a year above bills, (b) about 650 more than the index.
- **Why (b) gives so little:** the index earns on these days too. They are a sixth of the year and cost 1.2 points; the second pair of trades costs 0.5 (2 hundredths a side, protocol). `x_turn_of_month` found the index no worse at the month's end than elsewhere. Largest loss in 10 years, above bills: index -34% (1 in 10: -52%), form (b) -31% (-49%).
- **Best case after 2019:** one window alone, five days, comes to +1.2. Free trades in the index would add 0.5. Neither reaches 2.
- **Longer bonds do not help:** after 2019 TLT earned 7.6 and IEF 6.5 hundredths of a percent a day in the window, with twice the length.
- **Form (a) with markets abroad:** if they shrank like the US, the pool makes 0.35 and US and pool together 0.45. For 0.7 the pool would have to make 0.80 after costs, more than Britain (0.60) or the US in its best years (0.71); of all markets read only Canada made more (0.90).
- **Losses** are drawn, not measured. The parent's own book, less than half as risky, lost 6.6% at worst to 2018 and 3.4% after.
- To prove a lead of 0.5 points against a swing of 9 takes hundreds of years.

**Uncertain:** the ratio after 2019 has an error of 0.3, so 0.7 is not excluded; over all 24 years form (b) reaches the edge (1.9). A true ratio near 0.66 in TLT would be enough for (b). Foreign bonds cannot settle it, only US months to come can. Assumed: 5.4 points a year of index over bills, bond and index unlinked on these days, taxes left out.

## Ideas and decisions

One card: [`ca_bonds_month_end`](../../../ideas/ca_bonds_month_end.yaml), brought in with the advice to **reject**.

| My odds | in 100 |
|---|---|
| The effect in the US is real, 2002 to 2026 | 80 |
| The pool of the unread markets would pass both t lines | 30 |
| The true size from now on is a ratio of 0.7 for (a) or a lead of 2 points for (b) | 15 |

No second card. The short bond beside the long one and the same number of days elsewhere are checks of the reason, no rules that earn.

## Results, the skeptic, the recomputation

No screen, no test, no member started. No draft entry: no return was looked at (handbook, section 9). Three descriptive looks stand in `trials.csv`.

## What the next round should do

1. **Close.** The locked years 2022 to March 2024 stay shut.
2. The entry `tsy_eom` may be sharpened by the head: its cost for Switzerland was no protocol cost (25 steps; the rule says one), its strongest market abroad has a daily-changed index, and "other bond markets" should leave `reopen_if`, because those in the store are worth 1.3 markets and cannot lift the money. What can: US months from 2027 on.
3. Reopen only if the US rule makes a ratio above 0.7 over at least five years to come, or if somebody pays bonds on margin and wants a small calm part: that is another question than the owner's.

## Feedback of the head (31 December 2026, 00:20)

**Verdict: useful negative, stopped by arithmetic.** My reason for taking a tested rule up again was half right: the Swiss cost was 25 price steps where the desk's own rule says one. But the money decides, and it is too little whatever the foreign markets say: 0.44 for the neutral form, half a point a year beside the index.

- **Good:** eight minutes, no member, no return seen, two stop lines crossed and handed in. The finding on Canada (its index is changed daily, and yet it was the strongest market abroad) speaks against my own chain.
- **Weak, and mine:** the arithmetic of the money could have stood in the direction itself. The published figures were on the page I quoted. **From now on the head writes the money of both forms into a direction before a team starts.**
- **Checked beside it:** by the rule for Passed (A17) other markets decide nothing, so I looked whether `tsy_eom` would pass today. It falls on P3 (0.44 in the later years, 0.75 needed).
- **Where not:** bonds by the calendar, in any country.
