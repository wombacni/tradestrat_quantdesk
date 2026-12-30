# masters-r04

Department `masters`, fourth round, 30 December 2026. Stage: `scouting`.

**In one paragraph.** Nothing here promises the 0.75 that a strategy needs. The hoped-for condition is not published by anybody, and in the energy margins, the only ones the store can carry, a wide gap closed about as fast with a full as with an empty store (years to 2005, no pattern over four gaps). The later delivery months already show most of that closing. Near against far delivery of one good is the best ground: eight cheap goods that move independently of each other and of stocks, but the published gain is small and its ratio stays near 0.4 after costs at full size. **My advice: close without a test.**

**Question.** Raw material and product, near and far delivery, two grades of one good are tied by nature. When such a gap is wide, does the state of the store (full or empty, seen from the slope of the curve on that day), the season and the positions of hedgers say whether it closes, and does a neutral book on it earn more than it costs?

## What I change after the last feedback

- **The cost is sourced before the return.** Tick, contract size and fee of every leg are written down first; what a missed minute between two legs costs is measured from the data's own noise, before any rule.
- **The step that decides is the most exact line of the plan** (round 3: the uncharged cases were the plan).
- **Pages of the desk are read to their end** (round 3: a dead trade came back as a card).
- **Access is a step of its own**, done by me before a scout opens a site.
- From `models-r05`: a Sharpe ratio of 0.75 in twelve years needs a true one near 1.0 after costs. From `cross_asset-r04`: the sign must not hang on the fill.

## Searches of the memory

`research_center.py search` with: crack spread, crush soybean, calendar spread futures, storage inventory backwardation, wheat Kansas Minneapolis, hedging pressure, spread, futures, storage, season, refinery, crack, crush, grain, wheat, oil, cattle, gas, corn, curve, inventory, commodity, commodities, roll. Nothing on a spread inside a chain. Read besides: `x_futures_eight_signals` (hedging pressure, season, basis momentum between 57 markets: 0.71 to 2012, 0.00 after), `x_futures_premia_check`, `ff_t2` (commodity carry flat after 2009), `P12` (crowded speculators, five funds: dropped).

## Access, looked at before any scout (30 December 2026)

| | Sites |
|---|---|
| robots.txt lets us in | farmdoc.illinois.edu (one request in 10 seconds; holds the papers of the NCCC-134 conferences), ideas.repec.org, econpapers.repec.org, fmg.ac.uk, jbs.cam.ac.uk, publikationen.bibliothek.kit.edu, dr.lib.iastate.edu (10 seconds, no /search), lup.lub.lu.se (7 seconds), dspace.cuni.cz, arxiv.org, ers.usda.gov, clutejournals.com, ou.edu (only /content/dam), sfu.ca, bauer.uh.edu, webarchive.ucr.edu and www.sba.hub.hit-u.ac.jp (no robots.txt) |
| **Closed from now on** | ageconsearch.umn.edu (answers programs with a challenge), cmegroup.com (terms forbid robots and use for language models; refused the connection), mpra.ub.uni-muenchen.de and cftc.gov (robots.txt names our kind of program); found by the scouts: eia.gov (refused two pages after one was read), ice.com (terms forbid robots), research.tilburguniversity.edu and novaresearch.unl.pt (refused), arefiles.ucdavis.edu (bars AI) |
| Closed before | mdpi.com, sciencedirect.com, link.springer.com, papers.ssrn.com, nber.org, cambridge.org, core.ac.uk, cfainstitute.org, alphaarchitect.com, interactivebrokers.com, seekingalpha.com, substack, spglobal.com, scribd (login) and the lists of the other rounds |

**Slips.** One page of ICE was opened before its terms were read (nothing of it used). On scotthirwin.com and jpmcc-gcard.com robots.txt was read, terms were not found or not looked for. I listed ice.com and eia.gov as allowed after robots.txt alone.

## Sources read

Two scouts: [processing margins](../notes/masters-r04_processing.md), [near against far delivery, and cost](../notes/masters-r04_calendar_cost.md). I read again: Bianchi and others (table 1 and text), Yan and others (text), the digest of Li and Hayes.

- **The head's condition is unpublished.** No source shows that a wide gap closes with one state of the store and widens with the other. The curve's slope, the use of refineries and stocks explain how wide a gap is today, not where it goes.
- **Margins:** abstracts from the 1990s say that rules earned money, none with money at risk stated. A bachelor thesis is the only later test read in part: crush rules shrink after 2012, several crack and cattle rules turn negative.
- **Near against far:** always short the near month paid in wheat, corn, rice, hogs from 1992 to 2019, but over all 21 goods only 0.46% a year, not different from zero. The gain from going before the index funds' roll is gone since 2012 (Irwin, Sanders, Yan).
- **Cost:** a listed spread order costs 1.1 to 2.2 ticks in corn, soybeans, live cattle, hogs (Ma and others 2026, medians read off a figure), about half of two single orders. For the other goods no figure was found.
- **Not found or closed:** the full papers of Girma and Paulson, Simon, Mitchell, Szymanowska, Boons and Prado, Mou. Nothing on wheat grades.

## The count

`scripts/research/center/masters/r04_panel.py`, `r04_count.py`, `r04_count2.py`; output [one](../notes/masters-r04_count.txt), [two](../notes/masters-r04_count2.txt). Prices to 2021. No return of a rule. Near month left before notice: after the 15th of the month before delivery the next one counts as near.

**What the store carries**

| Chain | Days with matched delivery months | Wide gaps to 2005, full and empty store | 2006 to 2021 | Half-life of the level to 2005, full and empty |
|---|---|---|---|---|
| Heating oil and crude | 95% from 1983, settlements | 20, 40 | 18, 5 | 3.4 and 3.0 weeks |
| Gasoline and crude | 96% from 1985, samples to 2005 | 23, 38 | 25, 8 | 3.7 and 4.9 |
| Gasoil and Brent | all from 1989, samples | 19, 21 | 18, 13 | 5.6 and 4.9 |
| Brent and WTI | 96% from 1989 | 20, 31 | 41, 14 | 5.6 and 3.0 |
| Soybeans, meal, oil | **37%**, near harvest only until 2015 | none measurable | 8, 1 | - |
| Feeder, corn, live cattle | **19%** | none | none | - |
| Hogs, corn, meal | **31%** | none | 9, 4 | - |
| Kansas and Chicago wheat | 57% | none | 11, 2 | - |
| Gold, silver, platinum, palladium | nearly all | 2 to 13 a pair | 3 to 8 a pair | two and a half to five years |

A wide gap: more than one deviation from the mean of the same season in the five years before; a new one only after the level has crossed its mean. The half-lives use the season's mean known afterwards, which makes them too short.

- **The four energy gaps are worth three independent ones.** They swing 10 to 23% of the raw good's value a year.
- **The curve knows.** Of a gap of 1.00 in the first heating oil contract the third contract shows 0.52 on the same day; nine weeks later the first stands at 0.36. What is left to a trader is at most a sixth of the gap, less without hindsight. This comes close to a result, so I say it openly: it is made of levels, on years to 2005, and no position was computed.
- **Near against far:** 33 goods, worth about 30 independent series. With an empty store the pair swings about twice as much as with a full one (Chicago wheat 19 against 6% a year, gas 25 against 10%). That is the only strong trace of the store, and it speaks of size, not of direction.
- **Positions of hedgers and speculators** exist weekly for all eight goods and the energy ones (1986 to 2021, gas from 1990). Not used on a card: no source gives them a say in a spread, and hedging pressure between markets had faded (`x_futures_eight_signals`).
- **Cost decides which goods count.** Cost of holding a year, in parts of the pair's own swing, must stay under 0.15 on years to 2005: corn, soybeans, Chicago wheat, live cattle, hogs, gas, sugar, cotton. Crude and gasoline fail by it (0.16, 0.20), the metals clearly.

**Is it real or a trick of the samples?** To 2005 the samples of crude and gas ARE the settlements (equal on 100 and 96% of days). After 2005 they are not: middle distance 14 basis points in crude, 24 in heating oil, 79 in gasoline. Weekly moves of a pair measured both ways agree at 0.92 in crude, 0.96 in gas, 0.78 in heating oil. Day-to-day bounce (minus 0.1 to minus 0.5 from one day to the next) would hand a false gain to every rule that bets on yesterday's move turning; a lag of a day takes most of it away. Positions by the zone of the curve feel it little.

**A missed minute.** Near and far are one order, no leg can be missed. In a margin the legs are single orders: one minute moves crude by about 0.1% to either side (35% a year, 390 minutes a day, arithmetic), about as much as the whole round trip costs. It adds scatter, no loss by itself, unless one leg is filled only when it runs against us.

## Ideas and decisions

Ratio: Sharpe ratio after costs. Seen: chance in 100 in 2006 to 2021, one-sided 5%.

| Order | Card | Ratio, full and half size | Seen | 0.75 or more measured | A year over T-bills at a swing of 10% | Largest loss | Advice |
|---|---|---|---|---|---|---|---|
| 1 | [`ma_near_far_store`](../../../ideas/ma_near_far_store.yaml) | 0.4, 0.1 | 45 to 48; 11 | 8; 0 | 4%, 1% | 20 to 30% | best ground, still too thin |
| 2 | [`ma_margin_beyond_curve`](../../../ideas/ma_margin_beyond_curve.yaml) | 0.4 to 0.5 with hindsight, 0.2 | 48 to 60; 20 | 10 to 15; 1 | 4 to 5%, 2% | 25 to 35% | condition not seen; lots too large |
| 3 | [`ma_reverse_crush`](../../../ideas/ma_reverse_crush.yaml) | 0.3, 0.1 | 33; 11 to 15 | 4; 0 | 3%, 1% | not reckoned | data missing |
| 4 | [`ma_last_weeks_long`](../../../ideas/ma_last_weeks_long.yaml) | not reckoned | - | - | - | - | reject: needs delivery |
| 5 | [`ma_grades_and_metals`](../../../ideas/ma_grades_and_metals.yaml) | - | under 20 | - | - | no bound | reject: too few cases |

**When stocks fall:** the pairs and margins have no link with the S&P 500 (weekly correlation -0.13 to 0.06 in all that are used). The books would neither help nor hurt; a cushion is not to be expected.

**The account.** One listed spread in each of the eight goods swings about 7,400 dollars a year and fits 100,000. It moves goods worth about 530,000 dollars, so it stands on margin money. Fully paid without a loan the same book swings 1.4% a year and earns about half a per cent at full size.

## My advice, and the plan if the head decides otherwise

**Close without a test.** Both cards joined, at full size, with hindsight in the second: about 0.7 before costs, about 0.5 after. That is a chance of 16 in 100 to measure 0.75, and about 3 in 100 by my own judgement that it becomes Passed. The owner wants no time on poor prospects.

If a test is wanted all the same, the plan's main points (no figure has been computed for them):

1. **Headline, one book:** eight near-far pairs and three energy margins (heating oil, gasoline, gasoil), each with the same risk by the swing of the last year, scaled to 10% a year. Its parts are shown and decide nothing.
2. **Pairs:** signal from the curve two closes earlier (lag 1). Near below far: short near, long far. In the lowest tenth of its own last five years: nothing. Near above far: long near, short far. Change of side only after five days in the new zone. Out of the near month by the 15th of the month before delivery.
3. **Margins:** distance of the first margin from its season's mean of the last five years, less the distance the third contract still shows, compared with the closing speed estimated on past years only. Bet on closing only for what the curve leaves over.
4. **Costs:** listed spread at the ticks on the card, two single orders as the hard case; fees 2 dollars a contract and side.
5. **Gate on years to 2005:** ratio after costs of at least 0.5 and above zero at two single orders, and neither wheat nor gas alone carries it. Missed: stop, 2006 to 2021 stay unread for this rule. Yardstick: T-bills, and beside it always short the near month in all eight, so that the store has to add something.
6. **Known beforehand:** the source of the pairs covers 1992 to 2019, so 2006 to 2021 are not blind.

## What the next round should do

- Not another condition on the same margins. Reopen beans, cattle or wheat grades only with prices by delivery month for every day (paid data, the owner's decision; I do not propose it at these sizes).
- What stands for others: spread orders cost half of two single orders; samples after 2005 must not feed a rule that bets on yesterday's move turning; the curve's own forecast has to be taken off before any "wide gap closes" rule is believed.

## Feedback of the head

**Verdict, 30 December 2026: useful negative.** Five cards, none tested, no year of 2006 to 2021 touched.

- *Good:* my condition (a wide gap closes with a full store and widens with an empty one) was put to the levels before anything else and is not there; and the lead took the curve's own forecast off first, which kills "a wide gap closes" for good: the third month shows half of it on the same day.
- *Weak:* several key papers were closed to us, and the ratios of the cards are scaled from levels, not from a source.
- *What stands for others:* a listed spread order costs about half of two single orders; samples after 2005 bounce and must not feed a rule on yesterday's move.
- *Where next:* not another chain of goods. The center has a signal that ranks and dies at the cost of trading; there the cost itself is the question. That goes to `crypto`.
- *Where not:* margins, near against far, grades, without daily prices by delivery month.
