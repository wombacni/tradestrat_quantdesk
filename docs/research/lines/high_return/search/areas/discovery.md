# Area `discovery`: signals nobody named in advance (US stocks)

State: 27 Dec 2026, one agent, finished. **No candidate. None of the five rules that reached the final period held there.** Everything is in-sample search on 2016 to 2021;
nothing from 2022 on was loaded. The design (below, unchanged) was written before any outcome; what differs from it is listed under "Deviations and faults".

## Read this first

1. **On 405 features the discovery period looks like luck.** 1,620 rules (top or bottom tenth, 5 or 21 sessions): none passes the false-find control, and 5.25% have p under 0.05, where luck alone gives 5%.
2. **Learned models found nothing they could show.** Ridge and trees on all features: top tenth +7 to +45 bp before cost, best p 0.044 against a line of 0.025. No neural network was run (`x_rs_short_models` had closed that line on part of these stocks).
3. **One of 28 named pairs passed: cash profit with low risk.** That is the desk's own US23, found again.
4. **The second period was too kind.** 18 of 20 near misses kept their sign in 2019 to mid 2020, five rules qualified, and in the final 18 months three lost and two were left with +1.2 and +0.1 points a year.
   Two periods that agree are no proof when the same kind of company leads in both.
5. **Trap for every area using the minute archive:** having minute bars at all "earns" 10 bp a month (t 4.8), because the archive was collected for stocks that were S&P 1500 members at some later date. Use it only for members of the day, from February 2017.
   A shuffle check cannot see this. The sign that gave it away: top AND bottom tenth of the same feature both won.

## Result: the five rules in all three periods

Mean net of the list in bp per 21 sessions, before cost (t); "book" = points a year after cost against the same lists (t).

| Rule | Route | DISCOVER 4/2016-2018 | CONFIRM 2019-6/2020 | FINAL 7/2020-2021 | Book after cost: D / C / F | F at double cost | Verdict |
|---|---|---|---|---|---|---|---|
| R1 cash flow got worse | B | +34 (2.6) | +83 (2.9) | **-14 (-0.4)** | +2.7 (1.3) / +8.3 (2.8) / **-1.6 (-0.4)** | -2.7 | vanished |
| R2 cash went down | B | +36 (2.3) | +81 (2.5) | **-45 (-1.8)** | +3.4 (1.9) / +9.4 (2.5) / **-5.7 (-2.2)** | -6.9 | vanished, wrong sign |
| R3 weak month a year ago | B | +55 (3.6) | +87 (2.6) | **+37 (0.7)** | +2.3 (1.7) / +6.3 (2.2) / **+1.2 (0.2)** | -2.2 | halved; nothing left after sector (-4 bp) |
| R4 more debt-financed | B | +52 (2.9) | +81 (3.1) | **+19 (0.6)** | +5.5 (2.5) / +7.0 (1.4) / **+0.1 (0.0)** | -0.9 | halved; zero after cost |
| R5 cash profit, calm (US23) | A | +77 (3.3) | +74 (1.5) | **-17 (-0.3)** | +7.3 (2.4) / +9.3 (1.3) / **-2.5 (-0.4)** | -3.6 | vanished as extra return |

"Halved" is the word fixed in the design for positive but under half; in plain words R3 and R4 are indistinguishable from zero.

- **How sharp was the final look?** 18 months; the error of a book is 2.6 to 7.1 points a year, so only true effects of about 7 to 20 points would have shown reliably. R2 is clearly refuted; for the others the look speaks against the CONFIRM sizes of 6 to 9 points without excluding them all, and it says nothing on 1 to 2 points.
- **By list, final, after cost:** no rule is positive in all four. R1 -0.7 / -3.3 / +2.0 / -5.6 (S&P 500 / 400 / 600 / Russell rest); R2 -5.7 / -10.1 / -6.0 / -2.5; R3 +3.4 / -1.0 / +6.3 / -3.3; R4 +2.0 / +3.2 / +7.9 / -9.7; R5 -9.0 / -8.6 / -7.4 / +11.7.
- **Without the best month, final:** -3.1, -6.8, -1.7, -2.1, -4.6. All five below zero.
- **In money, final (a bull market):** the books made 30% to 39% a year, their lists 37% to 38%; largest loss 9% to 12% against 10% to 11%.
- **What they were.** R1, R2 and R4 lean to growth: low book value to price, health care and technology, few banks and property companies. Against the same list and sector the CONFIRM sizes shrink to +47 (R1), +57 (R2), +54 (R3), +34 (R4) and +45 bp (R5).
  Such companies led from 2016 to mid 2020; that this lean is what turned afterwards fits the figures but was not tested.
  R5 is known quality with low risk: beta 0.74 and alpha +6.2 a year (t 1.3) in FINAL; against its lists it was behind at a rate of 17.5 points a year in the second half of 2020 and 3.9 ahead in 2021. It lowers risk, it adds no return, as `us_stocks` had concluded.
  R3 is the opposite of the published seasonality and has no reason behind it.

## Count of everything tried

| Stage | Looked at | Passed |
|---|---|---|
| Single features, 405 x 2 ends x 2 horizons | 1,620 (200 of them twice, see faults) | 0 |
| Pairs, 28 x 2 horizons | 56 | 1 (2 under the line, 1 no better than its parts) |
| Models, 2 x 2 horizons | 4 | 0 |
| Confirmation, route A / B | 1 / 20 | 1 / 4 |
| Final | 5 | 0 |

So the five rules are the survivors of 1,680 looks. `trials.csv` also holds the noise runs, books, 110 neighbour settings as ranges, and the failed runs.

## Noise check (the single features and models were run on shuffled outcomes before the true ones)

| Shuffle | Rules under p 0.05 | under 0.01 | Runs of 10 with a find | Best t: middle, highest |
|---|---|---|---|---|
| A, across stocks within day and list | 4.0% (after the fault was fixed 4.0%) | 0.8% | 2 | 3.5, 5.5 |
| B, whole histories swapped for a month | 4.6% (4.6%) | 0.9% | 0 | 3.7, 4.2 |

Models on noise, top tenth in bp (t), A then B: ridge 5 sessions +1.2 (0.9), +4.6 (1.9); ridge 21 +5.8 (2.0), +2.8 (0.3); trees 5 -2.3 (-1.5), +2.0 (0.8); trees 21 +1.3 (0.4), +3.5 (0.3).
All inside the gate of two errors, the largest at 1.97. Ridge is above zero in all four; I found no cause and did not run more seeds, since no model passed on the true outcomes.
Look-ahead: 0 of 405 features change on 1,312,186 rows when the panel ends 18 months later.

## Discovery, the ten smallest p (21 sessions unless marked)

| Feature | End bought | bp (t) | p | CONFIRM bp (t) |
|---|---|---|---|---|
| gross margin | high | +91 (3.9) | 0.0003 | +40 (0.7) |
| return in the same week last year (5) | low | +19 (3.9) | 0.0003 | +17 (1.6) |
| change of return on assets | low | +58 (3.7) | 0.0004 | +56 (1.4) |
| return in the same month last year (R3) | low | +55 (3.6) | 0.0008 | +87 (2.6) |
| gross margin (5) | high | +21 (3.4) | 0.0010 | counted once, above |
| liabilities / assets, change (R4) | high | +52 (3.0) | 0.0030 | +81 (3.1) |
| the same (5) | high | +13 (2.9) | 0.0032 | counted once, above |
| change of return on assets (5) | low | +14 (2.9) | 0.0036 | counted once, above |
| surprise in gross profit | high | +99 (2.8) | 0.0045 | +115 (1.7) |
| residual return, 63 sessions (5) | high | +13 (2.8) | 0.0052 | +6 (0.6) |

The first would have needed p 0.00006. Holdings and volume features had 0% to 1.4% of their rules under p 0.05; price, night, trade and minute features about what luck gives. Filings had 10% to 11%, most of it the growth lean.
All: `discover_singles.csv`, `discover_pairs.csv`, `confirm_look.csv`; features with fill rates: `features.csv`.
Neighbours (share 5, 10, 20%, held 1 to 8 weeks), CONFIRM after cost: medians +4.6 to +8.7, all settings above zero. So the CONFIRM figures did not hang on one lucky setting; the final period suggests they hung on the years.

## Deviations and faults

- **Prices read on the wrong level** (open, high, low): found by a duplicate check of the inputs before any outcome, rebuilt.
- **S&P 500 members under two symbols:** the look-ahead test failed first (403 of 405 features), before any outcome; fixed and rebuilt.
- **Minute archive with hindsight:** found AFTER the first look at the single features. The design said "S&P 1500, from 2017"; the first build did not enforce it. Coverage alone paid +10 bp a month (t 4.8), after the fix +0.8 (t 1.0).
  The 200 first rows are marked void in `trials.csv`; 0 rules passed before and after.
- The noise check of the models was not repeated after that fix.
- I deleted `trials.csv` once by mistake when it held only look-ahead rows; they were entered again by hand and say so.
- **Route B is my addition** to the ordered design (written before any outcome). Without it one rule, R5, would have reached the final period.
- The last stage computed only the six inputs of the five rules, on a panel starting December 2017 to save memory; its codes equal the earlier ones on all 223,343 rows of the first half of 2020 (one feature differs on 0.03%).
- FINAL was not blind for R5 (`us_stocks` had reported 2020 and 2021 by year). The first noise run of the models used 4.3 GB, slightly over the limit; reduced after that.
- Limits: a few S&P 500 members have no company number, so no filings figures (5.6% of rows, 2016 to 2018); around spin-offs a few old and new symbols disagree. Index lists before September 2019 are reconstructed.

## Recommendation

- **No pre-registered test on the locked years.** Nothing held, so there is no frozen form to propose. As a guide: five more years would bring the error of such a book to about 1.5 to 4 points a year, so only true gains of 4 to 11 points would show; one to three points is the most one could expect.
- R5 stays what `us_stocks` says: a calmer way to own shares, not a source of return.
- For the next agent: do not mine these features on 2016 to 2021 again; the three periods are used up. New information (quotes, signed trades, longer history with dead companies) would be a reason, a new model on the same table would not.

# The design, as written before any outcome

DESIGN, written 27 Dec 2026, 21:50 local time, BEFORE any outcome was computed (only the feature tables of the first period had been
built, with counts of filled cells). Not changed afterwards; deviations are listed as deviations. Code: `scripts/research/search/discovery/`
(`dlib.py` panel and statistics, `features.py` the library, `plan.py` the fixed pairs, model settings and gates).

**What is known beforehand.** The owner wants to see what a data-driven search finds. I had read the results of the other areas on the same stocks
(2017 to 2021, some by year) before writing this, so the final period is unopened for these rules but not for the desk. The library was not
steered by them: it holds the features that did badly there as well.

**Stocks.** S&P 500, 400, 600 and the Russell 2000 outside them, as public on the day, dead companies with their last payment (`by_reason_v1`); price from USD 5,
median dollar volume of 63 sessions from USD 3M, one share class per company, not marked doubtful. Every session is a signal day.

**Outcome.** Bought at the close of t+1 (lag 1), held 5 or 21 sessions, less the mean of all eligible stocks of the same list over the same sessions. No clipping. "Net" in this
file means net of the list, before costs, unless costs are named.

**Periods.** DISCOVER 4 Apr 2016 to 31 Dec 2018, CONFIRM 2 Jan 2019 to 30 Jun 2020, FINAL 1 Jul 2020 to 31 Dec 2021. A signal belongs to a period only if its exit does too.
Each stage loads the panel only up to its last day (`Panel(cut)`), so later returns are not in memory. FINAL is opened once, by `final.py`, which refuses to run without the written rules.

**Features.** 405 (counted 21:57, before any outcome; the first build had read open, high and low on the wrong price level, found by a duplicate check of the inputs, rebuilt), in 12 families: past returns, place in the range, bars, nights against sessions, volume, risk, against industry and market, trades and average traded price,
minute bars (S&P 1500, from 2017), filings and value, calendar of results / other filings / insiders, 13F holdings. Exact list with fill rates: `features.csv`.
Ranks inside list x third of 63-day volatility (lesson 13), so no feature can win by preferring calm stocks; features that are themselves a level of risk
(volatility, beta, range, largest day) are ranked inside the list alone. Groups under 20 names are left out. Ties are broken by a fixed random number per stock.

**(a) Single features.** Two long rules each: buy the top tenth, buy the bottom tenth; two horizons. Figure: mean net return of the daily cohorts. Error: months drawn in blocks of 1 and of 3, the larger;
one-sided p from t with months - 1 degrees of freedom. Benjamini-Hochberg at 10% over ALL features x 2 ends x 2 horizons in one family.
**(b) Pairs.** 28 fixed pairs with an economic link (`plan.py`), signs fixed, and all pairs among the (at most) eight best features that passed (a). Score = mean of the two ranks, ranked again. Two horizons,
own Benjamini-Hochberg at 10%. A pair goes on only if it also beats both of its parts.
**(c) Models.** Ridge and boosted trees on all features, two horizons = four scores. Target: net return over the stock's own risk, cut at +-3. Refitted every month on all earlier rows whose outcome is known, first forecast January 2017.
Settings in `plan.py`, no tuning. The score is ranked like a feature, top tenth only. Passes at p < 0.025 (four looks, 10% together).

**Noise check, before (a) to (c) are looked at.** A: outcomes shuffled across stocks within day and list, ten times. B (harder, mine): for each month and list the stocks swap their whole return histories, which keeps the overlap of the 21-session returns, ten times.
The whole path (a) and (c) runs on them (models once on A and once on B). Gate: 3% to 7% of the rules under p 0.05 on average; at most 3 of 20 runs with a Benjamini-Hochberg find; every model's top tenth within two standard errors of zero. If not: find the fault first.
Look-ahead: the codes of 2016 to 2018 must be the same whether the panel ends in 2018 or in June 2020.

**Confirmation, one look each.** Route A: everything that passed. It holds if the sign is the same and the size at least half. Route B (my addition, kept apart): the 20 best features that did NOT pass; they hold only if they
pass Benjamini-Hochberg at 10% among the 20 on CONFIRM and keep half their size. Models go on refitting monthly with unchanged settings.
**Costs.** What holds is run as a book: top tenth, equal weight, four weekly tranches each held four weeks, mean of the five weekdays, real turnover, 5 / 15 / 20 bp a side by dollar volume (the desk's table, as in `smid_weekly`), double beside; for
5-session signals a one-week book beside it. Against the equal weight of the same lists in the same proportions. By list, without the best month. Neighbours (share 5% and 20%, held one, two or eight weeks) show luck, nothing is chosen from them.

**Final.** At most five rules: those that held, with a positive result after base cost in DISCOVER and in CONFIRM, in the order of the t of the cost-adjusted book in CONFIRM, skipping any whose monthly results correlate above 0.7 with
one already taken. Each is written out exactly before `final.py` runs. If nothing qualifies, FINAL stays closed. A rule "held" in FINAL if its net return is positive after cost and at least half its CONFIRM size, "halved" if positive but smaller, else "vanished".

## The five rules, written 2026-12-27 23:21, before any table of the final period was built

Common to all: stocks as in the design; on the signal day rank the figure inside each list x third of 63-day volatility; hold the top tenth (about 130 to 170 names), equal weight; a quarter of the book is renewed each week and held four weeks;
filled at the close of the day after the signal; filings count from the first close after their acceptance and up to 300 days after the period end; 5 / 15 / 20 bp a side.

- **R1, cash flow got worse.** Operating cash flow of twelve months / total assets, less the same figure a year earlier: LOWEST tenth.
- **R2, cash went down.** Cash now less cash a year ago, / total assets: LOWEST tenth.
- **R3, weak month a year ago.** Return over the 21 sessions that began 251 sessions ago (the same calendar weeks last year): LOWEST tenth. (Contradicts the published seasonality, which buys the highest.)
- **R4, more debt-financed.** Total liabilities / total assets, less the same a year ago: HIGHEST tenth.
- **R5, cash profit, calm.** Mean of two ranks: (operating cash flow + R&D + interest) / total assets, high; 252-day volatility, low; ranked again: HIGHEST tenth.

R5 is US23 of `us_stocks` found again. That area reported its yearly figures for 2020 and 2021, so FINAL is **not blind for R5**. R1 to R4 did not pass discovery and come by route B.
