# Area etf_allocation: ideas, screens, verdicts

State: 26 Dec 2026, 14:05, first agent of the area. 36 ideas screened, 2 candidates, 6 interesting but unproven, 28
dropped. 282 looks are counted in `scripts/research/search/etf_allocation/trials.csv` (about 150 of them are
neighbours of three rules, not separate ideas). **Everything is in-sample screening on data to 2021-12-31.**

## Table

SR = Sharpe ratio above T-bills, net of 5 bp a side, lag 1. DD = largest loss. "Against" names the comparison.
t = Newey-West t of the alpha against it. Rules of the candidates are spelled out in their entries.

| Id | Idea | Status | Headline figure |
|---|---|---|---|
| **EA36** | 60% large growth or value by ratio trend, 40% best two of five hedges, weekly | **candidate** | 1979-2021 13.2% a year, DD -32%, SR 0.76 against stocks 12.3%, -55%, 0.53 (t 4.0); funds 2008-2021 11.1%, -32%, 0.85 against SPY 11.7%, -51%, 0.62 (t 2.7). Against 60/40: ahead in the long set (t about 2.5), level in the funds (0.85 against 0.92) |
| **EA34** | Large growth or large value by the trend of their ratio | **candidate, weaker** | French 1926-2021 13.5% against 10.9% for half and half, SR 0.59 against 0.48, t 4.2, ahead in every decade; funds 2000-2021 IWF/IWD t 2.6, IVW/IVE t 1.5, VUG/VTV t 0.0 |
| EA21 | EA36 without the style rule, stock share cut by a trend share, 1.5 times | interesting | 1979-2021 11.4%, DD -25%, SR 0.63 against 12.4%, -55%, 0.53; Britain fails, Japan and Germany agree |
| EA12 | The rotating hedge alone (best two of five by 3 months) | interesting, part of EA36 | against the same hedges held fixed: +1.3 points a year, t 2.8 (1978-2021), 32 of 44 years; +1.7, t 1.8 in funds |
| EA03 | 2x fund above the 200-day average, else bills | interesting | 1927-2021 15.2%, DD -68%, SR 0.61 against 9.7%, -84%, 0.45 (t 3.8); SSO 2006-2021 14.3%, -43%, 0.64 against 11.1%, -55%, 0.58 (t 1.5) |
| EA29 | Best 2 of 6 macro assets by 3 months, weekly | interesting | 1979-2021 10.3%, DD -25%, SR 0.60, beta to stocks 0.15; 3 months is the best look-back of seven (others 0.39 to 0.57) |
| EA26 | SPY plus 10% VIXY while the VIX curve is inverted | interesting | 2011-2021 14.9% as SPY, DD -19% against -34%, t 1.3; rests on 2020 |
| EA30 | 55% UPRO, 45% TMF | interesting, dangerous | funds 2009-2021 39.2%, DD -44%; simulated 1962-2021 16.0%, DD -75%, SR -0.14 in 1962-1981 |
| EA01 | Stocks, Treasuries, gold lifted with 2x funds | dropped | funds 2010-2021 14.6%, DD -23%; long check 1975-2021 SR 0.44 against 0.53, behind before 2000 |
| EA02 | Volatility-managed index, cap 1.5 | dropped | SPY 0.67 against 0.58, t 1.4; 1926-2021 0.51 against 0.46, all of it before 1960 |
| EA04 | Canary rotations DAA, VAA | dropped | 0.78 (DAA) as 60/40 0.79; VAA 0.82, but 0.46 and 0.66 in the last two thirds against 0.93 and 0.94 for SPY |
| EA05 | Utilities as a warning light | dropped | XLU or SPY t 0.2; with TLT 0.64 against 0.95 for half and half |
| EA06 | Bond momentum as a stock signal | dropped | 0.48 against 0.58; 1963-2021 0.53, the plain stock trend 0.54 |
| EA07 | Best 4 of 14 funds, weekly | dropped | 0.64, monthly 0.75; weekly costs without a gain; all of the margin is 2008 |
| EA08 | Nights only: gold, silver, miners | dropped | gross 8.7% a year in GLD, -1.7% at 2 bp a side; break-even below 0.5 bp |
| EA09 | Country funds faded at 15:40 | dropped | gross +7.5% a year over the ten funds (t 1.9), cost 20% |
| EA10 | SVXY with VIXM as the hedge | dropped | -0.9% and -2.4% a year |
| EA11 | Short trend in credit funds | dropped | 1.04 against 0.56 held, but from 2010 no fund except BKLN beats half fund, half IEF |
| EA13 | QQQ or SPY in an uptrend, else IEF and GLD | dropped | 0.74 against 0.76; 0.33 against 0.86 in the middle third |
| EA14 | One-month industry momentum, funds | dropped | 0.27 against 0.49, turnover 39 |
| EA15 | USO only when the curve pays | dropped as a return source | +7.7% against -13.5% for USO: a rule for not holding USO; two episodes (2008, 2020) |
| EA16 | Treasury duration by slope and trend | dropped | 0.45 against 0.40; funds 0.36 against 0.47 |
| EA17 | Treasuries August to November | dropped | 0.38 against 0.30; TLT negative in the last third |
| EA19 | Trend share times volatility scaling, 0 to 2 | dropped | 1927-2021 0.58 against 0.45, but level or behind in each era after 1945; 7 of 12 foreign indices |
| EA20 | Commodity futures by carry | dropped | 0.52 against 0.31 held; plain trend 0.60; 0.05 to 0.24 in the last third |
| EA22 | Two keys to leave (trend and volatility) | dropped | 0.44 against 0.45; behind in 10 of 12 foreign indices |
| EA23 | Five-day dips in uptrends, 14 funds | dropped | 0.34 against 0.78 for the trend alone |
| EA24 | Credit as the signal for stocks | dropped | 0.78 against 0.55 from 2007; the same on Baa spreads 0.28 against 0.70 in 1986-1997 |
| EA25 | Country momentum with trend filter | dropped | 0.44 against SPY 0.46; weekly 0.36 |
| EA27 | Bonds as hedge only while they hedge | dropped | 0.59 against 0.64 for fixed 60/40 |
| EA28 | More exposure after a 20% fall | dropped | 0.41 against 0.46, DD -94% |
| EA32 | Same calendar month in 20 commodities | dropped | 0.20 against 0.31 |
| EA33 | Defensive industries in a downtrend | dropped | 1.2 points over the market (t 2.4), nothing over always holding half defensives |
| EA35 | Foreign stocks while the dollar falls | dropped | 0.32 against 0.53 |
| EA37 | Size first, then style | dropped | 1926-2021 0.61 against 0.51 for the four corners; funds 0.51 against 0.44, t 1.3; adds nothing to EA34 |
| EA38 | The ratio rule on many twins | dropped | nine fund pairs 0.53 against 0.57; 45 industry pairs t 5.7 from 1926, t 0.7 from 2000 |

## What I learned about this area (read this first)

1. **2008 makes everything look good.** Any rule that leaves stocks beats SPY on a sample that starts between 2005 and
   2008, and most of its margin is that one year. Look at the last two thirds and at a set that starts before 1980.
   This removed EA04, EA07, EA11, EA13 and EA24.
2. **Compare with a balanced mix, not only with SPY.** From 2002 to 2021 60/40 with Treasuries had a Sharpe of 0.75 to
   0.9; most rotations trail it. That mix had falling yields behind it and lost in 2022 (public knowledge, not read
   from the data here), so it is a hard comparison before 2022 and probably an easy one after.
3. **Faster was not better.** Weekly against monthly cost Sharpe in EA04, EA07, EA25. The rules that survived trade on
   20 to 25 days a year because several slow signals are staggered, not because each is fast. Daily and overnight ideas
   (EA08, EA09, EA23) had a small gross effect and died of costs.
4. **What survived is slow relative strength between assets that have different jobs** (hedges against each other,
   growth against value), not timing of the stock market itself. Timing cut losses and return together.
5. **The ratio rule does not carry over to other fund pairs** (EA38 V1). So growth against value is either a real
   special case (style momentum) or the lucky one. That is the open question on EA34 and part of EA36.
6. Long proxies: French portfolios (1926), US20, gold, ten commodities and four currencies from `futures_proxies`
   (1978). They are gross of fund fees and the early futures are samples, not settlements.
7. The tools are in `lib.py` (cut at 2021-12-31, lag 1, drift, costs, comparison at equal volatility). The timing was
   checked: a signal that knows the return of t+1 earns nothing, one that knows t+2 earns 100% a year (`s12_last.py`).

**For the next agent, in this order:** (a) EA34 on data I did not touch: growth and value in other countries (Kenneth
French's country files are monthly, or fund pairs EFG/EFV from 2005), and why VUG/VTV shows nothing; (b) EA36 against the desk's `xa_trend`
record (against a proxy of `rb_core` it is done, see the entry); (c) EA26 needs VIX futures from 2004, which are on hold for their terms: ask the lead; (d) not tried:
stops or bands to cut the turnover of the hedge rotation, managed-futures funds as a sixth hedge (too young), currency
funds against each other, municipal and mortgage bond funds, sector pairs at 15:40.

## Entries of the kept ideas

### EA36: Style and hedge rotation            status: candidate
- Group:        allocation, relative momentum across assets
- Thesis:       keep 60% in stocks always, but in the style that is winning, and let the 40% hedge sleeve move to the
                hedges that are working (Treasuries in a growth shock, commodities and the dollar in inflation).
- Edge:         styles and macro assets move in slow regimes because allocators shift with a delay; the other side are
                investors with fixed weights and rebalancers. It stops when regimes turn within weeks (2015 was the
                worst year of the sister rule EA21, -14%).
- Rule:         last session of the week, close: stock sleeve 60% in IWF if IWF/IWD is above its 100-day average, else
                IWD; hedge sleeve 20% each in the two best of TLT, GLD, DBC, UUP, BIL by 63-day return. Orders for the
                next session's close.
- Evidence:     cross-asset momentum (Asness, Moskowitz, Pedersen 2013) and style momentum: from memory, not opened.
                Desk: `xs_premia` (long and short, failed), `rb_core`, `xa_trend`, `multi_premium` are neighbours;
                none rotates the hedge or the style.
- Instruments:  seven liquid funds, orders at the close on about 23 days a year, turnover 12 times a year, no leverage;
                works from a few thousand dollars with fractional shares.
- Data:         French corners, computed and futures proxies 1979-2021; the funds 2008-2021. Cut at 2021-12-31.
- Screen (rows: set, return, volatility, Sharpe, largest loss, stocks alone, 95% interval of the difference, alpha, at 10 bp):
                | set | return | volatility | SR | DD | stocks alone | SR difference 95% | alpha (t) | at 10 bp |
                | long 1979-2021 | 13.2% | 12.0% | 0.76 | -32% | 12.3%, 0.53, -55% | 0.08 to 0.39 | 3.7% (4.0) | 0.71 |
                | funds 2008-2021 | 11.1% | 12.6% | 0.85 | -32% | 11.7%, 0.62, -51% | 0.02 to 0.45 | 3.8% (2.7) | 0.81 |
                1.3 times (borrowed at bills + 1.4%): 15.1%, DD -41% and 13.6%, DD -40%.
                1.5 times with the stock sleeve cut by a trend share: 13.1%, DD -26% and 12.3%, DD -24%.
                Thirds, long: 0.86, 0.75, 0.73 against 0.54, 0.47, 0.58. Ahead of stocks in 23 of 43 years; the best
                single year is 2000 (+34 points).
- Neighbours:   weekday of the check: long SR 0.71 to 0.75, funds 0.81 to 0.88; three days later 0.72 and 0.81; mixed look-backs 0.75 and
                0.74 (funds t 1.8). Parts, long: neither rule 0.56, hedge rule only 0.66, style rule only 0.68, both 0.76.
- Against 60/40: long 11.0%, SR 0.63, DD -31%: rule ahead, interval includes zero (-0.05 to 0.29 for the mixed look-backs, t 2.6).
                Funds: 10.7%, SR 0.92, DD -29%: **rule not ahead**.
- Joint check:  against its own fixed weights (30% growth, 30% value, five hedges at 8%): long +2.7 points a year, t 3.6, 28 of 43
                years; funds +3.1, t 2.5, 11 of 14 years. Against stocks and an inverse-volatility core (my proxy of
                `rb_core`) together: 2.9% (t 3.5) and 2.6% (t 2.2). Correlation with stocks 0.87 and 0.90.
- Reading:      a known premium (slow relative strength) on top of plain diversification. The smaller loss comes mostly
                from holding 60% instead of 100% in stocks; the rules pay for what that costs in return. It meets the
                owner's wish (about the return of holding, about 60% of the loss) in both sets.
- Selection:    **the headline form was picked after looking.** The written plan named only the form with a trend share at
                1.5 times; the plain unlevered form was run beside it without being written down, and became the headline
                because it was better and simpler. The rule also came from combining EA12 and EA34 after both had
                looked good on the same data. With the neighbours, EA12, EA21, EA34 and EA36 went past the three variants
                the brief allows. All intervals and t values above ignore this and are too kind.
- Verdict:      keep as candidate. Chosen after about 220 looks in this area; the hedge part is steadier than the style part.
- Next step:    pre-register this one rule, no grid. Question: does it beat 60/40 (SPY, TLT) and its own fixed-weight
                version in 2022-2026? Not blind: other tests of the desk read these funds in those years. Five years can
                show a large failure, not prove a Sharpe difference of 0.2; plan forward paper tracking with it.

### EA34: Growth or value by ratio trend            status: candidate, weaker
- Group:        momentum (style)
- Thesis:       leadership of growth or value lasts for years; a 100-day average of the ratio follows it.
- Edge:         slow flows between styles, return chasing by funds. Falsifier: quick back and forth of styles.
- Evidence:     style and factor momentum is published; from memory, nothing opened. Knowledge base: factor momentum
                `idea_b13`, `idea_w4_10` rejected from the literature, never tested.
- Instruments:  IWF and IWD at the close, 4 switches a year, always 100% in stocks.
- Data:         French six portfolios daily 1926-2021 (value weighted, big half); fund pairs from 2000 and 2004.
- Screen:       V1 QQQ or SPY 1999-2021 11.1% against 9.3% half and half, t 1.5. V2 see table; double cost t 3.5; DD -84%
                against -86%. V3 IWF/IWD 10.6% against 7.9%, SR 0.55 against 0.42, t 2.6, 15 of 22 years; IVW/IVE t 1.5;
                VUG/VTV t 0.0.
- Neighbours:   averages of 20 to 252 days t 2.6 to 4.2 (100 is the best), monthly check t 3.2, three days later t 3.7,
                small growth/value t 5.2, small/large t 4.0. Mean of 50 to 200 days on IWF/IWD: t 1.3.
- Reading:      real in the long published portfolios; in funds since 2000 it depends on the index family. It does not
                protect in falls.
- Verdict:      candidate for one small test, best as the stock sleeve of EA36. Next step: international style funds first.

### EA12 and EA21: rotating hedge, with and without a trend share            status: interesting
- Rule EA12:    60% SPY, 40% in the best two of five hedges. EA21: SPY share times the share of the 50, 100, 150, 200-day
                averages below the price, all at 1.5 times.
- Screen:       EA12 in the table. EA21 long: eras 0.46, 0.58, 0.80 against 0.42, 0.55, 0.58; funds 10.7%, DD -24%, 0.82.
- Neighbours:   EA12 long, 18 cells: alpha against the fixed mix positive in all, t 1.0 to 3.5; funds t -0.1 to 2.1 (12-month
                look-back and leaving out Treasuries give nothing). EA21: SR 0.52 to 0.67 long, 0.66 to 0.89 funds.
- Simple books: at 1.5 times, long: no timing 0.53, 60/40 0.59, 60/40 with trend 0.57, EA21 0.63 (no interval above zero).
                Funds: 60/40 with the same trend share 0.99, better than EA21 (0.82).
- Abroad:       unlevered, local money: Britain 0.05 against 0.08 for the index (fails), Japan 0.31 against 0.10, Germany 0.54 against
                0.26; largest losses -20% to -27% against -53% to -82%. The hedge rule alone beat its fixed mix in all three
                (+0.8, +0.5, +1.0 points, t 1.9, 1.2, 1.9); the hedges are partly the same assets, so not independent.
- Reading:      risk reduction that repeats, extra return small. EA36 dominates it on return, EA21 on largest loss.

### EA03: 2x fund only in an uptrend            status: interesting
- Evidence:     Gayed and Bilello 2016, "Leverage for the Long Run"; read only as a search summary
                (https://www.cxoadvisory.com/volatility-effects/leveraging-the-u-s-stock-market-based-on-sma-rules/ says
                leverage lowers the Sharpe of the rule). Desk: `turning_point_lev` (monthly, Tier C) is the neighbour;
                new here is the daily check and the real funds.
- Screen:       thirds from 1927: 0.72, 0.47, 0.60 against 0.44, 0.37, 0.55; QLD 0.76 against QQQ 0.80. Without leverage the
                same rule has 0.64 with DD -40% (1927-2021) and 0.67 with DD -23% (2006-2021, 8.6% a year).
- Reading:      more return than holding with a similar or somewhat smaller loss; six trades a year; the margin is the
                1930s and 2008. Not "clearly less drawdown".

### EA29: Best 2 of 6 macro assets            status: interesting
- Screen:       funds 2008-2021 8.4%, DD -17%, SR 0.68, beta 0.02; against the equal mix of six t 2.3 long, 1.7 funds.
- Reading:      a low-correlation sleeve beside stocks, not a replacement. The look-back is fragile.

### EA26: Small VIXY position while the VIX curve is inverted            status: interesting, not proven
- Screen:       V1 above; V2 (5%) 14.9%, DD -25%, t 1.3. About 12 trades a year; ahead of SPY in 3 of 11 years.
- Reading:      insurance that paid for itself in this window because of March 2020. The desk's `vix_term_regime`, the same
                signal, worked to 2021 and earned nothing after.

### EA30: UPRO and TMF            status: interesting, dangerous
- Reading:      a bet on stocks and falling yields with borrowed money. The simulated 1962-1981 shows what it does when
                yields rise. In the catalogue because it is popular, not as a proposal.

## Evidence notes on dropped ideas (search summaries read, papers not opened)

- EA02: Cederburg et al. 2020: volatility-managed versions beat the originals in 53 of 103 cases (https://www.lehigh.edu/~xuy219/research/COWY.pdf).
- EA04: Keller and Keuning 2018 (https://www.cxoadvisory.com/strategic-allocation/multi-class-momentum-portfolio-with-canary-crash-protection/).
- EA06: Pitkäjärvi, Suominen, Vaittinen 2020 (https://alphaarchitect.com/cross-asset-signals-and-time-series-momentum/); their book is
  long and short in 20 countries, our form is long only in one.
- EA08: https://quantpedia.com/dangers-of-relying-on-ohlc-prices-the-case-of-overnight-drift-in-gdx-etf/ warns about daily-bar opens.
  Confirmed here: GDX nights 27% a year on the open, 20% at 09:31 (2016-2021).
- EA11: https://systematicinvestor.github.io/High-Yield-Bond-Timing (20-day average on HYG).

## Variants, written down before each round was run

### First round (before any screen was run)

Development cut: all data end 2021-12-31. Lag 1 (decided at the close of t, filled at the close of t+1), 5 bp a side,
10 bp beside it. V1 to V3 are the only variants allowed for an idea. Ranked by prior.

| Id | Idea | Fixed variants |
|---|---|---|
| EA01 | Balanced book of stocks, long Treasuries and gold, lifted to stock-like risk with 2x funds | V1 inverse 63-day volatility, scaled to 15% volatility, weekly, gross up to 2; V2 the same at fixed weights 45% SSO, 35% TLT, 20% GLD monthly; V3 V1 with each sleeve cut to zero below its 200-day average |
| EA02 | Volatility-managed index with room above 100% | V1 SPY, V2 QQQ: weight = 16% (QQQ 20%) over 21-day volatility, cap 1.5, weekly; V3 V1 rule on the French market 1926 to 2021 |
| EA03 | Leverage only in an uptrend (daily check, 200-day average) | V1 SSO or bills; V2 QLD or bills; V3 V1 on the French market 1926 to 2021 |
| EA04 | Defensive rotation with canary funds (DAA, VAA) | V1 DAA G12 as published, monthly; V2 the same checked weekly; V3 VAA G4 |
| EA05 | Utilities against the market as a warning light (4 weeks, weekly) | V1 XLU or SPY; V2 SPY or TLT; V3 French utilities 1926 to 2021, V1 form |
| EA06 | Bond momentum as a stock signal, stock momentum as a bond signal | V1 stocks when both 12-month excess returns are above zero, bonds when bonds up and stocks down, else bills; V2 weekly; V3 V1 1962 to 2021 |
| EA07 | Weekly relative strength across asset classes | V1 14 funds, best 4 on the mean of 1, 3, 6, 12-month return, own trend positive, weekly; V2 monthly; V3 V1 with inverse-volatility weights |
| EA08 | Night and session returns outside stock indices (gold, miners, silver, Treasuries, emerging markets) | V1 night only GLD; V2 night only an equal mix of GLD, SLV, GDX, EEM, TLT; V3 minute-bar check at 09:31 if V1 or V2 is positive |
| EA09 | Country funds that copy the US session, faded at 15:40 with minute bars | V1 long the 2 of 10 country funds that ran least against their beta to SPY from the open, hold one session; V2 five sessions |
| EA10 | Inverse short-term VIX fund with a mid-term VIX fund as the hedge, both long | V1 always on, VIX-beta neutral; V2 only while VIX is below VIX3M |
| EA11 | Short trend in credit and income funds | V1 HYG, JNK, EMB, PFF, CWB, BKLN each held above its 20-day average, else IEF, daily; V2 50-day; V3 SPY's 20-day as the signal |
| EA12 | A hedge sleeve that rotates (Treasuries, gold, commodities, dollar, bills) beside a fixed stock share | V1 60% SPY, 40% in the best 2 of 5 by 3-month return, weekly; V2 by 12-month return, monthly |
| EA13 | Nasdaq in an uptrend, a productive shelter otherwise | V1 QQQ above its 200-day average, else half IEF, half GLD, daily check; V2 SPY |
| EA14 | One-month industry momentum through funds | V1 best 5 of the industry funds by 21-day return, weekly; V2 French 49 industries value weighted, long history |
| EA15 | Oil held only when the curve pays | V1 USO only when contract 1 is above contract 2; V2 USL |
| EA16 | Treasury duration by slope and trend | V1 10-year bond when slope and 12-month trend agree, 5-year when split, bills when both are against, 1962 to 2021; V2 funds TLT, IEF, SHY |
| EA17 | Late-summer strength of Treasuries (August to November) | V1 TLT; V2 10-year 1962 to 2021 |
| EA18 | Trend by many speeds on stocks, bonds, gold with 2x funds, cadence daily, sized by forecast | only if EA01 V3 or EA03 is positive |

Added the same day after the first screens, again fixed before looking (EA18 is replaced by EA19):

| Id | Idea | Fixed variants |
|---|---|---|
| EA19 | Index exposure from 0 to 2, trend share times volatility scaling | weight = share of the 50, 100, 150, 200-day averages below the price, times 20% over 63-day volatility (cap 2), weekly, borrowed part at bills + 1.4%. V1 French market 1926 to 2021; V2 SPY and SSO 2006 to 2021; V3 twelve foreign price indices to 2021, not tuned |
| EA20 | Commodity funds held only when the curve pays | futures of goods that have a fund, inverse-volatility weights, weekly. V1 held when the 63-day mean carry is positive; V2 also 12-month trend positive; plain: always held, trend only |
| EA21 | EA12 hedge sleeve plus a stock sleeve with the trend share of EA19 | V1 60/40 unlevered; V2 everything at 1.5 times; funds 2008 to 2021 and the long proxies 1978 to 2021 |

Third round, fixed before looking:

| Id | Idea | Fixed variants |
|---|---|---|
| EA22 | Two keys to leave: below the 200-day average AND volatility above its own yearly median | exposure 2 when neither key is turned, 1 when one is, 0 when both are; weekly. V1 French market 1926 to 2021; V2 SPY and SSO; V3 the twelve foreign indices |
| EA23 | Dips inside an uptrend across asset classes | 14 funds of EA07; hold a fund while it is above its 200-day average and its 5-day return is negative, equal slots, daily. V1 as said; V2 enter on the dip, leave after 10 sessions; plain: trend only |
| EA24 | Credit as the signal for stocks | V1 SPY while HYG over IEF is above its 50-day average, else bills; V2 the same with IEF as the shelter |
| EA25 | Country momentum with a trend filter | 18 country funds from 1996, best 4 by 6-month return with a positive own trend; V1 monthly, V2 weekly |
| EA21 checks | simple books the candidate must beat | the same 60/40 without timing at 1.5; stocks and Treasuries 60/40 at 1.5; four assets by inverse volatility at the same volatility; each half of EA21 alone |

Fourth round, fixed before looking:

| Id | Idea | Fixed variants |
|---|---|---|
| EA24 V3 | the credit signal on older data | Moody's Baa yield minus the 10-year Treasury, daily from 1986, below its 50-day average: stocks, else the computed 10-year bond |
| EA26 | Small long-volatility position while the VIX curve is inverted | V1 SPY plus 10% VIXY while VIX is above VIX3M; V2 5% |
| EA27 | Bonds as the hedge only while they hedge | V1 60% stocks, 40% Treasuries while the 126-day correlation of the two is below zero, else gold; V2 else bills; weekly, 1975 to 2021 |
| EA28 | More exposure after falls | V1 1 times always, 1.5 times once the index is 20% below its high until a new high; 1926 to 2021 |
| EA29 | Best 2 of 6 macro assets by 3-month return, weekly | stocks, long Treasuries, gold, commodities, dollar, bills. V1 1979 to 2021; V2 funds 2008 to 2021; V3 V1 at 1.5 times |

Fifth round, fixed before looking:

| Id | Idea | Fixed variants |
|---|---|---|
| EA30 | The popular 3x pair (55% UPRO, 45% TMF, quarterly) | V1 real funds 2009 to 2021; V2 simulated 1962 to 2021 with bills + 1.4% on the borrowed part |
| EA33 | Never leave stocks: defensive industries in a downtrend | V1 market while the trend share of EA19 is at least 0.5, else food, drugs and utilities in equal parts, weekly, 1927 to 2021; V2 funds SPY or XLP, XLV, XLU 1999 to 2021 |
| EA34 | Growth or the broad market by the trend of their ratio | V1 QQQ while QQQ over SPY is above its 100-day average, else SPY, weekly; V2 large growth or large value (French, 1926 to 2021), same rule |
| EA35 | Foreign stocks only while the dollar falls | V1 developed ex US (French, 1990 to 2021) while the trade-weighted dollar is below its 200-day average, else US market, weekly; V2 funds EFA and SPY |
| EA21 replication | the same rule for a British, a Japanese and a German investor | local index, local 10-year bond (computed), gold, commodities and dollar cash in local money, local cash; unlevered and 1.5 times; nothing tuned |
| EA21 look-back mix | mean of the 1, 3, 6 and 12-month hedge rankings in place of 3 months | one version, long and funds |

EA34 follow-up (V2 was strong on 95 years), fixed before looking: V3 the same rule on real funds, IWF over IWD, 2000 to
2021 (IVW over IVE and VUG over VTV as its repeats); neighbours of the average (20, 50, 150, 200 days), monthly check,
three days later; the same rule on small growth against small value and on small against large stocks (is it the pair or
the method?); then the stock sleeve of EA21 filled by the rule (EA36, V1 long 1979, V2 funds 2008).

Sixth round, fixed before looking:

| Id | Idea | Fixed variants |
|---|---|---|
| EA37 | Size first, then style, both by the 100-day ratio rule | V1 French four corners 1926 to 2021 (10 bp); V2 IWF, IWD, IWO, IWN 2000 to 2021 |
| EA38 | The ratio rule on many twin pairs | V1 equal mix of nine named fund pairs (EEM/EFA, EWJ/EZU, XLY/XLP, XLK/XLU, XLE/XLF, XLI/XLV, GLD/SLV, HYG/LQD, TLT/IEF) against holding both halves; V2 all 45 pairs of the French ten industries, 1926 to 2021 |
| EA34 checks | IWF and IWD from 2004 and from 2010, average of the 50 to 200-day cells, weekday of the check | |
| EA36 checks | look-back mix for the hedge (1, 3, 6, 12 months) and style average mix (50, 100, 150, 200 days), eras, worst years, weekday | |

Last additions, fixed before looking: EA32 (best 5 of 20 commodities by the mean excess return of the same calendar month
in at least 8 past years, monthly, 10 bp) and EA36 V3 (unlevered rule at 1.3 times).

Code: `s01` levered books, `s02` rotations, `s03` nights, VIX, hedge, oil, duration, `reduce_minutes` and `s04` minute
bars, `s05` to `s07` and `s09` later rounds, `s06` also the simple comparison books, `s08_robust` neighbours, `s10` and `s11`
style rule, `s12_last` timing test, `s13_joint` EA36 against the core. Run with `QUANTDESK_STORE` set, from the folder of the scripts.
