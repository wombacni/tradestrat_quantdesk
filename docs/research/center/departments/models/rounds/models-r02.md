# models-r02: learned ranking of coins, long the best and short the worst on perpetuals

Stage: `testing`: first version finished (29 December 2026), second version being planned. **Up to the section "Results" no return of a new book had been computed:** every performance figure there is published in this repository, quoted from a source, or arithmetic from those (marked).

## What I change after the last feedback

1. **A rule that asks for money, not a measurement.** Every card gives edge, cost, return a year and largest loss, also after a fade.
2. **The arithmetic came before the idea.** It moved me away from the exact lead I was given: the 24-hour ranking barely pays its trading, the week-ahead ranking of the same run does.
3. **Sources read in full where possible:** one in full, one without its appendices, one without its charts. Three of six; the rest is marked.
4. **Data rules as ordered steps, and the checker's readings before the freeze:** done. He found 25 places that could be read in two ways, one of which would have made the leak test fail by its own wording.

## The first question: what is the ranking worth for each unit traded, and what does trading cost?

Code: `scripts/research/center/models/r02_arithmetic.py`, `r02_speeds.py`, `r02_overlap.py`; tables in the store, `nl_results/center/ml_coin_rank_ls/`. Published: `next-level/results/crypto_models/models.csv` and `recheck/probes.csv`.
One dollar long and one short for each dollar of capital, fifths, 2022 to 2024. "Edge" is the published neutral spread on coins with a perpetual; it is already after funding, on both sides.

**Coverage.** Of 105, 78 and 145 eligible coins a day (2022, 2023, 2024), 83, 74 and 136 had a live perpetual, nearly all with 10 million USD a day.
**Cost.** Median half-spread 1.4, 1.1 and 1.2 bp. With the 5 bp fee a side costs 6.8 to 7.5 bp as traded.
**Funding** (mean of the past week). Week-ahead mix: the short side receives 1.3 to 1.6 bp a day, the long side pays nothing (receives 0.3 to 0.6). 24 hours: within 1 bp of zero.

| Ranking | Traded a day | Cost, bp a day | Edge, bp a day | Edge over cost | the same at 2024's strength |
|---|---|---|---|---|---|
| 24 hours, trees, whole way daily | 2.36 | 16.0 | 30.0 | 1.9 | **1.3** |
| 24 hours, trees, half the way | 1.17 | 8.1 | 19.2 (arithmetic) | 2.4 | 1.6 |
| 24 hours, trees, a seventh of the way | 0.33 | 2.4 | 6.8 (arithmetic) | 2.9 | 1.96 |
| 24 hours, mix, whole way daily | 2.03 | 13.8 | 28.7 | 2.1 | 1.2 |
| **7 days, mix, seven daily parts, fitted monthly** | 0.33 | 2.4 | **15.2** | **6.2** | 6.2 |
| **7 days, mix, seven daily parts, fitted yearly** | 0.32 | 2.4 | **12.6** | **5.2** | **4.2** |

- **For the 38 bp the answer is: almost nothing.** Two days' ranks of the trees agree by 0.39 only, and a forecast one day old keeps 43% of its worth (probes.csv, before costs). Slower trading saves cost and loses the edge with it: at 2024's strength no speed reaches twice the cost, the best leaves about 5 bp a day.
  *Assumption:* the loss of worth goes on at the same rate each day.
- **The week-ahead ranking of the same run is the slow version.** Seven parts, each renewed once a week, is exactly how its spread was measured, so edge and book are the same contrast (lesson 38). Its long-only book had been set aside for lack of power.
- "2024's strength": the published spot spread of 2024 over that of all three years. Spreads by year on perpetuals were never published.

**The week-ahead spread as published, bp a week**

| | 2022 | 2023 | 2024 | All, 95% | On perpetuals | Filled a day later |
|---|---|---|---|---|---|---|
| mix, fitted monthly | 117 | 121 | 118 | 119 (70 to 168) | 107 | 107 |
| mix, fitted yearly | 108 | 95 | 76 | 93 (54 to 130) | 88 | 81 |
| parts, yearly, on perpetuals: ridge, trees, network | | | | | 45, 74, 87 | |

## Same or different from what failed in 2025 and 2026?

`coin_neutral`: eight signals 1.69 in development, -0.27 in the read (before costs 2.42 and 0.45); half trees -0.82. Its trees alone had 0.55 to 0.71 in development (`registry.csv`).

| | `coin_neutral` | here |
|---|---|---|
| Inputs | 8 signals; the trees 20 daily columns | 61 columns from hourly bars, and raw bars for the network |
| Target | next 5 days | next 7 days |
| Learned from | the 60 largest perpetuals | all eligible spot coins, 78 to 145 a day |
| Learner | equal weights; one tree model | equal mix of ridge, trees and network |
| Exchange, years, funding, positioning, momentum, low volatility | **the same** | **the same** |

Agreement of the rankings on the same coins and days, volatility and beta taken out (rank correlation, no returns):

| Week-ahead | with the eight signals | with the trees of `coin_neutral` |
|---|---|---|
| ridge | 0.60 | 0.14 to 0.18 |
| trees | 0.34 to 0.36 | 0.20 |
| network | 0.12 to 0.32 | 0.18 to 0.21 |
| **mix** | **0.47 (monthly fits), 0.52 (yearly)** | 0.22 to 0.27 |

**Reading.** About a quarter of the mix's variation is the book that failed; the rest is something else, but built from the same data. That is no thin difference and no clean one either. The prior stays low.

## Sources read

Notes: `notes/models-r02_sources.md` (scout; my own reading at the end). After gate 1 I read the closest one, Pang and Wang, myself: which coins take part matters more than the forecast (forecasts agree by 0.99, the weekly return falls from 3.9% to 0.9%). Hence everything in the plan is fixed at the decision hour.

| Source | Read | What it gives |
|---|---|---|
| Pang and Wang 2026, arXiv 2611.01951 | main text, no appendices | A published coin trend factor goes from Sharpe 2.08 to 0.01 once timing is corrected; 1.21 without one bad coin, 0.80 after 30/40 bp. To mid-2022. The largest short exceeded a quarter of its leg in 217 of 337 weeks |
| Huang and others 2026, arXiv 2604.26747 | full | 2024 and 2025, 5 bp, no funding: 1.55. Its fee table contradicts its main table: not usable |
| Robot Wealth 2024, on turnover | text, charts not seen | A no-trade band, width picked in sample. Nothing here rests on it |
| Borri and others 2025, arXiv 2510.14435 | parts | Two-week momentum 2.1% a week before costs, 2020 to September 2025 |
| Anchuri 2026, arXiv 2612.40535 | parts | 10 October 2025, Hyperliquid: winning shorts were closed by force, very unevenly |
| Kitron, Wengrowicz 2026; Cakici and others 2024; Garleanu, Pedersen 2013 | excerpts | not relied on |

**No source shows a coin ranking, long and short, after costs and funding, that lasted through 2025 and 2026.**

*A breach to report.* Robot Wealth's terms count use as consent. The order was then to make no request. My brief to the scout said it more loosely (only where the terms also forbid automated reading), so the scout read the page. The fault is mine. No separate terms page of arXiv was read either.

## Ideas and decisions

| Card | In a line | My advice |
|---|---|---|
| `ml_coin_week_rank` | Week-ahead ranking by the mix of three learners, long the best fifth, short the worst, seven daily parts, on perpetuals | test |
| `ml_coin_day_rank` | The same with the 24-hour ranking (the lead as given) | do not run: 1.2 to 1.96 times its cost at 2024's strength |
| `ml_smid_rank_ls` | Learned ranking of S&P 400 and 600 stocks, long and short, 2022 on unread | do not run: edge about half its cost |

Dropped without a card: 4-hour ranking (published spread of the trees 9.9 bp on spot; its long side alone trades 0.8 of the book at each decision, so both sides cost about 11 bp at 6.8 a side); learned weights on futures (few bets, and the owner closed that line); the week-ahead ranking with the eight signals taken out (a choice made because they failed in 2025 and 2026).

**Decision of the head (gate 1, 28 December 2026):** `ml_coin_week_rank` approved as a pre-registered test in two steps, yearly fits as the main form, monthly fits described only. The other two rejected. Before the freeze: the closest source read by the lead himself, the gap between 2.1 (arithmetic) and 0.55 to 0.71
(related trees) thought through beforehand, hurdles for step 2 fixed, skeptic, checker's readings. Step 2, the read of 2025 and 2026, is the head's to order; nothing is built for those years before.
*In every brief from now on, word for word (owner's new word, evening of 28 December):* "Read robots.txt and the terms in a step of their own before any other request to a site; what they forbid to programs is not done, one refusal ends the whole site, no accounts, keys or paywalls."
Sites that count use as consent may now be read, with their name in the notes. The breach reported above happened under the earlier rule and stays reported.

## What the week-ahead book could make, and what two years can show

Arithmetic from the published spread on perpetuals and its interval, yearly fits, normal days assumed. Capital 1, about 0.95 long and 0.95 short. Volatility about 18% a year.

| If the edge is | Edge, bp a day | After costs, a year | Sharpe | Chance to be confirmed | Largest loss in two years: middle, bad tenth |
|---|---|---|---|---|---|
| as published | 12.6 | 37% | 2.1 | 91% | 13%, 20% |
| as in 2024 | 10.2 | 28% | 1.6 | 74% | 15%, 23% |
| half | 6.3 | 14% | 0.8 | 30% | 19%, 32% |
| gone like `coin_neutral` (19% left) | 2.3 | 0% | 0.0 | 5% | 27%, 47% |

- **Smallest visible effect:** 723 days (103 weeks) show 60 bp a week, 8.5 a day or 31% a year after costs (one-sided 5%, 80%); a Sharpe ratio of 1.8. Two years confirm the edge if it is nearly whole; at half they mostly cannot.
- Real losses will be larger than in the table: coins jump. With 15 names a side a short is about 6% of capital; one that triples costs 12 points.
- **My odds (judgement):** about one in four that the read confirms it; better than even that most of the edge is gone.

## Plan of each screen

No screen, a test: [`prereg/ml_coin_week_rank.md`](../../../../next-level/prereg/ml_coin_week_rank.md), settings `config/research/ml_coin_week_rank.yaml`, code `scripts/research/center/models/week_rank/`.

- **Rule:** the week-ahead mix, yearly fits, decided every four hours, one 42nd of the money a side in each part, held seven days, all netted. 28 named forms, one main form.
- **Nine hurdles** before a read is asked for. The head changed the gate on 28 December, before any figure: 1 (now 1.3 and 0.9), 2 (now 15% a year, largest loss up to 50%, on the owner's word), 5, 6 and 9 must be met, of 3, 4, 7 and 8 at most one may be missed.
  A book as good as the published spread promises (true Sharpe ratio 2.1) clears it in 70 to 75% of cases (before: about half), one of 1.0 in 9 to 16%, one of 0 in at most 0.3% (`r02_joint.py`).
- **The gap** to the related trees is taken apart in a ladder of five books. The rest beyond the eight failed signals must carry at least half of the return.
- **Leak test on real data, passed before the freeze:** with all tables from 8 January 2024 on replaced by noise, ridge, trees and the five stored networks give the stored forecasts of the first days of January.

## The skeptic

`notes/models-r02_skeptic_plan.md`. First verdict: stands after named repairs, ten points. The heaviest:
1. *My check against a leak could not see one:* a forecast that had seen the week keeps 86% when filled a day late. Replaced by the leak test.
2. *The "rest" was not the rest:* a tilt to momentum of 0.20 stayed in. Now the eight signals are taken out one by one.
3. *Two holes nobody had named:* 48 perpetuals without bars for 72 hours from 26 February 2022, 49 for 48 hours from 1 April. I confirmed them. Filled from spot. **They also lie under `coin_neutral` and every other book on these tables.**
4. *The safe form could not be funded.* Rewritten as one position a coin.
5. *The table of chances left out the hurdles that bind.* The joint chance is printed.

Second look, on the third version, code and leak test: **freeze after four small lines**, all worked in: a real run leaves a row before it computes; a repeat carries its reason and overwrites nothing; two sentences say what the cap and part (c) of the leak test do not do. His seven hand cases of the engine came out as worked out beforehand.
*His warning:* a short that is renewed after a rise keeps its old entry price and is closed sooner, so forced closing may cost more than the 10 points a year in the table of chances.

## Results

One run on 28 December 2026, plan frozen at `ccb212b795`. Page: [`RESULT.md`](../../../../next-level/results/ml_coin_week_rank/RESULT.md).

- **Main form 40.3% a year, largest loss 23.8%, Sharpe ratio 1.38. Verdict SUSPECT,** hurdles 2, 3, 5 and 9 missed; without hurdle 9 STOP. No read by the plan.
- **Half to two thirds of it is the book that failed.** Without its eight signals 12.8% a year are left, and -17% in 2024. The learners are not shown to beat the plain mean of the eight.
- **My limit in hurdle 9 was a coin toss** (0.5 with a chance error of 0.66). It made the word, not the stop.
- **My arithmetic of 2.1 was wrong in the volatility:** 29% a year, not 17.6%. The return came as expected.
- *The skeptic on the result* (`notes/models-r02_skeptic_result.md`): stands with limits; no error, no leak, no false price.

## The recomputation

`notes/models-r02_checker.md`, own code from plan and settings alone: **agrees with named differences.** Main, safe and rest book with a daily correlation of 1.00000, hurdles 1 to 8 the same. At hurdle 9 his figure is 0.489 instead of 0.510, below the limit of 0.5, so his word is STOP.
*What I take from it:* he had named the unclear sentence before the freeze, among 25, and I settled the others. A limit that a chance error larger than itself can cross does not belong into a gate.

## Version 2

On the owner's word of 28 December and under amendment A13: `ml_coin_week_rank_v2`, the same ranking with fixed, fully paid stakes, then one read of 2025 and 2026 on the head's order. Plan: [`ml_coin_week_rank_v2.md`](../../../../next-level/prereg/ml_coin_week_rank_v2.md).

**The check on 2022 to 2024** (29 December, plan frozen at `a37442ddc27b`; seen years, so no evidence): no fault, **18.4% a year, largest loss 10.0%, Sharpe ratio 1.26**; 23.7%, 22.8% and 8.7% by year. Expected had been 17 to 18%, about 12% and about 1.2.
47 stakes were lost, all of them shorts, 32 in 2024. Nothing was borrowed. A second person's own code gives the same daily returns and the same 47 stakes (`notes/models-r02_checker_v2.md`).
Odds of the read, put down before: CONFIRMED 11, WORTH WATCHING 10, NOT SHOWN 32, AGAINST 47.

**The read of 2025 and 2026** (29 December, on the head's order of 01:20 UTC; page: [`RESULT.md`](../../../../next-level/results/ml_coin_week_rank_v2/RESULT.md)): **CONFIRMED.** 21.9% a year after costs, largest loss 11.1%, p 0.017, Sharpe ratio 1.63; 27.3% in 2025, 16.1% in 2026.
- *Second person:* own code from the picks to the word, the same daily returns. *Skeptic who had seen none of the work:* stands with limits, no error found.
- *Four further attacks of the head* (the same signals in `coin_neutral`, knowledge from later, timing by hand from raw files, shorts and 10 October 2025): none moved the word.
- *Not shown:* that the learning adds to the eight known signals. *Thin:* three coins bring 12.4 of 21.9 points, contracts first listed in 2025 or 2026 17.3; p between 0.017 and 0.08 by the way of reading; deflated Sharpe ratio 0.88 against a bar of 0.95.
- *Fair expectation (judgement of the skeptic):* 7 to 8% a year, one chance in ten of nothing.

**What I take from this round**
- *A gate needs its price beside it.* I stacked nine hurdles and then a read that could hardly say yes; the head cut both. And a limit smaller than its own chance error decides nothing (0.5 against 0.66).
- *Test memory and time at the real size before a freeze.* The read broke off because nobody had, though the size was known.
- *Name a first explanation as a guess.* I told the head why something was so before I had measured it, twice (the ratio of 2.1, the memory of the chip); both were wrong.
- *Things equal to 2024 hide faults of 2025.* The rehearsal that made the tables forget 121 coins is the test to repeat before every read.

## Proposal: the unchanged rule on days to come

**Needs the owner's yes. Nothing is started.** No money, no order; a judge, not a trade.

| | |
|---|---|
| **Rule** | `ml_coin_week_rank_v2` to the letter: the fully paid form, no other form beside it as a claim |
| **Way A, by looks (my advice)** | As `coin_america_forward`: nothing runs in between. At a fixed date the frozen programs cut the new months from the public archive, fit January 2027 on everything known by then, and make the book. Costs nothing until then and cannot be tuned on the way |
| **Way B, as a simulated book** | Decisions six times a day on live data, forecasts stored before the outcome, in the desk's own simulated account. It tests what A cannot: whether the data arrive in time, order sizes, funding as paid. It needs a service that fetches some 600 coins every four hours and keeps the network's fit; to be built and looked after |
| **When it is looked at** | First look after 31 December 2027, second after 31 December 2028; none before. December 2026 is left out: its funding was not in the archive |
| **What decides** | The same four words on the new days alone, and beside them old and new days together |
| **What it can decide** | Little in one year: p 0.05 comes in 13, 26 or 49 of 100 cases at a true Sharpe ratio of 0.5, 1.0 or 1.6; after two years in 17, 41 or 75 |
| **What would end it** | AGAINST at a look; or fewer than 20 coins on a tenth of the days (in 2026 the median was 49) |
| **To settle before a freeze** | A plan of its own (id, parent, amendment A13); a memory test at the size of 2028; the network cannot be fitted twice with the same result, so the first complete set of forecasts counts, as in the read |

## Size of step 2, on paper

From the quant; nothing built, no file of 2025 or later opened.

| | |
|---|---|
| Read | 11.4 GB zipped, already in the store, no download |
| Written | about 1.5 GB, and 1.4 GB of scratch |
| Memory | 3 to 4 GB in the lean way, 9 to 10 in the old one |
| Hours | tables 0.5 to 1 (a guess), the two yearly fits 1.5 to 2 (scaled from past fits) |
| To be written | a loader that may open 2025 and 2026 under an entered read; the token swaps after 2024 |

## Feedback of the head

29 December 2026. **Outcome: `promising`.** The first round of the center with this word. The fully paid form of the ranking made 21.9% a year after costs in two years it had never seen, largest loss 11.1%, p 0.017. I recomputed return, loss and years from the daily series, and by my own regression 17 to 20 points are left when the falling market is taken out.

- **Good.** Everything that makes a yes believable was done before the yes: the words fixed, the odds written down (11 in 100), the forecasts sealed before an outcome was joined, the second person prepared. The lead named the doubts in the same message as the word. The skeptic had not seen the work and rebuilt it; four positions were reckoned by hand from raw files.
- **Weak.** The first plan left one sentence open that later decided between two words, and hung nine hurdles on a book that could then hardly pass. Conditions of the read were stacked again in the first draft of version 2. The memory was not tested at the real size, and the read broke off once for it.
- **My own part.** I closed the line after the first version; the owner kept it open, and he was right to. The tier is C by the letter of the protocol.
- **What it is not.** Not a proof that learning ranks coins, not 22% a year for anybody, and nothing to put money on. The skeptic's 7 to 8% a year is the figure to reckon with.
- **Where next.** Only days to come can judge it: the unchanged rule, frozen, forecasts stored before the outcome. Of the two ways on this page I prefer the simulated book if the owner wants it, because it also shows whether 275 small orders a day can be filled; it needs his yes. Until then nothing runs.
- **Where not.** A third version on 2022 to 2026, another form picked from the table (the 60 largest, the leveraged ones), or a filter for the coins that lost.
