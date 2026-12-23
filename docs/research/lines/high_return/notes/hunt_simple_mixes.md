# Simple mixes of a few sectors or assets (hunt, 23 December 2026)

Relatives of the 50/50 technology and energy rule (`tech_energy_claim.md`). Web sources only; no return was computed
and nothing was downloaded into the data store. Read depth: **F** page read through a fetch tool (model-made digest),
**S** search excerpt only. Figures are the sources' own.

**What the reading says overall.** I found no published test of a simple mix, with stated rules and a long period,
that shows a large and reliable lead over the Nasdaq-100. Several claim a lead over the S&P 500, mostly from short or
late-starting windows. The backtest should judge each against both.

**Common conventions.** Yearly rules: signal from data through the second-to-last close of December, fill at the last
close of December (lag 1). Total returns everywhere. Cash earns T-bills. Costs as the desk's ETF default. Also report
the other eleven start months, so that the January date is not luck.

## S1. Pair picker: the two-sector rule without hindsight (own combination)

Each year hold two strong sectors that move least together, chosen from past data only. It should earn from owning
winners' long cycles plus the rebalancing gain. The counterparty is whoever keeps one capitalisation-weighted mix.

**Sources of the parts.** Booth and Fama (1992), diversification return, about half of (average variance of the parts
minus variance of the mix) (S). Bernstein, "Rebalancing", efficientfrontier.com/ef/996/rebal.htm: the bonus rises
with volatility and with (1 - correlation) (S). Moskowitz and Grinblatt (1999), industry momentum (S). Against it:
Cuthbertson et al. (2016), much of the claimed bonus is plain diversification
(https://openaccess.city.ac.uk/id/eprint/13733/, S). I found no paper that tests this selection rule.

**Rule.**
- Universe: the Select Sector SPDRs with at least 60 months of history (nine from 1998; XLRE and XLC when eligible).
- Each December: rank by 60-month total return; keep the top half (round up). Among those, take the pair with the
  lowest correlation of monthly returns over the same 60 months.
- Hold 50/50 for a year. Two positions, no cash, no leverage.
- Grid: lookback {36, 60} months.
- Long version: French 12 industries without "Other", 1931 on.

**Data and period.** Sector funds: 2004 to 2026. French industries: 1931 to 2026. Compare with SPY, QQQ, fixed
XLK/XLE, equal weight of all sectors, and the distribution of all 36 to 55 pairs.

**Expect.** Index-like to 1 or 2 points above the S&P 500, with more volatility and a loss in a crash of about the
market's or worse. Main failure: trailing five-year winners revert. Second version: rank return on 12 months and
correlation on 60; or three sectors.

## S2. Growth engine plus gold, yearly, plain and at 1.3 times

Nasdaq-100 and gold, two assets that hardly move together, rebalanced yearly; the levered version restores the risk
and return that gold dilutes. The payer is the equity premium plus gold buyers in crises, and the rebalancing gain.

**Sources.**
- PortfoliosLab, "50/50 NASDAQ GOLD", QQQ and gold, yearly: 17.27% a year over the ten years to October 2025 (another
  table on the page says 15.92%) (S), https://portfolioslab.com/portfolio/jpbbcjt7yyih2lupbtbmq3ae
- Portfolio Charts (2022), US stocks and gold 50/50, 1970 to 2021: real 6.3% a year against 6.7% for stocks (S),
  https://portfoliocharts.com/2022/04/12/unexpected-returns-shannons-demon-the-rebalancing-bonus/
- Return Stacked, gold futures stack: gold 7.35% a year, US stocks 9.47%, August 1971 to December 2024, correlation
  near zero (S), https://www.returnstacked.com/golden-opportunities-enhancing-traditional-portfolios-with-a-gold-futures-stack/
- Live levered relative: WisdomTree GDE (90% S&P 500, 90% gold futures) from March 2022; the sponsor reports 60.2%
  against 16.4% for the S&P 500 in 2025 to early November (S). A very good period for gold.
- Gold and technology: I found no published long-run correlation for this pair.

**Rule.** QQQ 50%, GLD 50%, reset each December. Levered version: QQQ 65%, GLD 65% (1.3 times), borrowing 30% at
T-bills plus 0.5 points; reset each December and whenever gross exposure leaves 1.15 to 1.45. The 1.3 is the owner's
type of example, not a published optimum. Grid: gross {1.0, 1.3, 1.5}.

**Data and period.** GLD from November 2004; gold futures `GC=F` for about 2000 to 2004 (coverage not checked), which
brings the 2000 crash in. Compare with QQQ, SPY, and QQQ at the same gross exposure.

**Expect.** Unlevered: below QQQ since 2004, much smaller losses, possibly above SPY. At 1.3 times: perhaps near QQQ
with smaller losses. Main failure: a long gold slump (1980 to 2000, which no store data covers) and 2022-type years
when both stall. Second version: a third sleeve (TLT or managed futures), or weights by inverse 12-month volatility.

**Variant "three pillars".** XLK, XLE, GLD in thirds. AquaVis (April 2026): USD 1,000 from January 2005 to about
17,700 against 7,800 for SPY, gross; no drawdown given (F), https://aquavis.substack.com/p/the-pillars-of-power-portfolio

## S3. January top three sectors (Stovall's January Barometer Portfolio)

Hold the three sectors that led in January for the following twelve months. Slow reaction to new sector leadership.

**Source.** Sam Stovall, CFRA, interview summary: since 1990, 9.0% a year against 7.5% for the S&P 500, ahead in 66%
of years; price or total return not stated (S). Read only excerpts. Against it: a 1999 to 2025 table shows last
year's best full-year sector landed in the bottom third 12 times and the top third 7 times (S,
https://tradeonpurpose.com/resources/tools/sector-returns-by-year).

**Rule.** Signal: January total return of each sector SPDR, data through the second-to-last January close. Buy the top
three at the last close of January, equal weight, hold twelve months. No cash rule, no leverage. Grid: top {2, 3}.

**Data and period.** Sector funds 1999 to 2026; French industries from 1926 (1927 on). Compare with SPY, equal weight
of all sectors, the same rule ranked on the trailing twelve months, and the other eleven signal months.

**Expect.** 0 to 1.5 points a year over SPY. Main failure: the January choice is one of twelve possible and may be
luck. Second version: rank on 12-month momentum skipping one month, still held a year.

**Difference from `mom_rot_sectors`:** that rule rotates monthly; this decides once a year on one month.

## S4. Ten largest of the Nasdaq-100, equal weight, yearly

Own the few mega-caps that dominate the index, without letting one of them take over. The payer is the investor who
spreads money over the tail.

**Sources.**
- Nasdaq-100 Mega index (launched July 2024; leaders up to about 47% of index weight, cap weighted, yearly
  reconstitution). Nasdaq's research reports it ahead of the CRSP US Mega Cap index, December 2007 to August 2024,
  back-tested; no figure was readable (S), https://indexes.nasdaqomx.com/docs/NDXMEGA_Research.pdf
- Against: GMO (1Q 2024): since 1957 the ten largest S&P 500 names trailed the other 490 equal-weighted by 2.4% a
  year, but led by 4.9% a year in the last decade (S),
  https://www.gmo.com/americas/research-library/magnificently-concentrated_gmoquarterlyletter/ . Arnott and Wu
  (2012): sector leaders lag their sector by about 4% a year, 1952 to 2011 (S).
- Live relative: XLG (S&P 500 top 50, from May 2005), about 10.8% a year since inception (S); I found no matched SPY
  figure. UCITS S&P 500 Top 20 funds exist (IE000VA628D5, from November 2024).

**Rule.** Each December rank the Nasdaq-100 members of that date by market value (price times shares outstanding from
the last filing before the date). Buy the ten largest at 10% each; merge share classes of one company; hold a year.
Delisting: proceeds to T-bills until the reset. Grid: N {10, 20}.

**Data and period.** Members from 2007; fundamentals from 2009, so about 2010 to 2026. Compare with QQQ, equal-weight
Nasdaq-100, and the same rule on the S&P 500.

**Expect.** Probably above QQQ in this window, which is exactly the decade when the effect reversed; do not read it as
a long-run edge. Failure: 2000 to 2002 and 2022 type falls. Second version: only names above their 200-day average at
the reset.

## S5. Technology plus a defensive partner (Stovall's "free lunch")

Technology with consumer staples (or health care), half each: the low correlation keeps most of technology's return
with far smaller losses.

**Sources.**
- Fortune Financial Advisors: staples and information technology 50/50, 1990 to August 2019: 12.32% a year against
  12.01% for technology and 10.74% for staples, gross; rebalancing not stated; technology's largest loss about 80%
  (F), https://fortunefinancialadvisors.com/blog/the-low-vol-momentum-barbell-using-sectors
- Stovall, MoneyShow 2009: 9.0% a year, above technology alone, volatility 20.7% (S; period not seen),
  https://www.moneyshow.com/articles/guru-17486/

**Rule.** XLK 50%, XLP 50%, reset each December. Variants, fixed in advance: partner XLV; partner XLU. No leverage in
the first run; second run 1.3 times with S2's financing rule.

**Data and period.** 1999 to 2026; French BusEq with NoDur or Hlth from 1926. Compare with SPY, QQQ, XLK/XLE.

**Expect.** Near SPY to slightly above since 1999 (the start is the technology peak), below QQQ since 2009. Failure:
defensives lag for years. Second version: the 1.3 times form.

## Instruments for a German account

| Test fund | UCITS or ETC | ISIN |
|---|---|---|
| XLK, XLE | iShares S&P 500 IT and Energy Sector | IE00B3WJKG14, IE00B42NKQ00 |
| XLP, XLV, XLU | iShares S&P 500 Staples, Health Care, Utilities Sector | IE00B40B8R38, IE00B43HR379, IE00B4KBBD01 (from memory, check) |
| QQQ | iShares Nasdaq 100 (Acc) | IE00B53SZB19 (from memory, check) |
| GLD | Xetra-Gold | DE000A0S9GB0 (from memory, check) |
| TLT | iShares USD Treasury 20+yr | IE00BSKRJZ44 (from memory, check) |

S4 is held as single stocks. Leverage for S2 and S5: a margin loan, a micro future or a daily 2x fund; the last two
do not reproduce the test's financing exactly.

## Ranking

1. **S1 pair picker.** It answers whether the owner's idea works when the pair could not be known.
2. **S2 Nasdaq-100 plus gold, 1.0 and 1.3 times.** The clearest case for a smaller loss at a high return.
3. **S3 January top three.** A published, complete rule that the desk has not run.
4. **S4 ten largest of the Nasdaq-100.** Likely strong in sample; long-run evidence points the other way.
5. **S5 technology plus staples.** Cheap to run beside S1; more of a risk cut than a return source.

## Not verified

No source gave a long-run correlation table for sector pairs (published figures found cover a week to a year and
disagree). Nasdaq and Kiplinger/MoneyShow pages refused or truncated the fetch, so their figures rest on excerpts.
The French-industry link to sector funds is approximate.
