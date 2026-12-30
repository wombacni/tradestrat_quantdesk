# models-r06: two hundred small truths at once

Stage: `result_review`, opened on 30 December 2026. The rule stands since dac8dc09, before any joined figure; what came out stands under "Results".

## What I change after the last feedback

1. **The decay is measured, not assumed.** Round 5 hung on "40% lost after publication". Here every signal counts only from the year after its paper, so the loss is in the figures themselves.
2. **Costs that nobody has measured decide nothing alone.** The rule says before the figure what happens if the answer hangs on them.
3. **I read the code that made the portfolios, not its description** (lesson 57). It changed the rule in three places, see "What the code says".
4. The sources that decide are read at the place that decides, and what a graph shows is called a reading from a graph.

## Searches in the desk's memory

`osap`, `anomalies`, `composite`, `published`, `fingerprint`, `permno`, `crowd`, and longer phrases that found nothing. Nearest:

- `eq_composite`: ten families, **long side only**, against the market, 2006 to 2018: -0.24% a year. It failed because the long side of published effects is nearly the market. It is a warning for the long-only line of this round, not for the neutral book.
- `x_published_single_signals`, `ff_f5`: one by one; 44% of the size left after publication, on the long side 26%.
- `idea_w4_13`: this idea, refused on paper for want of a panel with vanished companies; that panel exists since 29 December.
- `learned_weights`, `_v2`: learned weights on five price measures were no better than equal ones. So equal weights lead here.
- `line_smallcap_quality` is closed by the owner. Quality signals inside a book of all signals are not that line.

**Seen before, so not fresh:** the desk has read these portfolios to 2021 (part of them to 2025). Known to me when I wrote the rule: in this very file (without the smallest fifth) the average signal made 2.05% a year long less short in 2005 to 2021 and 2.55% after publication, the average long side 0.3% over the market; and value-weighted tenths averaged within a group had ratios of 0.48 (accounts), 0.58 (price), 0.39 (analysts), 0.99 (options), whether published yet or not. Nobody has joined all of them, or by date of publication.

## Sources read

| Source, how much | What it says for this round |
|---|---|
| **Jensen, Kelly, Malamud, Pedersen**, version of 2023 (lead: table 2, figures 1 and 2), https://afajof.org/management/viewp.php?n=32368 | Net ratio 1.38 with 10 billion dollars, **1981 to 2020 in one piece**, no table by period. Read off figure 2: about 5.6 at the start of 2005 and 7.5 at the end of 2020, so about 12% a year against 20% over all years, at 14% swing a ratio of roughly 0.85; nothing at all from 2005 to 2010. The account carries 3.6 times its money in positions. Interest lost and fees on the short side are not mentioned. Signals are used before they were published. The plain sort of the same forecasts: about 5% a year from 2005 at 15% swing, before costs. A smaller account does better: 22% at 14% swing with 1 billion instead of 19% |
| **Chen, Velikov**, draft of 2020 (part: tables 2, 3, A.5), https://www.federalreserve.gov/econres/feds/files/2020039pap.pdf | Average of 120 effects after publication and 2005: 0.14% a month before, 0.08% after costs; 15% of each side renewed a month. Abstract of the printed version, by search summary: joining them nets about **0.20% a month** |
| Azevedo, Hoegner, Velikov (part again), https://afajof.org/management/viewp.php?n=75544 | Inputs only after publication (137 in 2005), 2005 to 2021: 0.80 before costs for the mean of the networks; plain linear model 0.32 |
| DeMiguel, Martin-Utrera, Nogales, Uppal 2020, search summary of a 2018 version only (the free copy forbids programs, site closed) | Trading a signal inside a mix costs about 65% less, because trades cancel |
| Code of the portfolios, https://github.com/OpenSourceAP/CrossSection (lead: five files) | next section |

**So the head's question is answered:** the large claim shrinks to roughly 0.85 after 2005, for 10 billion dollars, before lost interest and fees, with signals nobody had published yet.

### What the code says

1. **26 of the 212 price and volume signals hold funds, not only shares.** They are built from the full CRSP file; without the smallest fifth they carry 1.2 to 1.65 times as many names as the size sort (which holds common shares only). A side "calm shares" is then partly bond funds. These 26 are left out (list in the rule, found by counting names, no return).
2. The screen "without the smallest fifth" **replaces** the paper's own filter (for example "price over 5 dollars"). It is applied before the return, so it does not look ahead.
3. Equal weights are restored every month; that trade is not in anybody's turnover. A missing return on leaving the exchange is not filled in any more (it was until 2025). Small outside the smallest fifth, kind to the long side.
4. Signals of the month end are filled at that same month end: lag 0.

## The rule of gate 1 (written before any joined figure; second draft, the skeptic's repairs are in)

**Word of the head, 30 December 2026, before any joined figure:** the rule is taken as it stands, with the three answers (open, closed, hangs on the cancelling) in place of my single line after costs. Run once.

**Data.** `ext/osap/clean/ports_liqscreen_me_gt_nyse20pct`, long less short, monthly, to 31 December 2021. The reader asks the file for nothing later. **Weighting as published** (184 of 212 equal weights): without the smallest fifth that is what a small private account could hold; value weights answer for a fund.

**Which signal counts when.** In year Y a signal counts if
(a) its paper's year is Y-1 or earlier (the file knows only the year; the second date, end of the paper's sample, is not computed);
(b) it has at least 36 monthly returns in the 60 months to December Y-1;
(c) it is not one of the 26 with funds: AnnouncementReturn stays; out are Beta, BetaFP, BetaLiquidityPS, BidAskSpread, CoskewACX, Coskewness, DolVol, High52, IdioVol3F, IdioVolAHT, Illiquidity, MaxRet, PriceDelayRsq, PriceDelaySlope, PriceDelayTstat, RealizedVol, ResidualMomentum, ReturnSkew, ReturnSkew3F, VolMkt, VolSD, VolumeTrend, betaVIX, zerotrade1M, zerotrade6M, zerotrade12M;
(d) in the month itself both sides hold at least 20 names; else its share of the book stands idle, without cost. Such a month is **missing everywhere**: for the 36 months, the swing, K and B. This takes out sides of one or a few shares, such as the 1,625% of January 2021.

**Joining, headline A.** Every December: swing of each signal over the last 60 months; its size is 10% over that swing, at most 2.5; all signals get the same share. The shares stand for the year.
**Beside it, B (shrunk mean and variance).** Same signals and sizes; every December the last 120 months (60 at least): links halved towards zero, each signal's ratio moved half way to the mean of all; shares by the inverse, negative ones set to zero, sum one.
**Beside it, C.** A with accounts, price and trading signals only: what the desk could compute itself for a book that runs. The file comes once a year with ten months' delay, analysts' estimates and options not at all.

**A day's delay.** The desk's figure is lag 1. For the signals renewed monthly the first trading day of each month is taken out (month's return less that day's long less short in `daily_predictorvw`), as if the new book were bought one close later and the old one had stood idle that day. The other signals stay as they are. An idle day can also flatter, so **every condition must hold with both timings: the lower figure counts.** Beside it the same with `daily_predictor` (weights as published, all sizes, too strict): if only that one fails, the answer carries "hangs on the delay".

**Costs, each month,** for the sum of the shares times sizes of the live signals (the dollars short if nothing cancelled).
- *Trading:* 4 x half spread x 0.35 (what is left after trades cancel: a source's 65%, flat) x (share of a side renewed + 4.5% for restoring equal weights). Half spread by the notes of round 5 for a list spread 22/22/44/12 over places 1-500, -1000, -2000, beyond: 0.12% (2003-05), 0.09% (2006-07), 0.17% (2008-09), 0.09% (2010 on). Share renewed: measured by Chen and Velikov for each signal in the 2020 release (`PortCosts`, request `ml_osap_costs`), mean of first and last tenth; middle of its class where a signal is missing. Whether their figure counts one or two sides is settled by last month's return, which renews about 90% of a side: above 120% all are halved. Stop if the middle signal is not between 5 and 20%. If the request is refused: 5% a month for signals renewed yearly, 9% half-yearly, 15% quarterly, monthly ones 45% (price, trading, options, events) or 15% (others).
- *Short side:* fee of 1.2% a year and the T-bill rate (French; lost on the short money) on the dollars short that are left after positions cancel. T-bills are not subtracted a second time: a long less short is already over T-bills.
- *How much is left after cancelling* cannot be seen in the portfolios. My estimate K = 0.8 x root(M/n) x (swing of the book / mean swing of its sized parts; this year's shares over the last 60 months; M names of the size sort, n the square of the mean root of names on both sides) was strict on my made-up books; **the skeptic built some on which it is half of the truth,** because styles that hedge each other calm the book and leave the dollars. So K does not decide alone. True shares on both sets of made-up books: 0.15 to 0.54.

**The gate, on A.** Ratio (mean over swing, times root 12) at least 1.0 before costs in 2005 to 2021, at least 0.75 before costs in 2013 to 2021, and at least 0.7 after costs in 2005 to 2021. Three answers, fixed now:

| Answer | When |
|---|---|
| **open** | both conditions before costs hold, and 0.7 after costs holds with the larger of K and 0.55 left |
| **closed** | a condition before costs fails, or 0.7 after costs fails even with 0.25 left |
| **hangs on the cancelling** | everything between. The firm-level file would measure the positions without a return; the head decides whether that is worth the load. 0.7 is then asked once more, with the measured share |

The head's three conditions read with K alone stand beside it.

**Shown with it, deciding nothing:** each year; 2005-08, 2009-12, 2013-21; number of signals; without January 2021, without March 2020, without March to May 2009; without the best three months of each span; largest share of one signal in any month; floor of 50 names; with the 26 signals; by kind of data; spread at one and a half times and twice; fee of 2%; swing, largest loss, money a year for a dollar on each side and for a fully paid book; mean link between signals; break-even K.
**Second line, a book without shorts:** the long sides of the same signals, equal shares, less the market (French), and less all names of the size sort at equal weights (else it measures small against large): points a year, swing, ratio, beta. Costs with nothing cancelled. No gate.
**Settled for a second programmer:** the eleven readings at the end of the skeptic's note hold.
**Looks:** A, B, C and the long line are four rows in the log. Nothing is changed after the figure.

### Settled on 30 December after the turnover file was opened, before any figure of return

The rule was committed at dac8dc09. The file (`next-level/data/osap_costs.md`; only names, dates and turnover read) needs these readings:

1. `turn` counts **one side** (last month's return 74%), so nothing is halved. Middle signal 6.5%, inside the 5 to 20% asked. Each signal gets the mean of ports 1 and 10, 2005 to 2017 (the file ends there), for all years.
2. 145 signals are found by name. `STreversal` takes `Mom1m` (74%). The five signals of the same calendar month (`MomSeasonShort`, `MomSeason`, `...06YrPlus`, `...11YrPlus`, `...16YrPlus`) are new every month, but the 2020 release renewed them more rarely: they take 74% as well.
3. Every other missing signal takes the middle figure of its class among those found: renewed monthly and price, trading, options or event; renewed monthly and other; renewed every 3 or 6 months; yearly or rarer. An empty period means monthly.
4. **After costs, one line:** net = published or delayed return of the book - trading - left x (fee + T-bill) x sum of sizes. `left` is K, the larger of K and 0.55, or 0.25.
5. In the year's list "36 monthly returns in the 60 months to December" and the size need the same 60 months; a swing with fewer than 36 good months does not occur.

### What to expect

- The average signal: about 2.3% a year at 8 to 10% swing, ratio 0.25. The book's ratio is that divided by "book's swing over the parts' swing" (0.2 to 0.35): **0.7 to 1.2 before delay and costs.**
- **Costs in units of the ratio:** with K they come to 0.4 to 0.5, whatever cancels, because cancelling shrinks the swing as well; with 0.25 left and a book that swings 2.5% about 0.3, with 0.55 about 0.6. So "0.7 after costs" asks for 1.0 to 1.3 before them.
- Chance in 100 that the head's three conditions hold, months drawn by lot, costs of 0.4: true ratio 0.6: 2; 0.8: 12; 1.0: 34; 1.2: 65; 1.4: 88. The three are nearly one: the condition after costs alone gives 35 at a true 1.0.
- **My judgement: about 10 in 100 open, 15 to 20 "hangs", 70 to 75 closed.** A closed gate does not say that nothing is there; it says that it is not enough for this account.

## The skeptic on the rule

Verdict "stands after named repairs" ([note](../notes/models-r06_skeptic_rule.md)). No look ahead of weight found; the choice of the 212 rests on the papers' own years. All eight repairs are in: K no longer decides alone, both timings must hold, the factor of two in turnover is settled, thin months are missing everywhere, both chances are stated, the rest are lines beside. He computed no return.

## Part 2: the map by fingerprint (no return)

Plan and rehearsal: [`models-r06_map_plan.md`](../notes/models-r06_map_plan.md). Requests: `ml_osap_firm` (1.93 GB, only if the gate opens or hangs), `ml_osap_costs` (51 MB, needed for the gate).

**The map would work.** Rehearsed on two price sets the desk has, with the names hidden: 98.6% of the shares found (97.0% of the vanished, 98.9% of the living), and the 27 matches under another symbol agree in the largest day of every matched month as well, so there it is most likely the symbol that differs.

## Part 3: the card (expectations written before the figure)

`ml_signal_crowd`. In short: neutral, a dollar on each side, 1 to 5 points a year over T-bills in 2005 to 2021, fully paid half of that; since T-bills pay 3.8% about -1.6 to +2.5. Long only: the market plus 0 to 2 points. Chance to end as Passed: about 3 in 100 (judgement). And a running book would lack fresh signals: the file comes once a year.

## Results (30 December 2026, one run)

**The gate is closed.** All conditions fail on form A, the last one even with the kindest assumption about cancelling. Note [`models-r06_quant.md`](../notes/models-r06_quant.md), figures `notes/r06_gate1.json`.

| Ratio, published timing / a day later | asked | A equal shares | B shrunk mean and variance | C accounts, price, trading |
|---|---|---|---|---|
| before costs, 2005-2021 | 1.0 | 0.73 / **0.62** | 1.36 / 1.02 | 0.61 / 0.53 |
| before costs, 2013-2021 | 0.75 | 0.79 / **0.66** | 1.12 / 0.77 | 0.66 / 0.57 |
| before costs, 2017-2021 | | 0.24 / 0.09 | 0.39 / 0.06 | 0.18 / 0.10 |
| after trading alone, a day later | | 0.44 | 0.68 | 0.40 |
| after all costs, a day later: K / 0.55 left / 0.25 left | 0.7 | **0.00 / -0.22 / 0.14** | 0.30 / -0.38 / 0.19 | -0.03 / -0.17 / 0.14 |
| a dollar on each side, after costs with K: a year over T-bills, largest loss | | 0.6%, 28% | 2.7%, 32% | 0.4%, 28% |
| fully paid: the same | | 0.3%, 15% | 1.3%, 18% | 0.2%, 15% |

"After costs" is an estimate everywhere: spreads are interpolated, the fee is assumed, the dollars left after cancelling were never seen.

**What the signals are worth together:** the average signal has a ratio of 0.18 before costs, all together 0.73. **More, but only as calm:** the swing falls from 10% to 2.4%, a dollar in the book earns no more than a dollar in one signal. After costs between -0.2 and 0.15 is left, which cannot be told from zero.
**It is uneven.** 2008 and 2021 give 18 of 30 points; 2017 to 2020 lost in every form. 95% range of the 0.62 with blocks of six months: 0.02 to 1.22, so a true 1.0 before costs is not excluded. That does not save the book: the costs decide.

**Form C, the only one that could run:** 0.61 and 0.53 before costs, nothing after them. It hardly differs from A (their months move together at 0.96), so analysts' estimates, options and holdings are not what is missing. It does not show that the desk could compute these signals itself.

**Form B does not reopen the round.** It is a broad book (39 to 91 signals' worth, largest share 5.6%) and meets both conditions before costs. But a day's delay and trading alone bring it to 0.68 before a dollar is borrowed, and since 2017 it has earned next to nothing before any cost. It passes 0.7 a day later only on a fund's terms: half the spread, a fee of 0.35% and interest on the short money.

**Long sides against the market:** +0.4 points a year before costs, -0.1 after them; a day later +0.3 and -0.2. As `eq_composite` had warned.

## The skeptic on the result

"Closed" stands ([note](../notes/models-r06_skeptic_result.md)). No error found that pushes A down. In hindsight A reaches 0.99 without the whole of 2009, still under 1.0. He corrected three wordings, taken over here: the range (wider with blocks), "four times the ratio" instead of "four times as good", B since 2017. The lead recomputed ranges, spans and trading costs from the saved months: the same.

## The recomputation

`rc-checker` rebuilt form A from the text with own code and fixed his figures at 17:13, five minutes before the real run ([note](../notes/models-r06_checker.md)). Months before costs, K and dollars short agree to the last digit, returns after costs within 0.0005 points a year. He asked two things the text left open (month of the names in K, measure of the largest loss); neither moves the answer.

## What the next round should do

1. **Not load the firm-level file for this idea.** Better cancelling cannot save a book that has 0.44 after trading alone.
2. Not join published signals again in another way on these years: three forms are on record, and the kindest has faded.
3. What a neutral book of US shares needs is written down now: about 1.1 to 1.3 before costs, a day later. The short side costs a private account 2.4 points a year for each dollar short, before any gain (more since 2022, when T-bills pay 3.8%).
4. **Keep the map** ([plan](../notes/models-r06_map_plan.md), "For a later round"): it is the way to accounts and market values for shares that have vanished, whenever a question needs them and not a list of signals.

## Feedback of the head

**Verdict, 30 December 2026: useful negative.** Gate 1 closed by the rule written before the figure.

- *Good:* a gate that costs minutes stood before a load of 1.9 GB and weeks of work; the rule asked for a day's delay both ways and for three answers instead of one, because the lead knew what the portfolios cannot show. The form that would have tempted (B, 1.36 before costs) is taken apart on the page: a day later and after trading it is under the bar, and since 2017 there is nothing.
- *Weak:* what is left of the dollars short after positions cancel stays an estimate; here it did not matter.
- *What stands for all departments:* 175 published signals together leave nothing after costs since 2005, and next to nothing before costs since 2017. With `models-r05` this closes US shares ranked by anything published, by price or by accounts, for this desk. Matching firm files by the fingerprint of returns works (98.6% found in the rehearsal) and is kept.
- *Where next:* the department rests, but for the January fit.
- *Where not:* a fourth way of joining these signals.
