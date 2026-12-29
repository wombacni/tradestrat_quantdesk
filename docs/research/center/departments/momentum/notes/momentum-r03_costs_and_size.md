# momentum-r03, step 2: costs of smaller US shares, Nasdaq volume, winners by size

29 December 2026. Cleared hosts only. Units: **half spread a side**, in % of price, unless said otherwise. A round trip pays twice that. Spreads only:
no commission, no price impact, no tax.

## A1. Recommended half spread a side

Size groups by rank of company value (or of dollars traded, taken as rank on the day, which needs no Nasdaq divisor and no inflation figure):
larger = about the 1,000 largest; small = about ranks 1,000-2,500; micro = the rest.

| Period | larger | small | micro | anchors read (25th / 50th / 75th percentile of all shares) |
|---|---|---|---|---|
| 1998 to March 2001 | 0.40 | 0.70 | 1.70 | 0.37 / 0.81 / 1.66 |
| April 2001 to 2005 | 0.18 | 0.35 | 1.00 | 0.14 / 0.39 / 1.01 |
| 2006 to 2015 | 0.08 | 0.15 | 0.60 | 0.06 / 0.17 / 0.61 |
| 2016 to 2021 | 0.07 | 0.12 | 0.50 | 2016 only: 0.05 / 0.14 / 0.49; 2017-21 not covered |

**Every cell of the three size columns is my interpolation. Only the anchors are sourced, and they are percentiles by spread, not by size.**
The assignment: microcaps are about 60% of all shares (Fama, French 2008, search excerpt), so the median share is already a micro. Larger is set near
the 25th percentile (cautious, the true figure is probably lower), small between the 25th and 50th, micro near the 75th. Figures 2016-21 for larger and
small are rounded up. Crisis years are dearer: 2008-09 the three anchors are 0.08 / 0.26 / 1.03.

**Source of the anchors.** Chen, Velikov, 2020, Zeroing in on the expected returns of anomalies, FEDS 2020-039,
https://www.federalreserve.gov/econres/feds/files/2020039pap.pdf. Read in part (spread method, figures 2 and 3, appendix A.2). Figure 3: monthly 25th,
50th, 75th percentile of the effective spread of CRSP shares, from trade data (ISSM, TAQ) from 1983. Their spread is twice the distance from the
midpoint (appendix eq. 13), so I halved it. I read the values from the line coordinates inside the figure and averaged the months of each period
(a digitised figure, not a printed table). Full spreads so obtained, 25th/50th/75th: 1993-97 1.04/2.27/4.44; 1998-Mar 2001 0.74/1.62/3.32;
Apr 2001-05 0.27/0.78/2.02; 2006-15 0.11/0.33/1.21; 2016 0.10/0.27/0.97.

### Cross-checks (other sources, not the same size groups)

| Source | what | figure, half spread | read |
|---|---|---|---|
| Lesmond, Schill, Zhou 2004, JFE 71, Table 2, https://www.bauer.uh.edu/rsusmel/phd/Lesmond_et%20al%20_2004_JFE.pdf | effective spread of the winner group (top 30% or third), 1994-98, trade data; printed as round trip 1.56 / 2.96 / 2.19, halved | 0.78 / 1.48 / 1.09 (three strategy versions). Quoted spreads are about double: 2.06 / 2.43 / 1.69 | part (tables 2, 4; pages around them) |
| Korajczyk, Sadka 2004, JF 59, Table III, https://www.kellogg.northwestern.edu/faculty/korajczy/htm/korajczyk%20sadka.jf2004.pdf | NYSE winners' tenth only, effective half spread, fitted on TAQ 1993-97 and projected to 1967-99 | mean 0.50, median 0.47 (rule 12-2) | part (tables II, III, rule section) |
| Novy-Marx, Velikov, draft Aug 2015, Figure 1, https://mysimon.rochester.edu/novy-marx/research/ToAatTC.pdf | median round trip by value rank, 2000s, estimate from daily closes | about 0.4 at rank 1,000 and 0.5 at rank 2,000 (read off the figure) | part (pp. 1-11) |
| Hasbrouck 2009, JF 64(3), Figure 3, https://pages.stern.nyu.edu/~jh4/Research/GibbsCurrent/HasbrouckJF.pdf | mean effective cost (one way) by value quarter and exchange, daily closes, read off the figure | smallest quarter Nasdaq about 1.9 in 2000, 0.55 in 2006; NYSE about 0.9 and 0.3 | part (figure 3, table V) |

- **Daily-data estimates run high after 2000.** Chen and Velikov Figure 2: median estimate minus trade data, full spread, Hasbrouck's measure
  +0.31 (1998-Mar 2001), +0.32 (Apr 2001-05), +0.35 (2006-15); the high-low (Corwin-Schultz) and close-high-low (Abdi-Ranaldo) measures are worse
  (+0.59 and +0.69 in 2006-15; digitised as above). So take about 0.15-0.18 off a half spread from the last two rows after 2000, and do not build the
  count's costs on such estimators.
- **Desk's own quotes** (knowledge base x_cost_check, 2018-26): shares with 5 to 100 million dollars a day, median quoted half spread 0.08 all
  times of day, 0.044 at the close, 75th 0.18. My "small" 2016-21 is above the close and above the all-day median.
- **Commissions** come on top: Lesmond Table 2 puts round-trip commissions of the winner group at 1.6 to 2.1% in 1994-98. What a small account
  paid then is not established here.
- Period borders: decimals on NYSE January 2001, Nasdaq April 2001; sixteenths from 1997 (all **from memory**).
- Not read: Corwin-Schultz, Abdi-Ranaldo, Goyenko et al., Bessembinder 2003 (no open host). Holden, Jacobsen, Subrahmanyam: the Kelley link has moved
  (302 to another host, not followed).
- **No measured table of spreads by size tenth for 1998-2015 was found on a cleared host.**

## A2. Nasdaq volume divisors

Ritter, 20 February 2026, IPO turnover statistics, note to Table 3b, after Gao and Ritter 2010 (JFE) appendix B,
https://site.warrington.ufl.edu/ritter/files/IPOs-Turnover.pdf. **Read in full.** The appendix itself not read.

| Nasdaq volume, dates | divide by | reason given |
|---|---|---|
| before 1 February 2001 | 2.0 | dealer trades and trades among dealers both counted |
| 1 February to 31 December 2001 | 1.8 | "riskless principal" rule, about 10% less reported |
| 2002 and 2003 | 1.6 | institutions start paying commissions, about 10% less again |
| 2004 on | 1.0 | much volume off the exchange; no important difference left |

NYSE and Amex: unchanged. The figures are round conventions, not measurements. The source applies them to CRSP volume. **Whether Sharadar's volume
is already adjusted is not known to me**; a break in the Nasdaq-to-NYSE ratio of dollars traded at these dates would show it.

## B. Winners alone, by size and with few names

All figures before costs unless said. "Lead" below is over the middle group or the whole group, per month or half year; the subtractions are mine,
from printed figures.

### For

- **Lesmond, Schill, Zhou 2004, Table 4 A** (part read; same URL as above). 1980-98, NYSE/Amex/Nasdaq, value fifths on NYSE/Amex breaks, rank 6
  months, hold 6, top/middle/bottom 30/40/30, equal weight, half-year returns. Winners P3 minus the 30/40/30 average of the same size group,
  smallest to largest fifth: **+1.96, +3.30, +2.20, +1.36, +0.51** (about 3.9, 6.6, 4.4, 2.7, 1.0 points a year). Over the middle group:
  +1.97, +2.15, +1.43, +1.03, +0.53. So the winners' lead is largest in the second and third fifth, not in the smallest.
- **Arena, Haggard, Yan 2008, Financial Review 43, Table 4 A**, https://www.lehigh.edu/~xuy219/research/ivolmom.pdf (part: tables 2-4).
  1965-2002; price from 5 dollars, smallest NYSE value tenth excluded; rank 6, hold 6, tenths; value thirds. Winners' tenth minus fifth tenth, a
  month, by own-volatility third low/mid/high: small third 0.00 / **0.70** / 0.63; middle 0.15 / 0.54 / 0.80; large 0.48 / 0.54 / 0.55.
- **Korajczyk, Sadka 2004** (part): NYSE only, 1967-99, winners' tenth alone: raw 2.13% a month equal weight, 1.71 value weight (rank 12-2, hold
  3). In their text: after the effective spread, three-factor alpha **0.61 (equal) and 0.45 (value)** a month; after quoted
  spread 0.54 and 0.40. Not split by size; price impact then limits the money (not read in detail).
- **Fama, French 2008**, https://ideas.repec.org/a/bla/jfinan/v63y2008i4p1653-1678.html (abstract): momentum in micro, small and big shares.
  Full text not read (cochrane.com: notice allows non-commercial use, but the PDF redirects to another host, not followed).
- **Hong, Lim, Stein 2000** (abstract, ideas.repec.org): after the very smallest, momentum falls sharply with size. Long minus short, not winners.
- **Israel, Moskowitz 2013** (abstract, ideas.repec.org): the long side is about half of momentum profit; shorting matters less the smaller the
  company; momentum shows no reliable relation with size (86 years, US).

### Against

- **Costs eat it.** Lesmond Table 4 A: round trip of both sides (spread plus commission, 1994-98 spreads) per half year, smallest to largest fifth,
  12.1 / 6.7 / 4.5 / 3.0 / 1.9% against long-short returns of 3.9 / 8.1 / 5.4 / 3.2 / 1.0. Long-short and including commissions, so it overstates
  the cost of a long book today.
- **The winners' own alpha was small there.** Lesmond Table 1 text (1980-98, all sizes, rank 6 hold 6): CAPM alpha of losers -0.82% a month,
  middle -0.04, winners +0.09 (t 0.5).
- **After 2005.** Chen, Velikov text on Table 5: momentum nets 16 bp a month in 2006-16 (long-short, all sizes, cost-reduced version); size of the
  standard error 30-60 bp for single anomalies.
- **High turnover.** Novy-Marx, Velikov Table 3: momentum tenths turn over 34.5% a month one side, cost 0.65% a month (long-short, value weight,
  from daily-data spreads that run high); gross 1.33, net 0.68.
- **Israel, Moskowitz** (abstract): no reliable size relation, against the hope that small companies give a larger lead.

### Few names, extreme winners, lottery shares

- **Arena et al. Table 2** (1965-2002): the winners' tenth has the highest own volatility (14.2% against 9.2 in the middle) and smaller companies
  (mean 754 million dollars against about 1,500). **Table 3 A**: winners by volatility third earn 1.44 / 1.79 / 1.60 a month (t 6.8 / 6.2 / 4.0).
  **Table 4 A, small third**: winners 1.29 / 2.13 / 1.67. The most volatile small winners earn less than the middle ones and with more risk.
  My inference, not the authors': the top few of a small universe are mostly in that volatile third, so a volatility cap or risk-adjusted rank has
  some support; this is not a test of it.
- **Top few (e.g. 5 to 20 names) against the top tenth or fifth among small US companies: not found.** No source read measures it. Search
  excerpts only, not opened: a Brandeis working paper (extremes are small, volatile and illiquid; momentum adjusted for this weakens) and a UK
  study saying extreme winners and losers still show momentum.
- **Long side after 2000 by size against an equal-weighted group of the same size: not found.**

### Ranking window and holding time

- Jegadeesh, Titman 1993: ranking and holding of 3 to 12 months, optional one-week skip (as described by Korajczyk-Sadka; the paper not read).
- Used for size splits: 6 and 6 (Hong et al.; Lesmond; Arena). Korajczyk-Sadka winners: 12-2 with 3 months, and 6 months skip 1 hold 6.
- **No source read picks a best window or holding time for small companies: not found.** The lead for winners alone in small companies before costs
  is roughly **4 to 7 points a year** over the same size group in the second and third value fifth, 1980-98, equal weight (my arithmetic on
  Lesmond Table 4), before publication of most of the later work and before decimals. Expect less now.

## What was read, and access

- Fetched: the PDFs named above, three ideas.repec.org abstract pages plus the Fama-French one, the Cochrane disclosures page, one arXiv paper
  (1211.6517, Korean market, first page; not used). Not read: Jegadeesh-Titman 1993 and 2001 (2001 abstract only), Israel-Moskowitz body,
  Frazzini et al.
- No closed site opened; kelley and cochrane PDF redirects to other hosts were not followed. No page carried instructions that I noticed.
- Text extraction: the laptop has no PDF tool, so I used a small own script in scratch (text, single pages, figure line coordinates). Tables quoted
  from Korajczyk-Sadka III, Arena 2-4, Ritter and Lesmond 2 and 4 were read from the page or its extracted text.
