# Area us_stocks: stock selection on US shares, weekly to monthly, 10 to 50 names

Search catalogue under `../BRIEF.md`. Code and `trials.csv`: `scripts/research/search/us_stocks/`. Everything here is
**screened in-sample at most**; nothing is a tested strategy. State: 26 Dec 2026, second agent. 37 ideas screened, about
70 rules, every look (checks and published series included) in `trials.csv`, 3 ideas left to the `events` area, 1 needs data.

## What the second agent found (read this first)

1. **US23 c is real as a calculation and small as a promise.** Rebuilt from the text alone: daily correlation 0.99 with the
   first agent's book. What holds is less risk at a normal return; the plain extra return over the equal weight of the same
   stocks is +3.1% a year with an interval of -5 to +11. **Expect 0 to 2 points a year over that universe, about 1**, with
   some 70% to 75% of its market risk. Not the 9.6 points of the alpha.
2. **The t of 4.9 is too high.** On the same series a plain error gives 3.6 (Newey-West with 60 months flatters), against the
   narrower list 3.4, my rebuild 3.1. The best of 50 unrelated rules reaches 2.2 by luck in the middle case and 3.1 in one
   case of twenty.
3. **Ten new ideas from the filings (US33 to US42, 21 rules): no candidate.** Cash profit without the heavy investors (US33 b)
   is positive in all three sets, but not measurably better than cash profit alone. Payout, issuance, accruals, sales and
   margin surprises, turnarounds and growth without investment did not hold across the three sets.
4. With 18 stock rules in three sets, two were above the equal weight in all three. Coin flips give about two.

## What the first agent learned about this area

1. **One thing stands out: cash-earning companies among the calm ones, in small companies (US23 c).** Alpha in three
   sets of companies that do not overlap, not resting on a few names or on low costs (fill day checked in L and S only). In the S&P 500 the same
   rule only lowers risk; the choice by cash profit adds nothing to the calm pool there.
2. **Momentum of single stocks did not pay on the long side** in any form (plain, residual, calm half, profitable
   half, sized by its own risk) in the S&P 500 from 2005 or in mid and small caps from 2017. Published long-only
   portfolios say the same for 2005 to 2021. Stop here; the owner's momentum wish is better served elsewhere (abroad
   momentum still shows in published factors: 14 of 14 countries, 2005 to 2021).
3. **Anything that leans to technology looks brilliant in 2010 to 2021.** R&D, net cash, R&D ability: always show the
   figure against the same sectors and against QQQ. The barbell of calm and research-heavy stocks (US23 a, Sharpe
   1.42) is matched by half USMV and half QQQ (1.39).
4. Value, F-score, fundamental momentum, 13F breadth, insider dollars, paying down debt, companies on sale, low
   turnover, small size: nothing, or worse than the equal weight. A share-count rule worked in two sets and failed in
   the third.
5. "Alpha" below is after beta to the equal weight of the same eligible stocks. Calm books have a beta of 0.6 to 0.8,
   so their alpha is far larger than their plain extra return. Read both.
6. S and R have only five years (2017 to 2021), and SPY beat both small-company sets in them.

## Table

Sets: **L** S&P 500 (2010-07 to 2021-12; L05: from 2005), **S** S&P 400 and 600, **R** Russell 2000 outside the S&P
1500 (S and R: 2017 to 2021, dead names included). Figures net, a year, base cost; "vs EW" = less the equal weight of the
same eligible stocks.

| Id | Idea | Status | Headline figure |
|---|---|---|---|
| **US23** | Cash profit among calm companies | **candidate for lower risk, not for return** (c, small companies) | rebuilt: S and R together 20.9%, vol 21.1%, loss -35%; non-financial EW 15.8%, -44%; SPY 18.1%, -34%; excess +3.1% (t 0.8); alpha +8.0% (t 3.1), beyond plain calm and plain profit books +3.2% (t 1.6) |
| US33 | Cash profit without the heavy investors | interesting, not proven | b: vs EW L +2.6% (t 1.7), S +3.8% (1.1), R +4.2% (1.1); against cash profit alone +0.8%, +2.1%, +0.6% (t 0.6 at most) |
| US39 | Defensive stock books for the calm half | interesting, not proven | b (US23 c, market sold short): 4.9%, vol 7.3%, loss -9%, correlation to SPY -0.33, 4.5 years; a (large, 11 years) 2.4%, loss -17% |
| US12 | R&D / market value | interesting, not proven | b: vs EW L +5.3% (t 3.1), S +7.4% (1.7), R +8.4% (2.3); against the same sectors L +2.3% (1.8), S +1.4% (0.4) |
| US02 | Cash-based profitability | interesting; the building block of US23 | a: vs EW L +2.1% (t 1.2), S +3.2% (0.6), R +4.9% (1.5) |
| US31 | R&D that turned into sales | interesting, not proven | a: L +12.0% (t 2.8) with 13 names from 2016; S nothing beyond other R&D companies |
| US22 | Cash profit, low accruals and R&D in one score | interesting, not proven | a: L +3.8% (t 2.0), S +7.4% (1.9); same technology lean as US12 |
| US16 | Low volatility alone | known premium, baseline | L05 alpha to SPY +2.9% (t 2.4), return like SPY, loss -43% against -55% |
| US01 | Conservative formula | dropped | b: L vs EW -0.6%, S -0.9%; no better than US16 |
| US32 | Momentum inside calm, cash-profitable companies | dropped | adds nothing to US23 c in L and S; a: R +8.8% (t 2.0) |
| US11 | Low accruals, low asset growth | dropped | a: L +3.7% (t 2.8), but R +1.9% (0.4), and published large-company portfolios 2005-2021 about 0 |
| US03 | Shareholder yield, falling share count | dropped | b: L +2.2%, S +11.8% (one year), R -2.7% |
| US29 | Net cash | dropped | b within sector: L +1.7% (t 1.3), S +5.8% (2.0), R +1.7% (0.6) |
| US19 | January rebound of the year's losers | dropped | L05 +1.9% (t 1.6), +0.1% in the second half |
| US05 | Quality, value and momentum | dropped | a: L -2.2%, S +5.0% in one year of five |
| US06 | Residual momentum | dropped | a: L05 -1.4%, S -2.6%; b (plain): L05 -4.0% (t -1.7) |
| US14 | Momentum with drawdown control | dropped | a: L05 -2.0%; b (market filter): L loss -24% for 7.8% a year; c: L -1.0% |
| US24 | Momentum sized by its own active risk | dropped | a: L05 -0.9% |
| US04 | Avoid the worst | dropped | a: L -0.2%, S -2.1%, R -1.5% |
| US07 | Fundamental momentum | dropped | a: L -3.5% (t -2.1), S -7.8% (-1.9) |
| US08 | Insider dollars bought / market value | dropped | b: L -0.1%, S -1.8% |
| US09 | 13F breadth | dropped | a: S -4.3%, b: S -5.2% |
| US10 | Value, cheap with F-score | dropped | a: L +0.2%, S -0.8%, R +1.1% |
| US17 | Small and profitable | dropped | S -0.1% |
| US18 | Falling share count and insiders buying | dropped | L +1.3%, S +0.4% |
| US26 | Low turnover, smallest fifth | dropped | a: L -0.5%, S -1.9%; b: L +0.7%, S +1.4% |
| US27 | Good companies on sale | dropped | a: L +0.2%, S -0.8%; b: L -5.8%, S +1.9% |
| US28 | Steady earners | dropped | L -3.7%, S -3.6% |
| US30 | Paying down debt | dropped | L -5.3% (t -3.1), S -3.3% |
| US36 | Outside money, funded buybacks | dropped | a: S +5.4% (t 2.1), R -3.9%, L +0.5%; b: S one year, R -9.5% |
| US40 | Management score | dropped | a: S +16.1% (t 1.4, half of it one year), R +0.7%, L +1.3% (1.0) |
| US38 | Sales and margin surprise | dropped | a: R +5.5% (t 1.4), S +2.0%, L -1.4%; b: S -2.8%, L -0.5% |
| US37 | Earnings quality (three measures) | dropped | c (free cash after stock pay): +0.7%, +1.4%, 0.0%; a and b below zero in all three |
| US42 | Turn to cash | dropped | a: R +7.0% (t 1.4), S one year; S&P 500 has two such names |
| US35 | Dividend growth, dividend starts | dropped | a: S -4.3%, R -3.2%, L +0.1%; b: 4 to 8 names, S +7.5%, R -10.2% |
| US34 | Fallen companies whose business held | dropped | S 0.0%, R -6.2%, L -3.1% (t -1.6) |
| US41 | Growth without investment | dropped | a: S -7.5% (t -2.5), R -2.6%, L -2.1% |
| US08 a, US13, US15 | Insider clusters, index deletions, reversal without news | left to `events` | that area screens them as ev02, ev04, ev03 |
| US20 | Short interest as an avoid list | needs data | FINRA files, free; not in the store |

## Entries

### US23: cash profit among calm companies            status: candidate (variant c, small companies)
- Group: quality with low risk.
- Thesis: companies that earn a lot of cash on their assets and whose shares move little are underpriced, because
  neither property makes a story. In small companies fewer institutions correct it.
- Edge: buyers of exciting shares and funds judged against an index are on the other side. It would stop if the calm
  and profitable became dear (as in 2019) or in rallies of weak companies, where it lags.
- Rule (c): members with price from 5 dollars and median dollar volume from 3 million; within each sector the calmer
  half by 252-day volatility; of these the 40 with the highest (operating cash flow + R&D + interest) / total assets,
  ranked within the sector, no financials or property; equal weight, monthly, a holding stays while in the best 80.
- Evidence: cash-based profitability, Ball and others 2016 (abstract read by a helper); replication 0.63% a month long
  against short, 1967 to 2016 (read); low volatility, Blitz and van Vliet 2018 (summary read). Published portfolios in
  the store, top fifth by value, half cash profit and half low volatility, 1976 to 2021: 13.0% a year against 12.4%,
  volatility 13.0 against 15.4, largest loss -38% against -50%, alpha +1.8% (t 3.7), above zero in all three periods.
  Outside the US (long against short, 2005 to 2021): alpha above zero in 14 of 14 countries. Knowledge base: `eq_composite`
  (ten families mixed, published portfolios) found nothing; `line_smallcap_quality` expects 0% to 1% a year from
  small-company quality and asks for exactly this data before a test.
- Instruments: US shares, about 40 names, turnover 1.2 to 1.7 a year, four to six changes a month, orders at the close.
  Dollar volume of a holding: median 32 million (S), 12 million (R), lowest tenth 4 million (R): fine for a private
  account. Needs a live feed of filings (SEC, free), which the desk does not run yet.
- Data: us_panel with dead names (S, R), S&P 500 join (L, before 2016 mostly survivors), filings by acceptance time.
- Screen (net, base cost; double cost takes 0.2 to 0.7 points):

| Set | Return | Vol | Sharpe | Largest loss | vs EW (t) | Beta | Alpha to EW (t) | Alpha to SPY (t) | vs same volatility |
|---|---|---|---|---|---|---|---|---|---|
| L 2010-2021 | 16.4% | 15.9% | 1.23 | -33% | -0.1% (-0.1) | 0.76 | +3.7% (2.5) | +1.7% (1.4) | +0.7% (0.6) |
| S 2017-2021 | 17.9% | 19.7% | 1.09 | -30% | +2.3% (0.5) | 0.62 | +7.8% (2.9) | +2.3% (0.7) | +6.5% (1.4) |
| R 2017-2021 | 25.3% | 23.6% | 1.18 | -38% | +8.3% (2.2) | 0.77 | +11.9% (3.9) | +5.9% (1.0) | +10.1% (3.7) |
| S and R, half each | 21.7% | 21.0% | 1.18 | -34% | +5.3% (1.5) | 0.71 | +9.6% (4.9) | +4.2% (1.0) | |

  S and R by year against EW: 2017 23.7 / 18.0, 2018 1.5 / -12.2, 2019 27.4 / 26.9, 2020 33.9 / 26.0, 2021 24.6 / 17.2 (above in
  all five). Checks: against the pool it picks from +3.2% (S) and +7.0% (R, t 2.6), as good as or better than 98 of 100
  random books of that pool; L +0.0%, 38 of 100 random books do as well. Fills 6, 11 or 16 sessions late and
  quarterly trading change little (S). Without the R&D add-back: L 16.9%, S 18.9%, R 24.6%. Best five names 3.8 of 18.5
  points (S), 4.8 of 26.0 (R). 20 names at double cost: S 15.0%, R 26.2%. Worst delisting table: S unchanged, R -0.4.
- Variants a and b (two half books): a, calm with research-heavy, L 19.1%, Sharpe 1.42, alpha to SPY +3.8% (t 3.9), but half
  USMV and half QQQ gives 18.2% and 1.39, so a sector lean; b, calm with cash-profitable, L 17.3%, vol 15.7%, alpha to
  SPY +2.7% (t 2.8), S 14.8%.
- Reading: a known premium (quality and low risk), stronger than published in five years of small companies. The plain
  extra return over EW is not significant (t 1.5); the alpha rests on the low beta. It was found after 50 rules and is
  the third variant of its idea; published long-only figures suggest 1 to 3 points a year, not 10. In the crash of 2020 it
  fell as much as SPY. QQQ returned more (28.2%). Low-volatility small-company funds are not in the store.
- First agent's verdict: keep as candidate; next step a pre-registered read of 2022 on. Superseded by the scrutiny below.

**Scrutiny by the second agent** (26 Dec 2026; own code from the raw files: `v2_filings.py`, `v2_core.py`, `us23_*.py`; the
first agent's code was opened only after the rebuild had run)

- **Rebuild.** S 20.1%, R 23.0% a year (first agent 17.9% and 25.3%), daily correlation 0.990 and 0.989, 85% of names shared.
  The text leaves one point open: I ranked cash profit inside the calm half, he ranked it over the whole sector (and left
  out sectors with fewer than eight companies). With his reading: S 17.3%, R 24.1%, correlation 0.997 and 0.994, 94% shared;
  the gap (0.5 and 0.9 points, t below 1) is share classes and filing hours. His reading is used below.
- **Data.** Cash flows equal in 97% to 99% of the cases, same fiscal period in 99.7%. Values are the latest version filed by the
  signal hour (acceptance time, not period end); median age 2 months. 22 holdings stopped trading while held: 7 recorded
  deals, 13 with the price pattern of a deal, 2 in good standing without a record, none in distress. The strict delisting
  table costs 0.2 points. Look-ahead test passed (`v2_check_ahead.py`: same picks with everything after June 2019 cut away). Lists count from the day they were public, but
  those before September 2019 are reconstructed (92% to 99% right).
- **What it holds.** Not utilities (1% to 2%) and no banks (financials are excluded). S: industrials 29%, consumer cyclical 21%
  (restaurants 9%), technology 14%. R: health care 39%, of which pharmaceuticals 22%, technology 17%. Sector weights are close
  to the universe's. Larger than the universe (S median 4.0 against 2.2 billion dollars), volatility 32% against 40%.
  Valuation: S dear on book and sales, average on earnings, slightly dear on cash flow; R average on sales, cheaper than
  average on earnings and cash flow.
- **Against simple books** (S and R together, monthly, 95% interval from a block bootstrap):

| Against | Beta | Alpha a year | t | Plain excess (t) |
|---|---|---|---|---|
| SPY | 0.96 | +3.4% [-3.3, +13.7] | 0.8 | +2.6% (0.7) |
| Equal weight, non-financials | 0.70 | +8.0% [+4.6, +12.1] | 3.1 | +3.1% (0.8) |
| The calm half it picks from | 0.85 | +6.7% [+3.4, +9.7] | 3.2 | +4.4% (1.8) |
| Plain low volatility, 40 names | 0.99 | +4.2% [-0.7, +9.4] | 1.4 | +4.0% (1.5) |
| Plain cash profit, 40 names | 0.74 | +5.4% [+1.3, +9.6] | 2.0 | +0.5% (0.1) |
| Universe, calm and profit books at once | | +3.2% [-0.2, +6.2] | 1.6 | |
| Published five factors and momentum | | +5.7% [+1.4, +9.6] | 2.0 | |
| Published market, size, value, momentum, low beta, quality | | +4.2% [-0.4, +7.8] | 1.5 | |

- **Within industries.** At the universe's sector weights: 23.0% a year, excess +4.7% (t 1.1), alpha +10.0% (t 3.8), beyond calm and
  profit +5.2% (t 2.5). So it is no sector bet. (Asked for as a check; not a new variant to prefer.)
- **By part.** Excess on the equal weight, and what is left beyond calm and profit books: S&P 400 +2.4% (t 0.6), +1.7% (1.0);
  S&P 600 +0.8% (0.2), +2.6% (1.2), and there plain cash profit did better (22.0% against 18.4%); Russell rest +5.6% (1.2),
  +7.0% (2.3). S&P 500 -0.4% (-0.3), -0.4% (-0.4). The part beyond known sorts is in the smallest set.
- **By year** (book, non-financial EW): 2017 21.4, 21.3; 2018 2.1, -11.7; 2019 28.1, 26.4; 2020 30.5, 32.9; 2021 24.3, 15.8. Above in four
  of five, but clearly only in 2018 and 2021. Without 2020 excess +5.4% (t 1.7), alpha +8.2% (3.2). Without February to April 2020
  excess +2.5% (0.7), alpha +8.3% (3.1). The crash is not what carries it.
- **Luck.** Seven trading days within the month: excess +3.0% to +4.6%. Three quarterly calendars: +2.4% to +5.1%. 36
  neighbouring settings (30 to 60 names, calm third to two thirds, two volatility windows, with and without R&D): excess
  +0.2% to +4.7%, median +3.0%, alpha +5.3% to +11.2%. The headline sits in the middle. None of 200 random books from the
  calm pool did as well (median 14.1%, best 20.6%).
- **Deflation, rough.** For the best of 50 rules a t of about 3.1 is needed. The alpha (3.1 to 3.6) just reaches it, the plain excess
  (0.8 to 1.3) and the part beyond known sorts (1.6) do not. The alpha is mostly two published premia.
- **Capturable.** Turnover 1.4 (S) and 1.8 (R) a year; 16 to 18 bp a side charged, while the cost check measured 4.4 bp at the
  close for small stocks (75th percentile 7.8); double cost takes 0.6 points. Whole shares lose to rounding and idle cash: 40
  and 40 names 2.2 points at 25,000 dollars, 1.3 at 50,000, 0.8 at 100,000; 20 and 20 names 1.0, 0.6, 0.2. Fractions of shares,
  if the broker has them, remove this.
- **Fewer names.** 20 and 20: tracking 4.3 points; the return depends on which ones one owns: 17.9% to 24.2% (5% to 95% of
  draws). 10 and 10: tracking 7.4 points, 15.5% to 27.8%. 5 and 5: 9.4% to 32.2%. Sensible minimum: 20 and 20.
- **The desk's older verdict** (`line_smallcap_quality`, accepted 22 Dec 2026: 0% to 1% a year from small-company quality, no
  return test). US23 c is that idea with a low-risk filter, on the survivor-free data the verdict said was missing. It
  does not overturn it: the plain profit gain is inside chance, the period is five years, and its size cannot be told
  from 1%. What it adds is the lower risk, which the older line did not look at.
- **What to expect.** Over the equal weight of the universe 0 to 2 points a year after costs, about 1. Reasons: published
  long-only quality gave 0 to 1.9; published cash profit with low volatility had an alpha of +1.8% over 46 years; the calm pool
  itself trailed the universe slightly (15.2% against 15.8%); the measured +3.1% has an error of about 4 points, so it hardly moves
  a prior of 1. Loss about a fifth smaller than the universe's, but like SPY's (-35%). It will trail when weak companies rally.
- Verdict: keep, as a calmer way to own small companies; not as a source of extra return.
- Next step: for the lead. A read of 2022 on sees about 6 points a year at 80% power and I expect 1, so it **cannot decide the
  return question**. If a test is wanted, pre-register the risk claim (beta below 0.85 and a smaller largest loss than the
  universe at no lower return), or record it on paper from now on.

### US33: cash profit without the heavy investors            status: screened, interesting but not proven
- Group: quality with investment. Thesis: profitable companies that expand their assets fastest are the weak part of a profit sort
  (over-investment, dear shares). Other side: buyers of growth stories.
- Evidence: five-factor model, Fama and French 2015 (from memory). Published fifths by value less the market: lowest asset growth
  1965-1989 +3.8% (t 2.6), 1990-2004 +2.8% (1.3), **2005-2021 -0.5% (-0.4)**. The investment leg has not paid since 2005.
- Screen: a (mean rank of both) S -1.4%, R -0.6%, L +1.1% (t 0.8). b (without the third with the highest asset growth) S 20.2%, loss -36%,
  vs EW +3.8% (1.1), alpha +6.1% (1.8); R 21.4%, -46%, +4.2% (1.1), +6.1% (1.7); L 19.7%, -33%, +2.6% (1.7), alpha +5.1% (3.7), beyond calm
  and profit books +2.6% (2.1). Turnover 1.4 to 2.0.
- Checks: against cash profit alone L +0.8% (t 0.6), S +2.1% (0.6), R +0.6% (0.2). In L all of the gain over EW is after 2016
  (halves -0.1%, +5.2%). Leaving out a random third instead: none of 20 as good in L, 32% in S, 8% in R.
- Reading: the cash profit premium of US02 with a filter that may help. Verdict: interesting, not a candidate.
- Next step: none now; if US02 is ever tested, carry b as a second reading.

### US39: defensive stock books for the calm half            status: screened, interesting but not proven
- a: calm S&P 500 book, SPY sold short at its trailing beta, 2011 to 2021: 2.4% a year (T-bills 0.5%), vol 5.0%, loss -17%, 2020 -10.1%:
  calm stocks fell with the market and missed the rebound. b: US23 c hedged with SPY and IWM, July 2017 to 2021: 4.9%, vol 7.3%, loss
  -9%, Sharpe 0.62, correlation to SPY -0.33, 2018 Q4 +3.0%, first quarter of 2020 +5.4%; half and half with SPY 12.0%, loss -16% (SPY
  18.1%, -34%). c: calm staples, health care and utilities, unhedged, 2010 to 2021: 14.9%, vol 13.7%, loss -31%; half with SPY -32%.
- Reading: unhedged defensive stocks are no calm half, they fall with the market. b would be one, but it is US23 c again with
  4.5 years, one crash, and a short position the owner must be able to hold. Interest on the short sale is not counted.
- Verdict: interesting; not compared with the calm half of the `portfolio` area, whose sleeves cover other years.

### US12: R&D relative to market value            status: screened, interesting but not proven
- Group: value on intangibles. Thesis: research is booked as a cost, so spending companies look poor and cheap ones are
  overlooked. Other side: investors who read reported earnings. Stops when technology and biotech derate.
- Evidence: Chan, Lakonishok, Sougiannis 2001 (abstract read by a helper). Published top fifth by value less market: 1990-2004
  +9.6% (t 1.8), 2005-2021 +2.5% (t 0.7), with a loss of -68% after 2000. Abroad 2005-2021 alpha +2.1% (t 1.4).
- Screen: a (all) L 22.0% vs EW +5.1% (t 3.0), S 26.1% +10.8% (2.8); b (positive cash flow) L 22.3% +5.3% (3.1), S 21.8%
  +7.4% (1.7), R 23.8% +8.4% (2.3); c (within sector) L +3.4% (1.9), S +9.7% (2.3). Loss L -30%, S -43%, R -49%. Turnover
  0.4 to 1.5. b against the same sectors: L +2.3% (t 1.8), S +1.4% (0.4). QQQ over the same years 22.7%.
- Reading: mostly technology and health care; a remainder of about 2 points in large companies. Verdict: not a candidate
  alone; possible partner of a calm book. Next step: only against the same industries, on 2022 on.

### US02: cash-based profitability            status: screened, building block of US23
- a: L 18.7% vs EW +2.1% (t 1.2), alpha +4.0% (t 2.6), 9 of 12 years; S 18.3% +3.2% (0.6); R 19.6% +4.9% (1.5). b (gross
  profit): L +1.6%, S +3.9% (t 1.0). Published top fifth by value less market 1990-2004 +1.6%, 2005-2021 +2.5% (t 2.2); abroad
  alpha +5.1% (t 6.7) long against short. The best supported single signal here. Verdict: use through US23.

### US31: R&D that turned into sales            status: screened, interesting but not proven
- Cohen, Diether, Malloy 2013 (from memory). Published top fifth less market after publication (2014 to 2021) +8.2% (t 2.6),
  about 34 companies a side. Own version from filings since 2009: a: L 29.7%, vs EW +12.0% (t 2.8), against the same
  sectors +5.2% (t 2.1), 13 names, 2016-06 on; S 18.6%, +4.5% (0.9), exactly like all companies with an R&D history. b: L
  +5.0% (t 2.3), S -1.0%. Too few names and years, and S contradicts L. Next step: none before more history.

### US22: cash profit, low accruals and R&D in one score            status: screened, interesting but not proven
- a: L 20.5% vs EW +3.8% (t 2.0), S 22.7% +7.4% (1.9). b (without R&D): L +2.1% (1.4), S +3.5% (1.0). What R&D adds is the
  technology lean of US12.

### US16: low volatility alone            status: screened, baseline
- L05 11.3% against SPY 10.7%, vol 16.2 against 19.3, loss -43 against -55%, alpha +2.9% (t 2.4). S 10.9% vs EW -3.7%, R 12.2%
  -3.1%. A known premium a fund delivers (USMV, SPLV).

### Dropped, one line each
- US34: companies whose business held kept falling: the price knew more than the last twelve months of filings.
- US35: covered dividend growth trailed; starts are too few names (4 to 8) and of opposite sign in S and R.
- US36: good in S only; Russell companies that raise little money lagged. b in S is one stretch of 2020 and 2021.
- US37: the percent accrual and the receivables-and-stocks measure were below zero in all three sets; free cash flow after
  stock pay is cash profit under another name.
- US38: surprises against the own trend: one set of three, and the margin half made it worse. As US07: it is in the price.
- US40: S rests on its later half (+26% against +6%), nothing in R; with cash profit (b) S +4.8%, R -1.6%, L -0.4%.
- US41: growth without investment lost everywhere in form a.
- US42: 18 to 26 names of high risk, one good year in S.
- US01 conservative formula: payout and momentum add nothing to calm (L Sharpe 1.13 against 1.34 for US16).
- US03: b rests on 2021 in S (+42 points against its sectors), reversed in R. a: beta 1.4, no alpha.
- US04: the flagged names lost no more than the rest; before costs nothing to avoid.
- US05: value dragged it down; one good year of five in S.
- US06, US14, US24, US32: no long-only momentum edge; protection by calm names or a market filter costs the return.
- US07: companies with the best yearly improvement lagged in both sets; the news is in the price.
- US08, US09, US18: insiders and institutions in monthly books add nothing.
- US10, US27, US30: cheap, fallen or debt-reducing companies trailed (2010 to 2021 was a bad time for value; not a proof
  against it).
- US11: b is one year; a is strong in L (years with many technology names), absent in R and in published portfolios.
- US17, US26: size and illiquidity gave more risk, not more return.
- US19: works in the first half of L05 only, five events in S.
- US28: steadiness lagged; US29: net cash is technology again, thin inside sectors.

## For the next agent

1. The filings are used up for monthly long-only books: about 40 ideas, one that lowers risk. Do not reopen momentum, value,
   insiders, payout, accruals or surprises without new data.
2. Open: spin-offs and new listings, index additions in small companies (`events` area first), filing-text changes and
   short interest (both need data).
3. US23 c needs a live feed of filings before it can run on paper; the desk has none.

## Locked data seen by mistake

While checking file formats, the first agent printed the last rows of two published portfolio files: R&D / market value
(fifths, November and December 2025) and R&D ability (long less short, October to December 2025), both inside the locked
period. **US12 and US31 are therefore not blind for a later test**, and any pre-registration of them must say so. No stock
data after 2021 was read, no decision used the rows, and US23 is not concerned. Do not print or read such months again: cut
at 2021-12-31 before looking at any file. The second agent read nothing after 2021.

## How the numbers are made

Data build: `build_data.py panels outer funda flows` (three minutes, scratch folder only, cut at 2021-12-31 before
anything is computed). `engine.py` holds the book, costs and comparisons, `signals.py` the scores, `batch1` to `batch5` the
screens in order, `check1` to `check6`, `check_long`, `check_abroad`, `ability` the checks, `check_ahead` the look-ahead test
(passed). Running a screen again adds rows to `trials.csv`: remove the doubles.

Second agent, own code beside it: `v2_filings.py` (what was known after each filing), `v2_core.py` (panel, book, errors),
`us23_rebuild.py`, `us23_compare.py`, `us23_scrutiny.py`, `us23_what.py`, `us23_luck.py`, `us23_capital.py`; new ideas in
`v2_batch.py`, `us33_check.py`, `us39_defensive.py`. Its excess is against the equal weight of non-financial stocks (the first
agent's includes financials, which makes the excess about 1 point larger), and its t are plain monthly ones. Signals use
filings accepted before 16:00 on the signal day; `v2_check_ahead.py` passed for US23 c and the 18 rules of `v2_batch.py`.

## Ideas and variants, written down on 26 Dec 2026 BEFORE any return was looked at

US33 to US42 (second agent) were written down in `v2_batch.py` and `us39_defensive.py` before their run. US21 and US25 were not used; US22 to US32 came after the first round (texts in `batch2` to `batch5`).
Ranked by prior (my judgement: published evidence that survives in larger stocks, long side, low turnover). At most
three variants each. "S" = S&P 400 and 600 with dead names, "L" = S&P 500 members.

| Id | Idea | Variants fixed in advance |
|---|---|---|
| US01 | Conservative formula: calm half, then payout and momentum | a: as published (vol 252 days, net payout yield + 12-1); b: ranks within sector |
| US02 | Cash-based operating profitability | a: cash profit / assets within sector; b: gross profit / assets within sector |
| US03 | Shareholder yield and shrinking share count | a: net payout / market value; b: fall of the share count over a year |
| US04 | Avoid the worst: everything but the junk | a: all names without the flagged ones; b: the 50 most traded of them |
| US05 | Quality, value and momentum in one score, sector-neutral | a: equal thirds; b: quality and value only |
| US06 | Residual momentum, scaled by its own noise | a: residual 12-1 over residual volatility; b: plain 12-1 (baseline) |
| US07 | Fundamental momentum, alone and with price momentum | a: surprises in earnings, sales and margin; b: with 12-1 |
| US08 | Insider buying clusters | a: three or more insiders buying within 90 days; b: ranked by dollars bought / market value |
| US09 | More institutions holding (13F breadth) | a: change in number of managers; b: new less exits |
| US10 | Value on earnings, cash flow and sales | a: value within sector; b: cheap third with a strong F-score |
| US11 | Low accruals, low asset growth | a: accruals; b: asset growth |
| US12 | R&D relative to market value | a: R&D / market value in the whole universe |
| US13 | Rebound of stocks dropped from an index | a: held 12 months from the day the list was public |
| US14 | Momentum with a drawdown control | a: winners of the calm half; b: winners with market filter; c: winners that are profitable |
| US15 | Weekly reversal without news in liquid mid caps | a: 5-day residual loser, no results in 5 days, weekly |
| US16 | Low volatility alone (baseline of US01 and US14) | a: calmest 40 within sector |
| US17 | Small, profitable, liquid: size premium with a filter | a: smallest third of S with positive cash profit |
| US18 | Share count shrinking and insiders buying | a: both conditions, held while true |
| US19 | January rebound of tax-loss losers | a: December losers held to end of January |
| US20 | Short interest as an avoid list | needs data |

Common rules of every screen (`engine.py`): signal on the last session of a month with everything public by then,
traded at the close of the next session, held to the next trade; 40 names, equal weight, a holding stays while it
ranks in the best 80; price at least 5 dollars, median dollar volume of 63 sessions at least 3 million; costs a side
5 bp above 100 million dollars a day, 15 bp to 15 million, 20 bp below, and the double; dead names with
`by_reason_v1` in S. Benchmarks: the equal weight of the same eligible stocks (main), the same with the book's own
volatility mix (trap check), and the funds. Samples: S 2017-01 to 2021-12; L 2010-07 to 2021-12 (fundamentals start
with XBRL in 2009), price-only rules from 2005.
