# models-r02, scout: after-cost evidence for cross-sectional long-short books in coins

28 December 2026. Read marks: full, parts, abstract, excerpt. Figures are the authors'; nothing was computed here.

## Access log (robots and terms, checked before reading)
- arxiv.org: robots.txt allows /abs, /pdf, /html with Crawl-delay 15; /search and /api disallowed. The "Robots Beware" page (info.arxiv.org/help/robots.html) forbids indiscriminate downloading only. Single papers read, 15 s apart.
- export.arxiv.org: robots.txt is "Disallow: /". Not used further.

- Gaps in my own checking: no separate arXiv terms-of-use page was read (only robots.txt and "Robots Beware"); no terms were looked for on github.io; info.arxiv.org and lhpedersen.com returned an ordinary page for robots.txt; nber.org robots.txt was read, its terms page was not found (404), so no paper was requested there.
- No page read carried instructions aimed at the reader.

## S1. Pang and Wang 2026 (the critique of CTREND; the lead had the order "Wang and Pang")
Zhenling Pang, Yifei Wang, "The Cryptocurrency Trend Factor Revisited: Predictive Information, Portfolio Construction, and Pricing Claims", working paper, 30 October 2026, https://arxiv.org/html/2611.01951
Read: full main text (sections 1-10); appendices not read. Not peer reviewed. Sells nothing found. Replication package said to be public (not opened).
Scope: CoinMarketCap spot coins, over $1M cap, weekly, quintiles, value weighted, evaluation 2015W25-2022W22 (337 weeks). Nothing after mid-2022.
- Original code leaks later data into earlier weeks (a weekly fallback could take a 31 December price for July) and lets holding-period availability affect formation (sec. 7.1).
- Mean weekly gross H-L, Sharpe: as published code 4.07%, 2.08; timing fixed 4.25%, 1.48; fully corrected 0.05%, 0.01 (Table 1A).
- **The "to nothing" result hangs on one coin.** Excluding one coin with doubtful quotations (INNBCL) and re-estimating, the corrected figures are 2.66% and 1.21; with 27 more event coins out 2.51% and 1.10 (Table 1A). Alpha then 1.455% a week, HAC 95% 0.28 to 2.63 (Table 2A).
- Short leg is concentrated: with value weights the largest short weight exceeds 25% in 217 of 337 weeks; three largest shorts median 61% combined. One coin up 700% with 79% of the short leg cost 555 points in a week (sec. 7.5, Table 7).
- Large coins: top 100 by cap, gross 2.50% a week (t 3.3); most liquid tenth 2.38% (t 3.7) (sec. 8.1).
- After fees only (no funding, borrow, impact): net 1.77% a week at 30/40 bp long/short, net Sharpe 0.80; 0.56 at 50/60 bp (Table 8A, one coin excluded). With all coins -0.87%, Sharpe -0.16.
- Holding four weeks instead of one (gross, fixed members): Sharpe -0.05 to 0.61 by starting week; no alpha (Table 8B). The signal is short-lived.
- Short-leg capacity at 5% of reported volume: median about $7,000 (sec. 8.3).
- A redenomination (1000 old = 1 new) booked a 184,000% return (Table 7): quotation units matter.
Weakness: unreviewed; exclusions chosen after the fact; value weighting makes the short leg fragile in a way an equal- or volatility-weighted book need not be.

## S2. Huang, Fan, Hu, Ye 2026 (out of sample 2024 to 2025)
"From Hypotheses to Factors: Constrained LLM Agents in Cryptocurrency Markets", arXiv 2604.26747v1, https://arxiv.org/html/2604.26747v1
Read: full. Robots: arXiv, see log. Not peer reviewed.
Scope: CoinMarketCap spot, 2020-2025, 180 days history and a volume floor (not stated how large, coin count not stated), daily, quintiles, one-day execution lag; factors chosen on 2020-22, ridge fit there; "pure out of sample" from 2024.
- Equal weighted long-short, 2024 on, 5 bp one way: 44.5% a year, volatility 28.7%, Sharpe 1.55, largest loss -23.6%, turnover 0.37 a day (Table 2).
- Legs (absolute, same table): long fifth -10.4% a year, short fifth -52.9%. The spread is made on the short side of a falling coin market.
- Authors: value weighted does poorly, so the gain sits in small coins with limited capacity (sec. 1, 6). Signals: small, scarce volume, wide daily range, positive trend.
- No funding, borrow, impact or shortability. No split 2024 against 2025.
Weakness: serious. Table 3 (fee sensitivity) shows returns of 1.6% a year and Sharpe 0.57 to 0.46, which cannot be squared with Table 2's 44.5% and 1.55. Signals proposed by a language model that may know the later years. Do not use as evidence of survival.
What they sell: a method.

## S3. Robot Wealth (K. Longmore), turnover and the no-trade buffer
"A Simple, Effective Way to Manage Turnover and Not Get Killed by Costs", 11 February 2024, https://robotwealth.com/a-simple-effective-way-to-manage-turnover-and-not-get-killed-by-costs/ ; same text as a chapter with a conclusions page, https://robot-wealth.github.io/stat-arb-book/
Read: full text of article, chapter and conclusions; the charts with the Sharpe ratios were NOT seen, so no performance figure is quoted.
Robots: robotwealth.com disallows only admin and course paths. Terms (robotwealth.com/terms-of-use): use counts as consent; no clause on automated access found. github.io has no robots.txt.
- Rule: hold until a position leaves target +/- buffer, then trade to the edge of the band (proportional fees), not to the target.
- Example: Binance perpetuals, top 30 by 30-day dollar volume, three signals (carry, momentum reversal, breakout), costs 0.15% of traded value, funding charged, buffer 0.04 of capital chosen as the in-sample best; authors advise setting it a little higher. Performance said to be stable across a range of buffers. No out-of-sample test.
- Book view: the simple buffer gives most ("80+%") of what convex optimisation gives; a judgement, not a measurement.
What they sell: memberships and courses. Weakness: in sample, practitioner blog, no account statement in the pages read.

## S4. Borri, Liu, Tsyvinski, Wu, October 2025 (the factor spreads after 2020)
"Cryptocurrency as an Investable Asset Class: Coming of Age", https://arxiv.org/html/2510.14435v2
Read: parts (abstract, introduction of data, the factor section and Table 2). Survey; gross returns.
CoinGecko, all coins dead ones included, to September 2025; weekly quintiles, value weighted, no costs.
- From January 2020 to September 2025, high minus low a week: two-week momentum +2.1% (t 3.70), size -0.9% (t -1.69), value (price to new addresses) -2.3% (t -2.32) (Table 2 panel B).
- Says nothing about 2024 or 2025 by themselves, so it is no evidence against decay. No shorting cost, no tradability screen.

## S5. Kitron and Wengrowicz, August 2026 (short-horizon reversal on Binance)
https://arxiv.org/html/2608.21888 . Read: excerpt (abstract and lines on costs). Independent authors.
- 15-minute reversal on 183 Binance pairs, 2025-01 to 2026-02: gross edge peaks near 1.3 bp a trade against 5 bp round trip. A signal that still exists in 2025 and cannot be traded after costs.

## Refused or not used
- research-api.cbs.dk (accepted manuscript of Garleanu and Pedersen): robots.txt answers 403 with a browser challenge. No further request.
- archive.nyu.edu: under maintenance.
- open.icm.edu.pl (copy of Cakici and others): robots.txt allows item pages but disallows /info/*, where the terms stand; terms could not be read, so no request for the paper.

## S6. Anchuri 2026 (auto-deleveraging of shorts, 10 October 2025)
"How Fair Can Auto-Deleveraging Be Without Increasing Risk?", arXiv 2612.40535, https://arxiv.org/html/2612.40535
Read: parts (abstract, introduction, set-up). Venue Hyperliquid, not Binance.
- 10 October 2025: short positions force-closed in 67 markets in little over a minute; in the 18 largest, $544M closed; marks had fallen 5 to 28% in the hour before (abstract, sec. 1).
- Cuts very unequal: the top tenth of short notional took 65% of the reduction; Gini 0.83. Isolated-margin positions cut 37 points more than cross-margin ones at equal leverage (sec. 1, 7).
- For a long-short book: the winning short leg is what gets closed, leaving the longs unhedged. That sentence is my inference.
Also, excerpt only (search result): T. Chitra, "Autodeleveraging: Impossibilities and Optimization", https://arxiv.org/abs/2512.01112 : about $2.1B of positions closed by ADL in 12 minutes on Hyperliquid.

## Excerpt-only items (search results, not opened; do not rest a plan on them)
- Cakici, Shahzad, Bedowska-Sojka, Zaremba 2024, IRFA 94, 103244, https://ideas.repec.org/a/eee/finana/v94y2024ics1057521924001765.html : abstract-level summaries say the abnormal return comes mainly from the LONG leg and persists, most models stay profitable after costs despite high turnover, but it sits in hard-to-trade coins and depends on extreme returns of small, illiquid, volatile coins; model complexity adds little. One summary says costs eat more than half the long-short payoff. Old sample.
- Garleanu and Pedersen 2013, J. of Finance 68(6), https://www.nber.org/papers/w15205 : trade part of the way towards an "aim" portfolio that gives slowly decaying signals more weight than fast ones; net of costs it beat naive rules in commodity futures. Quadratic (price impact) costs, not flat fees: under a flat fee the theory's counterpart is a no-trade band (from memory: Davis and Norman 1990; Constantinides 1986).
- ProSP, probability-based long-short on crypto perpetuals, https://www.sciencedirect.com/science/article/abs/pii/S0378437126006473 : high turnover; holds mainly at low cost.
- Commentary on 10 October 2025 (no single source verified): some smaller funds in small-cap and mean-reversion books were hurt.

---

# Answer to the four questions

## 1. After costs, out of sample, since 2021, above all 2024-2026
**Shown:** nothing solid. I found no peer-reviewed or audited long-short coin book with costs AND funding for 2025 or 2026, and no machine-learned one on perpetuals at all.
**Claimed:** equal-weighted ridge of 25 factors, spot, 2024 to 2025, 5 bp: Sharpe 1.55, largest loss -23.6% (S2; its own fee table contradicts it; no funding or borrow). Two-week momentum still +2.1% a week gross over 2020 to September 2025 (S4). CTREND after fees 0.80 (30/40 bp) to 0.56 (50/60), only to mid-2022 and only with one coin removed; -0.16 with all coins (S1).
**Against:** corrected timing and accounting took CTREND from 2.08 to 0.01 gross (to 1.21 without one coin). A 15-minute reversal that still exists in 2025 is a quarter of its cost (S5). The desk's own sister book went from 1.69 to -0.27.
**Unknown:** whether any ranking survived 2025-26.

## 2. Where the profit of rankings comes from
**Claimed, conflicting:** Cakici: long leg, but small illiquid volatile coins and extremes (excerpt). S2: short leg (long fifth -10%, short fifth -53% a year, a falling market, so this mixes in market direction) and small coins; value weighted does poorly. The desk's own: more than half of the trees' spread sits in coins to avoid.
**Shown (S1):** single positions can make or break a factor: one 700% coin in a concentrated short leg; coverage (which coins get a forecast) moves results more than the forecast itself. Large and liquid coins still had positive gross means (2.3 to 2.5% a week, pre-mid-2022).
**Unknown:** split by year after 2022.

## 3. Trading slowly
**For:** theory says partial moves towards a target weighted to the slower signals (Garleanu-Pedersen, excerpt; quadratic costs). With flat fees a band traded to its edge is the matching practice; Robot Wealth finds performance stable across band widths and calls the simple band most of what optimisation gives (S3, in sample, judgement).
**Against:** no out-of-sample test of either on coins was found. The band width in S3 was picked in sample. A fast forecast slowed down may lose its content: four-week holding of CTREND had no alpha against one-week (S1, gross). Slow trading cannot rescue a signal that has decayed, and it makes shorts linger through squeezes (my inference).
**Unknown:** the share of gross a band or partial adjustment keeps on coins. No figure found.

## 4. Frictions of shorting small perpetuals
ADL (S6): on 10 October 2025 winning shorts were closed, unevenly, within about a minute on Hyperliquid; how much of this happened on Binance I did not establish. Quotation units: redenominations book absurd returns unless quantities are adjusted (S1). Delisting and availability: a rule that reads whether the coin still trades next period leaks the future (S1). **Not found:** numbers on funding spikes by coin size, squeeze frequency, delisting losses, or Binance-specific ADL.

## Numbers a planner could use (all from the sources, none for 2026)
| Quantity | Figure | Source, scope | Trust |
|---|---|---|---|
| Net Sharpe, long-short, 2024-25 | 1.55 (5 bp, no funding) | S2 | low |
| Net Sharpe, CTREND, 2015-2022 | 0.80 / 0.68 / 0.56 at 30/40, 40/50, 50/60 bp; -0.16 all coins | S1 Table 8 | medium |
| Share of gross kept after fees (ratio of S1's means) | about 65% at 30/40 bp, 45% at 50/60 | S1, weekly, one coin out | medium |
| Gross weekly momentum spread, 2020 to 9/2025 | 2.1% (t 3.7) | S4 | medium, gross |
| Gross, 100 largest coins | 2.3 to 2.5% a week, to 2022 | S1 sec. 8.1 | medium |
| Short leg | largest short over 25% of the leg in 217 of 337 weeks (value weighted) | S1 | medium |
| Share of profit in small coins / in short leg | no usable number | | unknown |

## For a plan (suggestions, not results)
1. Cap single weights in both legs, the short leg above all; report without the ten largest coin-weeks and without the worst coin.
2. Fix the universe and forecast coverage by what was known at formation; delisting and token swaps booked as a holder would live them.
3. Charge funding, and show the result by year and by leg; an expectation above about 0.5 to 0.8 net is not supported by anything read here (judgement, not a figure from a source).
4. Fix the band or speed before the run, or walk it forward.

---

# Read by the lead, 28 December 2026, evening

Access: robots.txt of arxiv.org allows /html (delay 15 s); info.arxiv.org has no robots.txt (404); its policy index and "Robots Beware" forbid indiscriminate downloading and do not count use as consent. One paper read.

**Pang and Wang 2026 (S1), text to the end and appendix D, through the fetch tool, which answers from the text and does not show it whole.** The closest source: a learned weekly ranking of coins, best less worst fifth.
- Forecasts on common coins agree by 0.99 before and after the corrections; equal weighted on each version's own coins the weekly gross return goes from 3.90% to 0.86% (section 7.3). **Which coins take part matters more than the forecast.** Hence steps 1, 4 and 7 of the plan: everything fixed at the decision, a missing price never removes a coin.
- Two positions in one coin cost 347 and 555 points in a week (table 7); the same coin left out lifts the Sharpe ratio from 0.01 to 1.21. Hence the cap, forced closing, and the result without three coins.
- 100 largest coins: 2.50% a week gross (t 3.3) without that coin, 1.00% with it. Held four weeks instead of one: no alpha.
- Last trading dates end a position mechanically; the authors have no notice dates either.
- To June 2022, spot, no funding, no borrowing cost. Unreviewed.
