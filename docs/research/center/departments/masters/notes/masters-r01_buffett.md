# masters-r01, scout B: "Buffett's Alpha" and a calm, profitable large-cap book with a loan

Date 2026-12-28. Reading depth: FULL / EXCERPT / ABSTRACT / SEARCH (search-result text only) / MEMORY. No returns computed; any arithmetic on published figures is labelled "arithmetic".

Desk already knows (kb search "buffett": no entry): calm and profitable US stocks had positive alpha 2005-2021 but no higher plain return; never tested with a loan.

## Access and terms (for the lead)
- READ: authors' copy of the 2013 working paper, http://docs.lhpedersen.com/BuffettsAlpha.pdf (linked from www.lhpedersen.com).
- NOT READ, published FAJ 2018 version: CFA Institute's terms (search-result text of its legal terms page) forbid automated and AI-tool access. One fetch of the CFA PDF was made before this was known; its content was unreadable and the saved file was deleted unread. Do not use cfainstitute.org.
- LEFT, aqr.com: its terms say that using the site is acceptance. I fetched only its robots.txt and terms page. The AQR factor files (BAB, QMJ) therefore need the lead's/owner's decision before anyone downloads them.
- REFUSED: nber.org (403 on robots.txt), research.cbs.dk (403). Not retried. sec.gov not used.

## 1. The paper (2013 working paper, FULL text; Tables 1-5 and C1 viewed as page images)
Frazzini, Kabiller, Pedersen, "Buffett's Alpha", this draft 21 Nov 2013. All authors at AQR (they sell factor strategies). Sample: Berkshire stock Nov 1976 to 2011; 13F portfolio 1980-2011; private holdings 1984-2011; CRSP, Compustat, 13F.

### Construction of the "systematic Buffett-style portfolio" (sec. 7, p.19-24; App. C, p.33-34)
1. Regress Berkshire's monthly excess return on the market: beta_B (0.68).
2. Regress (Berkshire excess return - beta_B x MKT) on MKT, SMB, HML, UMD, BAB, QMJ. Coefficients m,s,h,u,b,q (= Table 4 col. 3, market loading less beta_B).
3. Active return = the weighted factor mix, rescaled so that its volatility equals Berkshire's idiosyncratic volatility (22.4%).
4. Portfolio = T-bill + beta_B x MKT + rescaled active return.
- Headline version uses full-sample coefficients (in-sample, hindsight; the authors say discount it). "Implementable" version (App. C): coefficients, beta and volatility from data up to month t, at least 60 months, monthly.
- It is a mix of long-short FACTOR returns, not a stock list. Leverage 3.73 (Table 2). No trading costs, no financing spread, no short fee (p.21): financing is the T-bill inside the factor definitions.
- Long-only variant (p.23): each month sort stocks on the portfolio weights implied by the active tilts, hold the top 50 equal weighted, no leverage, no costs.
- GAPS: the paper does not say how a stock's "portfolio weight" for the sort is built from the six factors, the stock universe or size floor of the 50 names, or any price/accounting lag beyond what the factor papers use. The long-only weights use full-sample coefficients in Table 2 (real-time variant described, but its table C2 is not in this copy: only C1 was found). No 1.6x long-only calm-quality portfolio is tested anywhere in the paper.

### Table 1 (p.37): rank (see section 5)
### Table 2 (p.38): the table to reproduce. Excess over T-bill, annual
| | Berkshire 76-11 | 13F stocks 80-11 | Private 84-11 | Market 76-11 | Systematic (BRK) | Systematic (13F) | Long-only top50 (BRK) | Long-only (13F) |
|---|---|---|---|---|---|---|---|---|
|Beta|0.68|0.77|0.28|1.00|0.68|0.77|0.83|0.82|
|Excess return|19.0%|11.8%|9.6%|6.1%|28.2%|19.3%|7.0%|7.9%|
|Volatility|24.8%|17.2%|22.3%|15.8%|24.8%|17.2%|15.5%|15.1%|
|Sharpe|0.76|0.69|0.43|0.39|1.14|1.13|0.45|0.52|
|Info ratio|0.66|0.56|0.36|0|1.07|1.18|0.24|0.37|
|Leverage|1.64|1.00|1.00|1.00|3.73|2.19|-|-|

Sub-periods, Berkshire vs market vs systematic vs long-only(BRK): 1976-80 42.1/7.8/10.2/4.6; 1981-85 28.6/4.3/54.8/10.5; 1986-90 17.3/5.4/23.7/2.1; 1991-95 29.7/12.0/38.5/18.5; 1996-2000 14.9/11.8/33.2/9.2; 2001-05 3.2/1.6/33.0/4.0; 2006-11 3.3/0.7/4.7/0.6 (percent a year).
- The long-only column is the one an investor without short sales could hold: 7.0% excess against 6.1% for the market, 2006-11 0.6 against 0.7, below the market in 1976-80, 1986-90, 1996-2000 and, by 0.1, 2006-11. It is in-sample and before costs.

### Table 4 (p.40): factor regressions, alpha annual, t in brackets
| | BRK (1) | BRK (2) | BRK (3) | 13F (1) | 13F (2) | 13F (3) | Private (3) |
|---|---|---|---|---|---|---|---|
|alpha|12.1% (3.19)|9.2% (2.42)|6.3% (1.58)|5.3% (2.53)|3.5% (1.65)|0.3% (0.12)|4.9% (1.09)|
|MKT|0.84 (11.65)|0.83 (11.70)|0.95 (10.98)|0.86 (21.55)|0.86 (21.91)|0.98 (20.99)|0.39 (3.94)|
|SMB|-0.32 (-3.05)|-0.32 (-3.13)|-0.15 (-1.15)|-0.18 (-3.14)|-0.18 (-3.22)|0.00 (0.02)|-0.31 (-2.17)|
|HML|0.63 (5.35)|0.38 (2.79)|0.46 (3.28)|0.39 (6.12)|0.24 (3.26)|0.31 (4.24)|0.27 (1.81)|
|UMD|0.06 (0.90)|-0.03 (-0.40)|-0.05 (-0.71)|-0.02 (-0.55)|-0.08 (-1.98)|-0.10 (-2.66)|0.05 (0.55)|
|BAB|-|0.37 (3.61)|0.29 (2.67)|-|0.22 (4.05)|0.15 (2.58)|0.17 (1.41)|
|QMJ|-|-|0.43 (2.34)|-|-|0.44 (4.55)|-0.05 (-0.24)|
|adj R2|0.25|0.27|0.28|0.57|0.58|0.60|0.08|
- For the Berkshire share itself, R2 is 0.28 and the point alpha is still 6.3% a year: "explained" means no longer significant, not gone. The 0.3% alpha holds only for the 13F stock portfolio.

### Table 5 (p.41) and C1 (p.36)
Correlation of systematic portfolio with Berkshire 0.47 (13F 0.73, private 0.27). Real-time version C1: correlation only 0.42 / 0.63 / 0.17; alpha of systematic over Berkshire 30.4% (t 5.81). No level statistics (return, volatility) for the real-time version are in this copy despite the appendix text.

### Leverage, largest loss, float
- Leverage = (market value of total assets - cash) / market value of equity, total assets MV = book assets + equity MV - equity BV; average 1.6 (p.10-11). With debt + float only: 1.4.
- Largest loss reported: -44% June 1998 to Feb 2000 while the market gained 32% (p.8). No maximum-drawdown table.
- Table 3 (p.39): insurance float cost 2.20% a year on average, 3.09 points BELOW T-bill (full sample); 36% of liabilities are float. A private investor pays ABOVE the bill rate (section 4).

### Market, loan, rest (arithmetic on Table 2 and 4, not from the paper as a decomposition)
- Market exposure: beta 0.68 x 6.1 = about 4.1 of Berkshire's 19.0 points (at the Table 4 loading 0.95: about 5.8).
- Paper p.12: 1.6 x market gives about 10% excess, "far short" of 19%.
- So the loan on a market-like book explains about 4 extra points over the market; the rest is selection/factors/alpha.

### Recomputable from free data?
- Kenneth French library (MEMORY: market, SMB, HML, UMD, RF monthly; French's SMB/HML/UMD differ slightly from any AQR versions): Table 2 market column; Table 4 columns (1) if a Berkshire monthly total-return series is at hand (needs a price source; Berkshire pays no dividend since 1967, MEMORY).
- BAB and QMJ are only from AQR (terms issue above). Without them Table 4 cols (2)-(3) and the systematic portfolio cannot be rebuilt exactly; a home-made BAB/QMJ is a proxy.
- Not recomputable freely: 13F portfolio before the desk has holdings (SEC not allowed), private holdings, leverage series (needs balance sheets), Tables 1 and figures (CRSP).

## 5. Survivorship / selection (paper p.8-9, Table 1)
- Berkshire: Sharpe rank 1 of 1,777 stocks with >=30 years (percentile 100), rank 1 of 196 mutual funds with >=30 years. Over ALL stocks in CRSP 1926-2011: rank 1,360 of 23,390 (93.9%); all funds: rank 88 of 3,479 (97.5%).
- Information ratio: rank 1 of 1,777 stocks; rank 2 of 196 funds.
- The paper argues against pure luck via the factor explanation and Buffett's 1984 "same village" argument, and says it avoids ex-post selection of Graham followers. It does NOT adjust for having chosen Berkshire BECAUSE it is the best: no deflated Sharpe ratio or multiple-testing correction.

## 2. After publication (2013 to 2026)
**Berkshire** (FULL: performance table, Berkshire Hathaway 2025 annual report p.19 area, https://www.berkshirehathaway.com/2025ar/2025ar.pdf ; per-share market value vs S&P 500 with dividends; company's own table from an audited filer; its disclaimer bars reproduction without permission, so only summary figures here). Calendar years BRK/S&P, percent: 2013 32.7/32.4, 14 27.0/13.7, 15 -12.5/1.4, 16 23.4/12.0, 17 21.9/21.8, 18 2.8/-4.4, 19 11.0/31.5, 20 2.4/18.4, 21 29.6/28.7, 22 4.0/-18.1, 23 15.8/26.3, 24 25.5/25.0, 25 10.9/17.9.
- Arithmetic on these: 2013-2025 about 14.2% a year vs 14.9%; 2019-2025 13.8 vs 17.3; 2022-2025 13.8 vs 11.1. So after publication: level with the index over 13 years, ahead only through 2022.
- 2026 (SEARCH): 24/7 Wall St, 2026-12-21, BRK.B up about 14.6% YTD at 18 Dec; no same-date S&P figure read; other snapshots conflict.
- Float (same report): cost negative in 2023-2025; about USD 176bn end 2025.
- A study of Berkshire's factor alpha after 2011 was NOT found. One search result only: Hou et al., "Security Analysis" (NBER w26060), reports a reproduced AQR six-factor alpha of 0.46%/month (t 1.69), sample end unknown (not opened, NBER refuses).

**Calm-stock funds** (SEARCH; aggregator figures, not verified): portfolioslab, total return 2022/23/24/25: SPLV -4.9/0.5/13.9/4.1; USMV -9.4/10.3/15.7/7.7; SPY -18.2/26.2/24.9/17.7. Schwab fund page as of 2026-09-30: SPLV 5 years +5.2% a year vs S&P 500 +13.8%. Calm funds won 2022 and lost by wide margins since.

**Quality** (SEARCH): Grimes & Co: QUAL 11.5% vs S&P 16.4% in 2025, its largest calendar gap since 2014; Davy and Eastspring describe 2025 to H1 2026 as an unusually deep quality drawdown (MSCI quality). Vendor commentary, they sell funds.

**QMJ and BAB factor returns 2013-2026**: not read (AQR terms, see above). No figure given.

**Novy-Marx and Velikov**, "Betting Against Betting Against Beta" (working paper Nov 2018; JFE 2022) https://mysimon.rochester.edu/novy-marx/research/BABAB.pdf (EXCERPT: abstract, intro, secs 2 and 3; sample 1968-2017; first author consults for Dimensional):
- BAB puts on average USD 1.05 per dollar into the smallest 1% of market value (nano-caps).
- Sharpe 1.08 as published vs 0.49 value-weighted (56 bp/month, t 3.48); value-weighted five-factor alpha 24 bp (t 1.63), mostly profitability and investment tilts (RMW 0.45, CMA 0.50).
- Trading costs 60 bp/month (26 in the last 10 years); net 48 bp/month (t 3.30), net generalized alpha 16 bp (t 1.20).
- Meaning here: the BAB loading in Table 4 is partly a tiny-stock, equal-weight object. A large-cap long-only book does not get it; profitability is what remains.

**Novy-Marx**, "Understanding Defensive Equity" (March 2016 version) https://mysimon.rochester.edu/novy-marx/research/UDE.pdf (EXCERPT: abstract, intro, sec 2 start, conclusion; US 1968-2015, value-weighted, before costs):
- Defensive performance is explained by size, value and profitability; not the other way round.
- Of the 68 bp/month three-factor alpha of the low-minus-high volatility spread, 57 come from the short side; the calm stocks themselves give 12 bp/month. Levering only the long side therefore levers the weak part.

## 3. Real money with calm or quality stocks plus a loan
All SEARCH (result text only) unless said. **No audited multi-year record of a fund or private account running calm large stocks at about 1.5x was found.**
- UBS ETRACS 2x US High Dividend Low Volatility ETN (HDLV): UBS media release 2020-03-17, mandatory redemption of all notes (https://www.ubs.com/global/en/media/display-page-ndp/en-20200317-etracs-high-dividend-low-volatility.html). A claimant law firm (oakesfosher.com) puts losses at over 60% of principal (interested party). The index was a high-dividend low-volatility one, the leverage 2x monthly, so harsher than 1.5x on large caps.
- Current notes of the kind: ETRACS 2x MSCI US Minimum Volatility (USML, since Feb 2021, fee 0.95% before financing) and 2x MSCI US Quality (QULL). Undated aggregator snapshots (etfdb) give 5-year returns of about 7.9% and 15.0% a year; other sources conflict; no dated index comparison read. Do not use these figures without a dated fact sheet. They are bank debt and can be called early.
- Low-volatility funds that closed for lack of size (unlevered): Putnam 2018, TD 2019, Legg Mason EM 2020.
- Forum (experience, not evidence): Bogleheads box-spread threads (https://www.bogleheads.org/forum/viewtopic.php?t=371120) warn that margin cushion shrinks and that a fall may stop a box being rolled; several favour little leverage (about 1.2x). No account statement; no post about calm stocks with a loan found.
- What can go wrong, as far as shown: forced closing in March 2020 (HDLV); rising rates raise the loan and hit calm, bond-like stocks together (MEMORY for the second part; SPLV's 5-year gap above is consistent with it but does not prove cause); tax treatment of loan interest differs by country and some do not allow deducting it (MEMORY, not researched).

## 4. What the loan costs (end of December 2026)
- Fed target range 4.00-4.25% since 2026-12-10 (SEARCH citing federalreserve.gov/newsevents/pressreleases/monetary20261209a.htm).
- Interactive Brokers Pro, USD: benchmark + 1.5% up to USD 100k, + 1.0% to 1m, + 0.75% above; Lite benchmark + 2.5% (SEARCH of IBKR's own pages; IBKR's rate page refused the fetch tool with 403). Third-party December 2026 tables: about 5.4-5.6% at small size. Schwab and Fidelity about 11.8-12.3% under USD 25k (SEARCH, sources disagree on base rates).
- SPX box spreads: 6-44 bp above 3-month T-bills in H1 2025 (Cboe as quoted), 35 bp above Treasuries on average 1996-2023 (New York Fed, Liberty Street Economics, as quoted), a later premium up to 69 bp (summitward.com, late 2025). So roughly bill + 0.3 to 0.7. No December 2026 quote read. Needs options permission and margin; a fall can force it to be unwound.
- Compare: Berkshire's float cost 3.09 points BELOW the bill rate (Table 3). The paper's systematic portfolio is financed at the bill rate with no spread.

## Arithmetic for the desk (from the paper's published figures, no price data; not a result)
- Long-only top-50 column: excess 7.0%, volatility 15.5%, beta 0.83 (1976-2011, in-sample, no costs). At 1.5x financed at bill + s: excess about 10.5 - 0.5 x s, volatility about 23%, beta about 1.25. With s = 1.5 about 9.75%, against 6.1% x 1.25 = 7.6% for the index at the same beta. The gain over the index is mostly beta: unlevered, the edge was 0.9 points a year and was negative in four of seven sub-periods (one of them by 0.1).
- Each extra half unit of exposure pays only if the stock book returns more than the loan rate (about 4.4 to 5.6% now), before the drag of compounding at higher volatility.

## 5 (continued). How much to take off for selection (my judgement, not the paper)
- The paper takes nothing off. A rough yardstick: an information ratio measured over 35 years has a standard error near 0.17 (MEMORY formula, 1/sqrt(years)); the best of about 1,777 independent draws lies about 3.3 standard errors above the middle; middle 0.13 (Table 1) + 0.55 is about 0.68, against Berkshire's 0.66. Stocks are not independent and histories differ, so this overstates the case; it still says the rank alone is weak evidence. 
- The stronger test is time after 2011: about level with the index over 2013-2025 (section 2). A reader should plan on no alpha from Berkshire's record and judge the rule only on evidence that did not pick Berkshire.

## The idea in the handbook's form
- **Rule (our reading; the paper has no such rule):** at each month end, among large US companies (say the 500 largest), score low beta/volatility, gross or operating profitability and price-to-book using only filed accounts; hold the best 50 equally, hold-band to limit turnover, gross exposure 1.5x reset monthly, trade on the next day's close.
- **Who pays and why he keeps paying:** investors who cannot or will not borrow buy risky stocks instead (leverage constraints, Frazzini-Pedersen BAB); lottery-like small unprofitable growth stocks are overpriced (Novy-Marx: that is where most of the effect sits). The second is on the SHORT side, which this book does not hold.
- **Data with time known:** daily prices with dead names (day t); accounts from filing date (not period end); index membership or market cap at t; broker or bill rate at t. Trades monthly.
- **Effect after publication:** none shown for this rule. Berkshire level with the index 2013-2025; calm funds far behind since 2023; quality behind in 2025 and H1 2026; desk: positive alpha, no higher plain return 2005-2021.
- **Strongest objection:** the long calm side carries little of the published alpha and trails a rising market; 1.5x then mostly buys market beta on borrowed money (spread about 0.3-0.7 by box, 1.5 by a cheap broker), which a levered index position gets more simply.

## Recommendation on reproduction
Reproduce **Table 2** (p.38), and of it first the market column and the long-only top-50 column: it is the only column a no-short investor can hold. Gaps: stock weights and universe are not specified, and the exact version needs AQR's BAB and QMJ (terms question). Table 4 column (1) needs only French factors and Berkshire prices and is a check of the harness, not of the claim.

## Not found / not read
Published FAJ 2018 version (terms); NBER page; AQR factor files and any post-2013 QMJ/BAB numbers; a factor regression of Berkshire after 2011; a same-date 2026 S&P figure; a largest-drawdown figure for Berkshire beyond -44% (1998-2000); Table C2; any audited levered calm-stock account; dated USML/QULL comparison with the index; a December 2026 box quote. Frazzini, Friedman, Kim (AQR white paper) not opened. No instructions to readers were seen in the pages opened.
