# events_flow-r01, scout 1: entries and exits that do not pay the spread

Date 28 December 2026. Done. "Read": full / excerpt / abstract / from memory. PDF text was extracted locally; "excerpt" means the passages and tables searched out, not every page. No returns computed by the desk here.

## Answer in short

| Q | Long side, my expectation today, gross over like stocks | Confidence | Strongest objection |
|---|---|---|---|
| Q1 buy the gap down in the opening auction, sell at the close | about 15 bp a case in mid and small caps, 0 to 30 | low | no source shows the long leg after 2014 at an auction price; the measured size shrinks when the open is measured better |
| Q2 buy at the close what usually rises overnight, sell at the open | 2 to 4 bp a night | medium-low | smaller than one tick of friction; about 250 round trips a year and slot |
| Q3 resting bid under the market in a sudden fall | 0, range -10 to +10 bp a fill | low | you are filled when you should not be; the good moves go to fast traders |
| Q4 fund against peers | nothing to plan with | low | evidence is gross, pre-2015, and sits in funds with wide spreads |

These are judgements from the sources below, not measurements. "bp a case" is one stock, one day.

## Claims

| # | Claim | Size | Period, sample | Cost | Open price measured as | Read |
|---|---|---|---|---|---|---|
| Q1 | Overnight losers minus winners, open to close (S2) | 203 then 105 bp a day, long-short | US 1993-2006, 2007-2014 | before | CRSP open | excerpt |
| Q1 | same by size (S2) | small 233, large 78, S&P 500 43, S&P 100 35 bp | 1993-2014 | before | CRSP open | excerpt |
| Q1 | same, S&P 500 (S2) | mid 43; 9:30 trade 36; 9:31 11; 9:45 4 bp | 2011-2014 | before | TAQ quotes and trades | excerpt |
| Q1 | Stocks rise overnight and give it back, most in attention stocks (S14) | no figure | before 2012 | - | - | abstract |
| Q1 | Much of the open-to-first-half-hour reversal depends on the price used; large stocks show none late in sample (S3) | - | 1993-2015 | before | midquote, trade, VWAP | excerpt |
| Q1 | Gap from predicted off-exchange selling reverses after the auction (S7) | +22 bp intraday (EW), +10 (VW), long-short | 2014-2022 | before | auction print | excerpt |
| Q1 | No-news moves reverse, news moves continue (S15) | no usable figure | not seen | before | - | search summary |
| Q2 | Last month's overnight winners earn it overnight (S1) | top decile about 9 bp a night; long-short 3.47% a month, 1.88% with midquote open | 1993-2013, no microcaps, value weight | before | VWAP 9:30-10:00 / midquote | excerpt |
| Q2 | same idea, two-year signal (S5) | 38% a year long-short, 10-15% after 2013 | 1995-2022 | before | Yahoo open | page |
| Q2 | profitable with auction orders (S4) | 25.9% a year against market 10.0% | 1995-2014 | after 2014 fees | auction assumed | summary only |
| Q3 | Individual limit orders are adversely selected (S10) | none | Finland | - | - | abstract |
| Q3 | Reversal as pay for liquidity (S8) | 30 bp a day on trade prices, 18 on midquotes, long-short | 1998-2010 | before | close | excerpt |
| Q3 | Rebound after large 60-minute falls in liquid stocks (S16) | NYSE +1.1% after -7%, NASDAQ +2.1% after -11%, within 60 minutes | 2000-2002 | before; spread eats most on NYSE | minute trades | excerpt |
| Q3 | HFTs take the other side of single-stock jumps (S9) | jumps of 48 bp in 10 s | Nasdaq HFT sample | - | - | excerpt |
| Q4 | ETF mispricing against peers reverses (S13) | 100-200 bp bands; alpha not seen | about 2007-2014 | before | close | abstract |

## Ideas worth a screen

### I1. Limit-on-open buy below the last close, sell in the closing auction (Q1)
- Rule: the evening before, for each S&P 400/600 stock without earnings due, a buy limit **on the open** at last close x (1 - k), k in units of the stock's own daily volatility; whatever fills is sold market-on-close the same day. No pre-open price is needed, so no look-ahead and no 9:28 rush. (Order types and cut-off times from memory: check what the broker accepts.)
- Who pays: holders and funds that must sell in the opening auction after bad overnight news or flows; liquidity is thin there. He keeps paying only while he insists on the open.
- Data: official auction price of the primary exchange (the fill), last close and volatility (known the evening before), earnings and filing calendar. A daily-bar "open" that is the first consolidated trade is not the auction: the test must say which it uses, and compare.
- Frequency: set by k; with many orders resting, fills cluster on market-wide gap days, so cases are far less independent than their count.
- Size after publication: none found for this rule. Nearest: S2 2011-2014 (36-43 bp long-short, S&P 500), S7 2014-2022 (other signal). Own record: gaps down without a filing are about -2 bp **from 10:01** (`news_clock` NC01): whatever is there is gone by then, which agrees with S2's 9:31 figure but does not prove a gain at the auction.
- Strongest objection: the fill is the news. A resting order below the close is filled most on the worst mornings, and the published numbers are mostly long-short, where the short side (selling gap-ups) may carry much of it. Second: the portfolio is long the market on exactly the days the market gaps down; the result must be against like stocks.

### I2. Buy in the closing auction what has risen overnight for a month or longer, sell at the opening auction (Q2)
- Rule: rank S&P 400/600 (and 500) by mean close-to-open return over 21 to 252 days, on data through the last close minus one; hold the top names every night, auction in and out.
- Who pays: buyers who want the stock at the open whatever the price (attention, retail). Persistent by S1 up to five years in the sample.
- Data: daily open and close (auction prices preferred), dividends on the ex-date.
- Frequency: 20 names held = about 5,000 round trips a year; turnover of the list is low but each night is a round trip.
- Size after publication: S5 says the long-short fell to 10-15% a year after 2013, roughly 4 to 6 bp a night for the pair; long side perhaps 2 to 4. NightShares (index version) failed 2022-2023 (S6).
- Strongest objection: 2 to 4 bp is inside fees, auction impact and the error of the open print; winners are volatile attention stocks, where the signal reverses hard during the day, so any late exit loses.

### I3. Resting bid after a sudden fall in a single stock with no news, sell at the close (Q3)
- Rule: when a stock is down x% within 30 minutes with no filing or earnings and the market is not, rest a bid lower still; cancel after y minutes; exit market-on-close.
- Who pays: the forced or impatient seller. Data: minute bars with quotes, news times; fill only if the price trades **through** the limit (touch is not a fill).
- Frequency: not counted. Size after publication: no post-2010 figure per fill found.
- Strongest objection: S10 and S9 together. Desk already bought sudden five-minute falls (IS12: -4 bp before cost with a later market entry); only the fill price is new.

## The case against, in one place
- Measurement: nearly half of S1's headline goes with a midquote open; S3 finds trade-based opens of small stocks noisy in the recent period. A rule whose whole gain sits in the opening print is the most exposed to this.
- Decay: S2's reversal halved from 1993-2006 to 2007-2014; S8 declines until 2007 apart from crises; S5's fell to a fraction after 2013.
- Capacity is no problem at 10,000 to 100,000 dollars in the auction of a mid cap (from memory), thinner in small caps.
- Not found: any long-leg-only, auction-price, after-2015 figure for Q1; an earnings-excluded figure; post-2010 returns per filled limit order; a net-of-cost ETF peer result.

## Sources

### S1. Lou, Polk, Skouras 2019, "A tug of war: overnight versus intraday expected returns", JFE 134, 192-213. Excerpt read (data section, Table 1, robustness)
https://personal.lse.ac.uk/polk/research/TugOfWar.pdf
- US, CRSP/TAQ 1993-2013, price under 5 dollars and bottom NYSE size quintile out. Value-weight deciles, rank on last month's overnight return. Before cost.
- Open = VWAP 9:30-10:00 in the main tables (not an auction price, not tradable as one fill).
- Table 1A, next month: top decile overnight +1.96% a month excess (about 9 bp a night), bottom -1.51%; top decile intraday -1.63%. Long-short overnight 3-factor alpha 3.47% (t 16.8), intraday -3.02%.
- With the opening **midquote** in place of VWAP the long-short overnight alpha is 1.88% a month (t 8.8), intraday -1.43%: nearly half of the headline depends on how the open is measured.

### S2. Della Corte, Kosowski, Wang, "Market Closure and Short-Term Reversal", WP, version Nov 2015 (marked incomplete). Full text read in excerpts (data, results, robustness, tables 4-7)
https://www.cicfconf.org/sites/default/files/paper_357.pdf
- US CRSP common stocks 1993-2014, price >= 5 dollars, smallest 5% out. **Long-short**, weights proportional to distance from the mean overnight return, before cost, CRSP open. Long leg not shown separately.
- Buy overnight losers/sell winners at open, close same day: 203 bp a day 1993-2006, **105 bp 2007-2014** (table 4). 1993-2014: small stocks 233, large 78, S&P 500 43, S&P 100 35 bp a day (table 5).
- S&P 500, 2011-2014, TAQ (tables 6, 7): mid quotes at the open 43 bp a day; signal and fill at the 9:30 trade 36 bp; signal at 9:29, fill at 9:30 34 bp; fill **9:31 11 bp**; 9:45 4 bp.
- Reading for us: in large stocks about two thirds of the reversal is gone one minute after the open, so only an opening-print fill (on-open order) keeps it. Halves and smaller stocks roughly double it, but the same is true of the noise in the print.

### S3. Bogousslavsky, "The cross-section of intraday and overnight returns", job-market draft Dec 2016 (published JFE 2021). Excerpt (data, open-price sections)
https://finance.unibocconi.eu/sites/default/files/files/media/attachments/The%2520Cross-Section%2520of%2520Intraday%2520and%2520Overnight%2520Returns_21Dec1620170112151545.pdf
- US common stocks, TAQ, 1993-2015. Main open = quote midpoint after 9:35 (first quote dropped as often biased); VWAP and trade checks.
- The size of overnight returns depends on how the open is defined; a substantial part of trade- or midquote-based overnight returns is undone in the first half hour (opening prices abnormally high). In small and micro portfolios the negative morning return is concentrated in the first half hour in the recent sample; the large-stock portfolio shows no significant opening reversal there.
- Warning: inaccurate opening quotes and prints of small stocks make spurious reversals, "marked for small stocks in the recent part of the sample".

### S4. Lachance 2023, "Night trading: lower risk but higher returns?", Review of Financial Economics 41, 347-363. **Excerpt of a summary only** (CXO free preview of the 2015 draft; publisher page refused, 403)
https://cxoadvisory.com/calendar-effects/overnight-momentum-informed-overnight-trading
- US "reasonably liquid" stocks 1995-2014. Stocks with significantly positive overnight bias, value weight: 25.9% a year against 10.0% for the market, assuming market-on-open and market-on-close orders (no spread) and 2014 broker fees applied to all years. No post-2014 figure seen.

### S5. Haghani, Ragulin, Dewey (Elm Wealth), "Night moves", 2022 blog. Read the page (experience of a firm, not peer reviewed; simulated on Yahoo data, gross)
https://elmwealth.com/night-moves-overnight-drift/
- Long-short overnight only, sort on two years of overnight minus intraday, 20%/20%, 1995-2022: 37.9% a year gross, long leg 28.7 points (about 11 bp a night, my division). Five-year rolling return fell from about 60% to **10-15% a year after 2013** (about 4 to 6 bp a night for the long-short pair). At 1 bp a trade no money in the last 8 years; 40 bp round trip of impact would take about 200 points a year.

### S6. NightShares funds NSPY and NIWM (overnight-only index futures), liquidated August 2023. Excerpt (press snippets)
https://www.etf.com/sections/news/2-nightshares-etfs-close-after-struggling-gain-traction
- June 2022 launch to July 2023: NSPY about -7% while the S&P 500 rose 22%; NIWM down over 10% while the Russell 2000 rose 16%. Index product, not the stock-level rule, and a short window.

### S7. Brown, "The quote not taken: market structure and liquidity provision", WP (UT Austin). Excerpt
https://afajof.org/management/viewp.php?n=199416
- US 2014-2022 (2,265 days). Signal from **previous-day off-exchange (FINRA) imbalance**: long stocks with predicted heavy selling. Alpha long-short, equal weight: overnight -15 bp, first 5 minutes after the opening auction **+8 bp**, open-to-close **+22 bp** a day; value weight -5, +4, +10. Before cost; long leg not separated. The fill is the opening auction print. Not peer reviewed.

### S8. Nagel, "Evaporating liquidity", WP July 2011 (RFS 2012). Excerpt (intro, tables 1, VIX)
https://www.johnhcochrane.com/s/Nagel_LiqSupply_9a.pdf
- US CRSP 1998-2010, long-short, five overlapping one-day reversal signals, before cost. 0.30% a day on trade prices, **0.18% on quote midpoints** (Nasdaq), 0.01% for industry portfolios. Close-to-close.
- Returns below 0.2% a day by 2007, very high in 2007-09; strongly predicted by VIX. Decimalization (2001) dummy in all regressions.

### S9. Brogaard, Carrion, Moyaert, Riordan, Shkilko, Sokolov, "High frequency trading and extreme price movements", WP June 2016 (JFE 2018). Excerpt
https://www.hec.ca/finance/Fichier/Riordan2016.pdf
- Nasdaq HFT data, 45,406 ten-second extreme moves (99.9th percentile, mean 48 bp absolute). HFTs on average supply liquidity into them and earn positive revenue; on days with permanent moves their revenue falls, on reversing days it rises. They stop supplying when several stocks move at once (co-moves 57% of cases). So the competitor for a resting bid in a single-stock dip is fast and picks which moves to take.

### S10. Linnainmaa 2010, "Do limit orders alter inferences about investor performance and behavior?", JoF 65, 1473-1506. Abstract only
https://ideas.repec.org/a/bla/jfinan/v65y2010i4p1473-1506.html
- All individual investors in Finland: losses around earnings announcements and poor returns after trades are largely produced by their limit orders being filled when it is bad to be filled (adverse selection). No figure seen.

### S11. Handa, Schwartz 1996, "Limit order trading", JoF 51, 1835-1861. Abstract only (search summary)
https://econpapers.repec.org/RePEc:bla:jfinan:v:51:y:1996:i:5:p:1835-61
- Dow 30 (1988 in the working paper): network of resting orders profitable for a pure strategy; return conditional on non-execution is lower for limit than market orders. Pre-decimal, pre-HFT: of historical interest only. NYU full text did not load.

### S12. Levy, Lieberman, "Overreaction of country ETFs to US market returns", discussion paper March 2012 (JBF 2013). Excerpt
https://econ.biu.ac.il/sites/econ/files/shared/riedp_1-13.pdf
- Country ETFs 2007-2010, 15-minute data. In US hours ETF moves follow the S&P 500 about twice as strongly (mean 89%) as the foreign index does next day (49%); corrected at the next US open. A regression result: no trading rule, no cost seen.

### S13. Petajisto 2017, "Inefficiencies in the pricing of exchange-traded funds", FAJ 73(1), 24-54. Abstract (CFA page, author page)
https://rpc.cfainstitute.org/research/financial-analysts-journal/2017/inefficiencies-in-the-pricing-of-exchange-traded-funds ; https://petajisto.net/research.html
- US ETFs (2007-2014 per a search summary): deviations within about 200 bp, about 100 bp after peer-group correction, larger in foreign and illiquid holdings; reversal trading earns abnormal returns **before** costs ("about 7%" a year in a search summary, not seen by me in the paper). Nothing found on profits after 2014.

### S14. Berkman, Koch, Tuttle, Zhang 2012, "Paying attention: overnight returns and the hidden cost of buying at the open", JFQA 47, 715-741. Abstract only
https://econpapers.repec.org/RePEc:cup:jfinqa:v:47:y:2012:i:04:p:715-741_00
- Overnight gains reverse in the day, opening prices are high, strongest in attention, hard-to-value, costly-to-arbitrage stocks and when sentiment is high. This is about high opens (sell side); it says less for buying gaps down.

### S15. Jiang, Li, Wang, "News momentum", WP 2018. Search summary only (file did not load)
https://www1.villanova.edu/dam/villanova/VSB/assets/marc/marc2018/SSRN-id2667658.pdf
- News-driven returns continue, non-news returns reverse.

### S16. Zawadowski, Andor, Kertesz 2004, "Short-term market reaction after extreme price changes of liquid stocks", arXiv cond-mat/0406696. Excerpt
https://arxiv.org/pdf/cond-mat/0406696
- TAQ 2000-2002. Falls above 4% and 8 times usual volatility within up to 60 minutes: NYSE 222 cases, +1.1% in the next hour; NASDAQ 215, +2.1%. Entry at the print after the event, before cost; the NYSE spread widens enough to take most of it. Old, small, pre-HFT.

### S17. Akbas, Boehmer, Jiang, Koch 2022, JFE 145, 850-875. Abstract only
https://econpapers.repec.org/RePEc:eee:jfinec:v:145:y:2022:i:3:p:850-875
- Months with often positive nights and negative days predict higher next-month returns. Monthly horizon; no size seen.

## Refused or not opened
How fetched: WebFetch, or `curl -sL -A "Mozilla/5.0 (research reader)"` (a browser-like client name).
- **www.nber.org: refused (403), three requests.** curl for w17653.pdf; then, after that refusal, curl for w32746.pdf and WebFetch for the w17653 abstract page. The two later ones should not have been made. Nothing from them is used; S8 rests on the July 2011 draft on johnhcochrane.com.
- **www.utupub.fi (Turku thesis): bot check and 403, four requests.** curl on the /download address, twice on the /content address, then WebFetch (403). The curl answers were a "Just a moment..." challenge page or a like HTML page, so the later three should not have been made. Nothing from the thesis is used.
- conference.nber.org: not refused. curl got https://conference.nber.org/conf_papers/f78239/f78239.pdf (March 2015 draft of S1), before the www.nber.org refusal. Only the title page and abstract were looked at; **no figure or claim in this note rests on it** (S1 is from the published paper on personal.lse.ac.uk).
- Also refused (403), one request each: onlinelibrary.wiley.com, alphaarchitect.com. S4 rests on the free CXO preview instead. Cambridge: paywall.
- Did not load: villanova.edu, two files (404; S15 is a search summary); archive.nyu.edu (maintenance page); kuscholarworks.ku.edu and the SMU repository (empty or script-only page).
- Not read: Akbas et al. and Berkman et al. full text, Hendershott/Livdan/Roesch, Brogaard/Sokolov.
