# Area etf_allocation: ideas, screens, verdicts

State: 26 Dec 2026, second agent. 57 ideas screened. **No candidate is left for the book.** EA36 and EA34 were downgraded by
the sceptic's checks; EA52 is new and small. 559 looks are counted in `scripts/research/search/etf_allocation/trials.csv` (277 of
them by the second agent, 90 of those the spread of EA36; sub-period figures are not separate rows). **Everything is in-sample
screening on data to 2021-12-31.**

## Table

SR = Sharpe ratio above T-bills, net of 5 bp a side, lag 1. DD = largest loss. "Against" names the comparison.
t = Newey-West t of the alpha against it. Rules of the candidates are spelled out in their entries.

| Id | Idea | Status | Headline figure |
|---|---|---|---|
| **EA36** | 60% large growth or value by ratio trend, 40% best two of five hedges, weekly | **interesting, no longer a candidate** | middle of 45 neighbouring settings: 1979-2021 12.4% a year, SR 0.71; funds 2008-2021 10.3%, SR 0.80 (the headline 13.1%, 0.76 was the best of the 45). Over its own fixed weights +2.2 points (t 2.8) and +2.4 (t 2.0), before any allowance for the search; not ahead of 60/40 in the funds; adds nothing to the two-part book |
| **EA34** | Large growth or large value by the trend of their ratio | **interesting, faded** | works in most places before 2005, hardly after: Europe, Japan, Asia-Pacific +1.7 points a year over half and half (t 3.0, 1990-2021), from 2005 +0.5 (t 0.7); 11 US large fund pairs +1.6 (t 1.8), from 2004-08 +1.0 (t 1.1) |
| EA52 | Inflation-linked or nominal Treasuries by commodity trend | interesting, small | TIP or IEF 2006-2021 6.2%, SR 0.86 against 0.66 for half and half (+1.5 points, t 2.3); without 2008 +0.8 (t 1.3) |
| EA21 | EA36 without the style rule, stock share cut by a trend share, 1.5 times | interesting | 1979-2021 11.4%, DD -25%, SR 0.63 against 12.4%, -55%, 0.53; Britain fails, Japan and Germany agree |
| EA12 | The rotating hedge alone (best two of five by 3 months) | interesting, depends on gold | against the same hedges held fixed: +1.3 points a year, t 2.8 (1978-2021), 32 of 44 years; +1.7, t 1.8 in funds |
| EA03 | 2x fund above the 200-day average, else bills | interesting, second look passed in part (see below) | 1927-2021 15.2%, DD -68%, SR 0.61 against 9.7%, -84%, 0.45 (t 3.8); SSO 2006-2021 14.3%, -43%, 0.64 against 11.1%, -55%, 0.58 (t 1.5) |
| EA29 | Best 2 of 6 macro assets by 3 months, weekly | dropped after a second look (0.26 against 0.34 on substitute markets) | 1979-2021 10.3%, DD -25%, SR 0.60, beta to stocks 0.15; 3 months is the best look-back of seven (others 0.39 to 0.57) |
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

New ideas of the second agent, all dropped except EA52. "Half" = both legs held half each.

| Id | Idea | Headline (Sharpe, rule against the plain comparison) |
|---|---|---|
| EA39 | High yield or Treasuries by the curve | funds 0.58 and 0.38 against 0.77 half; Baa bonds 1986 0.84 against 0.71 (t 2.1, but only level with holding Baa) |
| EA40 | High yield or Treasuries by the stock trend | funds 0.74 against 0.77 half, from 2010 t 0.5; Baa bonds 1986 t 4.6, gone when filled 10 days later: slow quotes, not money |
| EA41 | Hedged or unhedged foreign stocks by the interest gap | 0.28 against 0.25 half hedged (t 1.0); DXJ/EWJ 0.40 against 0.46 |
| EA42 | Emerging bonds, local or dollar | 0.31 against 0.27 half, EMB alone 0.53 |
| EA43 | Oil and gas funds while the front fund leads the 12-month fund | -0.10 against -0.44 held: a rule for not holding them (as EA15); DBC 0.00 |
| EA44 | Countries by dividend yield | 0.21 against 0.35 for the equal mix (t -2.5); with momentum 0.30 |
| EA45 | US or foreign stocks by the ratio rule | 0.47 against 0.51 half; funds 0.44 against 0.43 |
| EA46 | Three calmest sectors, weekly | 1926 0.52 against 0.45 market, but 0.55 for simply holding food, health and utilities; funds 0.46 against 0.51 |
| EA47 | Sectors by the same calendar month | 1950 0.64 against 0.58 (t 2.2), after 2005 -0.4 points; funds t -1.9 |
| EA48 | Risky or calm industries by breadth | 0.50 against 0.50; funds 0.32 against 0.48 |
| EA49 | Calm stocks as the calm half of a two-part book | 1963 14.1%, DD -49%, 0.63 against 11.9%, -29%, 0.69 with Treasuries; half QQQ, half SDY/XLP/XLU/XLV 13.5%, -47%: more return than SPY (10.7%, -55%), **not a calm half** |
| EA50 | Best 2 of 7 bond funds by 63 days | 0.61 against 0.80 for the equal mix; from 2010 nothing |
| EA54 | Gold while real yields fall | 0.39 against 0.46 held |
| EA55 | Credit funds after forced selling | 0.37 against 0.48 for IEF; 2020 cost 9 points |
| EA57 | Currencies by relative strength | futures 0.80 in 1977-1990, -0.24 from 2006; funds -0.35 |
| EA61 | Growth or value by the direction of yields | 0.46 against 0.51 half; so yields are not the reason behind EA34 (same side on 54% of days) |
| EA65 | Sectors by their own dividend yield | 0.46 against 0.56 |
| EA66 | Small or large stocks by credit spreads | 0.51 against 0.52; funds 0.38 against 0.41 |
| EA67 | Banks or utilities by the direction of yields | 0.36 against 0.42; funds 0.28 against 0.36 |
| EA68 | Stocks after falling oil | 0.37 against 0.52 at constant exposure |

## The sceptic's checks (second agent)

**(a) What pays in EA36.** Same days, paired block bootstrap (63 days, 95%), points of return a year:

| Difference | long 1979-2021 | funds 2008-2021 |
|---|---|---|
| EA36 minus own fixed weights | +2.4 [+0.9, +3.9], alpha t 3.5 | +2.5 [+0.3, +4.9], t 2.5 |
| EA36 minus own average weights (timing alone) | +2.3 [+0.7, +3.8], t 3.5 | +1.8 [-0.2, +4.2], t 2.0 |
| style switch, hedges fixed, minus own fixed | +1.2 [+0.1, +2.2], t 2.6 | +1.4 [+0.1, +2.6], t 2.1 |
| rotating hedges, styles fixed, minus own fixed | +1.2 [+0.3, +2.2], t 2.6 | +1.2 [-0.5, +3.1], t 1.8 |
| EA36 minus 60/40 | +2.0 [-0.3, +4.2], SR +0.13 [-0.07, +0.33] | +0.6 [-2.6, +4.0], SR -0.06 [-0.36, +0.21] |
| the 40% alone at 100%, minus the five held | +3.0 [+0.7, +5.4], t 2.3 | +2.9 [-1.2, +7.8], t 1.1 |
| the switch alone, minus half and half | +2.0 [+0.2, +3.7], t 2.6 | +2.3 [+0.2, +4.4], t 2.1 |

Both parts give about half each. The two sets overlap from 2008, so they are not two proofs.

**(b) What it is made of.** Beta to stocks 0.60, bonds 0.07 to 0.12, dollar about 0; that explains 76% to 82% of its variance.
Alpha after stocks, bonds and dollar: 3.3% (t 3.5) long, 2.6% (t 1.9) funds. After the plain 12-month trend on the same funds as
well: 2.8% (t 3.1) and **1.9% (t 1.4)**. The plain trend book alone: 9.6%, DD -19%, SR 0.72 and 6.6%, -13%, 0.77.

**(c) Luck in the headline.** 5 weekdays, hedge look-back 42, 63, 84 days, style average 50, 100, 150 days (45 cells):

| | SR lowest, middle, highest | headline | return lowest, middle, highest | t over own fixed, lowest, middle, highest |
|---|---|---|---|---|
| long | 0.65, 0.71, 0.76 | 0.76, **rank 1 of 45** | 11.7%, 12.4%, 13.1% | 1.8, 2.8, 3.5 |
| funds | 0.70, 0.80, 0.89 | 0.85, rank 5 of 45 | 9.0%, 10.3%, 11.5% | 1.0, 2.0, 3.1 |

No cell is below its own fixed weights, so it is not one lucky setting; quote the middle, not the headline. Against 60/40 the funds
are behind on Sharpe in all 45 cells.

**(d) Beside the desk's book, 2008-2018.** Monthly correlation with `xa_trend` 0.34 to 0.54, `rb_core` 0.52 to 0.62, Nasdaq
momentum 0.63 to 0.66, `pf_two_part_filter` 0.65 to 0.72. Alpha on the two-part book 1.0% (t 0.4). A third of EA36 beside it:
SR 0.80 as before, loss -21% instead of -17%; a third of plain 60/40 does better (0.85 to 0.87). In place of the calm half: 12.4% to 12.9% a
year, loss -28%. **It adds return only by adding stocks.**

**(e) Growth and value elsewhere, rule unchanged.** Points a year over half and half (t):

| Place | all | 1990s, 2000s, 2010s (t) |
|---|---|---|
| Europe, value factor | +3.3 (4.1) | 2.8, 2.3, 2.1 |
| Japan | +1.4 (1.6) | 2.0, 1.0, -0.3 |
| Asia-Pacific | +0.4 (0.5) | 1.3, -0.8, 0.4 |
| mean of the three | +1.7 (3.0), from 2005 +0.5 (0.7) | |
| 41 JKP countries, equal mix from 1995 | +1.0 (2.2), 34 positive | 18 developed: +0.9 (1.6), from 2005 **-0.5** (-0.9) |
| EFG/EFV 2006-2021 | +0.5 (0.5) | |
| 19 US fund pairs | 15 positive; large +1.6 (1.8), mid and small +0.6 (0.7) | IWF/IWD +2.4 is second of 11 large pairs |

Reading by the rule written down before: a method, not a lucky pair (outside the US t 3.0, 15 of 19 US pairs positive). But the
rule did not ask about time, and time is the answer: it paid in most markets until about 2005 and little since. IWF/IWD is the
friendly pair of its family, by about one point a year; VUG/VTV (-0.1) has 0.88 correlation with it and sits on the same side on
89% of days, so the difference between them is noise in a small effect. Value factors contain small stocks and are before costs of
the stocks inside; the fund pairs are the tradable evidence.

**The hedge part on other instruments** (long set 1983-2021, 60% stocks, alpha over its fixed mix): as in EA36 +0.9 (t 2.1), from 2000
+0.7 (t 1.2); 10-year for 20-year bond t 1.9; commodities without energy and silver t 1.4; yen t 2.7; franc t 2.0; **silver for gold
t 0.6**. Bond, gold and commodities replaced together: +0.1 (t 0.2). In funds (EFA, IEF, IAU, GSG): +1.0 (t 1.1) against +1.6 (t 1.7).

**What is left.** EA36 is a sound balanced book with about 60% stocks. A fair expectation is one point a year over its own fixed
weights, not 2.5: half the style gain is gone since 2005 and the hedge gain leans on gold. The active part swings by about 4.6% a
year, so one point needs some 80 years to show with t 2 and even 2.2 points need 17. The locked years 2022-2026 cannot decide
it. Do not spend the test on it; track it on paper if the owner likes the rule for its weekly decisions.

## The six interesting ideas: second look or not

- EA21: no. EA36 or 60/40 with the same trend share (0.99 against 0.82 in funds) does its job better; its one merit is the smaller loss.
- EA12: checked above as part of EA36; rests on gold as one of the five. No separate look.
- EA03: **yes, done.** Share of the 100, 150, 200, 250-day averages below the price, times 2, against a *constant* exposure of
  the same size (1.43): 1927-2021 12.9% to 14.3% a year by weekday, DD -68% to -73%, SR 0.52 to 0.58 against 0.42 (t 3.0 to 3.8).
  By era the market returned 5.1%, 11.2%, 11.3%, 10.6%, 11.3%, the rule 11.3%, 15.2%, 12.0%, 10.1%, 15.6% (t over constant 2.0,
  1.5, 0.6, 0.3, 1.8). Twelve foreign indices: SR above constant in 8, level in 1, below in 3; no single t above 1.9; loss smaller than the index
  held in 8. Reading: the known trend premium with borrowed money. More return than the index, about the same loss. Interesting.
- EA29: **yes, done, and dropped.** On substitute markets (10-year, silver, no energy) SR 0.26 against 0.34 for the equal mix; Friday is
  the best weekday of five in the long set (others 0.47 to 0.55). It worked with gold, crude and the 20-year bond.
- EA26: left alone (VIX futures on hold); rests on March 2020.
- EA30: no. A bet on falling yields with borrowed money; the 1962-1981 simulation has already answered it.

## What the owner would do each week

- **EA36**: Friday after the close compute one ratio average and five 63-day returns; Monday's close (orders in by 15:50 New York time)
  trade only if something changed. That is 36% of weeks, 4 style switches and 16 hedge changes a year, two to four orders each.
  Trading only on a change gives the same result as weekly trimming (11.0%, SR 0.88 against 0.85). Funds: IWF or IWD, two of
  TLT, GLD, DBC, UUP, BIL.
- **EA52**: TIP or IEF, 6 switches a year, two orders each. **EA03**: 0 to 2 times the index with SPY and SSO, turnover 7 a year.
- Capital: with whole shares a position is within 1% of its target from about 8,500 dollars at the prices of end 2021 (GLD and IWD decide);
  prices since then were not read, so plan with about twice that. Fractional shares remove the limit.
- **Caveat the owner must check himself:** all of these are US-listed funds. They are often not purchasable by retail clients in the
  EU under the product rules (no key information document). The paper account does not show this. European versions of the
  same ideas were not tested; the desk does not research his broker.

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

8. (second agent) **Take the middle of the neighbours, not the headline.** EA36's setting was the best of 45 in the long set.
9. **Compare a leveraged or rotating rule with its own average exposure held constant.** Most "ahead of SPY" results vanish there.
10. **Swap the instruments.** A cross-asset rule that needs gold instead of silver, or crude in the basket, is partly a story about those markets.
11. **Style switching is real but old**: most countries until about 2005, little after. Yields do not explain it (EA61).
12. Of 21 new ideas one (EA52) beat its plain comparison in every third. A t of 2.3 somewhere among 21 useless ideas has a chance of
    about one in five, more when their variants are counted.

**For the third agent:** the area is close to empty for daily data. What is left: EA52 on inflation-linked bonds of other countries
(Britain from 1981, needs data), funds of managed futures as a sixth hedge once they are old enough, and EA03 as one leg of the
portfolio area's market filter (both are the same trend premium; do not count them twice).

**Suggestions of the first agent (a and b are now done):** (a) EA34 on data I did not touch: growth and value in other countries (Kenneth
French's country files are monthly, or fund pairs EFG/EFV from 2005), and why VUG/VTV shows nothing; (b) EA36 against the desk's `xa_trend`
record (against a proxy of `rb_core` it is done, see the entry); (c) EA26 needs VIX futures from 2004, which are on hold for their terms: ask the lead; (d) not tried:
stops or bands to cut the turnover of the hedge rotation, managed-futures funds as a sixth hedge (too young), currency
funds against each other, municipal and mortgage bond funds, sector pairs at 15:40.

## Entries of the kept ideas

### EA52: Inflation-linked or nominal Treasuries by commodity trend            status: interesting, small
- Group:        relative trend, bonds
- Thesis:       expected inflation follows commodity prices with a delay, so inflation-linked bonds beat nominal ones after commodities rise.
- Edge:         holders of nominal bonds who react to published inflation; weaker while central banks buy linkers. A one-day market
                reaction would remove it.
- Evidence:     no paper opened; the thesis is the agent's own. Knowledge base: nothing on inflation-linked bonds.
- Instruments:  TIP while DBC is above its 100-day average, else IEF; weekly decision, 6 switches a year, turnover 12.
- Data:         funds 2006-2021, crude spot from 2003.
- Screen:       V1 6.2%, SR 0.86, DD -9% against 4.8%, 0.66, -10% half and half, t 2.3; at 10 bp 0.76; thirds 1.15, 0.63, 0.72 against 0.90, 0.47,
                0.53. V2 crude as signal 5.8%, 0.77 against 0.57, t 2.5. V3 SCHP, SCHR, GSG from 2010 0.71 against 0.64, t 0.9.
- Neighbours:   other weekdays t 2.1 to 2.6, three days later t 2.3. Net of stocks and high yield +1.6% (t 2.5).
                2008 gave 9.7 of about 21 points; without it +0.8 (t 1.3), from 2009-07 +0.9 (t 1.4).
- Reading:      plausible cause, stable to timing, but it is the best of 21 ideas (chance alone gives a t of 2.3 there about one time in five or more), and 2008 carries it.
- Verdict:      interesting but not proven; at most a better bond leg (about one point a year on that leg).
- Next step:    the same rule on British linkers or US breakeven swaps before 2003; needs data.

### EA36: Style and hedge rotation            status: interesting (was candidate; see the sceptic's checks)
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
- Verdict:      first agent: candidate. Second agent: interesting, not a candidate (headline = best of 45 settings, level with 60/40, adds nothing to the two-part book).
- Next step:    pre-register this one rule, no grid. Question: does it beat 60/40 (SPY, TLT) and its own fixed-weight
                version in 2022-2026? Not blind: other tests of the desk read these funds in those years. Five years can
                show a large failure, not prove a Sharpe difference of 0.2; plan forward paper tracking with it.

### EA34: Growth or value by ratio trend            status: interesting, faded (was candidate; see the sceptic's checks)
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
- Verdict:      second agent: no candidate. Real in most countries until about 2005, small since; no test.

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

## Second agent (26 Dec 2026): written down before looking

All data end 2021-12-31, lag 1, 5 bp a side (10 bp beside), weekly on the last session unless said. EA26 is left alone.

**The sceptic's checks of EA36 and EA34** (no new form of the rule; everything counted):

- (a) on the same days: the rule; style switch with the hedges fixed; rotating hedges with the styles fixed at half each; own fixed
  weights; own *average* weights (known only afterwards; what is left over them is timing); 60/40; stocks. Alone: the switch
  against half and half, the rotating 40% against the five hedges held. Paired block bootstrap (63 days) of return and Sharpe.
- (b) regressions of the excess return on stocks, bonds, dollar, then plus gold and commodities, then plus the plain trend book
  (same funds at the fixed weights, each held only while its 12-month return beats bills, monthly).
- (c) 5 weekdays x hedge look-back 42, 63, 84 x style average 50, 100, 150: 45 cells in each set, shown as a spread.
- (d) `xa_trend`, `rb_core` and `pf_two_part_filter` 2008-2018 as recorded: correlation, alpha, and two fixed mixes (a third
  EA36 beside two thirds of the book; EA36 in place of the calm half).
- (e) the 100-day weekly switch, unchanged, on EFG/EFV, on every US growth/value fund pair of the store, on the value factor of
  Europe, Japan, Asia-Pacific and developed ex US (French, daily from 1990) and of every JKP country with 20 years. Reading
  fixed now: a method if the mean over regions outside the US is above zero with t of at least 2 and most of the US pairs
  are positive after 2000; a lucky pair if neither; otherwise "US long history only".

**New ideas** (V1 to V3 are the only variants allowed):

| Id | Idea | Who is on the other side | Fixed variants |
|---|---|---|---|
| EA39 | High yield or Treasuries by the slope of the curve | banks lend less when the curve is flat; holders of credit funds react late | V1 HYG while 10-year minus 3-month is above 1 point, else IEF; V2 HYG while the slope is above its 200-day average; long check V3 a Baa bond return computed from DBAA against the 10-year, V1 form, 1986 |
| EA40 | High yield or Treasuries by the trend of stocks | credit funds are priced off slow bond quotes, stocks move first | V1 HYG while SPY is above its 100-day average, else IEF; V2 the same with the computed Baa bond 1986 |
| EA41 | Hedged or unhedged foreign stocks by the interest gap | investors who avoid the hedge cost or never hedge | V1 five markets (Japan, Germany, Britain, Switzerland, Australia; local index 1999 to 2021): currency hedged while the US short rate is above the local one, else open; V2 Japan funds DXJ or EWJ, same rule plus the yen below its 100-day average |
| EA42 | Emerging bonds, local or dollar | investors who flee local currency late | V1 EMLC while the emerging-market dollar index is below its 100-day average, else EMB; V2 the same with IEF as the other leg |
| EA43 | Commodity funds by a carry proxy without futures | index investors who roll the front contract whatever it costs | carry = 63-day return of the front fund minus that of the 12-month fund (USO and USL, UNG and UNL) V1 hold the front fund when positive, else bills, half each; V2 broad: DBC while USO beats USL, else bills |
| EA44 | Countries by dividend yield | sellers of unloved markets | V1 best 4 of 18 country funds by 12-month distributions over price, monthly; V2 half the rank from 12-1 momentum |
| EA45 | US or foreign stocks by the ratio rule | slow flows between regions | V1 US market or developed ex US (French, 1990), 100-day weekly; V2 SPY or EFA |
| EA46 | Calmest sectors, weekly | investors who cannot borrow pay up for risky sectors | V1 the 3 calmest of 10 French industries by 63-day volatility, 1926; V2 the 3 calmest of 9 sector funds 1999 |
| EA47 | Sectors by the same calendar month | recurring flows | V1 best 10 of 49 industries by the mean relative return of that month in the past 20 years (at least 10), 1950 on; V2 best 3 of 9 sector funds (at least 8 years) |
| EA48 | Risky or calm industries by breadth | late reaction to a narrowing market | V1 the riskier half of 49 industries while more than half of the industries are above their 100-day average, else the calmer half, 1927; V2 cyclical or defensive sector funds by the same count |
| EA49 | Calm stocks as the calm half of a two-part book | as EA46 | V1 half momentum winners (French), half the 10 calmest of 49 industries, against half Treasuries, 1963; V2 half QQQ, half an equal mix of SDY, XLP, XLU, XLV from 2006 against half IEF; V3 the same with SPLV and USMV from 2011 |
| EA50 | Bond funds by relative strength | slow bond allocators | V1 best 2 of 7 (TLT, IEF, LQD, HYG, EMB, TIP, BIL) by 63 days, weekly, against the equal mix; V2 monthly |
| EA52 | Inflation bonds or nominal ones by commodity trend | breakevens follow commodities late | V1 TIP while DBC is above its 100-day average, else IEF |
| EA54 | Gold while real yields fall | holders who look at nominal yields | V1 GLD while the 10-year real yield is below its 100-day average, else bills; V2 else UUP |
| EA55 | Credit funds after forced selling | retail holders who sell bond funds after losses | V1 HYG, LQD, EMB, MUB, PFF: bought when the 20-day return against IEF is 2 standard deviations low, held 20 sessions, else IEF |
| EA57 | Currency funds by relative strength | central banks and hedgers | V1 best 2 of 7 (six currencies and the dollar) by 63 days, futures proxies 1973 on; V2 funds 2007 |
| EA61 | Growth or value by the direction of yields | the reason often given for EA34 | V1 large growth while the 10-year yield is below its 100-day average, else value (French, 1962); V2 IWF or IWD |

**The six interesting ideas:** the second looks go to EA29 (sleeve with little stock risk) and EA03 (return); see the entries.
EA29: 5 weekdays, look-back mix, the same rule on substitute funds (IWM or EFA, IEF, IAU, GSG, FXE and FXF short leg
replaced by UDN's counterpart is left out), against `xa_trend` and 60/40. (Run in the second round with the set written there.) EA03: averages 100 to 250 pooled, weekday
and delay, twelve foreign indices, against constant exposure of the same average size.

Second round of the second agent, fixed before looking (after the first looks at EA39 to EA61):

| Id | Idea | Fixed variants |
|---|---|---|
| EA52 checks | only idea of the round ahead in every third (t 2.3) | V2 crude oil spot (DCOILWTICO, usable the day after) as the signal, from 2003-12; V3 substitute funds SCHP and SCHR with GSG as the signal; weekday spread, three days later, and TIP minus IEF net of stocks and high yield |
| EA40 checks | is it the 2008 margin or stale bond quotes? | V3 mean of LQD and HYG against IEF; V1 from 2010; V2 three days later and by decade |
| EA65 | Sectors by dividend yield against their own past | V1 3 of 9 sector funds with the highest 12-month yield over its own 5-year mean, monthly, from 2004 |
| EA66 | Small or large stocks by credit spreads | V1 small (French, value weighted) while the Baa spread is below its 100-day average, else large, 1986; V2 IWM or SPY |
| EA67 | Banks or utilities by the direction of yields | V1 French banks while the 10-year yield is above its 100-day average, else utilities, 1962; V2 XLF or XLU |
| EA68 | Stocks after falling oil | V1 market while oil is down over 21 days, else bills, 1986, against constant exposure of the same size |
| EA29 second look | substitutes | five hedges and stocks on other instruments: funds EFA, IEF, IAU, GSG, UUP, BIL; long set 10-year futures, silver, energy-free commodities, single currencies; weekday spread; look-back mix 1, 3, 6, 12 months; the hedge rotation of EA36 on the same substitutes |
| EA03 second look | share of the 100, 150, 200, 250-day averages below the price, times 2 | French market 1927; twelve foreign indices; weekday spread; against a constant exposure of the same average size (the only fair yardstick for timing) |

Deviations from this plan, stated: the check "each single currency" ran for the hedge rotation (yen, franc), not for EA29; IWM was not
used; EA29 was compared with its equal mix, not again with `xa_trend`, because it had failed already. Added after the second round:
one hedge replaced at a time, EA52 without 2008, orders only on a change (`s19`).

Code of the second agent: `s14_sceptic` (a, b, c), `s15_books` (d), `s16_pairs` (e), `s17_new_ideas` (EA39 to EA61), `s18_second_looks`
(EA65 to EA68, EA52, EA40, EA29, EA03), `s19_last_checks`.
