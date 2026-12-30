# models-r05: trading cost and share borrowing, US common shares 1999-2021

30 December 2026. Builds on `momentum/notes/momentum-r03_costs_and_size.md` (not repeated). No market data opened, no returns computed.
**M** = figure measured in a source (table named). **I** = my interpolation; a judgement, not a measurement.

## Table 1. HALF effective spread a side, % of price (a round trip pays twice this)

Recommended values. Ranks by company size: A = 1-500, B = 500-1,000, C = 1,000-2,000. **All 21 cells are I**; anchors below the table.

| Years | A | B | C | nearest measured anchor |
|---|---|---|---|---|
| 1999-2000 | 0.20 I | 0.35 I | 0.60 I | all shares median 0.84 (1997-2000, S1); NYSE only 1994-2005: 0.08 to 0.25 (S3) |
| 2001-02 | 0.12 I | 0.20 I | 0.35 I | all shares median 0.63 (S1) |
| 2003-05 | 0.05 I | 0.08 I | 0.15 I | NYSE Dec 2002-Jul 2003: 0.036 / 0.048 / 0.066 / 0.085 / 0.145 by fifth (S4) |
| 2006-07 | 0.035 I | 0.055 I | 0.12 I | S&P 500/400/600, 2003-17: 0.030 / 0.045 / 0.100 (S2); all median 0.155 (2003-07, S1) |
| 2008-09 | 0.06 I | 0.10 I | 0.22 I | all median 0.125 (2008-11, S1); crisis anchors of r03 about 1.3 to 1.5 times 2006-15 |
| 2010-15 | 0.03 I | 0.05 I | 0.11 I | S2; all median 0.09 (2012-15, S1) |
| 2016-21 | 0.03 I | 0.05 I | 0.11 I | all median 0.09 (2016-20, S1); S2 ends 2017; 2021 not covered |

For comparison, r03 had 0.40 / 0.70 (1998-2001) and 0.08 / 0.15 (2006-15) for "larger / small". **The measured index figures (S2) are two to three times
lower than r03's** for 2006-15. The values above are set above S2 because S2 is means of index members and our list also holds non-members.
Cautious second run: 1.5 times every cell (covers the gap to r03 in part, and quoted rather than effective fills).

### Measured anchors

| Id | what | figures (converted to half spread) | read |
|---|---|---|---|
| S1 | Ardia, Guidotti, Kroencke, draft Feb 2022, Efficient estimation of bid-ask spreads, Tables 3, 4 (TAQ benchmark, all CRSP shares, 1993-2020), https://sites.insead.edu/facultyresearch/research/file.cfm?fid=68847 | median by period: 1993-96 1.25; 1997-2000 0.84; 2001-02 0.63; 2003-07 0.155; 2008-11 0.125; 2012-15 0.09; 2016-20 0.09. By size fifth of all shares, 1993-2020 pooled, smallest to largest: 1.55 / 0.94 / 0.41 / 0.125 / 0.04 | part (tables 3, 4, sec. 3.4) |
| S2 | Jahan-Parvar, Zikes 2019, FEDS 2019-051, Table 4, https://www.federalreserve.gov/econres/feds/files/2019051pap.pdf | Oct 2003-Dec 2017, mean: Dow 30 0.021; S&P 500 0.030; S&P 400 0.045; S&P 600 0.100 (quoted half: 0.015 / 0.028 / 0.055 / 0.146) | part |
| S3 | Hendershott, Menkveld 2014, Price pressures, Table 1, https://faculty.haas.berkeley.edu/hender/price_pressures.pdf | NYSE, 697 shares alive throughout, 1994-2005, by size fifth: 0.084 / 0.125 / 0.165 / 0.246 / 0.461 (mean caps 34, 5.3, 2.1, 0.9, 0.29 bn) | part (table 1) |
| S4 | Hendershott, Jones, Menkveld 2011, JF 66, Table I, https://faculty.haas.berkeley.edu/hender/algo.pdf | NYSE, Dec 2002-Jul 2003, by size fifth: 0.036 / 0.048 / 0.066 / 0.085 / 0.145 (caps 29, 4.1, 1.7, 0.9, 0.41 bn) | part (table I) |

- No measured table **by size and year** for 1999-2021 was found. Holes: Nasdaq by size before 2003; anything by size after 2017.
- S3 and S4 are NYSE only; S3 has survivors only. Both run low for us. Nasdaq in 1999 was dearer (from memory).
- Effective spread may overstate true cost: Hagströmer 2019 draft, average bias 18% in S&P 500, https://www.hec.edu/sites/default/files/documents/overestEspr-v12.pdf (abstract).
- Daily-price estimators run high after 2000 (r03), and are what Novy-Marx-Velikov use. Do not build our costs on them.

## Table 2. Borrowing by tier

| Tier | share of names | fee a year | long-short left inside the tier | source |
|---|---|---|---|---|
| General collateral (easy) | 2000-01: 91% of lent names (M, S5 T3); 2004-13: deciles 1-8, 80% by construction (M, S6 T2); 2004-13 other data: 85.7% under 1% (M, S8) | 0.03 to 0.29% by decile (M, S6 T2); value weighted 0.17% (M, S5) | **about nothing for price rules** (M, S6 T5, monthly raw): momentum -0.15, own volatility -0.14, largest day jump -0.10; alphas 0.05 / 0.32 / 0.35 (t 0.2 / 1.4 / 1.7) | S5, S6, S8 |
| Warm | 2004-13: 13% (the top fifth by fee cut in three equal parts F1-F3 of 6.7% each; this row is F1 and F2) | decile 9 mean 0.71% (M) | momentum 0.22 / 0.11; volatility 0.69 / 0.65; jump 0.41 / 0.62 (M, F1 / F2; terciles not tenths) | S6 T5 |
| Special / hard | dearest 6.7% (F3); 2000-01: 8.7% over 1% (M, S5); 0.3% with negative rebate | 2004-13: top decile mean 5.71% (halves 2.23 and 9.21) (M); 2000-01 specials mean 4.7%, extreme 19% (M) | momentum 0.56 (t 1.1), volatility 1.56 (t 3.4), jump 1.26 (t 2.7), before fees | S6, S5 |
| Cannot be borrowed | up to 16% of CRSP names but under 1% of value; about a third of the bottom NYSE size decile and of shares under 5 dollars (M, S5 T1, 2000-01) | none | outside our universe mostly (price 5 dollars, top 2,000) (I) | S5 |

**Share of names in the worst tenth that are special** (over 1% a year). Not found for 2004-2021 by size. Measured only for losers, April 2000-Sep 2001
(M, S5 Table 5; losers = bottom momentum tenth, price under 5 dollars and smallest NYSE decile excluded): large 3.6%, medium 9.6%, small (NYSE deciles 1-3)
21%; non-losers 2.2 / 6.7 / 20.6%. My use (**I, weak**): worst tenth special A 5%, B 10%, C 20-25% for losers; C 25-35% for high volatility or jump.
Check against S6 Table 4 (M, 2004-13, equal weight): mean fee of the short tenth, momentum 1.69%, volatility 2.28%, jump 1.87%, value 1.51%; long tenth 1.04 / 0.26 / 0.37 / 0.80.
**Cost rule for a test (I):** short book 0.35% a year for easy names (retail minimum, from memory), measured tier fee for flagged ones, plus Table 3 below.

Fee by size (M, S5 T5, 2000-01, % of names special and mean fee, small/medium/large): low institutional holding 31.5/16.6/8.4% and 1.47/1.00/0.51%;
high turnover 29.1/12.0/5.0% and 1.31/0.71/0.35%; recent IPO 32/29/21%. Low institutional holding and youth flag better than price rules.
Fee by year, equal-weighted mean of all names (M, S6 T1), bp: 2004 29, 2005 55, 2006 65, 2007 75, 2008 126, 2009 68, 2010 70, 2011 98, 2012 96, 2013 67.
1999-2003 by year and 2014-2021: **not found**.

## Table 3. What a retail account pays on top

- **No interest on short proceeds.** Interactive Brokers pays 0% on the first 100,000 dollars of proceeds (search excerpt only; the page itself answered 403, so the site is closed to us).
  Academic long-short returns assume the proceeds earn roughly the bill rate. A small account loses that on the whole short book: about 4 to 6% a year in 1999-2001 and 2006-07,
  about 0 in 2009-15 (rates from memory). **This is larger than the general-collateral fee and than the spread.**
- Recalls (M, S5): 2% of shares on loan recalled a month; then mean 23, median 9 trading days until the loan can be had again.
- September 2008 ban on shorting financial shares, about three weeks; old uptick rule until July 2007; new one from 2010 (all from memory). Not researched.

## Table 4. Bands and overlap (question 3)

**S7** Novy-Marx, Velikov, A taxonomy of anomalies and their trading costs, draft (RFS 2016 version not read), https://mysimon.rochester.edu/novy-marx/research/ToAatTC.pdf
(part: tables 3, 5, 6, sec. 5). 1973-2012, NYSE-decile long-short, value weighted, % a month; turnover = one side, % a month; costs from daily-price estimates.

| Rule | turnover | gross | cost | net | gross kept |
|---|---|---|---|---|---|
| Momentum plain tenths | 34.5 | 1.33 | 0.65 | 0.68 | |
| Momentum, buy top 10%, hold to top 20% | 18.8 | 1.20 | 0.35 | 0.85 | 90% |
| Own volatility plain / 10-20 band | 24.6 / 12.4 | 0.63 / 0.43 | 0.52 / 0.25 | 0.11 / 0.18 | 68% |
| Failure probability plain / 10-20 | 26.1 / 10.3 | 0.85 / 0.61 | 0.61 / 0.23 | 0.24 / 0.38 | 72% |
| Short-term reversal plain / 10-50 | 90.9 / 57.1 | 0.37 / 0.28 | 1.65 / 1.00 | -1.28 / -0.72 | 76% |
| 23 mid and high turnover rules, average, band | -41% | "slightly lower" | -42% | higher | |
| Momentum factor (thirds, not tenths): staggered quarterly | n.r. | 0.62 | 0.26 | 0.37 | |
| Momentum factor: band | n.r. | 0.77 | 0.26 | 0.51 | |

- Our band (in at 10%, out at 30%) is wider than their 10/20: turnover perhaps 13-15% a month for momentum (**I**). Not tested in the parts read.
- The 2019 paper "Comparing cost-mitigation techniques" (FAJ 75, 1975-2016): abstract excerpt only, paywalled. Says banding does best, ahead of rarer rebalancing and a cheap-share filter.
- With A-B spreads of 0.03 to 0.12% after 2003, turnover matters far less than in S7; in 1999-2002 it still does.

## Outside evidence against the short side

- Drechsler and Drechsler (S6): in the 80% cheapest-to-borrow names the price-rule anomalies are gone; the return sits where the fee is, and there it is pay for short risk.
- Muravyev, Pearson, Pollet 2025, JF, Anomalies and their short-sale costs (**search summary only**, host refused): 162 anomalies, from mid-2006, 0.15% a month before fees,
  about -0.02 after; nothing left even before fees when the 12% of share-months over 1% fee are dropped.
- Beneish, Lee, Nichols, draft 2014, https://accounting.wharton.upenn.edu/wp-content/uploads/2015/04/BeneishLeeNichols.pdf (S8, part), 2004-13, nine accounting anomalies: short-side returns only in specials.
  Their Table 2: special names are cheap (median price 3 to 6 dollars) with falling prices, so a 5 dollar floor removes many of them (M for the prices, I for the floor).
- Da, Fu, Lin, Lu, draft Feb 2026, Table 6, https://academicweb.nd.edu/~zda/SSP.pdf (part): 151 anomalies, high-minus-low 0.152% a month before fees, 0.072 after (t 1.6).
  Its "return after fee" rows per decile look inconsistent (above the before-fee rows); use only with that doubt.
- Engelberg, Evans, Leonard, Reed, Ringgenberg, draft, The loan fee anomaly, Table I, https://uncipc.org/wp-content/uploads/2021/05/The-Loan-Fee-Anomaly.pdf (part), 2006-19, shares above the 5th NYSE size percentile:
  fee score 1 (about 0.36% a year) 88.6% of names, 2 (1.8%) 4.6%, 3 (3.2%) 2.1%, 4 (4.9%) 1.3%, 5-6 1.3%, 7-10 (14 to 53%) 1.6%. Fees mapped from scores, not observed.

## Strongest warnings

1. No interest on short proceeds (Table 3): a long-short result taken from academic returns overstates what a small account gets, most in 1999-2001 and 2006-07.
2. The short side of price rules works where borrowing is dear (S6). Removing or charging the flagged names may remove the return with the fee.
3. Table 1 is interpolated. Run every test at 1.5 times as well.

## Sources S5, S6 and access

- S7 host mysimon.rochester.edu: robots.txt read before fetching; it says `User-agent: *`, `Allow: /novy-marx`, `Allow: /favicon.ico`, `Disallow: /`; the PDF (under /novy-marx/, so allowed) was then fetched from that host, once, with curl.
- S5 D'Avolio 2002, JFE 66, The market for borrowing stock, https://www.johnhcochrane.com/s/davolio_borrowing_stock_JF.pdf (part: summary, tables 1, 3, 5). One lender, April 2000-Sep 2001.
- S6 Drechsler, Drechsler, The shorting premium and asset pricing anomalies, seminar draft March 2014, https://w4.stern.nyu.edu/finance/docs/pdfs/Seminars/1403f-drechsler.pdf
  (part: tables 1, 2, 4, 5). Markit, January 2004-December 2013, bottom tenth by cap and price excluded, equal weight. The later NBER version may differ (not read).
- Refused, so left closed: sec.gov (403 on robots.txt; tick pilot, Collver, Angel-Harris-Spatt), www.nber.org (403; so conference.nber.org not used either: Muravyev, Corwin-Schultz, Frazzini draft),
  pure.uva.nl (browser check), interactivebrokers.com (403 on the price page), mpra (bans Claude). Search tool results listing those hosts were not opened.
- Not read or not found: Frazzini-Israel-Moskowitz (only search summary: mean price impact about 9 bp; large companies about 9, small about 19, not controlled for trade size), Corwin-Schultz tables, Bessembinder 2003,
  Holden-Jacobsen, Rule 605 tables, Geczy-Musto-Reed, Cohen-Diether-Malloy, Engelberg-Reed-Ringgenberg on recalls.
- Read: Abdi-Ranaldo draft 2017 (all-share TAQ mean full spread 0.82%, median 0.27%, Oct 2003-2015; no size-year table), Chordia-Sarkar-Subrahmanyam draft (dollar quoted spreads, not used).
- Text of the PDFs was pulled with a small own script in scratch; digits from tables read as extracted. No page carried instructions that I noticed.
