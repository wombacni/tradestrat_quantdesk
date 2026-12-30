# Catalogue of the strategy search, 26 to 28 December 2026

State: 28 December 2026, end of the search. Everything here is **in-sample screening on development years** (stocks and funds to 2021, coins to 2024), except the formal tests marked as such.
Nothing is live. What follows from it: [`PORTFOLIO_PROPOSAL.md`](PORTFOLIO_PROPOSAL.md). Figures carry the name of the file they come from.

## Zusammenfassung auf Deutsch

Wir haben an diesem Wochenende rund 370 Ideen durchgerechnet und etwa 70 weitere nur aufgeschrieben, weil Daten fehlen oder schon das Lesen dagegen sprach.
Sie stammen aus 23 Bereichen: Aktien, Fonds, Kalenderregeln, Nachrichten, Tageshandel, Futures, Volatilität, Kryptowährungen, deutsche und europäische Werte und mehr.

1. **Keine einzige Strategie ist als Gewinnquelle bewiesen.** Es gibt nichts, das den Markt nachweislich schlägt.
2. **Eine Sache hält in fast allen Märkten, in denen wir sie geprüft haben: der Trendfilter.** Er verkauft Aktien, wenn der ganze Markt länger fällt, und kauft später zurück.
3. In 27 Ländern sank der größte Verlust damit im Mittel von 61 auf 35 bis 40 Prozent. Der Ertrag blieb etwa gleich.
4. Der Filter bringt also **weniger Verlust, nicht mehr Gewinn**. Seit 2013 hat er sogar Ertrag gekostet, und bei schnellen Einbrüchen wie 1987 und 2020 half er kaum.
5. Einige kleine Bausteine sind noch am Leben: der Januar bei kleineren Firmen in Europa, ruhige und gut verdienende kleine US-Firmen, eine Bremse für Bitcoin. Jeder bringt höchstens wenig.
6. Viele Ideen sahen beim ersten Blick gut aus und fielen beim zweiten. Darum stehen in der Tabelle beide Zahlen nebeneinander.
7. Beispiel: Aktien am Abend nach guten Zahlen kaufen sah nach 43 Basispunkten (0,43 Prozent) Gewinn je Handel aus. Mit echten Abendkursen blieben 3 übrig, also nichts.
8. Beispiel: Gewinner unter Europas kleineren Firmen lagen bis 2021 um 8,3 Punkte im Jahr vorn. In den bis dahin ungelesenen Jahren 2022 bis 2026 waren es 2,0 vor Kosten und nach Kosten nichts.
9. Tageshandel scheitert an den Kosten: Die Regeln verdienen meist 0 bis 5 Basispunkte und kosten 2 bis 16.
10. Bei Kryptowährungen findet der Computer eine echte Rangfolge der Münzen, aber die Depots daraus haben trotzdem Geld verloren.
11. Die Mustererkennung in Charts erkennt inzwischen, was du auch erkennst. Dass sich damit Geld verdienen lässt, ist nicht gezeigt.
12. **Was „nicht bewiesen" heißt:** Fünf Jahre Daten zeigen meist nur Vorteile ab 5 bis 10 Punkten im Jahr. Ein echter kleiner Vorteil von 1 bis 3 Punkten bleibt unsichtbar.
13. Von den gesperrten Jahren haben wir auf deine Anordnung zwei Teile geöffnet: Europas veröffentlichte Momentum-Portfolios und, am 28. Dezember, den Fonds kleiner europäischer Firmen mit Filter. Dort hat der Filter 2022 bis 2026 nicht geholfen (+2,2 % im Jahr statt +3,5 %, größter Verlust -31 % statt -33 %).

**So liest du die Tabelle:** „Erster Blick" ist die Zahl, die eine Idee interessant machte. „Letzter Blick" ist die Zahl nach der strengsten Prüfung. Es gilt immer die letzte.

## How to read the table

- **Figures.** "a%, -b%" = return a year and largest loss. "Points" = percentage points a year. "bp" = 0.01%, here per trade. "t" says how clearly a figure differs from chance: about 2 is the usual line for one idea looked at once; after hundreds of ideas it is far too low.
- **n/a** under "first look": the idea never showed a promising figure.
- **Looks** = rows in the area's trial log (sub-periods, checks and neighbours included).
- **Status**, one of: *holds as loss reduction*; *small building block*; *interesting, not proven*; *not confirmable with this data*; *tested and not shown*; *dropped*; and *measurement* where no strategy is meant. Where two files disagree the latest counts, and the row says "changed".
- **Can he do it:** *yes*; *EU funds* = with products listed in Europe, after checking with his broker; *paper* = paper account only; *no*.

# The table

## 1. Risk control and gates

| Id, name | Thesis | Edge and who pays | Tested on | First look | Last look | Status | Trades | Can he do it | Next step |
|---|---|---|---|---|---|---|---|---|---|
| `pf_turn_filter`, `pf_stagger`: turning-point filter in quarters | Leave stocks only if the index is down over 12 months and over the last month; four decision dates a month | Trend premium; holders who sell at the bottom | US winners 1928-2021, two desk books, regions, 27 countries; over 300 looks | 14.6%, -68% against 14.0%, -84% held; t 2.0, about 12% by luck after 15 variants (portfolio.md) | Quarters 14.5%, -62%. Abroad 9.5 log points less loss a fall (1.9 to 16.9), extra return +1.0 (-0.8 to 2.8), since June 2013 -1.8 (portfolio.md). Clean years 2016-21: cost 4.8 points, saved 2 points of loss (exits.md). **European small-company fund 2022 to Nov 2026: AGAINST** (europe_smallcap_filter) | **holds as loss reduction**; not supported on European small companies (28 Dec) | 5 to 7 filter sessions a year | yes | Plan waits for the owner's word |
| `pf_trend_out`, `pf_gates_abroad`: plain 10-month trend | Out while the index is under its own mean | as above | as above, plus 39 published country markets; about 190 looks | US winners 12.3%, -64% against 14.0%, -84% (portfolio.md) | 27 countries 9.3%, -35% against 9.3%, -61% held; 10.6 log points less loss a fall (2.5 to 18.3); since June 2013 -2.4 points a year (portfolio.md). European small-company fund 2022 to Nov 2026, beside, no verdict: +0.5%, -20% against +3.5%, -33% held (europe_smallcap_filter) | **holds as loss reduction** | 1 to 2 full switches a year | yes, EU funds | Choose by dose: protects more, holds less stock |
| `pf_gates_mix`: equal parts of the gates | Do not bet on one gate | none of its own | US 1961-2021, books, 27 and 39 countries; 486 looks | US index 10.8%, -31% against 10.6%, -55% | At the same exposure +0.8 points (t 0.9); abroad 9.8%, -35% (portfolio.md) | **holds as loss reduction** | 8 to 11 sessions a year | yes, EU funds | The honest default if no gate is to be chosen |
| `pf_lt05`: filter plus unemployment | A fall matters only if jobs turn too | trend premium with fewer false alarms | US 1961-2021; 12 countries to 1999; about 300 looks | 12.2%, -34%, +1.9 points at equal exposure (t 2.0) (portfolio.md) | Quarters +1.5 (t 1.6); 11 falls, four carry it. With own-country data 5.2 log points *less* protection a fall than the plain trend (portfolio.md) | interesting, not proven (changed: was a candidate) | once in 3.4 years | yes | Comparison line only |
| `pf_two_part_filter`, `pf_long_two_part`: half filtered momentum, half calm | A return part and a part that hardly falls | market, momentum, bond premia | 2008-2021; published data 1963-2021 | 10.5%, -17% against SPY 8.2%, -52% (2008-18) (portfolio.md) | T-bills as calm half 10.9%, -18%; 10-year Treasuries 12.7%, -14% (factors_futures.md). Expected growth above T-bills 2.3 with bills, SPY 5.4 (PORTFOLIO_DRAFT.md) | **holds as loss reduction** | about 16 to 19 orders a month | yes | Base of the proposal |
| Portfolio A of the first draft | Filtered momentum plus three small rules | mixed | 2008-2021 | 14.5%, -19% against SPY 11.8%, -51%; expected 4.0 points above T-bills (PORTFOLIO_DRAFT.md) | About 3.1 after two of its parts weakened (arithmetic in PORTFOLIO_PROPOSAL.md) | interesting, not proven; superseded | about 5 orders a week | yes, EU funds | See the proposal |
| Other books: rebuilt core book, five families, German form of B (`pf_core_rebuilt`, `pf_five_families`) | Mix momentum with the 15:40 reversal, premia, coins | known premia | 2017-21, 2008-18; about 30 looks | Core 18.0%, -18% against SPY 18.3%, -34%; five families 7.9%, -32% (portfolio.md) | No mix is shown to beat its best part: every interval includes zero (portfolio.md) | interesting, not proven | 22 to 60 orders a month | partly (15:40 needs paper) | none |
| Volatility sizing, own-loss rules, crash states (`pf_vol_size`, `pf_dd_rule`, `pf_crash_state`, `pf_lt03`, `pf_lt06`, `EA02`, `EA19`, `VO07`) | Hold less when it is wild or after losses | none found | 1926-2021, desk books; about 80 looks | n/a | No reliable gain over simply holding less: -3.6 to +2.4 points, no t above 1.4 (portfolio.md, etf_allocation.md) | dropped | | yes | none |
| `EM6`: European small-company fund with the filter | The same filter on smaller European companies | trend premium | Published European portfolios in euro, 2000-2021; 18 looks | 10.3%, -38% against 7.7%, -65% held (europe_momentum.md) | From 2010: 9.2%, -38% against 11.5%, -41%; -1.0 at equal exposure (t -0.7) (europe_momentum.md). **Real fund 2022 to Nov 2026: +2.2%, -31% against +3.5%, -33% held** (europe_smallcap_filter/RESULT.md) | **tested: AGAINST** (28 Dec) | 7 to 8 quarter orders a year | EU funds | Closed on small-company funds; proposal 3 holds them without it |
| `DE11`: MDAX fund behind the gates | the same on German mid caps | trend premium | 1997-2021; 6 looks | 9.5%, -31% against 9.1%, -64% held | Since August 2009 4.7 points a year behind holding (de_stocks.md) | **holds as loss reduction** | about 13 order days a year | EU funds | none |
| `RB01` to `RB06`: the gate or the books with borrowed money | Smaller loss leaves room for a loan | stock premium on more money | 1928-2021, 27 countries; 849 looks | Gated index at 1.5 times 11.2%, -73% against 9.5%, -84% (risk_budget.md) | Expected +0.3 to +0.9 points over the index; since 2013 -2.9 abroad; chance of losing half in ten years 22% to 28% against 1% to 2% unborrowed (risk_budget.md) | interesting, not proven (`RB01`); momentum, two-part and coin books dropped | 11 sessions a year | EU funds (2x fund, knowledge test) | No test can settle it |
| `BG06 v1`: breadth thrust as the way back in | A burst of rising stocks marks the turn earlier | early buyers | SPY 2001-2021, industries 1927-2021; 41 looks | 11.9%, -20% against 8.9%, -21% for the filter | Same rule on industries 1927-2000: +0.5 and +0.25 points, loss -63% and -62% (breadth_gates.md) | interesting, not proven | a few times a decade | EU funds | none |
| Second keys: breadth, new highs, credit, curve (`BG03` to `BG05`, `BG08`, `SW03`, `LT32`) | Another warning beside price | none found | US 1961-2021, 2001-2021; about 80 looks | n/a | 4.9% to 8.4% against 8.9% for the filter; credit and curve +0.1 and +0.5 points, inside chance (breadth_gates.md, literature_screens.md) | dropped | | | none |
| `ex_a` to `ex_f`: stops, trailing stops, time stops, replacing losers | Sell what falls | trends in single stocks | Books with dead names 2016-2021, industries 1928-2021; 734 looks | Best row +4.8 points (-0.9 to 11.2) on the ten-stock book | The same rule -2.9 on 20 stocks, -4.1 on mid caps. Mean of six stops 0.0 and -0.6 points at the same money held (exits.md) | dropped | 23 to 41 extra sales a year | yes | If he wants a stop: wide, once a day |
| `EA03`: fund with twice the daily move, only in an uptrend | Borrow only while the trend is up | trend premium with a loan | 1927-2021, 2006-2021, 12 indices; 25 looks | 15.2%, -68% against 9.7%, -84% (etf_allocation.md) | 12.9% to 14.3% by weekday, better than a constant loan in 8 of 12 countries; European fund 18.0%, -31% against 20.2%, -29% (etf_allocation.md, executable_eu.md) | interesting, not proven | about 6 a year | EU funds | Same premium as the filter: do not count twice |

## 2. Momentum

| Id, name | Thesis | Edge and who pays | Tested on | First look | Last look | Status | Trades | Can he do it | Next step |
|---|---|---|---|---|---|---|---|---|---|
| Ten-stock book (5 Nasdaq-100, 5 S&P 500) | What rose most in six months goes on | slow reaction; sellers of winners | 2005/07-2021, dead names from 2016 | Nasdaq five 27%, -52%; S&P five 16%, -67%. Extra over QQQ and the momentum factor 4.2% (t 0.9) (portfolio.md) | Clean years Aug 2016-21: 30.4%, -33%; the 20 best of the S&P 500 9.8%, -39% (exits.md). Published large winners 2010-21 +0.5 (t 0.2) (smid_weekly.md) | interesting, not proven: **its edge over the market is not secured** | about 15 orders a month | yes | Older years with dead companies |
| Other forms in US stocks (`US06`, `US14`, `US24`, `US32`, `SW11`) | Cleaner or safer momentum | as above | S&P 500 from 2005, small and mid caps 2017-21; about 30 looks | n/a | Residual -1.4, plain 40 names -4.0 (t -1.7) (us_stocks.md); 13 weeks +0.8 (t 0.4) (smid_weekly.md) | dropped | monthly | yes | none |
| `SW14 c`: winners among the smallest listed companies | News travels slowly there | early sellers | Russell 2000 outside the S&P 1500, 2017-21; published portfolios 1927-2021; over 150 looks | +8.1 points after costs (t 1.7) | Published since 2010: +2.9 before, +1.3 after costs, -0.3 at double costs (smid_weekly.md) | dropped (changed) | about 7 orders a week | yes | none |
| `EM1`: winners among Europe's smaller companies | the same in Europe | early sellers; dear trading keeps it alive | Published portfolios with dead companies 1990-2021; **one locked read** | +8.3 points before costs (t 4.4), +5.1 after costs for euro names (europe_momentum.md) | **2022 to October 2026: +2.0 (-4.4 to +8.4), p 0.27; after costs -1.1 and lower** (europe_momentum_oos/RESULT.md) | **tested and not shown** | 5 to 10 orders a month | a German broker | Closed as a share book |
| `DE01`: momentum in MDAX and SDAX | the same in Germany | as above | Published sorts only; no German share computed | Europe +5.2 (t 3.2), Germany long less short +8.2 (t 2.2), before costs (de_stocks.md) | The European read above did not confirm it | not confirmable with this data | monthly | German broker | Needs dead members' prices |
| `DE10`: DAX or MDAX, the stronger | Leadership lasts | slow flows | 1997-2021; 13 looks | +2.3 points (t 2.3) | Second half +0.4 at double costs; Britain +0.5, US +0.1 (de_stocks.md) | interesting, not proven | monthly check | EU funds | none |
| `EA34`: growth or value by the trend of their ratio | Style leadership lasts for years | slow allocators | 1926-2021, 41 countries, 19 fund pairs; 55 looks | 10.6% against 7.9% (t 2.6) in funds | Outside the US from 2005 +0.5 (t 0.7); large fund pairs lately +1.0 (t 1.1) (etf_allocation.md) | interesting, not proven (changed: was a candidate) | 4 a year | no European twins of that age | none |
| `EA36`, `EA12`, `EA21`, `EA29`: style and rotating hedges | Hold the hedge that works | slow allocators | 1979-2021, funds 2008-2021; about 340 looks | EA36 13.2%, -32%, Sharpe 0.76 | Middle of 45 settings 12.4%, 0.71; in funds not ahead of 60/40; EA29 on other markets 0.26 against 0.34 (etf_allocation.md) | interesting, not proven (changed: EA36 was a candidate); EA29 dropped | in 36% of weeks | paper | none |
| `ff_f1` to `ff_f4b`: momentum, timing and volatility sizing of factors | Factors that worked go on; size them by risk | slow money | US 1928-2021, 22 countries, funds; about 110 looks | Sizing by risk: Sharpe 2.27 against 1.31, long against short, before costs | Momentum 0.35 to 0.67 against 1.31 for holding all; funds 12.7% to 13.4% against 13.8%; the sized form cannot be held by him (factors_futures.md) | dropped | monthly | partly | none |

## 3. Stock selection

| Id, name | Thesis | Edge and who pays | Tested on | First look | Last look | Status | Trades | Can he do it | Next step |
|---|---|---|---|---|---|---|---|---|---|
| `US23 c`: calm small companies that earn cash | Neither property makes a story, so they are cheap | buyers of exciting shares | Small and mid caps 2017-21 with dead names; about 120 looks | +5.3 points on equal weight (t 1.5), alpha 9.6 (t 4.9) | Rebuilt: +3.1 (t 0.8), loss -35% like SPY's; expected 0 to 2 (us_stocks.md). July 2020 to 2021 -2.5 (t -0.4) (discovery.md) | **small building block**: a calmer way to own small companies, no extra return | 4 to 6 changes a month | yes, but needs a daily feed of filings | Paper only once the feed exists |
| `US39 b`: the same with the market sold short | Keeps only the calm part | as above | 2017-21; published data 1953-2017; 10 looks | 4.9%, -9%, correlation to SPY -0.33 | 64 earlier years: T-bills +1.3 (alpha t 4.0), -15% (SECOND_LOOKS.md) | **small building block**, a third of the first size | monthly | paper (needs short sales) | none |
| `US33 b`, `US02`, `US22`: other cash-profit sorts | Profit without over-investment | buyers of growth stories | Three sets, 2010-21 and 2017-21; about 25 looks | US33 b +2.6, +3.8, +4.2 (t 1.7, 1.1, 1.1) | Against cash profit alone +0.8, +2.1, +0.6 (t 0.6 at most) (us_stocks.md) | interesting, not proven | monthly | yes | none |
| `US12`, `US31`: research spending against price | Research is booked as a cost | readers of reported profit | the same; about 20 looks | +5.3 (t 3.1), +7.4, +8.4 | Against the same sectors +2.3 (t 1.8), +1.4 (t 0.4): mostly technology (us_stocks.md) | interesting, not proven; not blind (locked rows seen by mistake) | monthly | yes | none |
| `HO11 b`: stocks sold by funds that lose money | Forced sales are paid back | clients who leave funds | March 2020-2021; 13F 2016-21; 17 looks | +18.6 points (t 3.0) in 22 months | Cleaner measure, six years: +6.2 (t 1.2), loss -47% (SECOND_LOOKS.md) | interesting, not proven | four dates a year, about 350 orders | yes | none; **doubtful since 30 Dec 2026: the fund flows it read carry redemptions with the wrong sign (`sec_nport_holdings.md`)** |
| `HO01 b`, `HO08`: best ideas of concentrated managers | Their largest bets hold their knowledge | index-bound funds | 2016-21; 16 looks | +5.1 (t 1.5) | Without the five best names +1.6 (t 0.5); loss -45% (holdings.md) | interesting, not proven | four dates a year | yes | none |
| Discovery `R1` to `R4`: rules found by machine among 405 features | none named in advance | unknown | 2016-18, 2019 to June 2020, July 2020-2021; 1,680 looks | Second period +6.3 to +9.4 points after costs | **Final period -5.7 to +1.2** (discovery.md) | **tested and not shown** | weekly tranches, 130 to 170 names | too many names | none |
| About 35 further sorts from filings, insiders and holdings (`US01` to `US42`, `HO02` to `HO12`, `ev56`) | Value, payout, accruals, debt, insiders, crowding | various | the same sets; about 150 looks | n/a | Most at or below equal weight, e.g. fundamental momentum -3.5 (t -2.1) (us_stocks.md), stable owners -7.9 (t -2.8) (holdings.md) | dropped | monthly or quarterly | yes | none |

## 4. Events and news

| Id, name | Thesis | Edge and who pays | Tested on | First look | Last look | Status | Trades | Can he do it | Next step |
|---|---|---|---|---|---|---|---|---|---|
| `NC09 D`: buy the evening after good results, sell at 10:01 | Few trade in the evening, so prices lag | sellers in thin trade | S&P 1500, 2017-21; 26 looks and one check of quotes | +43 bp net (t 2.9) | With a real quote 34 bp (t 1.1), **3 bp after the spread (t 0.1)**; the 66 trades nobody quoted show 160 bp (news_clock.md) | dropped (changed by the quote check) | 4 to 5 a week | only by program | none |
| Avoid lists (`NC10`, `ev18`, `ev54`, `NC09 C`, and all together) | Do not buy bad news that still falls, late reporters, promoted or lottery stocks | hurried buyers | 2017-21; about 60 looks | `NC10` -34 bp in five sessions (t -2.3); late reporters -7.0 points (t -1.8) | On three stock books -0.4 points in the mean (t -0.1); the books hardly ever buy such names (SECOND_LOOKS.md) | dropped as a filter; a free reminder for purchases by hand | | yes | none |
| `ev06`: large stocks go on after results | Attention in very large names | late readers | 100 most traded, 2009-21; 11 looks | +135 bp in 20 sessions (t 1.8) | Other data 2009-15 +75 (t 2.1), 2016-21 +25 (t 0.6) (events.md) | interesting, not proven | about 45 a year | yes | Overlay question only |
| `ev15`: stocks added to the Nasdaq-100 in December | Index funds must buy | index funds | 66 additions 2008-21; 4 looks | +123 bp against QQQ (t 1.6) | not looked at again (events.md) | interesting, not proven | one week a year | yes | none |
| `ev38`: small companies in the last week of June | Index funds trade new lists at one close | index funds | 2004-21; 1984-2003 as check; 8 looks | +52 bp, +32 net (t 2.2) | Older years +114 (t 3.5), but other quarter ends then showed +47 too (events.md) | interesting, not proven | one trade a year | EU funds, long side only | none |
| Published patterns after publication (`ev57` Fed cycle, `ev55`, `ev58`) | Known calendar of news | sellers before news | 1994-2021; 8 looks | `ev57` in +10.0, out -2.6 bp a day (t 4.0) to 2016 | 2017-21: +0.8 in, +12.6 out (t -1.7) (events.md) | dropped | about 50 a year | yes | none |
| About 27 further events (splits, dividends, index deletions, news-day shapes, 8-K filings, peers) | News is taken in slowly | slow readers | 2016-21 with dead names; about 120 looks | n/a | No book beat its group with t 2 after costs (events.md); strong news days -17 to -99 bp (news_clock.md) | dropped | | yes | none |

## 5. Calendar

| Id, name | Thesis | Edge and who pays | Tested on | First look | Last look | Status | Trades | Can he do it | Next step |
|---|---|---|---|---|---|---|---|---|---|
| `ev20` with `ev17`, `ev35`: long Treasuries from the 30-year auction to month end | Dealers press prices before auctions; funds must buy at month end | the Treasury; index-bound funds | 2009-21; 29 looks for `ev20` | 12.2%, -13%, Sharpe 1.05 | 0.4 to 0.8 after counting looks (events.md). Auction half since 2015 not different from zero: 3.8% (-0.8 to 8.2) above bills; month-end half later 0.44, 0.13 at double costs (portfolio.md) | interesting, not proven (changed: was a candidate) | 2 orders a month | EU funds (one day later: 8.2% against 8.6%) (executable_eu.md) | No read |
| `ev25`: market or T-bills by the last earnings months | Investors carry earnings news too far | those who extrapolate | US 1937-2021; 47 countries 1996-2021; 34 looks | +2.2 points at equal exposure (t 2.8) | Abroad +1.0 (t 0.8), positive in 30 of 47; US since 2000 t 1.2 (SECOND_LOOKS.md, events.md) | interesting, not proven (changed: weakened) | about 5 switches a year | EU funds | Keep as a record, no read |
| `DE08`: January in smaller European companies | Year-end selling ends | December sellers | MDAX, 14 further countries 1987-2021; 34 looks | MDAX less DAX +142 bp (t 2.5) | 14 countries 2005-21 +149 (t 5.3), 2015-21 +80 (t 2.4); **a real fund collected about nothing from 2015 to 2021** (SECOND_LOOKS.md) | **small building block**, fading: 0 to 80 bp a year | two dates a year | EU funds | Fund prices first |
| `IN47`, `ev49`, `ev16`, `cf04`: month-end switch, winter, year-end losers | Rebalancing, holidays, tax sales | various | 1927-2021; about 13 looks | Winter +215 bp (t 1.4), 17 countries +445 (t 2.3); month end alpha 1.3% (t 1.6) | Winter 1927-92 +180 (t 1.1); year-end losers +145 (t 1.4) (events.md, intraday.md) | interesting, not proven | 1 to 12 a year | EU funds | none |
| About 17 fund calendars and the turn of the month (`ev36` to `ev53`, `SW10`) | Known flow dates | various | 1927-2021; about 60 looks | 9 of 50 looks had t 2; luck gives 2 or 3 | One survived older data (`ev38`). Turn of the month in the smallest companies +6.5 points to 1999, +0.2 since (smid_weekly.md) | dropped | | partly | none |

## 6. Intraday and day trading

| Id, name | Thesis | Edge and who pays | Tested on | First look | Last look | Status | Trades | Can he do it | Next step |
|---|---|---|---|---|---|---|---|---|---|
| `IN42`: breadth washout, buy the S&P 500 for 3 days | Broad selling in an uptrend is forced | forced sellers | 2001-21; industries 1927-2000, S&P members; about 90 looks | 3.5% a year at 9% invested, alpha 2.9 (t 3.0) (intraday.md) | **1927-2000 alpha -0.4 (t -0.7), 1950-75 -2.0 (t -2.8)** (breadth_gates.md); second agent -0.5 (t -1.0) (smid_weekly.md) | interesting, not proven (changed: lost its candidate mark; an effect of the years since 2001) | about 24 signal days a year | EU funds, not tested | none |
| `IN24`, `IN28`: buy the session after a fall while fear is high; and relatives `IN01`, `IN24s`, `IN26`, `IN35` | Frightened sellers overshoot | sellers who must | SPY, QQQ 2001-21; about 250 looks | 7.0%, alpha 4.9 (t 2.7) | It is the desk's 15:40 reversal book again: extra over that book 0.7 (t 0.4) (intraday.md); relatives live in 2020 | dropped as a new idea (changed: was a candidate) | about 36 sessions a year | paper | none |
| `IS01`: opening-range breakout in busy stocks | News takes longer than minutes | late buyers | S&P 1500 and Nasdaq-100, 2017-21; 42 looks | Sharpe 2.69 with the published fill and commission only (published: 2.81) | -5.9 bp a trade at the measured spread (t -4.2); three quarters of the gain gone after one minute (intraday_stocks.md) | dropped | about 16 orders in ten minutes | only by program | none |
| `IS02 C`, `P05 short`: stocks falling on bad results, sold short | First sellers are not the last | slow holders | 2017-21; about 19 looks | +26.6 bp before, 16.1 after costs (t 1.7); +21 (t 3.6) before the open | All of it in stocks already down 10%, where the short-sale rule blocks the fill; two thirds over by 9:36 (intraday_stocks.md, pressure.md) | interesting, not proven, not tradable as shown | about 300 a year | no | For a buyer: do not buy them that morning |
| `SW01 b`: washout counted on small stocks | as `IN42` | as `IN42` | 2016-21; 6 looks | +2.1 points (t 1.9) | 19 entries only (smid_weekly.md) | interesting, not proven | about 4 entries a year | EU funds | none |
| About 45 other rules within the day (gaps, midday, last half hour, news mornings, learned models) | Patterns of the clock | hurried traders | Funds and stocks 2016-21; about 260 looks | n/a | Funds 0 to 5 bp gross against 2 to 12 cost (intraday.md); stocks -9 to +13 against 6 to 16 (intraday_stocks.md) | dropped | daily | partly | none |

## 7. Pressure and flow

| Id, name | Thesis | Edge and who pays | Tested on | First look | Last look | Status | Trades | Can he do it | Next step |
|---|---|---|---|---|---|---|---|---|---|
| `P02`: jumps made by many small trades | A crowd is paid back | the crowd | S&P 1500, Russell, 2017-21; 14 looks | -55 bp, large trades +26 (t 1.2 each) | Other 533 stocks a day: -46 by trade, +40 by day (pressure.md) | dropped | about 200 a year | yes | none |
| `P04`, `SW13`: unusual volume attracts buyers | Attention | late buyers | 1,860 stocks, 2017-21; 9 looks | n/a | Wrong sign: -14 bp in 20 days (t -1.9) (pressure.md), -1.1 points before costs (smid_weekly.md) | dropped | weekly | yes | Heavy volume is no reason to buy |
| Trade size, guessed buying and selling, auctions, off-hours prices, futures positions (`P01`, `P03`, `P05` to `P12`, `LT35`) | Large orders leave a trace | impatient traders | 2017-21; about 50 looks | n/a | Trade size, guessed buying and auction share -5 to +17 bp before costs of 16; none of the others pays either (pressure.md); afternoon after a Treasury auction 8.6 bp, 62% of it 2021 (literature_screens.md) | dropped | weekly | yes | Needs quotes or order imbalances |
| Leaders and followers, one-week reversals, industry strength (`SW06` to `SW08`, `P09`, `NC08`) | Small firms react late | slow holders | Small and mid caps 2016-21; about 25 looks | best +3.7 points before costs (t 1.2) | Costs 14 points a year at weekly turnover (smid_weekly.md) | dropped | weekly | yes | none |

## 8. Funds across assets

| Id, name | Thesis | Edge and who pays | Tested on | First look | Last look | Status | Trades | Can he do it | Next step |
|---|---|---|---|---|---|---|---|---|---|
| `EA52`: inflation-linked or plain Treasuries by commodity trend | Inflation follows commodities late | holders of plain bonds | 2006-21; bonds outside the US; 14 looks | +1.5 points (t 2.3) | Outside the US +1.0 (t 1.2), without 2008 +0.3 (t 0.4) (SECOND_LOOKS.md) | dropped (changed: "as good as gone") | 6 a year | EU funds | none |
| `EA30`: three-times stock and bond funds together | Bonds soften the loan | nobody: a bet on falling yields | 2009-21; simulated 1962-2021; 2 looks | 39.2%, -44% | 16.0%, **-75%**, a loss against bills from 1962 to 1981 (etf_allocation.md) | interesting, dangerous; not proposed | quarterly | paper | none |
| About 50 other rotations, warnings and timing rules in funds (`EA01` to `EA68`, `CF24` to `CF27`, `BG07`) | Relative strength, seasons, credit, oil, put/call | various | 1926-2021; about 130 looks | n/a | Nearly all level with or behind the plain mix; the margin of many is the single year 2008 (etf_allocation.md) | dropped | | partly | none |

## 9. Volatility

| Id, name | Thesis | Edge and who pays | Tested on | First look | Last look | Status | Trades | Can he do it | Next step |
|---|---|---|---|---|---|---|---|---|---|
| `VO03` (`EA26`): crash cover while short-term fear is above longer-term fear | Falls go on after the curve turns | nobody; it is insurance | Funds 2011-21, a model 2006-10, **real futures 2006-21**; 86 looks | 14.0%, -21% against 12.2%, -28% for less stock (t 1.5); model +4.7 (t 2.6) (SECOND_LOOKS.md) | Real contracts **+0.4 points (-1.7 to 2.8, t 0.35)**; without 2008 and 2020 -1.1 (volatility.md) | dropped as a return source (changed); insurance at about its fair price | about 8 spells a year | paper | none |
| `VO08`: short volatility in the five days before settlement | Hedgers roll early | hedgers | 2011-21; 6 looks | 23.1%, -37% | Below SPY per unit of risk (0.84 against 1.00); the products that died are missing (volatility.md) | not confirmable with this data | monthly | paper | none |
| Selling volatility, and nine warnings from option prices (`VO01`, `VO02`, `VO04` to `VO07`, `VO09` to `VO11`) | Fear is overpaid, or warns | hedgers | 1990-2021; about 65 looks | n/a | Sharpe 0.58 to 0.90 against 1.00 for SPY; after a fear jump -24% a year (volatility.md) | dropped | | paper | none |

## 10. Futures

| Id, name | Thesis | Edge and who pays | Tested on | First look | Last look | Status | Trades | Can he do it | Next step |
|---|---|---|---|---|---|---|---|---|---|
| `ff_t2`: hold what the curve pays for | Hedgers pay | hedgers | 52 futures 1980-2021; about 100 looks | Sharpe 0.81 (2009-21) | 0.55 on random lists of markets; simply long stocks and bonds 1.36 (factors_futures.md) | dropped for him (changed: was interesting) | monthly | no, about 200,000 dollars | none |
| `ff_t1`, `ff_t3`: trend on futures, also as calm half | A market's own year goes on | hedgers, slow money | 1980-2021; about 60 looks | Sharpe 0.59 | 0.34 without 2014; published series 0.23; as calm half 12.9%, -19%, no better than the first draft's own calm half (14.5%, -19%) (factors_futures.md) | interesting, not proven: insurance | weekly or monthly | only through a fund | none |
| `ff_t4`: carry and trend in small contracts | the same for a private account | as above | 23 markets; about 150 looks | 0.92 on 52 markets | 0.30, 0.39, 0.73 with 25, 50, 100 thousand dollars; nothing earned 2016-21; 14% lost in one day in 1987 (50,000) (factors_futures.md) | dropped | about 50 rolls a year | broker with futures | none |

## 11. Closed-end funds

| Id, name | Thesis | Edge and who pays | Tested on | First look | Last look | Status | Trades | Can he do it | Next step |
|---|---|---|---|---|---|---|---|---|---|
| `cf01 c`: funds far below the value of what they hold | The gap closes, and each dollar pays more | private sellers who ignore the value | 313 living funds 2003-21; 542 dead ones missing; 15 looks | +2.7 points on the equal mix (t 4.4), +1.4 at double costs (closed_end_funds.md) | Among funds that look like the dead ones +3.3 (t 3.8); careful reader 1 to 2.5 (SECOND_LOOKS.md) | **not confirmable with this data** | about 17 changes a month | paper; real money probably blocked | Order preview; a record of all funds from now on |
| `cf05`, `cf12`: funds at a premium, new funds | Buyers overpay for payout and novelty | those buyers | the same; 6 looks | -7.4 points (t -3.3); -11.8 (t -3.7) | not looked at again (closed_end_funds.md) | not confirmable with this data; use as "do not buy" | | paper | none |
| `cf11`, `cf02`, `cf03`, `cf06`, `cf10`: value momentum, reversal, siblings, payout cuts, timing | various | various | the same; about 20 looks | `cf11` +3.5 (t 3.1) | 0.0 in 2016-21; weekly reversal -7.4 after costs (closed_end_funds.md) | dropped; `cf11` faded | | paper | none |

## 12. Crypto

| Id, name | Thesis | Edge and who pays | Tested on | First look | Last look | Status | Trades | Can he do it | Next step |
|---|---|---|---|---|---|---|---|---|---|
| `crypto_map` T1: coins only above their price of 28 days ago (**formal test**) | Coins trend | late buyers and sellers | All eligible coins 2018-24, dead ones in; 166 tests | Passes its plan: 24%, -35% against Bitcoin 30%, -81% | Extra over Bitcoin with its own trend 9 points, t 1.0; without March 2020 the pass falls (t 1.28) (CRYPTO_MAP.md) | **holds as loss reduction**; a narrow pass, no tier | three round trips a day, about 100 coins | not at small size | Paper beside a plain Bitcoin trend, on his word |
| `co09 b`: exposure falls with the book's own loss | Bear markets are long | late sellers | Bitcoin and Ether 2016-24; 56 looks and 32 more | 101%, -45% against 104%, -88% (t 3.3) | From ten later starts it meets his measure in 2; run again on resampled prices in 18% to 27% (crypto_other.md) | **holds as loss reduction** (changed: weaker than first shown) | about 26 to 35 small orders a year | yes | none |
| Nine breakout speeds on Bitcoin (`LT36` form) | Trend without choosing a length | as above | 2018-24; part of 40 looks | 31%, -45% against 30%, -81% | 40% of the money in Bitcoin, held: 18%, -45%. From ten later starts his measure is met in none (crypto_other.md) | **holds as loss reduction** | orders on about 80 days a year | yes | The best form for paper |
| Other brakes on coins (28-day trend on Bitcoin with volatility control, five largest coins, `co17`, `LT37`) | the same | as above | 2018-24; about 130 looks | Five largest with trend and volatility 30.27%, -38%: missed his measure by 0.05 points | From ten later starts 0 of 10 (crypto_other.md) | interesting, not proven; `LT37` dropped | 32 to 134 order days a year | yes | none |
| `co36 a`: weekend after a rising week | Private buyers have time at weekends | professional sellers | Bitcoin, Ether 2018-24; Bitcoin 2012-15, Ether, Litecoin; 18 looks | +97 bp, 76 net (t 3.3) | Against falling weeks t 1.6; earlier Bitcoin 20 bp, -1 net; expected about nothing after a retail fee (SECOND_LOOKS.md) | interesting, not proven (changed: weakened) | about 27 a year | yes | Only if he orders a read of 2025-26 |
| `crypto_models`: trees, networks, mix (**formal test**) | A machine ranks coins a day ahead | slower traders | 435 coins, tested 2022-24; 35 tests | +7 bp a day over like coins after costs: three pass | The books lost 11% to 14% a year, -73% to -79%; nothing at double costs (CRYPTO_MODELS.md). Best third of the 20 largest -0.4% a year; with a trend gate 16%, -58% against Bitcoin 26%, -67% (crypto_other.md) | ranking real before costs; **as a strategy tested and not shown** | half the book a day | no, costs | none |
| Funding, buyers among fallen coins, crowding (`crypto_map`, **formal test**) | Who is in a hurry, who is crowded | borrowers | as T1 | 20 finds before costs | Low funding +31 bp, others 2 to 14, a round trip costs 24 to 28 (CRYPTO_MAP.md) | **tested and not shown** (to pay) | daily | partly | none |
| `co01`, `co32`: spot long, future short | Borrowers pay | borrowers | 2020-24; 8 looks | 7.6 points above T-bills | 2022 to 2024: -1.1, -0.3, +2.8 (crypto_other.md) | dropped, blocked by access | daily look | no | none |
| `co10 a`, `co05 a`: coins while the Nasdaq rises; after option expiry | Risk appetite; hedging ends | various | 2016-21, 2016-24; 6 looks | t 1.6 and 1.3 | not looked at again (crypto_other.md) | interesting, not proven | | yes | none |
| About 18 further coin rules (hours, turn of month, new listings, basis warning, jumps) | Clock and flow | various | 2016-24; about 60 looks | n/a | Costs or no effect; a high futures basis was no warning (crypto_other.md) | dropped | | yes | none |

## 13. Chart patterns

| Id, name | Thesis | Edge and who pays | Tested on | First look | Last look | Status | Trades | Can he do it | Next step |
|---|---|---|---|---|---|---|---|---|---|
| `crypto_engine`: a network that sees patterns early (**formal test**) | Patterns show who pushes | late traders | Coins 2020-24; 52 price tests | n/a | **0 of 52 pass**; best picks -24 bp after costs (CRYPTO_ENGINE.md) | **tested and not shown** | | | The money line rests |
| Engine, second version: recognition only | A reader's checklist finds what a reader sees | no claim about money | 470 fresh charts, the owner's 240 marks | Clean to a strict reader 69%, first version 29% (STAGE1.md) | Owner: a real pattern in 86% of calls, right name in 79%. After changes the name is right in 86% (74 to 93) of the judged calls on the half kept aside, 77% before: "a hint, no proof" (MARKS1.md) | a **reading aid**; no money claim has passed | | on his computer | His second marking round |
| His belief: a strong move before a triangle decides its side | Continuation | late followers | Coins 2020-24, description only | n/a | 51.2% go on against 50.6% after pauses without a pattern. Strong, loud and down 56.1% against 46.9%; the mirror image 48.4% against 51.9% (CONTEXT.md) | not shown in general; his own example is a question for the plan | | | Frozen and run on 28 December (nine tests): no test in the set; after falls +10.7 points over pauses, p 0.037 alone, mostly bear flags (`results/crypto_engine2/CRYPTO_ENGINE2.md`) |

## 14. Execution and measurements

| Id, name | Question | Tested on | Result | Status |
|---|---|---|---|---|
| `N28`: waiting orders instead of market orders | Do they save the spread? | Two coin books, 2018-24; about 140 looks | 88% to 94% filled; what runs away costs more: -4.7 to -5.5 bp a side at equal fees (crypto_other.md) | dropped |
| European funds for the rules | Does the rule survive the swap? | 2008-21; 55 looks | Portfolio A 13.2% against 13.4%, same loss (PORTFOLIO_DRAFT.md); Treasury calendar 8.2% against 8.6% (executable_eu.md). Spreads not measured | measurement |
| `LT45`: the filter against live trend funds | Is the simulation flattering? | Three US funds 2015-21 | Simulation less fund +0.5, +0.9, -1.1 points a year; single years -7 to +10 (literature_screens.md) | measurement: no sign of it |
| `pf_lt08`, `co15`: on which day or hour to trade | Is there a better moment? | 2005-21, coins to 2024 | -4.4 to +1.1 points, inside luck (portfolio.md); coins 0.7 points a year (crypto_other.md) | dropped |
| `ff_f5`: what is left of published effects | How much survives publication? | 205 published signals to 2021 | Long less short keeps 44%; **the long side over the market keeps 26%**, 1.5 points a year before costs (factors_futures.md) | measurement |

# Area by area

"Computed" = distinct ideas with at least one logged figure (my count of the logs). "Looks" = rows in `scripts/research/search/<area>/trials.csv`.

| Area | Computed; looks | Main reason for the drops | The one lesson |
|---|---|---|---|
| `portfolio` | 22; 1,474 | Same result by simply holding less | A filter on the whole market is the only loss control with broad support |
| `etf_allocation` | 57; 559 | The margin was the year 2008 | Compare with a balanced mix and take the middle of the neighbouring settings |
| `events` | 50; 261 | No edge after costs in stocks one can trade | Single-stock events are used up without the text of the news |
| `intraday` | 45; 460 | 0 to 5 bp against 2 to 12 of cost | Every short dip rule on the index is the 15:40 reversal book again |
| `us_stocks` | 37; 361 | Level with the equal weight, or a technology lean | Calm, cash-earning companies lower risk; they do not add return |
| `crypto_other` (four passes) | 29; 601 | Costs, or plain trend in disguise | Good figures come from avoiding 2018 and 2022: two events |
| `literature` | 45 listed, none computed here | Effects fade after publication | More lists will not help; the open question is the filter outside the US |
| `literature_screens` | 5; 108 | A second key only keeps money in longer | No second key beats the plain trend filter |
| `executable_eu` | none new; 55 | n/a | US single stocks and most funds have a way; closing-minute rules do not |
| `de_stocks` | 8; 69 | Only surviving companies have prices | Without dead companies no German share can be tested |
| `closed_end_funds` | 9; 43 | Weekly trading dies on spreads | The discount itself is the steadiest sort, and the data cannot prove it |
| `factors_futures` (two passes) | 11; 413 | Holding everything did better | Carry was mostly long stocks and bonds in years of zero rates |
| `volatility` (two passes) | 11; 143 | Only less stock under another name | Test cover on real contracts: a model showed 446% in 2008, contracts 123% |
| `holdings` | 12; 64 | Inside chance, larger loss than the market | Reports come four times a year and 45 days late |
| `intraday_stocks` | 12; 98 | Spread in the first minutes | A famous result rests on the assumed fill |
| `breadth_gates` | 11; 170 | Says what the price filter says, later | Test a find on years before it was found |
| `smid_weekly` (two passes) | 16; 246 | Weekly turnover costs 14 points a year | Five years see little |
| `news_clock` | 10; 86 | Too late by 10:00; no quotes in the evening | The best trades sat where nobody was quoting |
| `pressure` | 12; 56 | Direction of trades is only a guess | The guess mostly repeats the price move |
| `risk_budget` | 6; 849 | Forward figures leave no gain for a loan | A lower loss at the same quality is no gain for a borrower |
| `discovery` | 1 procedure, 405 features; 1,962 | Nothing held in the third period | Two periods that agree prove little if the same companies lead in both |
| `europe_momentum` | 1 idea, 8 measurements; 128 | Costs, tax, then the locked years | A strong history (t 4.4) can shrink to a quarter |
| `exits` | 6 (18 rules); 734 | Same as holding less | A stop is a trigger, not a price |
| Second looks | 8 looks and one list; 60 | Weaker on other data | Four of eight weakened or went |

# What the search keeps finding

1. **Effects exist before costs and rarely after.** The coin models rank with 38 bp a day between best and worst (CRYPTO_MODELS.md) and their books lose money; one-week stock rules earn at best 3.7 points and cost 14 (smid_weekly.md).
2. **They sit where a private buyer cannot collect them:**
   - *on the short side:* earnings losers sold short 26.6 bp, winners bought about zero (intraday_stocks.md); more than half of the coin models' spread lies in the coins to avoid (CRYPTO_MODELS.md);
   - *in the first minute:* three quarters of the opening-range gain is gone one bar later (intraday_stocks.md);
   - *where nobody was quoting:* 160 bp without a quote, 34 with one (news_clock.md);
   - *in the smallest names:* Europe's smallest fifth +11.5 points before costs of 40 to 70 bp a side, the largest +1.5 (europe_momentum.md).
3. **Or they are the market in other clothes.** Futures carry 0.81 against 1.36 for simply holding stocks and bonds (factors_futures.md); a stock and bond switch whose timing adds nothing (events.md); research spending that is technology (us_stocks.md).
4. **Published effects fade.** The buyable long side kept 26% of its lead after publication, so about three quarters are gone. The long-short form kept 44% (factors_futures.md). Both are before costs.
5. **Five years are short-sighted.** The smallest effect a stock rule had to have was 3.5 to 17 points a year, mostly 5 to 10; a trend gate 14 to 16 (smid_weekly.md); the calm small-company book 6 (us_stocks.md). Realistic effects are 1 to 3. **"Dropped" therefore means "no usable sign", not "shown to be zero".**
6. **The first figure flatters.** `SW14 c` 8.1 to 1.3 points; `US23 c` 5.3 to 3.1 to -2.5; `VO03` 1.8 to 0.4; Europe's winners 8.3 to 2.0; `NC09 D` 43 to 3 bp.

## What repeatedly held: the trend filter as loss reduction

These are confirmations of a *smaller loss*, not of more return. **They are not fully independent:** world markets fall together, and the 27 national indices and the 39 country markets are one test seen twice (portfolio.md).

| Where | Held | With the filter | Source |
|---|---|---|---|
| US index 1961-2021, turning point | 10.6%, -55% | 10.6%, -32% | portfolio.md |
| US winners 1928-2021 | 14.0%, -84% | 14.5%, -62% | portfolio.md |
| 27 national indices, trend / turning point | 9.3%, -61% | 9.3%, -35% / 10.1%, -40% | portfolio.md |
| 39 country markets with dead companies | 8.7%, -73% | 10.2%, -43% / 10.8%, -52% | portfolio.md |
| the same without 2007-09, loss saved a fall | | 6.8 and 5.9 log points (27 indices), intervals above zero | portfolio.md |
| 48 US industries, five strongest, 1928-2021 | -84% | -69% at no cost in return | exits.md |
| European small companies 2000-2021, euro | 7.7%, -65% | 10.3%, -38% | europe_momentum.md |
| MDAX fund 1997-2021 | 9.1%, -64% | 9.5%, -31% (half of each rule) | de_stocks.md |
| Bitcoin 2018-24, plain 28-day trend | 30%, -81% | 39%, -68%; nine speeds 31%, -45% | crypto_other.md |
| Against real crash cover, SPY 2006-21 | 11.1%, -55% | filter 11.4%, -30%; cover 10.7%, -44% | volatility.md |
| With a loan of 1.5 times in 1973-74 | -66% | -29% | risk_budget.md |

**Where it failed**

- **European small-company fund from 2022, the one locked test of the filter.** +2.2% a year and -31% against +3.5% and -33% held; 2022 -23.8% against -22.1% (`europe_smallcap_filter/RESULT.md`).
- **Fast crashes.** October to December 1987 at 1.5 times -33% with, -35% without; in spring 2020 the gated loan lost 35% and missed the rebound (risk_budget.md). European small companies in 2020: -29% with, -27% without (europe_momentum.md).
- **2016 to 2021.** On the ten-stock book it cost 4.8 points a year and saved almost nothing (-31% against -33%) (exits.md).
- **Since June 2013** it trailed the same money held by 0.6 to 2.4 points a year abroad (portfolio.md); the MDAX form is 4.7 points a year behind holding since August 2009 (de_stocks.md).
- **An older test of the same signal with leverage** (`turning_point_lev`): its claim of a smaller loss failed in 5 of 10 series (portfolio.md, risk_budget.md).
- **On the Nasdaq book** there is no gain at the same exposure (portfolio.md). For Bitcoin, holding 40% of the money had the same loss of 45% (crypto_other.md).

# Counts

| | |
|---|---|
| Ideas computed | about 370 (my count of distinct ideas in the logs; a few appear in two areas) |
| Ideas listed but not computed | about 70 (literature, "needs data", dropped by arithmetic) |
| Looks logged | **9,000 rows** in 23 trial logs. Not 9,000 independent looks: checks, comparison lines, noise runs and repeated or void rows (200 in `discovery`) are included |
| Formal tests frozen and run this weekend | 4: `crypto_map` (166 tests), `crypto_engine` (52 on prices, 12 on shapes), `crypto_models` (35, plus 34 on its own finds), `europe_momentum_oos` (1 claim); on 28 December also `europe_smallcap_filter` (3 claims) |
| Passed their own plan | the 28-day coin trend (narrowly) and three coin models at 24 hours. No desk tier, no strategy proposed |
| Locked reads spent | **2:** Europe's published momentum portfolios, 58 months to October 2026; on 28 December the European small-company fund with the filter, to November 2026 (`europe_smallcap_filter`, AGAINST) |
| Locked data seen by mistake | the last rows of two published portfolio files (`US12`, `US31`); no decision used them (us_stocks.md) |
| Drafted, not frozen | `crypto_engine2`, stage 2 (ten tests) |

# What could not be tested, and why

| Idea or question | What is missing | Source |
|---|---|---|
| Does large-company momentum beat the market before 2016? | US stocks with dead companies, 1998 to 2015. The owner buys no data now | DATA_US_HISTORY.md |
| Momentum, low risk, dividends, index changes in MDAX and SDAX | Prices of 228 members that left; free float; reporting dates | de_stocks.md |
| Closed-end funds at a discount | 542 dead funds with price and value | closed_end_funds.md |
| Short volatility | The products that died in 2018 | volatility.md |
| The unemployment key in other countries after 1999 | First-printed figures; the OECD page refused automated reading | portfolio.md |
| Dividend payment days | Payment dates before the second quarter of 2020 | events.md |
| Cash mergers, odd-lot offers, spin-offs, buyback news | Deal terms and text of filings | events.md |
| Closing pressure, who was buyer and who seller in stocks | Order imbalances and quotes | pressure.md |
| Bad-news shorts with real fills | Quotes, options | intraday_stocks.md |
| Short interest as an avoid list | FINRA files | us_stocks.md |
| Token unlocks, stablecoin supply, chain activity, implied volatility of coins | Not in the store, or terms unclear | crypto_other.md, DATA_SCOUT.md |
| Headlines, wording of annual reports, text-based peers | Not in the store | literature.md |

# Data faults found on the way

| Fault | Effect | Recorded in |
|---|---|---|
| Five coins changed their unit after a halt; read as a price jump of up to a thousandfold | The first run of the map was repeated; one "gain" of 11,976% | CRYPTO_MAP.md |
| The minute archive holds *future* index members | Merely having bars "earned" 10 to 13 bp a month; no finished result needs a rerun | `docs/research/notes/minute_archive_hindsight.md` |
| Six former S&P 500 companies lose their minute bars when they move to smaller lists | What is left looks slightly too good, at most 0.3 points a year | the same note |
| Closing-auction volume looks counted twice, **inferred**: at least twice the official figure | Daily volume perhaps 10% too high | pressure.md |
| False falls in the US panel: WestRock -84% on 16 May 2016 (marked), TEGNA -78% on 1 June 2017 (**not marked**; the price fell 35%) | No book held them | exits.md |
| Five real days of 2019 and 2020 marked as doubtful for almost all stocks | Tests leave them out or override the flag | `docs/WORKPLAN.md`, smid_weekly.md |
| Daily store before 2016 mostly survivors: 53% of S&P 500 members priced in 2005, 73% in 2015 | All older stock figures are flattered by an unknown amount | breadth_gates.md |
| Closed-end data: living funds only | See `cf01 c` | closed_end_funds.md |
| Dead volatility products missing; fund prices of 16:00 and index values of 16:15 differ most on the days that matter | Two fifths of the cover's gap was one spell in February 2018 | volatility.md |
| German price set: 249 of 526 companies | Not usable for any result | de_stocks.md |
| Put/call ratios not as first published; corrected later | No clean timing test | breadth_gates.md |
| Unemployment of five countries without seasonal adjustment | The key was mostly the season | portfolio.md |
| 8-K times are the filing deadline, not the moment of the news | Only 3.4% of filings in the session show a reaction | news_clock.md |
| European fund prices without distributions before 2014, broken prints | Cut and marked | executable_eu.md |

# For the next reader

The latest word on each idea is the row above, not the header of its area file: `news_clock.md` still lists `NC09 D` as "interesting" in its table, `intraday.md` still calls `IN42` a candidate, `events.md` does so for `ev20` and `ev25`, `de_stocks.md` for `DE08`.
`docs/WORKPLAN.md` counts "about 300 ideas in nine areas, 3,455 looks": that was the state before the last day.
