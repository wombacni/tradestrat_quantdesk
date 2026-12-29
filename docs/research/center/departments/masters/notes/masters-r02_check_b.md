# masters-r02: checker's own step B of ma_gmx_follow

Own program `scripts/research/center/masters/check_follow.py stepb`, from the plan (sections 2, 3, 5, 6 for the lead, and 10). Section 1 was written before any `step_b.*` result or `step_b_daily.csv` was opened; no file of 2025 or 2026; no single account.

**Independence is not complete.** To explain step A I had read the department's `follow.py`, `rules.py`, `load.py` and the first 200 lines of `study.py` (they show the follower's list, the loader, the weekly-sum and money formulas). `book.py`, which builds the book, was not read before these figures.

## 1. First figures (saved before comparing)

1 October 2023 to 31 December 2024, 458 days, shares of 25,000 dollars, a year = 365 days.

| Figure | Main form | Costs twice | One hour instead of 60 s |
|---|---|---|---|
| Money a year after costs | +23.33% | +9.00% | +21.75% |
| Largest loss | -22.94% | -30.86% | -24.34% |
| Swing a year | +25.08% | +25.08% | +24.84% |
| Money at work: stakes in use | +75.62% | +75.62% | +75.74% |
| Money at work: net positions, marked | +46.44% | +46.44% | +46.35% |
| Orders a day | 16.79 | 16.79 | 16.66 |
| Fee and half-spread a year | +14.33% | +28.67% | +14.26% |
| Funding paid a year | +5.55% | +5.55% | +5.60% |
| Usual weights' own result a year | +24.28% | +24.28% | +24.78% |
| **Lead a year from 29 Oct 2023 (gate B)** | +2.28% | -11.54% | -1.85% |
| Lead a year, whole span | -0.95% | -15.29% | -3.03% |
| Lead a year, 65 whole weeks | -0.83% | -15.20% | -2.94% |
| Newey-West error a year | +9.85% | +10.04% | +8.21% |
| t | -0.084 | -1.514 | -0.359 |
| Money, 2023H2 (not annualised) | +7.79% | +3.85% | +9.61% |
| Money, 2024H1 (not annualised) | +7.95% | +1.78% | +7.38% |
| Money, 2024H2 (not annualised) | +13.53% | +5.66% | +10.30% |
| Positions of the chosen opened in their month | 5681 | as main | 5670 |
| Left out: no place in the account's list | 1338 | as main | 1336 |
| Left out: no room in the 25,000 | 202 | as main | 217 |
| Followed | 4141 | as main | 4117 |

Gate B on these figures: **passed** (+2.28% a year); over the whole span the lead is below zero.

Choices where the plan is silent: book = the chosen accounts' listed positions whose block lies in the month; limit of 25,000 on entry stakes, exits first, then block, score rank, market; usual weights from the holding really held (after the 100-dollar rule), closes 00:00 to 23:55; one hour: choice and places of the 60-second form; "money at work" both ways, since the plan does not say which.

## 2. Compared with step_b.json and step_b_daily.csv (opened after section 1)

Nothing in my program was changed after the comparison; the figures of section 1 stand as first and final.

- **Daily net result, 458 days:** correlation 1.000000, largest gap of a day 6e-17 of the capital (rounding). Usual weights' daily result: the same, largest gap 1e-16.
- **Equal to the digits shown,** main form, costs twice and one hour: money a year, largest loss, swing, orders a day, cost a year, positions left out for lack of room (202, one hour 217), money by half-year, usual weights' result, gate B (+2.285%).
- **Money at work:** the department's 46.440% is the net positions marked; mine 46.441%. Not traced (0.0005 points). My second figure, 75.6% of the capital in entry stakes, is the measure the limit of 25,000 works on; positions in one coin net against each other.
- **One difference above 0.5 points a year: the weekly lead.** Department: 61 weeks from 29 October, +2.77% a year, t +0.28. Mine "whole span": 65 weeks from 1 October, -0.83%, t -0.08. Cause: the first four weeks, where the usual weights are not filled. My series from 29 October gives their 61-week figures exactly (error 9.99%, t 0.278). The plan sets 29 October for gate B and names no weekly figure for step B, so theirs is the consistent one. Costs twice: -11.08% against -15.20%; one hour: -1.42% against -2.94%, same cause.

**Not rebuilt** (not asked): 25 and 100 accounts, without the best account, month or coin, long and short apart, loan, trend book, bitcoin.

**What the independence covers.** The book (netting, 100-dollar rule, limit of 25,000, costs, funding, usual weights of the book) was built without sight of `book.py`. The follower's list underneath was brought to agreement with the department's in step A, after reading `follow.py`; agreement there is not a second independent confirmation.

## 3. Does gate B stand

Yes by the letter: +2.28% a year from 29 October 2023, and the plan says a pass is no evidence. It is close to nothing: the weekly error is about 10% a year; from 1 October the lead is -0.95%; the book earned +23.3% a year against +24.3% for its usual weights without costs over the whole span; with one hour of delay the lead is -1.85%, with costs twice -11.54%.
