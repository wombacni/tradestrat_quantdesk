# Second looks: the "interesting, not proven" shelf, checked again (27 Dec 2026)

**In short.** Eight looks, one combination, 60 rows in `scripts/research/search/second_looks/trials.csv`. All in-sample, to 2021 (coins 2024); no locked period was read.
Three finds hold on data they were not found on, each smaller or less certain than it sounds: **cover while the VIX curve is inverted** (modelled fund, 2006 to 2010), **January in smaller European
companies** (published data; a fund collected nothing from 2015 on), **the hedged calm-and-profitable book** (64 earlier years, a third of the size). The closed-end discount sort survives what can be checked.
Four weakened. **The avoid list does not help the books.** None of this is a proven strategy, and nothing here improves momentum. Section 5 ranks what is worth more work.

Sections 1 to 3 were written before any figure of this round. Sections 4 and 5 are the results.

## 1. Shortlist, written BEFORE any figure of this round was computed

All entries with the status "interesting" or "candidate" in the area files. (a) other data for the unchanged rule, (b) cleaner comparison, (c) combination with a reason,
(d) another use. "Look" = chosen for step 2. The rank mixes the chance that a second look changes the verdict with what the owner wants.

### Chosen

| Rank | Id | What, and its figure | Why not promoted | What a second look adds |
|---|---|---|---|---|
| 1 | `co36 a` | Bitcoin and Ether over the weekend after a rising week: 97 bp gross, 76 net (t 3.3), 187 trades | difference to falling weeks t 1.6; best of nine | (a) Bitcoin January 2012 to February 2015, Ether and Litecoin at Kraken before 2018: not read by the third pass |
| 2 | `ev25` | Market or T-bills by the last newsy months: +2.2 points a year over the same exposure (t 2.8) | the sample is the paper's; t 1.2 since 2000 | (a) single countries, with the paper's months abroad; so far only three regions were looked at |
| 3 | `VO03` | 90% SPY, 10% VIXY while VIX > VIX3M: Sharpe 1.00 against 0.88, t 1.5, 2011 to 2021 | one decade, mostly 2020 | (a) July 2006 to 2010 with a modelled fund: 2008 was never seen; (b) the signal alone, stock halved |
| 4 | `HO11 b` | Stocks sold by funds with outflows: +18.6 points, 22 months; 13F retest +0.8 (t 0.2) | one rebound after one crash | (b) a cleaner 13F measure: only managers who sell across the board, so that the sale is not a choice; 24 quarters |
| 5 | `US39 b` | Calm, profitable small companies with the market sold short: 4.9% a year, loss -9%, correlation -0.33 | 4.5 years, one crash | (a) published portfolios from 1952 to June 2017: the same hedge through 1973, 1987, 2000 and 2008 |
| 6 | `cf01 c` | Closed-end funds, widest discount fifth: +2.7 points on the equal weight (t 4.4) | living funds only, 542 are gone | (b) how bad must the dead funds have been to erase it; the sort among living funds that look like the dead ones |
| 7 | `DE08` | January: MDAX less DAX +142 bp (t 2.5) | 25 windows; August was larger | (a) small less large in the other European countries: named as the test by its author, not opened |
| 8 | `EA52` | TIP or IEF by commodity trend: +1.5 points (t 2.3) | best of 21; 2008 carries it | (a) inflation-linked against nominal bonds outside the US (WIP, BWX). British linker prices are not in the store |

### Looked at, not chosen

| Id | What, and its figure | Reason |
|---|---|---|
| `IN42` | Breadth washout, Sharpe 0.76, t 3.0 | being replicated in `breadth_gates`; not repeated here |
| `IS02 C` | Earnings loser still falling at 10:00, sold short: 26.6 bp gross (t 2.8) | (d) avoid list: used in step 3; on minute bars `news_clock` NC10 is testing it now |
| g, five largest coins, trend and volatility | 30%, loss 38%; owner's measure missed by 0.05 points | the staggered starts exist already: the money half holds in **0 of 10** later starts (`crypto_other`, third pass). Before 2018 "the five largest" at Kraken are two to four coins with today's survivors: no second look can lift it |
| `co09 b`, nine speeds on Bitcoin | loss limiters, 45% loss against 81% | answered in the third pass (start dates, resampling, 2012 to 2016). Only paper trading is new |
| `co10 a`, `co05 a` | QQQ above its 50-day mean; after option expiry: t 1.6, 1.3 | 2022 to 2024 of QQQ is locked; no options before 2016 |
| `ev20`, `ev17`, `ev35`, `pf_add_tsy_eom` | Auction to month end in long Treasuries: Sharpe 1.05, 0.4 to 0.8 after counting | no second bond market with auction dates in the store; frozen form exists. Next: German and Japanese auction dates |
| `ev38` | Small companies in the Russell week: +52 bp (t 2.2) | one trade a year; 1984 to 2003 and a placebo are done. No test can settle it |
| `DE10`, `DE11` | Stronger of DAX and MDAX (+2.1); MDAX behind gates | replication failed in Britain and the US; insurance only |
| `US23 c` | Calm cash earners: expected +1 point, less risk | rebuilt and attacked already; its open use is the hedge (`US39 b`) and the avoid list (step 3) |
| `US33 b`, `US02`, `US12`, `US22`, `US31` | cash profit variants, R&D | same signal as US23, or technology lean; US12 and US31 have seen locked rows |
| `HO01 b`, `HO08` | best ideas few hold (+5.1, t 1.5); large openings | need a stock history with dead names before 2016 |
| `cf05`, `cf12` | premium funds, new funds: avoid (-7.4, -11.8) | clear already, no use for stocks |
| `cf04`, `cf11`, `ev16` | tax selling, NAV momentum, year-end losers | faded since 2013 or 2016 |
| `ev06`, `ev18` | drift after earnings in very large stocks; late reporters (-7.0, t -1.8) | (d) avoid list, step 3 |
| `ev15`, `ev49`, `IN47` | Nasdaq additions, winter, month-end switch | few events; `stockbond_flow` failed for the same cause |
| `pf_turn_filter`, `pf_stagger`, `pf_two_part_filter`, `pf_lt05`, `pf_five_families` | the filter and the books | attacked by a sceptic, tested on 27 countries |
| `EA03`, `EA12`, `EA21`, `EA26`, `EA30`, `EA34`, `EA36` | 2x fund in trend, hedge rotation, style | second looks done by the second agent; EA26 is VO03 |
| `IN24`, `IN28`, `IN26`, `IN35`, `IN24s`, `IN01`, `IN02` | fear rules, weak close | the reversal book again |
| `VO08` | SVXY before the settlement day | dead products missing; needs the VIX futures |
| `ff_t1`, `ff_t2`, `ff_t3`, `ff_f4a` | futures trend and carry, managed factors | second pass done: not holdable |

## 2. The eight looks, fixed before computing

One written form each; the independent period comes first. Everything ends 2021-12-31, coins 2024-12-31. "Held" = right sign with t of at least 1.65 on the independent data;
"weakened" = right sign, less than that; "gone" = zero or the wrong sign.

- **SL1 `co36 a`.** Rule unchanged (move from Monday 00 to Friday 18 UTC above zero, bought Friday 21, sold Monday 00). Headline: Bitcoin at Bitstamp, weekends from January 2012 to February 2015 (the
  third pass had read from March 2015). Beside it: Ether from August 2015 and Litecoin from November 2013 at Kraken, both to 2017. Figure: mean after rising weeks, after falling weeks, t of the difference.
- **SL2 `ev25`.** Every country with at least 20 years and 30 stocks in the published country markets, US left out. Newsy = first two months of a quarter (the paper abroad). Signal = sum of the last eight newsy
  months, own past mean and deviation (60 months), sign turned for newsy months; in the market unless in the lowest third of its own past. Figure: mean over countries of the gain over the same exposure,
  t from the monthly mean across countries.
- **SL3 `VO03`.** Fund modelled from VIX and VIX3M: daily return of VIXY on the changes of both logs and yesterday's log ratio, fitted 2011 to 2021, checked by fitting one half and predicting the other; applied
  July 2006 to 2010, 10 bp a side. Rule unchanged. Against less stock at the same volatility, and SPY halved on the same signal. The Cboe futures file would be better; the volatility area left it alone on a
  ruling of the lead although the owner lifted the hold on 22 December, so I leave it too.
- **SL4 `HO11 d`.** As `c` (13F, 24 quarters), but a manager counts only if his net sales exceed 10% of his book **and** he cut at least two thirds of at least 20 positions. The rest unchanged: 50 highest shares sold over
  shares held, at least 10 owners. Against the size group and the past-return match.
- **SL5 `US39 b`.** Published US thirds, value weighted with a cap: half highest cash profit, half lowest own volatility, daily; hedge code unchanged (beta of 252 days, monthly, 0.5% borrow), 1% a year charged
  for turnover. 1953 to June 2017. Figure: return over T-bills, alpha to the market, loss, months in which the market lost over 5%, against 10-year Treasuries where they exist (1971 on).
- **SL6 `cf01 c`.** (i) Arithmetic: share of missing funds by year, and the shortfall of dead wide-discount funds that erases 2.7 points. (ii) One run: the sort only among eligible funds whose three-year NAV return
  is in the lower half of their class (what liquidated funds look like), against the equal weight of the same funds.
- **SL7 `DE08`.** Size factor of the published country set (small less large third), January less the mean of the other months, in Austria, Belgium, Denmark, Finland, France, Greece, Ireland, Italy, the Netherlands,
  Norway, Portugal, Spain, Sweden, Switzerland; equal mix, all years and 2005 to 2021. t over Januaries. Beside it the same figure for each other month, since August beat January in Germany.
- **SL8 `EA52`.** WIP while DBC is above its 100-day average, else BWX; weekly, lag 1, 5 bp a side; 2008 to 2021 against half and half. Without 2008 beside it.

## 3. The combination, fixed before computing: an avoid list for stocks the desk buys anyway

Reason: the search found few things to buy and several to leave alone; not buying costs nothing. A stock is **flagged** at the signal close if one of these holds:

| Flag | From | Definition |
|---|---|---|
| F1 bad news still falling | `IS02 C`, `ev06` | within the last 20 sessions a day with an earnings filing on which it opened at least one ATR (14 days) lower and closed under its open |
| F2 promoted | `ev54` | leaves the S&P 400 for the S&P 500: from the announcement to the effective day |
| F3 stable owners | `HO09 a` | the fifth with the slowest-trading owners in the latest public 13F reports |
| F4 lottery | published (Bali, Cakici, Whitelaw 2011, from memory) | the tenth with the highest mean of its five best days in 21 sessions |
| F5 late | `ev18` | earnings report at least 5 sessions later than last year's date |

Books, 2017 to 2021, dead names included, monthly, lag 1, costs as in `us_stocks`: **M1** 40 best of the Russell 1000 by 12-1 month return (stays while in the best 80); **M2** the same in the S&P 400 and 600;
**C** `US23 c` in the S&P 400/600 and in the Russell rest, half each.
V1 (headline): a flagged stock is not newly bought, the next in rank is; holdings stay. V2: flagged holdings are sold as well. V3: V1 without F4, because the first four came from the desk and F4 did not.
Placebo: the same number of flags dealt at random among eligible stocks of the same volatility third, 100 times. A gain counts only if it is positive in all three books and beats 90 of 100 placebos in the mean.
F3 was found on 2016 to 2021 in much the same stocks, F1 and F5 as well: **this is in-sample by construction**, the upper bound of what the list can do.

## 4. Results

### The eight looks

| Look | Old figure | New figure, other data | Verdict | A careful reader now expects |
|---|---|---|---|---|
| SL1 `co36 a` weekend | 97 bp after rising weeks; +65 over falling weeks (t 1.6) | Bitcoin 2012 to February 2015: 20 bp, net -1; difference +67 (t 0.7). Ether 2015-17: 288, +285 (1.8). Litecoin 2013-17: 154, +207 (1.9) | **weakened**: right sign in every set, too small in Bitcoin | 30 to 50 bp gross a trade, about nothing after a retail fee |
| SL2 `ev25` newsy months | +2.2 points a year (t 2.8); since 2000 t 1.2 | 47 countries 1996-2021: +1.0 (t 0.8), positive in 30; 23 developed: +1.5 (t 1.1), positive in 18 | **weakened** | about 1 point at 68% exposure |
| SL3 `VO03` cover | alpha +1.8% (t 1.5), loss -21% against -34%, 2011-21 | August 2006 to 2010, modelled fund: 7.3% a year, loss -40%; SPY 1.8%, -55%; less stock at the same volatility 2.3%, -47%; alpha +4.7% (t 2.6) | **held, on a model** | +1 to +2 points a year, nearly all in crashes |
| SL4 `HO11` forced selling | 22 months: +18.6; first 13F form +0.8 (t 0.2) | managers who sell across the board, 6 years: +6.2 (t 1.2), against like past returns +5.0 (t 1.1), beta 1.24, loss -47% | **weakened**: right sign, inside chance | 2 to 5 points at more than market risk |
| SL5 `US39 b` hedged book | 4.9% a year, loss -9%, 4.5 years | published thirds 1953 to June 2017: T-bills +1.3% at 1.9% volatility, alpha t 4.0, loss -15%, every sub-period above zero | **held at about a third of the size** | T-bills plus 1 point, gains in crashes |
| SL6 `cf01 c` discount | +2.7 points (t 4.4), living funds only | among funds that look like the dead ones +3.3 (t 3.8), double cost +1.4 | **held as far as it can be checked** | 1 to 2.5 points, if dead funds do not say otherwise |
| SL7 `DE08` January | MDAX less DAX +142 bp (t 2.5) | 14 other European countries: 2005-21 +149 bp (t 5.3), 1987-2004 +177 (t 3.3); 13 of 14 countries above zero | **held in published data, fading** | 0 to 80 bp a year in funds |
| SL8 `EA52` linkers | +1.5 points (t 2.3) | outside the US +1.0 (t 1.2), without 2008 **+0.3 (t 0.4)** | **as good as gone** | nothing |

**SL3, cover while VIX is over VIX3M.**
- The fund before 2011 is a model: VIXY's daily return from the changes of VIX and VIX3M and the slope of the evening before. Fitted on one half of 2011 to 2021 it explains 87% to 91% of the other half, and understates the days on which the
  cover is held. With either half's coefficients the alpha for 2006 to 2010 is +4.9% to +5.0%.
- **Weak spot:** the model lets the fund rise 446% in 2008, which I cannot check and which may be too much. If true moves were half as large, the alpha would be about +2.4% (arithmetic).
- Both periods together, 2006-08 to 2021: 12.1% a year, loss -40%, against SPY 11.1%, -55%, and 9.4%, -46% for less stock at the same volatility; alpha +2.6% (t 2.6), double cost +2.5%, 13 of 16 years above zero, +2.0% without 2008,
  +1.3% without the three best months (March 2020, October 2008, August 2011). The loss is 73% of SPY's: **it misses the owner's two thirds.**
- **The signal alone does not do it:** halving SPY on the same days has alpha +0.9% (t 0.3) in the unseen years. What pays is the long volatility position.
- VIX3M was first published in late 2007 (from memory); its values for 2006 and most of 2007 are back-calculated.
- A test: at the 2011-21 strength five years give an expected t of about 1.3. The desk's `vix_term_regime` read the same signal to 2026 as an exit and found nothing after 2021. VIXY is a US fund: paper account only.

**SL5, hedged calm and profitable companies.** Hedge code unchanged; long side charged 1% a year for turnover, short side 0.5% borrow.

| | a year over T-bills | Volatility | Sharpe | Loss |
|---|---|---|---|---|
| 1953-71, 1972-89, 1990-2004, 2005-June 2017 | 1.1, 1.4, 1.5, 1.0% | 1.4 to 2.5% | 0.79, 0.87, 0.62, 0.45 | -10, -12, -15, -5% |

- Bear markets: 1973-74 +1.7% (market -56%), October 1987 +5.5% (-25%), 2000-02 +29% (-48%), 2007-09 +8% (-59%). It lost 9.6% in the boom from 1999 to March 2000.
- In months with the market under -5% it made +0.6% (78 months). Ten-year Treasuries had about the same Sharpe ratio from 1990 and earned more; from 1972 to 1989 they lost 1.1% in such months while this book gained 0.6%. That is its case: it does not need falling yields.
- Half with the market: 4.4% over T-bills, loss -33%, against 3.8%, -38% with T-bills. A small improvement.
- These are larger companies than US23 c, gross of real trading, and both signals are published on much of this sample. Five years would show an expected t of 1.0 to 1.5. The short leg has no ordinary way from Germany.

**SL6, how bad would the dead funds have to be?**
- Share of funds missing, by the directory lists: 63% of those alive in 2009, 48% in 2012, 46% in 2018, 39% in 2021 (name-checked 61, 47, 41, 33%). Before 2009 unknown, probably higher.
- If dead funds were spread evenly over the discount fifths, the dead *wide* ones must have trailed the average *dead* one by 2.7 points a year at half missing (6.3 at 30%, 1.8 at 60%): the sort would have to work backwards among them.
- If dead funds were simply worse everywhere, and 1.25 times over-represented in the wide fifth, they must have trailed living ones by 18 to 36 points a year. At 1.5 times: 9 to 18.
- Closures at net asset value would add to the figure (a 12% discount pays 14% once). The published sort that includes dead funds (Patro and others, 1984 to 2011) is 14.9% a year long against short, gross; its long leg is not published separately.
- So the bias is unlikely to erase the sort, but it could halve it. It is not a proof: the exit reason is unknown for 491 of 542 funds.

**SL7, January.** Extra = January less the mean of the other months. Fading: 2005-12 +183 bp, 2013-21 +119, **2015-21 +80 (t 2.4)**. No other month comes near in this set (August +26 in 2005-21), so Germany's strong August was chance.
Checked in funds after the look: DFE less VGK +147 bp (t 2.8) for 2007 to 2021, **but about zero from 2015 to 2021**, before 40 bp of cost. The published figure is gross and holds very small companies. The French Europe set read earlier contains these countries, so this is a check, not a fully
new sample. A read of January 2022 to 2025 would confirm the full 2005-21 effect in 63 of 100 cases, half of it in 26.

**SL2.** The slope has the right sign in 37 of 47 countries. The equal mix with the rule made 5.9% over T-bills, loss -52%, held 7.1%, -60%: less return, a little less loss. No test.

**SL4.** 188 to 414 managers a quarter meet the definition. Halves +6.0 and +6.4, five of six years, alpha to SPY -1.4%. The cleaner measure helped, which speaks for the cause, and the error is about 5 points a year. Not worth the unread years yet.

### The combination: an avoid list for stocks the desk would buy anyway

**It fails by the rule fixed before.** 2017 to 2021, after cost:

| Book | Plain | With the list (V1) | Difference (t) | Beats random lists |
|---|---|---|---|---|
| M1 momentum, Russell 1000 | 15.7%, loss -39% | 18.8%, -39% | +2.7 points (2.5) | 100 of 100 |
| M2 momentum, S&P 400 and 600 | 13.4%, -57% | 12.0%, -57% | **-3.7** (-0.5) | 38 |
| C calm cash earners | 20.9%, -35% | 20.9%, -35% | 0.0 (0.0) | 18 |
| Mean of the three | | | -0.4 (-0.1) | 61 |

- Selling flagged holdings as well (V2): 0.0, -4.8, -0.1 and twice the turnover. Without the lottery flag (V3): -0.2, -7.5, +0.3.
- **Most of what the search learned to avoid is hardly ever bought.** In five years the two momentum books bought 16 and 21 earnings losers among some 470 purchases each, one and two late reporters and no promoted stock. Stable owners are a tenth of purchases; leaving them out changes the books by -0.9 to +0.4.
- **One stock decides M2:** the list kept GameStop out, which was flagged and then rose many times over. Without that name (looked at afterwards) M2 gains 3.8 points (t 1.9). But such names are what a momentum book lives on.
- **The one part that stood out was checked on other years and is gone:** leaving lottery-like names out of momentum gave +1.9 points (t 2.0) in the Russell 1000, but -0.3 (t -0.8) in the S&P 500 from 2005 to 2016, 5 of 12 years (dead members partly missing).
- `news_clock` found the same on minute bars the same evening: its earnings list is worth +5 bp a year to a momentum book.
- Use left over: none for the monthly books. For single purchases by hand the earnings rule costs nothing (do not buy a stock on the day it falls 10% on its results).

## 5. Worth investigating further, ranked

| Rank | What | Old, new | Next concrete step |
|---|---|---|---|
| 1 | **Cover while the VIX curve is inverted** (`VO03`), 90% stock fund and 10% volatility fund | alpha +1.8% (t 1.5); unseen years +4.7% (t 2.6) on a model | Run the unchanged rule on the real VIX futures in the store, 2006 to 2010 (minutes of work). The volatility area reports a ruling of the lead not to use them; the owner lifted that hold in `DECISION.md`, section 8. **The lead must say which holds.** Only if it survives: pre-register |
| 2 | **January in smaller European companies** (`DE08`) | +142 bp (t 2.5); 14 countries +149 (t 5.3), last seven years +80 | First the fund question: price history of a broad European small-company UCITS fund (needs data). If it earned nothing after 2015 like DFE, stop. Else pre-register one line for January 2022 to 2025 on the published set: the clearest question the locked years can answer here, at 63% power at best |
| 3 | **Closed-end funds at a wide discount** (`cf01 c`) | +2.7 (t 4.4); look-alikes of the dead +3.3 (t 3.8) | Two cheap steps: the owner's order preview, and a **forward record** from now on of all listed funds. It includes every fund that dies from here, so it has no such bias. At the old strength it reaches t 2 after about four years |
| 4 | **Weekend after a rising week, Bitcoin and Ether** (`co36 a`) | difference t 1.6; older data +67, +285, +207 bp (t 0.7, 1.8, 1.9) | If the owner ever orders a read of 2025 and 2026, this line as written, power below one half. Otherwise paper only; a fee above 15 bp a side removes most of it |
| 5 | **Calm, profitable companies with the market sold short** (`US39 b`) | 4.9% with T-bills; T-bills +1.3% over 64 years (t 4.0) | No read: too small. Compare it on paper with the T-bills in the calm half, once the desk has a daily feed of company filings |

**Not for a pre-registration now:** `HO11`, `ev25`, `EA52`, the avoid list. `IN42` was downgraded by two areas while this ran (nothing before 1999 to 2001).

**Appeared while this ran, not looked at here (the limit was eight):** `NC09 D` (results after the close, bought at 18:01, sold 10:01: +43 bp net, t 2.9, chosen after the first look, no evening quotes) and `SW14 c`
(12-1 momentum among Russell 2000 companies outside the S&P 1500: +8.1 points, t 1.7, hindsight). The second fits the owner's wish best. It has an unread check: the published size-by-momentum portfolios, smallest fifths, before 2016.

## 6. Method and limits

- Files: `sl1` to `sl8` (looks), `sl3b`, `sl7b`, `avoid_checks` (added after a result, marked so), `avoid_prep`, `avoid`. Existing area code was reused for books, hedge, closed-end engine and 13F; four old figures came out again (`VO03` 14.0%, `EA52` 6.2%, `US23 c` 20.9%, loss -35%).
- Selection: these eight were picked as the best of about 60 entries out of some 400 ideas. The new t values are for data the rules were not found on, but eight looks were taken, and the best of eight worthless ones shows a t of about 1.4 in the middle case and 2.5 in one case of twenty.
- The avoid list was found on the years it was applied to: its result is an upper bound, and still nil.
- **Limits broken:** three crashed runs of `avoid.py` took 6.8 to 7.6 GB for some ten seconds each, against the 2 GB allowed; fixed (now 1.1 to 2.1). `sl4` peaked at 2.2 GB. No run lasted a minute.
- Not rebuilt by a second person.
