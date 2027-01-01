# masters-r12: who bought and sold goods futures this week, and does it tell anything (scout, 1 January 2027)

No return was computed here. "S1" to "S16" are the sources below; S1, S3, S4, S6 and S12 were read in full.

## The story in plain words (draft)

A **goods future** fixes today the price of wheat, oil or sugar to be delivered later. One side buys ("long"), one sells ("short").

**Who trades, and who must.**
- **Producers** (farmers, miners, drillers) sell futures to be safe from a fall. Their need changes slowly.
- **Merchants and processors** (grain traders, millers) use futures daily, and also act on views: they sell more as prices rise, far more than crops change (S6).
- **Trend funds** buy what rose and sell what fell. Their own rules and risk limits force them. In 2008-09 they sold together when fear rose (S5).
- **Index funds** hold a basket of goods and move to later delivery months on fixed days, whatever the price.
- **Swap dealers** are banks selling such baskets to clients. The old report counts them as "hedgers", though no goods stand behind them.
- **Small traders** are too small to be named. Their trades told nothing (S1).

**What the weekly change is.** Positions are counted on Tuesday and printed on Friday afternoon. The change is how much the net position (bought less sold) of the "commercials" (called hedgers) moved in the week, as a share of all open contracts. It is a sum over a group. It does not say who wanted the trade.

**Who is in a hurry.** Funds buy in and after weeks of rising prices; hedgers sell to them (S1, S3, S12). Funds turn over 9.4% of their positions a week, hedgers 5.4% (S1). The story: the fund wants in now; the merchant did not plan to sell and does so only at a price a little too high. The price then slips back. That slip is his pay.

**Why it may not be competed away:** the patient side holds what it did not plan, ties up cash, and may lose more before the price returns. **Why it may be:** the signal is public, and willing counterparties have grown. The dent from index funds' announced orders was clear in 2004-2011 and gone in 2012-2019 (S13).

**The links, and what was seen.**
1. Funds follow prices. Firm (S1, S3, S12).
2. Hedgers take the other side. Seen (S1). In the finer report only producers and merchants do; money managers are the main takers; swap dealers show little (S1).
3. The price comes back. Seen across many goods (S1, S2). Not seen good by good (S3, S12).
4. It comes back **after** the report is out. In part. Buying the fifth of goods hedgers bought most and selling the fifth they sold most gave, before costs, 0.21% on days 1-4 after Tuesday (not yet printed), 0.30% on days 5-10, a weak 0.15% on days 11-20, then nothing (S1, 1994-2014).
5. Hedgers go back to plan. In part, from week 3 (S1).
6. It is more than last week's price turned round. **Not shown well enough.** In S1's regression the position change stays strong beside last week's return. But its sorted groups had moved 6.8% apart in the ten days before, and no source sets them against groups sorted by price alone.

**When it should be stronger.**
| Condition | Source | Proof |
|---|---|---|
| Hedgers' usual position (52-week mean) is large | S1: days 5-20, 0.51% against nothing | the clearest |
| Hedgers just lost much on their futures (4 weeks) | S1: effect more than doubled | one test, t 2.8 |
| Hedgers pushed the same way 4 weeks running | S1: about doubled | t 2.0 |
| Thin market | S1: about doubled (from 2001) | t 2.4; costs higher too |
| Wild week, fear in share markets | S5: funds flee. S1: the position effect is unchanged by it | no test as a condition |
| Funds after losses; before delivery months; crop news | reasoned only; S7 shows a wider buy-sell gap on report days | not tested on this signal |

(t is a measure of how unlikely luck is; under about 2 is weak.)

**What speaks against it.**
- Good by good, positions hardly ever foretell prices (S3, 1995-2006; S12, 1995-2011). Their level does not foretell the next month (S9, S16). Index funds' changes foretell nothing (S4).
- The weekly effect rests on one team and one repeat with the same method (S2). Nothing found tests the years after 2014 on their own.
- The slow level of positions, the sister signal, was negative in goods in 2013-2018 (S11).
- The hurried need not lose: by following trends they earn over months (summary only), and hedgers lose on average (S14, energy).
- **No source on the weekly effect counts costs.** Corn: about 0.07% of price for one buy and one sell at the exchange's quotes, 2008-10 (my arithmetic from S7). Goods on average: 0.086% (quoted in S11). One unit long and one short, replaced every two weeks at that rate, is about 4.5% a year before commission and contract changes (my arithmetic). Thin goods cost more. Standard contracts are large for a small account.

**For the desk's test.** A rule acting at Monday's close gets what S1 calls days 5 onward. From the start, set it against the plain rule "sell the last one or two weeks' winners, buy the losers" in the same goods; only what is left over belongs to positions.

## Sources

### S1. Kang, Rouwenhorst, Tang, "A Tale of Two Premiums" (Journal of Finance 75, 2020, 377-417)
- Read: **in full**, the draft of 4 December 2016 (61 pages: text, all tables, appendix, model), https://www7.uc.cl/economia/finance_uc/docs/conferences/11th/Rouwenhorst-Tale%20of%20two%20premiums.pdf . The printed 2020 version was NOT read; tables may differ.
- Market, years: 26 US goods futures, January 1994 to October 2014, weekly, front contract, rolled on the 7th of the expiry month.
- The change: Q = change in net long of a group from Tuesday t-1 to Tuesday t, divided by open interest at the START of the week. Hedgers = "commercials" of the old report. Hedging pressure = (commercial short - long) / open interest. Smoothed = its 52-week trailing mean.
- Speed: speculators turn over 9.4% of their gross positions a week, hedgers 5.4% (table 1). Average absolute weekly change about 3-3.5% of open interest.
- Who chases: change in speculators' position goes with the same week's and last week's return, hedgers against it (table 2).
- Prediction, regression (table 3, next week Tuesday to Tuesday, average of weekly cross-section slopes, x100): hedgers' Q 3.13 (t 4.84) alone; **4.77 (t 6.55) with controls** (log basis, this week's return, own-swing times side). Speculators -4.04 (t -5.99) and -5.56 (t -7.43). Small traders nothing. This week's return: -0.04 (t -0.29). **The paper does not show the slope with last week's return added alone**; only none against all controls together. The slope does not shrink, it grows.
- Caution on that regression: the week it forecasts starts on the report's Tuesday, so 3 of its 5 days come before anybody can see the report.
- Sorts (table 4; fifth bought most by hedgers less fifth sold most, Tuesday close as start, before cost): days 1-4 0.21% (t 3.04); **days 5-10 0.30% (t 3.62)**; days 11-20 0.15% (t 1.23); days 21-40 -0.07% (t -0.39); days 1-40 0.61% (t 2.28). The paper calls days 1-4 unreleased (release Friday after the close), so day 4 is the Monday and days 5 onward are what a reader of the report can get from Monday's close.
- What the sorted goods had done before: the hedger-bought fifth had fallen 3.09% over the ten days before, the sold fifth risen 3.68% (spread -6.77%). The hedgers' positions go partly back after week 2 (table 4B).
- When stronger (table 5, panel, hedgers' Q, base slope then extra): after large hedger losses on their futures over 4 weeks (top quarter): 2.55, **extra 3.50 (t 2.82)**; after 4 weeks of buying or selling in one direction: 2.70, extra 2.35 (t 2.04); in the least liquid quarter (Amihud measure, from 2001): 1.89, extra 3.17 (t 2.35). In words of the paper: 8.9 bp a week for an average change, 21.2 bp after large losses.
- Double sort (table 7, days 5-20): in the half with HIGH smoothed hedging pressure the Q spread is **0.51% (t 3.89)**; in the low half **-0.07% (t -0.48)**. Days 1-4: both halves (0.23, 0.17). Days 21-40: nothing. The level pays the other way round: high less low smoothed pressure 0.34-0.92% over days 5-20, persisting to day 40.
- Level and change (table 6): unsmoothed level -0.07 (t -0.43); smoothed 0.54 (t 3.35); with Q in: smoothed 0.49 (t 2.80), Q 4.8 (t 6.20).
- Volatility: VIX change in the same week matters, lagged VIX does not, Q unchanged (table 8). No sort by a good's own volatility.
- Halves (appendix A1, hedgers' Q slope): 1994-2003 4.07 (t 5.23), 2004-2014 5.43 (t 4.52); before 15 Sep 2008 3.66 (t 4.67), after 8.17 (t 4.69).
- Finer report 2006-2014 (table 9, A2): producers only 5.40 (t 3.69), with controls 8.59 (t 5.32); **smoothed level then only t 1.61**. Money managers -6.91 (t -3.97) are the hurried side; swap dealers -2.88 (t -0.81) nothing. Index-trader report: no clear role either way (footnote 24).
- Which goods: no return result by good or sector (only descriptive table 1). Costs: **none anywhere**. No figure for the spread portfolio's swing or ratio.
- Their account of the payer: trend followers need to trade now; hedgers hold a plan, move off it only for a price concession (model in appendix; in it the concession grows with the hedger's risk aversion).
- Strongest objection: the sort is close to a sort by the past one or two weeks' return turned round (spread of -6.77% before ranking), and the portfolio sorts have no control for it; the regression controls for one week's return only, linearly. Most of the t comes from days nobody can trade; no cost; no test after 2014.

### S2. Maréchal, "A tale of two premiums revisited" (Journal of Futures Markets 43, 2023, 580-614)
- Read: **the author's 15 slides of 16 August 2022, all** (https://business.ucdenver.edu/jpmorgancenter/sites/default/files/attached-files/5._loic_marechal_-_presenter.pdf). The article itself NOT read (publisher; author copy restricted at serval.unil.ch; draft at acfr.aut.ac.nz is a closed site). Does not count as a full read of the paper.
- Market, years: 26 futures of the two big commodity indices, 1994-2021 prices (Datastream), weekly; panel table headed 1994-2017.
- Same definitions as S1 (change of commercials' net long over last week's open interest; 52-week mean level).
- Their replication of the original: level 0.43 (t 2.67), change 4.66 (t 5.97). With four risk factors: change 3.80 (t 4.91). With index-trader pressure and three factors (shorter data): 2.32 (t 1.88). Change before financialisation 3.70 (t 4.63), after 2.63 (t 3.10), reading the slide's columns in order (split date not on the slides).
- Panel regression: change 2.78 (t 5.73); before 2.52 (t 4.83), after 3.19 (t 3.26) and 4.79 (t 3.31, with controls); level after: 0.25 (t 1.34) and -0.37 (t -0.76).
- In words of the slides: robust to risk adjustment, financialisation, the index roll days; the price of insurance fell after financialisation, the price of immediacy did not.
- Controls are factors and positions; **no last-week return** on the slides, no portfolio, no costs.
- Objection: same weekly Tuesday-to-Tuesday timing with three unpublished days; exact split years and the link to 2014-2021 only cannot be read off the slides.

### S3. Sanders, Irwin, Merrin, "Smart Money? The Forecasting Ability of CFTC Large Traders" (NCCC-134 conference 2007; printed JARE 34, 2009)
- Read: **in full** (text and tables 1-9), https://farmdoc.illinois.edu/assets/meetings/nccc134/conf_2007/pdf/confp01-07.pdf
- Market, years: 10 US farm and livestock futures, weekly 1995-2006; positions as percent net long, 3-year index, and **weekly change** (table 4-6).
- Finds: positions do not lead returns. Weekly change of funds: no market of ten at 5%. Change of commercials: two (KC wheat, corn). Levels of commercials: three (two wheats, hogs), sign positive (commercials buy before rises). Returns lead positions in all ten; funds are trend followers in six of ten. Before costs; no trading rule.
- Objection: one market at a time on 616 weeks, so weak power; the pooled cross-section of S1 can find what ten single tests cannot. No post-2006 data.

### S4. Hamilton, Wu, "Effects of index-fund investing on commodity futures prices" (draft December 2013; J. International Money and Finance 2015, from memory)
- Read: **in full** (42 pages, text and tables), https://econweb.ucsd.edu/~jhamilto/commodity_index.pdf
- Market, years: 12 farm futures with index-trader positions, April 2006 - January 2012; crude oil with inferred positions; weekly. Before costs.
- Finds: level, weekly change and 13-week change of index funds' position do not foretell returns. Weekly change significant at 5% for cotton only, of 12 (sign opposite to sugar's near miss); 13-week change none of 24. Oil 13-week change "works" to 2010, fails after (squared error 24.0 against 22.0 for "no change"). Their review: Brunetti-Buyuksahin-Harris (daily CFTC micro data 2005-09, no group's position change forecasts oil, gas, corn), Sanders-Irwin 2011 (swap dealers, 14 goods, nothing), Alquist-Gervais (oil, COT changes, nothing 2003-10).
- Objection to using it against S1: it tests index funds, which S1 also finds neither side (footnote 24); slow positions by design. It says nothing on the hedgers' weekly change.

### S5. Cheng, Kirilenko, Xiong, "Convective Risk Flows in Commodity Futures Markets" (Review of Finance 19, 2015, 1733-1781)
- Read: printed version **in large part** (intro, model, data and trader classes, results 4.1-4.3, tables III, IV, IX, X, later robustness, end; skipped part of 4.4 and the summary tables), https://inghawcheng.github.io/data/rfu043.pdf
- Market, years: 19 US goods, daily account data of the regulator, 2000 - June 2011.
- Finds: in the crisis (Sep 2008 - Jun 2011) index funds and hedge funds sold as the fear index VIX rose, prices fell, commercial hedgers bought (13 of 19 goods significant); before the crisis no such link. Same-week slope of return on hedge funds' position change about +1.6 to +3.3% per one standard deviation, commercial hedgers' the opposite sign. Hedge-fund positions respond to shocks from outside the goods. Public report gives the same direction.
- For us: a second reason why funds are in a hurry (their own risk limits), strongest in crisis weeks. It measures the same week, **not what comes after**; position changes by index funds "largely persistent over 13 weeks" (section 4.4.f), so a come-back is not shown.
- Objection: one crisis; a same-week link is no forecast.

### S6. Cheng, Xiong, "Why Do Hedgers Trade So Much?" (Journal of Legal Studies 43, 2014, S183-S207)
- Read: **in full**, https://inghawcheng.github.io/data/Hedgers_JLS.pdf
- Market, years: wheat, corn, soybeans, cotton; producer/merchant class of the finer report, 2006-2012, monthly changes.
- Finds: producers' positions swing far more than their crops (volatility of yearly change 0.5-0.7 against about 0.07 for yield); they sell more when prices rise and buy back when they fall (price explains most of the change; R2 rises to 0.37-0.63 for three specifications shown); news of the crop forecast explains little. Hedge ratios only 17% (corn) to 57% (cotton) of the crop. The authors read it as hedgers speculating or otherwise trading for reasons that are not output.
- For us: the "patient side" is not a farmer who never moves; elevators and merchants trade against price all the time, by habit or view. This fits S1's story (they take the other side) and also a rival one (they take a view that price will come back).
- Objection: monthly, four goods, no returns after.

### S7. Wang, Garcia, Irwin, "The Behavior of Bid-Ask Spreads in the Electronically Traded Corn Futures Market" (NCCC-134 2012; AJAE 2014)
- Read: conference version **in part** (summary, data, findings, table 1, conclusion), https://farmdoc.illinois.edu/assets/meetings/nccc134/conf_2012/pdf/confp04-12.pdf
- Corn, Jan 2008 - Jan 2010, every quote of the exchange's screen. Average gap between buying and selling price 0.314 cents a bushel (front), 0.376 (next); tick 0.25. Wider on government crop report days (up to about 15% wider) and after price runs. My arithmetic: about 0.07% of price at 4.50 dollars for one buy plus one sale. Commissions not in it.
- Objection: one very liquid good; says nothing on oats, rice, orange juice, lumber, feeder cattle.

### S8. Zhang, Urquhart, "Do momentum and reversal strategies work in commodity futures?" (Review of Behavioral Finance 12, 2020, 375-409)
- Read: accepted version **in part** (introduction, set-up, cost section, conclusion), https://eprints.whiterose.ac.uk/id/eprint/159905/
- 29 goods (S&P index series), 1979-2017: **no significant reversal profit** in 189 windows. But the windows are 1 to 60 MONTHS: nothing on the weekly turn. Its remark that Wang and Yu (2004) found weekly turns in 24 US futures, Miffre-Rallis and Bianchi-Drew-Fan not. Cost: it takes 0.004-0.033% a trade and 0.69% a year from others.

### S9. Gorton, Hayashi, Rouwenhorst, "The Fundamentals of Commodity Futures Returns" (working paper; Review of Finance 17, 2013)
- Read: **in part** (abstract, section 6 on positions, tables 10-11, conclusion), https://www.sba.hub.hit-u.ac.jp/assets/files/research/fs_wp/FS-2012-E-002.pdf
- 22 goods with positions, January 1986 - 2011, **monthly**. Commercials' level of position: strongly linked to the SAME month's return (they sell as price rises; R2 about 11%), not to the NEXT month's (R2 under 1%). Of 22 goods three with |t| > 2 on the next month (live cattle -2.47, feeder cattle +2.80, milk -2.03) and one near (gas -1.97). Their words: no evidence that positions foretell premiums. Gross.
- Objection: monthly level, not the weekly change.

### S10. Ready, Ready, "Order Flows and Financial Investor Impacts in Commodity Futures Markets" (draft Sept 2018; Review of Financial Studies 35, 2022)
- Read: draft **in part** (abstract, introduction), https://robertready.github.io/files/ready_ready_order_flows928.pdf
- Minute data of signed trades, wheat, corn, crude, Brent, gold, copper, 2007 - April 2014. Weekly changes of index funds' positions go with price moves in the minutes before the daily settlement (one standard deviation in wheat: 45 bp over those minutes in the week); little or no reversal seen, small power for slow reversals.
- For us: same-week price pressure from a trader who does not care about price can stay; a come-back is not automatic.

### S11. Fan, Fernandez-Perez, Fuertes, Miffre, "Speculative Pressure" (Journal of Futures Markets 40, 2020, 575-597)
- Read: accepted version **in part** (text of method, robustness, costs, tables 8, 10), https://audencia.hal.science/hal-02500777/document
- 84 futures of four kinds, of them goods; weekly reports, signal = LEVEL of speculators' net position averaged over 12 months, rebalanced **monthly**, long-short. Goods: 4.12% a year, ratio 0.61, October 1993 - May 2018, before costs; turnover 0.15 a month, break-even cost 2.35% a round trip. Commercials' level gives much the same.
- **Goods by five-year block (ratio): 0.52, 0.42, 0.65, 1.50, and -0.19 for October 2013 - May 2018.**
- Objection for us: a slow level signal, the other half of S1's story; it says the slow premium was absent in the years after S1's sample in goods.

### S12. Lehecka, "Hedging and Speculative Pressures ... trading positions and prices" (NCCC-134 2013)
- Read: **in full** (text and conclusions; result tables only as described in the text), https://farmdoc.illinois.edu/assets/meetings/nccc134/conf_2013/pdf/Lehecka_NCCC-134_2013.pdf
- 24 US goods, weekly, COT March 1995 - 2011 (index-trader report 2006-2011), each good alone, lead-lag tests both ways; halves 1995-2003 and 2004-2011; also on weekly changes and later contracts.
- Finds: positions rarely lead prices (the hedgers' position measure: 5 of 24 goods, no common sign; halves: 4 and 4); **prices lead positions** for speculators in all 24 and hedgers in 22; hedgers buy after falls, speculators after rises. No change with financialisation.
- Objection: one good at a time, linear, low power; no pooled sort, which is where S1 finds its effect.

### S13. Irwin, Sanders, Yan, "The Order Flow Cost of Index Rolling in Commodity Futures Markets" (draft January 2022)
- Read: **in part** (abstract, introduction, event study results, cost section), https://scotthirwin.com/wp-content/uploads/2022/02/Irwin_Sanders_Yan_AEPP_All.pdf
- US goods, 1980-2019. The price dent from a known, price-blind order (index funds rolling) was 30-40 bp on the spread in 2004-2011 and gone in 2012-2019; yearly cost of the roll window 4.36% (2004-2011) against 0.64% (2012-2019). Authors: far more supply of the other side, sunshine trading, electronic trading.
- For us: the closest evidence that a premium for taking the other side in goods futures was competed away after 2011. Objection: a roll is announced in advance; trend funds' trades are not, and S1 is about outright prices.

### S14. Dewally, Ederington, Fernando, "Determinants of Trading Profits of Individual Futures Traders" (draft August 2009; Review of Financial Studies 26, 2013)
- Read: **in part** (abstract, introduction, some results), https://www.ou.edu/dam/price/Finance/CFS/paper/pdf/Trading%20paper%20Aug09.pdf
- Daily positions of single traders, crude oil, gasoline, heating oil (about 962 days). Hedgers lose on average, hedge funds gain; gains come from standing opposite hedgers' net side. Market makers lose apart from the buy-sell gap.
- For us: over days to months, in energy, the money ran from hedgers to funds, the other way from S1's weekly premium. S1 says both exist and partly cancel. Objection: energy only, old, not a test of the weekly turn.

### S15. Aulerich, Irwin, Garcia, "Returns to Traders and Existence of a Risk Premium in Agricultural Futures Markets" (NCCC-134 2010)
- Read: abstract and introduction only, https://farmdoc.illinois.edu/assets/meetings/nccc134/conf_2010/pdf/confp24-10.pdf
- 12 farm goods, daily account data 2000-2009: index traders lost (about -6.9 billion dollars), lost in 9 of 12 goods; no sign of a premium for just holding opposite hedgers.

### S16. Hammerschmid, "Commodity Return Predictability" (draft October 2017)
- Read: excerpt (the section with hedging pressure), https://wp.lancs.ac.uk/fofi2018/files/2018/03/FoFI-2017-0019-Regina-Hammerschmid.pdf
- Goods as one basket, monthly, January 1986 - August 2015: hedging pressure (level) never significant at monthly or yearly horizon.

## Seen only as search summaries or quotes (not read; do not lean on them)
- Wang, Yu 2004, "Trading activity and price reversals in futures markets" (J. Banking and Finance 28): 24 US futures, weekly turns, stronger with more trading. Summary via quantpedia and as quoted in S8.
- Bianchi, Drew, Fan 2015 (J. Banking and Finance 59): momentum joined with long reversal, 20.24% a year; monthly, not our question.
- Moskowitz, Ooi, Pedersen 2012 (J. Financial Economics 104): trend goes on 1-12 months, then partly turns back; speculators profit from it at hedgers' cost. This is the strongest reason the hurried need not lose: over months they win.
- Boos, Grob 2023, "Tracking speculative trading" (J. Financial Markets 64): price-trend signals explain over 40% of large hedge funds' position changes. (digitalcollection.zhaw.ch served only a script page.)
- Fishe, Smith, "Identifying informed traders" : summaries conflict on who is informed; money managers' changes said not to foretell next week. Unverified.
- Brunetti, Buyuksahin, Harris 2016 (as quoted in S4): daily regulator data 2005-09, no group's position change foretells oil, gas, corn.
- Marshall, Nguyen, Visaltanachoti 2012 (Review of Financial Studies 25): round trip 0.086% in goods futures, as quoted in S11; S8 quotes 0.0004-0.033% a trade from this and older work. Costs by good NOT obtained.
- Kaniel, Saar, Titman 2008: in shares, private people who trade against the move earn afterwards; as described in S1.
- CME micro grain futures since February 2025: one tenth of the size, tick twice as large (search summary; cmegroup is closed to us).
- de Roon, Nijman, Veld 2000; Basu, Miffre 2013: the level of positions predicts; not opened. S9 says it could not reproduce de Roon's timing.

## Sites refused or not usable in this search (for the closed list)
- www.carloalberto.org: 403 on robots.txt (copies of S1 not taken).
- www.bayes-cid.com: answers robots.txt with a captcha page.
- digitalcollection.zhaw.ch: robots.txt open, file link gives a script page only (not a refusal).
- docs.lhpedersen.com: certificate error (self-signed), not forced.
- Closed already and not touched: ssrn, nber, sciencedirect, ageconsearch, acfr.aut.ac.nz, arefiles.ucdavis.edu, bankofcanada.ca, cftc.gov, cmegroup.com, aqr.com, centaur.reading.ac.uk, openaccess.city.ac.uk.
- No instructions aimed at a reader or program were seen in any page or file.

## Every rule others have tested with positions (or next door)

| Rule | Goods, years | Result | Costs |
|---|---|---|---|
| Fifth hedgers bought most less fifth they sold most, by the week's change; from report day on (S1) | 26, 1994-2014 | days 5-10 after Tuesday 0.30% (t 3.6), days 11-20 0.15% (t 1.2) | out |
| Same, split by the 52-week average level (S1) | same | days 5-20: 0.51% (t 3.9) in high-level half, -0.07% (t -0.5) in low | out |
| Weekly slope on hedgers' change with controls (S1) | same; halves | t 6.55; 5.23 and 4.52; before/after Sep 2008 4.67 / 4.69 (includes 3 unpublished days) | out |
| Same with producers of the finer report (S1) | 2006-2014 | t 5.32; the smoothed level only t 1.6 | out |
| Change after large hedger losses / 4 weeks one way / thin market (S1) | 1994-2014 (thin: 2001 on) | slope about doubled | out |
| Replication of S1 with factors, index pressure, later years (S2) | 26, 1994-2021 | change keeps its sign, t 1.9 to 6; level's price fell after financialisation | out |
| 52-week average level, next week (S1) | 1994-2014 | t 3.35 | out |
| Last week's level, next week (S1) | 1994-2014 | nothing (t -0.4) | out |
| Speculators' level, 12-month mean, monthly long-short (S11) | goods within 84 futures, 1993-2018 | 4.12% a year, ratio 0.61; **-0.19 in 2013-18** | out (break-even 2.35% a round trip) |
| Do positions or their weekly change lead price, good by good (S3) | 10 farm, 1995-2006 | funds' change: 0 of 10; hedgers' change: 2 of 10 | out |
| Same, many measures (S12) | 24, 1995-2011 | rarely, no common sign | out |
| Level at month end, next month, good by good (S9) | 22, 1986-2010 | nothing (3 of 22, signs mixed) | out |
| Index funds' level, 1- and 13-week change (S4) | 12 farm, 2006-2012 | nothing (1 of 12 weekly, 0 of 24 at 13 weeks) | out |
| Hedging pressure of the whole basket (S16) | 32, 1986-2015 | nothing | out |
| Price reversal without positions, monthly windows (S8) | 29, 1979-2017 | none | partly |
| Price reversal, weekly, with volume and open interest (Wang, Yu; summary) | 24 US futures, to about 2000 (from memory) | found | not seen |
| Level of hedgers' position, one of eight signals (our desk, x_futures_eight_signals) | 2013-2021 | -0.14 | see the desk's record |

