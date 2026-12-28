# Area `europe_momentum`: winners among Europe's smaller companies

State: 27 Dec 2026, one agent. 8 measurements (EM1 to EM8), 128 rows in `scripts/research/search/europe_momentum/trials.csv` (23 marked `added`: checks made after the first tables).
The screen is **in-sample**; it read no return after 31 December 2021. Afterwards, on the owner's order, one pre-registered read of 2022 to 2026 (last section): **not shown**. The plan (`plan.yaml`) was fixed before the first return of this area. **No candidate.**
No company-level data was used: only published portfolios, which include dead companies.

## In plain words (read first)

1. **The effect is real as history.** Winners among companies of about one billion euros beat their own size group by 8.3 points a year from 2010 to 2021 (t 4.4), before cost. It is there in value and equal weights, and in euro.
2. **It is not two countries.** In a second data set from other authors, winners beat losers in all 13 countries from 2010 to 2021, clearest in Denmark, Switzerland, Norway, Finland and Germany.
3. **It has become weaker and leans on one year.** 2016 to 2021: +7.0 points, without 2020 only **+3.2 (t 1.2)**. One size step up (2.4 billion euros) it was +2.2 (t 0.8).
4. **Costs decide by country.** After cost, 2010 to 2021: euro-area names without purchase tax about +5, Switzerland and Nordics +3.5, **United Kingdom +1.5**, because its purchase tax alone takes 2 points a year.
5. **Tax takes about 1.7 points more** from a German private investor, because a share book realises its gains each year and a fund does not.
6. **The market filter halved the loss of 2000 to 2009 and did nothing useful since 2010.**
7. **No small-company momentum index fund was found.** The Europe momentum funds hold large companies, where the effect was +1.5 points (t 0.7).
8. **Verdict: do not build an own share book.** My honest expectation is -1 to +2 points a year after costs and -2 to +1 after tax.

## Table

| Id | Question | Status | Headline |
|---|---|---|---|
| EM1 | Winners less own size group, Europe | **not shown from 2022; share book closed** | fifth 2: +8.3 (t 4.4) 2010-21; +3.2 (t 1.2) 2016-21 without 2020 |
| EM2 | By country | done | 13 of 13 above zero 2010-21, long less short, t over 2 in five |
| EM3 | Do the two data sets agree? | done | correlation 0.96; country sorts earn 3.4 points less than the pan-European one |
| EM4 | Why Europe and not the US? | partly answered | no proof that the US lost it and Europe kept it; Europe was always about 5 points higher |
| EM5 | Net of costs and purchase taxes | done | +5.1, +3.5, +1.5 by country group; at high cost +3.5, +1.9, -0.1 |
| EM6 | Losses and the filter, in euro | screened | small fund with filter 2000-21: 10.3%, -38%; held 7.7%, -65%. From 2010 9.2%, -38% against 11.5%, -41% |
| EM7 | Tax | illustration | a share book needs 9.7% where a fund needs 8% |
| EM8 | What the unread years could show | done | 88% chance if the true gain is 8 points, 28% if it is 3 |

## 1. How solid is the published effect?

**The sets.** `ext/french`: built from Bloomberg data (file header), companies sorted across all of Europe each month by market value and by the return of months 12 to 2, in dollars. `ext/jkp`: CRSP and Compustat, sorted
inside each country, best less worst third, market value capped. **It has no size groups, and outside the US the store holds only long less short.** So "winners less own size group by country" cannot be computed today; the country
figures below include the losers' side.

**Winners less own size group, points a year before cost (t).** Value weights, dollars:

| Size fifth | Mean company, end 2021 | 1990-99 | 2000-09 | 2010-15 | 2016-21 | **2010-21** (95% range for 2 and 3 in the csv) |
|---|---|---|---|---|---|---|
| 1 (smallest) | EUR 0.1 bn | +21.2 (4.8) | +7.8 (2.2) | +13.5 (6.9) | +9.5 (5.1) | +11.5 (8.7) |
| **2** | **EUR 1.0 bn** | +14.6 (4.9) | +4.9 (1.4) | +9.6 (4.4) | +7.0 (2.2) | **+8.3 (4.4)** |
| 3 | EUR 2.4 bn | +12.0 (4.0) | +0.9 (0.2) | +8.3 (3.6) | +2.2 (0.8) | +5.2 (2.9) |
| 4 | EUR 5.8 bn | +8.0 (3.6) | +2.8 (0.7) | +7.3 (2.6) | +1.1 (0.4) | +4.2 (2.1) |
| 5 (largest) | EUR 36 bn | +5.6 (1.7) | -0.1 (0.0) | +2.1 (0.7) | +1.0 (0.3) | +1.5 (0.7) |

- **Equal weights agree:** fifth 2 +15.1, +5.1, +10.1, +7.3 and +8.7 (t 4.7) in the same columns. **Euro** (from 2000) differs by at most 0.2 points.
- **The gain is largest in small companies:** fifth 2 less fifth 5 is +6.7 (t 3.5) from 2010 to 2021.
- **By year, fifth 2:** 2000 -18, 2009 -19, **2020 +26**, 2018 -2; the other years from 2000 are above zero. Without 2020: 2010-21 +6.6 (t 3.9), 2016-21 +3.2 (t 1.2, range -2.1 to +8.0). Fifth 3 for 2016-21 without 2020: +1.5 (t 0.5).
- Worst stretch behind the own group since 2000: 26% (fifth 2), 39% (fifth 3).

**Can he trade these companies?** Yes. The size limits are the 3rd, 7th, 13th and 25th percentile of Europe's total market value (search summary of the data library page), not equal numbers of companies. Fifth 2 held 600 companies at the
end of 2021, 183 of them winners, of about EUR 0.6 to 1.6 bn (my estimate from the mean sizes): the SDAX and lower MDAX. Fifth 1 (3,700 companies, EUR 0.1 bn) is where costs of 40 to 70 bp a side rule.

**By country, best less worst third (long less short, `ext/jkp`), points a year (t):**

| | 1990-99 | 2000-09 | 2010-15 | 2016-21 | **2010-21** | Long side only, **estimate** |
|---|---|---|---|---|---|---|
| Germany | +7.6 (2.1) | +12.7 (1.7) | +12.1 (2.9) | +2.8 (0.6) | **+7.4 (2.3)** | +3.3 |
| United Kingdom | +14.2 (2.6) | +5.3 (0.7) | +13.9 (3.3) | -0.1 (0.0) | +6.9 (1.8) | +3.1 |
| France | +6.1 (1.5) | +2.7 (0.4) | +6.8 (1.5) | +3.4 (0.6) | +5.1 (1.4) | +2.3 |
| Switzerland | +9.4 (2.0) | +8.4 (1.1) | +11.4 (2.7) | +5.2 (1.1) | **+8.3 (2.5)** | +3.7 |
| Italy | +11.2 (2.3) | +5.0 (0.8) | +10.7 (1.6) | +5.3 (0.7) | +8.0 (1.6) | +3.5 |
| Netherlands | +11.8 (2.0) | +0.5 (0.1) | +4.0 (0.7) | +3.7 (0.5) | +3.8 (0.8) | +1.7 |
| Spain | +7.4 (1.2) | +4.6 (0.8) | +13.5 (2.0) | +4.0 (0.5) | +8.7 (1.6) | +3.9 |
| Nordics (mean of four) | +8.5 (1.6) | +7.6 (1.3) | +14.5 (3.9) | +7.4 (1.8) | **+11.0 (4.0)** | +4.8 |
| All 13, by number of stocks | +10.8 (2.7) | +6.3 (1.0) | +11.5 (3.3) | +3.2 (0.7) | +7.3 (2.5) | +3.2 |

- 2010-21 inside the Nordics: Denmark +17.0 (4.5), Norway +10.8 (2.3), Finland +10.3 (2.5), Sweden +5.7 (1.8). Belgium +3.8, Austria +3.7. In local currency no 2010-21 figure changes by more than 0.7.
- The last column multiplies the spread by 0.44, the winners' share of it in the French fifths 2 to 4 in those years. It is an estimate for all sizes together, not a measurement.
- In 2016-21 only Denmark (t 2.2) stands out; no other country has a t of 2.

**Do they agree?** In the month-to-month path yes (correlation 0.84 before 2000, 0.94 to 0.98 since). In size no: the country sorts earned 3.4 points less a year than the published European factor in 2010-21 (t -3.8). For the US the same comparison
differs by only 0.6 (t -0.6), so the gap is probably not design alone: **part of the European gain seems to be a bet on countries and currencies**, which a book of German or euro names would not collect. Not proven; the small halves are also cut differently.

**Why Europe and not the US?**

| Reason | Predicts | Found |
|---|---|---|
| High costs protect it | stronger in small companies | yes: fifth 2 less fifth 5 +6.7 (t 3.5) |
| | stronger in small, less covered markets (Belgium, Austria, Denmark, Finland, Norway) | sign right, +2.4 (t 1.1): not proven. Analysts: 8.5 a company in large centres, 5.6 in small ones (Oxera 2020) |
| Few quantitative funds, so no decay | no fall in Europe, a fall in the US | **not supported.** Fifth 2 from 1990-2009 to 2010-21: Europe -1.3 (t -0.4), US -1.7 (t -0.5). Europe led the US by 5.0 points (t 2.3) before 2010 and 5.4 (t 2.4) after |
| Bets on countries and currencies | weaker inside countries | consistent, see above |

Published: Jacobs and Mueller (39 markets, 241 effects to 2015; their slides read) find a reliable fall after publication only in the US, partly explained by barriers between countries. If costs protect the effect, he pays those costs too.

## 2. Costs

**Measured, by others** (PDFs opened and read as text or picture; "S" = search summary only):

| Source | What | Figure, basis points |
|---|---|---|
| [Oxera for the EU Commission, 2020](https://www.oxera.com/wp-content/uploads/2020/11/Oxera-study-Primary-and-Secondary-Markets-in-the-EU-Final-Report-EN-1.pdf), Figure A9.7, institutional orders | full bid-ask spread, EU | EUR 0.5 to 5 bn: 47 (2009), about 24 (2010-16), 18.5 (2019). **EUR 0.2 to 0.5 bn: 151, about 95, 84.** Under 0.2 bn: 290, about 150, 139 |
| the same | small against large financial centres, all sizes, 2019 | 14.0 against 6.8 |
| [Oxera, UK, 2024](https://www.oxera.com/wp-content/uploads/2024/10/Oxera-report-on-UK-equity-market-October-2024.pdf), Figure 2.10 | FTSE 250, plain average, full spread, read off the chart | about 20 to 30 (2018-19), 80 (March 2020), 20 to 25 (2021), **about 45 to 50 (end 2023)** |
| [Klar and van den Bongard, 2008](https://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2008-Athens/papers/Klar.pdf), Table 1 | **half** spread, Xetra 2003-06 | quoted MDAX 19, SDAX 60; **actually paid 12 and 44** |
| [Euronext, 2020](https://www.euronext.com/en/media/4008/download) | full spread, smallest Belgian mid caps | almost 40 |
| [Hagstroemer, SNS 2025](https://www.sns.se/en/articles/sns-research-brief-112-liquidity-in-the-swedish-stock-market-an-international-perspective/) | Sweden against Europe, 2010-24 | lower spreads in every size but the largest; no figures on the page |
| [Brogaard and others, 2025](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5782262) (S) | European small caps | more than twice the US spread |

**Not found:** a table of small-company spreads by country, and any MDAX or SDAX figure after 2006 (Deutsche Boerse shows only daily lists). The same spread is therefore used for all countries. The Oxera figures weigh by orders and favour the easier names.

**Used, one side:** half spread 24 bp in fifth 2 and 11 in fifth 3 (Oxera, interpolated by size); "high" 45 and 20. Order fee 15 bp and currency conversion 20 bp are **assumptions**. Turnover 4.0 (fifth 2) and 3.85 (fifth 3) times a year, measured by `smid_weekly` on US stocks.

**Purchase taxes** (read by a helper on 27 Dec 2026; sources marked S are search summaries):

| Country | Rate on purchases | Hits fifth 2 (about EUR 1 bn)? |
|---|---|---|
| [United Kingdom](https://www.gov.uk/tax-buy-shares) | 0.5%, no size limit; AIM exempt (S) | **yes, always** |
| [France](https://www.legifiscal.fr/actualites-fiscales/4794-taxe-transactions-financieres-liste-societes-concernees-1er-decembre-2026.html) | 0.4% since April 2025, above EUR 1 bn | only the larger half |
| [Italy](https://en.ilsole24ore.com/art/the-first-doubling-of-the-tobin-tax-has-made-it-more-predictable-now-the-budget-bill-doubles-it-again-AJCZFOfC) | 0.2% on exchange, **0.4% from 2027 if the Senate agrees**; exempt under EUR 0.5 bn (S) | yes |
| [Spain](https://sede.agenciatributaria.gob.es/Sede/en_gb/declaraciones-informativas-otros-impuestos-tasas/impuesto-sobre-transacciones-financieras.html) | 0.2%, above EUR 1 bn | the larger half |
| [Ireland](https://www.revenue.ie/en/property/stamp-duty/shares-stocks-marketable-securities/market-capitalisation-exemption.aspx) | 1%; under EUR 1 bn exempt from 2026 if notified | sometimes |
| Germany, Netherlands, Austria, Portugal, Sweden, Norway, Denmark | [none](https://taxfoundation.org/data/all/eu/financial-transaction-taxes-europe/) | no |
| Switzerland | 0.15% only through a Swiss dealer | normally not (S, to be checked) |

**What is left over the own size group, points a year.** Gross figure of all Europe with each group's costs, because the long side by country is not in the store. Cost in brackets:

| | Fifth 2, 2010-21 (gross 8.3) | at high cost | Fifth 2, 2016-21 (7.0) | Fifth 3, 2010-21 (5.2) | Fifth 3, 2016-21 (2.2) |
|---|---|---|---|---|---|
| **Euro area, names without tax** | **+5.1** (3.1) | +3.5 | +3.8 | +3.2 (2.0) | +0.2 |
| **United Kingdom** | **+1.5** (6.7) | -0.1 | +0.2 | -0.2 (5.5) | -3.3 |
| **Switzerland; Nordics** | **+3.5** (4.7) | +1.9 | +2.2 | +1.7 (3.5) | -1.4 |
| Taxed French names | +3.5 (4.7) | +1.9 | +2.2 | +1.7 (3.5) | -1.4 |

- Standard error of these figures 1.8 to 3.2 points. **Without 2020 the euro names of fifth 2 kept nothing in 2016-21** (3.2 gross, 3.1 cost). "Below zero at double cost" from the earlier pass is too harsh for euro names and right for Britain.
- With the country-sort estimate (+3.2 long side for all sizes) instead of 8.3 the euro names keep about zero.
- **The order fee depends on the account.** With 30 names, an order fee of EUR 5 is 60 bp at 25,000 euros, 30 at 50,000 and 15 at 100,000; EUR 1 is 12, 6 and 3. Each 10 bp cost 0.8 points a year.
- **Slower form: not computed**, the published portfolios do not allow it. US literature ([Novy-Marx and Velikov](https://mysimon.rochester.edu/novy-marx/research/ToAatTC.pdf), read): buying the best tenth and holding until a stock leaves the best fifth cuts momentum's
  turnover from 34.5% to 18.8% a month and the gross return from 1.33% to 1.20%. If that carried over: euro names +5.7, Nordics and Switzerland +4.8, Britain +3.7 (2010-21, fifth 2). A saving of 0.6 to 2.2 points, largest where trading is dear.

**Tax (illustration, no advice).** Gains on shares are taxed at 26.375%; 30% of an equity fund's income is exempt ([tax office page](https://www.finanzamt.nrw.de/steuerinfos/privatpersonen/einkuenfte-aus-kapitalvermoegen/ertraege-aus-investmentfonds), S). A fund earning 8% for 20 years
keeps 7.2% after tax. A book that is turned over four times a year pays every year and must earn 9.7% for the same: **1.7 points more**. Left out: the yearly advance tax on funds (makes the gap a little smaller), the saver's allowance, foreign tax on dividends.

## 3. Losses, and the filter on Europe

Euro, after cost, daily; the winners at 60 bp a side before 2010 and 39 since. Filter: turning point in quarters (`pf_stagger` S1), unchanged, on the published European market. Funds pay 0.3% (small) and 0.1% (market) a year.

| | 2000-2021: a year, largest loss | 2010-2021 |
|---|---|---|
| Small winners (fifth 2) | 11.8%, -57% | 18.6%, -41% |
| **Small winners with filter** | **12.7%, -39%** | 14.9%, -39% |
| Small-company fund | 7.7%, -65% | 11.5%, -41% |
| **Small-company fund with filter** | **10.3%, -38%** | 9.2%, -38% |
| European market | 4.7%, -57% | 9.1%, -36% |
| European market with filter | 6.9%, -34% | 6.6%, -34% |
| Fifth 3 winners, with filter | 8.2%, -56%; 9.2%, -46% | 12.9%, -45%; 10.0%, -42% |

| Fall | Winners / filtered | Small fund / filtered | Market / filtered |
|---|---|---|---|
| March 2000 to March 2003 | -45 / -24% | -45 / **-2%** | -49 / -12% |
| June 2007 to March 2009 | -55 / -28% | -61 / -32% | -53 / -23% |
| Rebound, April to September 2009 | +30 / +13% | +63 / +30% | +40 / +18% |
| May to September 2011 | -22 / -19% | -24 / -19% | -20 / -16% |
| February and March 2020 | -25 / -28% | -27 / -29% | -22 / -25% |

- **Without a filter the winners fall like everything else** and miss half of the rebound.
- **Filter against the same money held at its average share:** small fund +3.4 points a year for 2000-21 (t 1.7), **-1.0 since 2010** (t -0.7); winners +2.5 (1.5) and -1.4 (-0.9). Two long falls carry it; in 2011 and 2020 it was too slow.
- **The owner's measure** (return of holding, at most two thirds of its loss): against the small-company fund it is met by both filtered fifth 2 books for 2000-21; against the market only by the filtered market itself (the small fund misses by a hair, -38.5% against -38.3%). **From 2010 nothing meets it.**
- The settings come from US data, so Europe is out of sample for them. It is not unseen: `portfolio` and `smid_weekly` had read Europe behind this filter, and world markets fall together.
- These daily portfolios are re-sorted daily. In fifth 2 they show 1.1 to 1.6 points a year more than the monthly ones after the same cost (monthly: 11.1% and 17.7%), in fifth 3 less. Trust the monthly gap of section 2.

## 4. Can it be done?

**(a) Funds** (R = page read by the helper or me, J = [justETF](https://www.justetf.com) profile, not the issuer). Sale in Germany was not checked fund by fund:

| Fund | ISIN | Holds | Charge |
|---|---|---|---|
| [iShares Edge MSCI Europe Momentum](https://www.ishares.com/uk/professional/en/products/272019/ishares-msci-europe-momentum-factor-ucits-etf) | IE00BQN1K786 | about 123 **large** companies; [index average USD 50 bn](https://www.msci.com/indexes/index/703764/msci-europe-momentum-index) (R; fund page S) | 0.25% |
| Amundi MSCI Europe Momentum | LU1681041460 | the same index (J) | 0.23% |
| [Chahine (Digital Stars) Europe Smaller Companies](https://www.irivest.com/en/gestion-action/chahine-funds-equity-europe-smaller-companies), active | LU1506569588 | purely quantitative, from EUR 50 M up (R); price and earnings momentum, EUR 23 M in the fund, thus small | 1.82% running, 5% entry (onvista, R) |
| Xtrackers MSCI Europe Small Cap | LU0322253906 | about 840 companies, [average EUR 1.7 bn, median 1.1 bn](https://www.msci.com/documents/10199/d4ed5888-098f-4063-8674-0a2168e1461c) (R) | 0.30% (J) |
| SPDR MSCI Europe Small Cap | IE00BKWQ0M75 | the same index (J) | 0.30% |
| iShares STOXX Europe Small 200; iShares MSCI EMU Small Cap | DE000A0D8QZ7; IE00B3VWMM18 | 200; 378 (J) | 0.20%; 0.58% |
| iShares MDAX; Amundi SDAX | DE0005933923; LU2611732475 | 50; 70 (J) | 0.51%; 0.70% |

- **No small or mid-cap momentum index fund was found**, only that one tiny active fund. Its charge is 1.5 points above the index fund. The momentum funds sit in fifth 5: +1.5 points (t 0.7) before cost.
- **The simple version** is Xtrackers or SPDR Europe Small Cap plus the filter: about seven to eight quarter-size orders a year. It is a form of insurance: good in 2000-03 and 2008, 2.3 points a year behind holding since 2010.

**(b) An own book** needs members as known on the day, prices with dead companies, dividends, free float.
- In the store: `ext/intl_stocks` = FTSE 100, DAX, CAC 40 and two non-European indices, 580 series from 2006, **survivors only and large companies: useless here**. `ext/de_midcaps` = good MDAX and SDAX membership, prices for 249 of 526 companies; its sheet forbids counting results, so nothing was run.
- **For later, not a request.** Cheapest candidate that might suffice: [Portfolio123](https://www.portfolio123.com/fund.jsp) with its Europe data, "20 years" (R); about USD 84 to 116 a month plus 40% for Europe (S, third parties); says it keeps delisted stocks, not said for Europe. **Ask its support for the start year
  and dead European names before paying.** [EODHD](https://eodhd.com/pricing), EUR 20 a month (R): dead names sold, but sources disagree on depth (from 2000, S; the desk's scout: six to seven years, S). Norgate has no Europe (R). Compustat, LSEG and Bloomberg are for institutions.
- **Free and closer at hand:** the authors of `ext/jkp` offer the portfolios of each country (best, middle, worst third; listed in the store's `availability.json`, not downloaded). They would replace the estimated column of section 1 by a measurement. Needs the lead's yes.

**(c) A forward paper record without buying data: possible, but it proves nothing about the edge.**
- Members today are public: MDAX 50 and SDAX 70 (STOXX, quarterly), [FTSE 250](https://www.londonstockexchange.com/indices/ftse-250/constituents/table), [CAC Mid 60](https://live.euronext.com/en/product/indices/QS0010989117-XPAR/market-information), [FTSE Italia Mid Cap](https://borsaitaliana.it/borsa/azioni/mid-cap/lista.html),
  or the holdings of a small-cap fund. **The terms for reuse of these lists were not read** (the desk's scout found the STOXX terms strict). Lists must be saved each quarter, and names that vanish kept to their last price.
- The owner, monthly: rank about 250 euro-area names by 12-month return without the last month, hold 30, sell what leaves the best 40%, perhaps 5 to 10 orders.
- With 30 names and a tracking error of 10% a year (assumed), a true gain of 3 points needs **about 44 years** for a t of 2. A record of one or two years only shows real spreads and effort.

## 5. Verdict

Rule fixed before looking: in fifths 2 **and** 3, 2010-21 **and** 2016-21, gross t above 2, net above +2 points and not below zero at high cost, and momentum in two thirds of the countries.

| Condition (euro names) | Fifth 2 | Fifth 3 |
|---|---|---|
| Gross t above 2 | 4.4 and 2.2: holds | 2.9 and **0.8: fails** |
| Net above +2 points | +5.1 and +3.8: holds | +3.2 and **+0.2: fails** |
| Not below zero at high cost | +3.5 and +2.2: holds | +2.5 and **-0.5: fails** |
| Countries above zero | 13 of 13; 12 of 13 since 2016 | |

- **An own share book: no.** The effect lives in the smallest companies he could reasonably trade, 2020 made the recent record, part of it is probably country choice, and tax takes 1.7 points.
- **Expectation (a judgement):** 4 to 5 points before cost in euro names (between 8.3 and the 2.4 to 3.2 of the harder readings), less 2 to 4 for costs: **-1 to +2 a year, after tax -2 to +1**, with 20% to 40% behind the group at some time.
- **Funds:** a momentum fund on large companies has no measured edge here. The small-company fund with filter is insurance, not a gain. Neither is a candidate.
- **Forward paper book:** only if he wants to see the practice. **Data purchase:** not worth it for this alone.
- **What a pre-registered test could be:** the published winners less their own group, fifths 2 and 3 together, January 2022 to October 2026 (58 months, already in the store, unread by me). One question: above zero before cost? Error 2.8 points: a true 8 points pass (t 1.65) with 88%, 5 points with 55%, 3 points with 28%.
  It costs nothing but uses up the read, and a pass would still not show a gain after cost and tax. **Do it only as the gate before any purchase of European prices.** The lead decides.

### EM1: small European winners            status: read once for 2022 to 2026, not shown; share-book form closed
- Group:        momentum
- Thesis, edge: news on little-followed companies spreads slowly; early sellers pay. It stays because trading is dear, so little is left. Ends in rebounds (2009: -19) and if spreads fall.
- Evidence:     sections 1 to 3; `DE01`, `SW14`; knowledge base `idea_hr_europe_momentum`, `search_de_stocks`.
- Instruments:  30 euro-area names of EUR 0.6 to 2.5 bn, monthly, at a German broker; EUR 50,000 or more because of fees. Not at Alpaca.
- Data:         `ext/french`, `ext/jkp`, to 2021. Missing: single stocks with dead names; long sides by country.
- Next step:    none; the gate above was run on 27 December 2026 (last section).

## Method, limits, mistakes

- Files: `common.py`, `effect.py` (EM1 to EM4), `losses.py` (EM5 to EM7), `added.py` (checks after the first tables), `effect.csv`, `net.csv`. t and ranges: month blocks of 1 and 3, the wider; points = monthly mean x 12. Fifth 2 for 2010-21 equals the figure of `smid_weekly` (+8.3, t 4.4): same data, no second proof.
- About 250 single figures were read, so t values near 2 mean little. The long history was already known to two agents: **nothing here is an independent confirmation**.
- French portfolios trade at the close at which they are formed, but the sort ignores the last month, so one day's delay matters little (not measured). Look-ahead check of the filter passed on three dates.
- Turnover is from US stocks, spreads from institutional orders, fee and currency are assumptions. Spread figures for 2022 and 2023 were read; they are costs, not returns.
- The first start stopped on punctuation in `plan.yaml` before any figure; two lines were reworded without changing their content. A thesis with German spread data (TU Muenchen) refused automated reading and was left alone.
- Not rebuilt by a second person.

## The one read of 2022 to 2026 (27 December 2026)

Pre-registered as `europe_momentum_oos` (`next-level/prereg/europe_momentum_oos.md`), ordered by the owner, run once by the lead on the 58 months January 2022 to October 2026. It differs from the
idea in "What a pre-registered test could be" above: one claim, on the second size fifth alone, with a pass at one-sided p below 0.05.

- **The claim:** winners of the second size fifth, value weights, less their own size group, before costs: **+2.0 points a year** (95% range -4.4 to +8.4, one-sided p 0.270). The range still contains the 8.3 points of 2010 to 2021.
- **Secondary, no pass rule:** the third fifth +3.9 (p 0.132); the second fifth in equal weights +2.1 (p 0.245); the published long-short momentum factor +7.9 (p 0.042).
- **By year:** 2022 +3.5, 2023 -5.4, 2024 +4.0, 2025 +3.1, 2026 (ten months) +4.5.
- **After the plan's assumed costs** (arithmetic on the gross figure) the second fifth is negative in every country group, at central and at high cost.
- **Power, stated before the read:** 26%, 54% and 87% chance of a pass at a true 3, 5 and 8 points.

**Reading, fixed in the plan:** NOT SHOWN: not shown, consistent with a smaller effect or none.

**What follows, by the plan:** the area is closed in its share-book form. The note on the small-company fund with the market filter stays as it is (it was not part of the read). The 58 months are spent for this question and close
variants; a new test needs months after October 2026 or data of single companies. Limits: published portfolios, before costs, low power, and `mom_div` had read the same file before (largest size fifth only).

## Real funds and the filter: development figures (28 December 2026)

Ordered by the owner for the pre-registered test `europe_smallcap_filter`. **To 31 December 2021 only; nothing later was fetched.** Euro, after 25 basis points per unit moved (double: 50), signal of the close before, traded at the close.
Code and full tables: `scripts/nl/tests_europe_smallcap_filter/` (`select_form.py`, `develop.py`, `power.py`; `selection.csv`, `selection_falls.csv`, `development.csv`, `development_falls.csv`, `power.json`, `signals.json`).
**Amended the same night:** the owner called the averages "only an example". The test now claims the present filter (primary), `page_hinkley` (second) and `kalman` (third, named with hindsight), both from the [trend toolkit](../../trend_toolkit/RESULTS.md); the averages and `partial` are only described beside them. Data sheet: `next-level/data/eu_funds.md`.
Growth here is per calendar year; section 3 above counted 252 days a year on a series with 261, which made its figures 0.3 to 0.4 points too low (small fund 2010-21: 11.5% there, 11.9% here). At the old cost and day count the old figures come out again exactly.

**In short**

1. **The real fund did what the reconstructed one did.** 12.5% a year and -41% from 2010 to 2021, against 11.9% and -41%.
2. **The owner is right about speed.** The present filter began to sell on 13 March 2020, with the market already 30% down. His daily crossing would have sold on 28 February, at 13%.
3. **He pays for it in rising markets.** On the real fund from 2010 to 2021 his filter halved the largest loss (-22% against -41%) and cost **6.6 points a year**; the present one cost 3.2 and saved almost nothing (-39%).
4. **No form is shown to earn more than another at the same share of money invested.** Not the owner's, not one of the desk's five, not the toolkit's.
5. **`page_hinkley` looks best on the real fund (9.7% a year, -15%, from 2010) and that is mostly luck:** the same rule fed by a second fund on the same index made 6.2%. `kalman` made 5.4% and -29%.

### Real fund against the reconstructed one

| | Growth, largest loss 2010-21 | With the present filter |
|---|---|---|
| **Xtrackers MSCI Europe Small Cap** | 12.5%, -41% | 9.3%, -39% |
| SPDR MSCI Europe Small Cap | 12.4%, -42% | 9.4%, -39% |
| iShares STOXX Europe Small 200 (dividends missing before June 2013) | 10.2%, -38% | 6.8%, -37% |
| iShares MSCI EMU Small Cap | 11.0%, -39% | 8.6%, -38% |
| Reconstructed (second size fifth less 0.3%) | 11.9%, -41% | 9.2%, -39% |
| *Xtrackers MSCI Europe (the market)* | 8.3%, -35% | 5.2%, -34% |

Monthly correlation of the Xtrackers fund with the reconstructed one 0.97, with the SPDR fund 0.997. Single years differ by up to 9 points (2016: fund +0.5%, reconstructed +9.3%).

### The present filter on the real fund

Signal: the real European market fund, with the published market in front of 2008 as warm-up. Largest losses in 2008 to 2021: held 19 May 2008 to 2 March 2009, filtered 19 February to 18 March 2020.

| | Held | Present filter | Double cost | Same average share held | Filter less that share, points a year (95%) |
|---|---|---|---|---|---|
| 2008-2021 | 9.5%, -55% | 8.7%, -39% | 8.0% | 8.1%, -48% (83% invested) | +0.1 (-4.9 to +5.5) |
| **2010-2021** | 12.5%, -41% | **9.3%, -39%** | 8.8% | 11.0%, -37% (88%) | -1.7 (-4.8 to +1.3) |
| 2010-2015 | 15.7%, -28% | 15.6%, -26% | 15.3% | 14.5%, -26% | +0.8 (-2.4 to +4.4) |
| 2016-2021 | 9.4%, -41% | 3.3%, -39% | 2.6% | 7.9%, -36% | -4.4 (-9.9 to +0.1) |
| *Reconstructed 2000-2021* | 8.0%, -65% | 10.4%, -39% | 9.8% | 7.0%, -57% | +3.1 (-0.6 to +7.1) |

- Worst year 2011, -19% (fund -18%). About 1.2 whole exits a year, orders on 9 to 10 days. **59% of the exits bought back higher**; those cost 4.2 points a year before what the good exits saved.
- Moving the four days by 1 to 4 sessions: 8.6% to 9.3% a year from 2010, loss -36% to -39%.

### How late the present filter was

What it asks is not whether the market has fallen *for* twelve months, but whether it stands *below its level of twelve months ago* and below that of one month ago. After a good year a market can fall far before that is true. Fall of the signal index on the day of the first sale:

| Fall | High to low | **Present filter:** first quarter sold; half sold | First quarter back | **Owner's 10/50:** all sold |
|---|---|---|---|---|
| Europe 2008 (published) | 16 Jul 2007 to 9 Mar 2009, -57% | 7 Jan 2008 at **-12%**; 14 Jan at -13% | 22 Feb 2008 | 30 Jul 2007 at **-6%** |
| Europe 2011 | 11 May to 22 Sep 2011, -23% | 5 Aug at **-15%**; 12 Aug at -15% | 22 Sep, the day of the low | 8 Jun at **-5%** |
| Europe 2015-16 | 15 Apr 2015 to 11 Feb 2016, -26% | 15 Jan 2016 at **-20%**; 22 Jan at -18% | 22 Feb 2016 | 10 Jun 2015 at **-5%**, back 21 Jul |
| Europe late 2018 | 7 Aug to 27 Dec 2018, -15% | 15 Oct at **-7%**; 22 Oct at -7% | 15 Nov | 6 Sep at **-4%** |
| **Europe 2020** | 19 Feb to 18 Mar 2020, -35% | **13 Mar at -30%**; 20 Mar at -32%, after the low | 17 Apr | **28 Feb at -13%**, not back by the end of April |
| **US 1987** | 25 Aug to 4 Dec 1987, -33% | **21 Oct at -23%**, two sessions after the crash; 30 Oct at -26% | | **15 Oct at -10%**, two sessions before it |

The toolkit's two forms, same falls (day of the sale, fall of the market by then):

| Fall | Present: first sale | **`page_hinkley`** | **`kalman`** | 10/50 |
|---|---|---|---|---|
| Europe 2000-03 (published, -56%) | 21 Dec 2000, -14% | **10 Sep 2001, -32%** | 25 Sep 2000, -6% | 25 Sep 2000, -6% |
| Europe 2007-09 (published, -57%) | 7 Jan 2008, -12% | already out at the high | 7 Aug 2007, -7% | 30 Jul 2007, -6% |
| Europe 2011 (-23%) | 5 Aug, -15% | already out at the high; back 14 Oct | 17 Jun, -5% | 8 Jun, -5% |
| Europe 2015-16 (-26%) | 15 Jan 2016, -20% | 25 Aug 2015, -13% | 24 Aug 2015, -17% | 10 Jun 2015, -5% |
| Europe late 2018 (-15%) | 15 Oct, -7% | already out (since February) | 7 Sep, -4% | 6 Sep, -4% |
| **Europe 2020 (-35%)** | 13 Mar, -30% | **28 Feb, -13%; back 30 Mar** | **28 Feb, -13%;** not back by the end of April | 28 Feb, -13%; not back |
| US 1987 (-33%) | 21 Oct, -23% | 16 Oct, -15%, one session before the crash | 19 Oct, -29%, at its close | 15 Oct, -10% |

In February to April 2020 the fund lost 19%; with the present filter 27%, with 10/50 and `kalman` 7%, with `page_hinkley` it gained 7%. "Already out at the high" is not speed: the rule had sold earlier, for another reason, and the market had gone on rising without it.

### The owner's daily filter: four pairs

**Rule written first** (settings file, block `selection`): daily, whole book, out when the short exponential mean is 0.5% below the long one, back when 0.5% above. Compared on 27 national indices (daily; Japan from 1965, Canada 1979, most from 1985 to 1997) and the US market (daily from July 1926), 279 falls of 20% or more in
32 calendar windows of three years. Eligible: loss saved per fall at the same average share not below the present filter's. Winner: highest gain at the same share. Mean of the country figure and the US figure.

| | Present | **10/50** | 20/100 | 50/200 | Price/100 |
|---|---|---|---|---|---|
| Loss saved per fall, log points | 9.1 | **13.4** | 12.4 | 10.8 | 14.2 |
| less the present filter (99% range) | | **+4.2 (1.1 to 8.5)** | +3.2 (1.1 to 5.9) | +1.6 (-2.0 to 4.7) | +5.1 (1.4 to 9.8) |
| Gain at the same share, points a year | +0.5 | **+0.5** | +0.2 | +0.2 | +0.1 |
| less the present filter (99% range) | | **-0.1 (-1.8 to 1.7)** | -0.3 (-1.8 to 1.2) | -0.3 (-1.6 to 0.8) | -0.5 (-2.2 to 1.4) |
| 27 countries: growth, largest loss (held 9.2%, -61%) | 9.6%, -41% | 8.6%, -34% | 8.5%, -37% | 8.3%, -40% | 7.9%, -37% |
| US: growth, largest loss (held 10.1%, -84%) | 10.0%, -63% | 8.7%, -49% | 8.6%, -40% | 9.1%, -53% | 8.9%, -47% |
| Share invested, countries / US | 83 / 86% | 64 / 68% | 67 / 72% | 71 / 76% | 66 / 70% |
| **Exits a year**, countries / US | 1.1 / 0.9 | **2.1 / 2.0** | 1.1 / 1.0 | 0.5 / 0.4 | 3.7 / 3.1 |
| Bought back higher | 66 / 63% | **74 / 78%** | 77 / 80% | 77 / 78% | 76 / 80% |
| **False exits cost**, points a year | 3.5 / 2.7 | **6.0 / 5.4** | 4.4 / 4.2 | 3.2 / 2.9 | 6.4 / 4.9 |
| Good exits saved, points a year | 4.3 / 2.9 | 6.6 / 5.2 | 4.4 / 3.4 | 2.7 / 2.1 | 7.0 / 5.5 |
| Trading cost, points a year | 0.5 / 0.4 | 1.0 / 1.0 | 0.5 / 0.5 | 0.2 / 0.2 | 1.9 / 1.6 |
| Gain at the same share since June 2013 | -2.1 / -1.3 | -3.4 / -0.5 | -2.6 / -0.7 | -3.3 / -4.0 | -3.6 / -2.7 |

**Chosen: 10/50.** Fall of the national index when it first sold, mean of the countries, and what the book lost on the way to the low:

| Fall (index) | Present: first sale at, book to the low | 10/50 | 20/100 | 50/200 | Price/100 |
|---|---|---|---|---|---|
| 2000-03 (-51%) | -19%, -30% | **-10%, -19%** | -14%, -19% | -18%, -18% | -11%, -24% |
| 2007-09 (-58%) | -19%, -27% | **-9%, -13%** | -14%, -15% | -17%, -17% | -9%, -12% |
| 2011 (-26%) | -13%, -19% | **-6%, -8%** | -9%, -9% | -13%, -13% | -5%, -9% |
| 2015-16 (-24%) | -13%, -18% | **-7%, -12%** | -10%, -14% | -15%, -16% | -7%, -14% |
| 2018 (-14%) | -5%, -10% | **-4%, -5%** | -5%, -5% | -6%, -7% | -4%, -5% |
| 2020 (-33%) | -20%, -26% | **-8%, -8%** | -14%, -14% | -26%, -27% | -7%, -7% |
| 1987, US (-33%) | -23%, -29% | **-10%, -10%** | -29%, -29% | -25%, -24% | -6%, -8% |

- **Both sides of the trade.** Faster filters lose less in every fall, fast and slow. Outside the falls they give it back: three of four exits buy back higher, and growth is 0.6 points below holding in the countries and 1.4 in the US.
- **50/200, the classic crossing, is no earlier than the present filter in 2020**, only smoother.
- *Looked at after the choice:* in the US the gain of 10/50 at the same share came from 1928 to 1962 (+1.6 points a year); 1963 to 1989 it was 0.0, 1990 to 2021 -0.7, 2010 to 2021 -3.9. Old index prices followed the day before (correlation up to 0.20), which flatters fast filters.

### The desk's five changes (third line, outside the verdict)

Same data, rule and cost, in quarters:

| | Loss saved per fall | less present (99%) | Gain at the same share | less present (99%) | Countries: growth, loss | US: growth, loss |
|---|---|---|---|---|---|---|
| Present | 9.1 | | +0.5 | | 9.6%, -41% | 10.0%, -63% |
| `mix`: half trend, half turning point (LT30) | 10.3 | +1.1 (0.1 to 1.9) | +0.5 | 0.0 (-0.7 to 0.6) | 9.4%, -36% | 9.5%, -56% |
| **`partial`: half out on 12 months, all on both** | 9.9 | +0.7 (-1.0 to 2.4) | **+0.6** | **+0.1 (-0.4 to 0.6)** | 9.0%, -39% | 10.1%, -53% |
| `confirmed`: back only above the exit level | 10.5 | +1.4 (-1.1 to 4.0) | +0.4 | -0.2 (-1.3 to 0.7) | 8.4%, -41% | 10.1%, -43% |
| `quick_back`: back on any of the four days | 7.7 | -1.5 (-3.1 to 0.2) | +0.3 | -0.3 (-0.9 to 0.3) | 9.9%, -45% | 9.5%, -72% |
| `volatility`: also out in a storm | 10.5 | +1.4 (-1.0 to 5.1) | 0.0 | -0.5 (-1.1 to 0.0) | 9.1%, -39% | 9.0%, -52% |

`quick_back` was not eligible. **Chosen: `partial`, by a tenth of a point: not shown better in development.** The faster way back did not help.

### All seven forms on the real fund

Each run once, after it was chosen. Growth a year, largest loss, at 25 basis points a unit:

| | 2008-2021 | **2010-2021** | Invested, exits a year | The same share held all the time | Form less that share, points a year (95%) | Double cost | *Reconstructed 2000-2021* |
|---|---|---|---|---|---|---|---|
| Fund held | 9.5%, -55% | **12.5%, -41%** | | | | | 8.0%, -65% |
| Present (primary claim) | 8.7%, -39% | **9.3%, -39%** | 88%, 1.0 | 11.0%, -37% | -1.7 (-4.8 to 1.3) | 8.8% | 10.4%, -39% |
| `page_hinkley` (second) | 10.4%, -15% | **9.7%, -15%** | **51%**, 0.4 | 6.5%, -23% | +3.2 (-2.1 to 8.9) | 9.5% | **7.6%, -40%** |
| `kalman` (third) | 7.3%, -29% | **5.4%, -29%** | 77%, 1.8 | 9.7%, -33% | -4.1 (-9.7 to 1.8) | 4.5% | 12.2%, -27% |
| beside: owner's 10/50 | 7.5%, -22% | **5.9%, -22%** | 71%, 2.3 | 9.0%, -31% | -3.0 (-8.6 to 2.8) | 4.7% | 10.7%, -21% |
| beside: `partial` | 6.6%, -39% | **7.2%, -39%** | 81%, 0.8 | 10.2%, -35% | -2.8 (-6.8 to 0.6) | 6.8% | 8.8%, -39% |
| beside: `vote` | 7.0%, -24% | **5.8%, -24%** | 76%, 1.6 | 9.6%, -33% | -3.7 (-9.2 to 2.0) | 5.0% | 11.4%, -18% |
| beside: 10-month rule | 9.1%, -28% | **8.5%, -28%** | 75%, 0.8 | 9.4%, -33% | -1.1 (-5.1 to 2.8) | 8.1% | 10.6%, -28% |

- **Every range includes zero.** From 2010 no form grew as fast as the fund held; only `page_hinkley` was better than its own share held all the time.
- **The owner's measure** (return of holding, two thirds of its loss) is met on the real fund by `page_hinkley` from 2008, by nothing from 2010.
- On the broad market fund 10/50, `kalman` and `vote` made nothing from 2010 to 2021 (-0.1%, 0.2%, 0.8% a year; held 8.3%).

**The same rule on equal signals.** The same small-company fund, 2010 to 2021, behind three measurements of the same European market (monthly correlation 0.98 to 0.999):

| Signal from | Present | `page_hinkley` | `kalman` | 10/50 | `vote` | 10-month rule |
|---|---|---|---|---|---|---|
| Xtrackers MSCI Europe (used) | 9.3%, -39% | **9.7%, -15%** | 5.4%, -29% | 5.9%, -22% | 5.8%, -24% | 8.5%, -28% |
| iShares MSCI Europe | 9.3%, -39% | **6.2%, -18%** | 5.3%, -34% | 5.8%, -22% | 6.5%, -24% | 8.8%, -28% |
| Published market | 9.4%, -39% | **4.3%, -39%** | 6.8%, -30% | 6.1%, -22% | 7.7%, -20% | 7.6%, -29% |

`page_hinkley` made five exits in 14 years (May 2010, June 2013, August 2015, February 2018, February 2020). A sum that just passes its limit on one series and just misses it on the other gives another history. **Its good figure on the real fund is the lucky end of 4 to 10% a year.**

### Chance of a pass in the test

Pass: largest loss at most two thirds of the fund's and growth at most 2.5 points a year behind it; in brackets: met with under 60% invested and no better than that share held ("passed by holding less").

| | Present | `page_hinkley` | `kalman` |
|---|---|---|---|
| Years like 2000 to 2021 | 39% | 42% (13%) | 62% (2%) |
| Years like 2010 to 2021 | 7% | 30% (5%) | 11% |
| Worthless, years like 2000 to 2021 | 7% | 11% (9%) | 10% (2%) |

### Limits

- Many looks: ten forms and a yardstick on other data (the toolkit: 53 tools on 30 markets), seven forms on the European lines and three signals. World markets fall together, so the 27 countries hold Europe's own falls too: **no independent confirmation**.
- Costs are assumptions; the spread of these funds was not measured. Every sale can trigger tax; not counted. The daily forms need a look every day and give 1 to 5 order days a year.
- The first figures of 2009 of the Xtrackers fund rest on repaired prices (data sheet). Not rebuilt by a second person.

## The one read of the fund with the filter, 2022 onwards (28 December 2026)

Pre-registered as `europe_smallcap_filter` (`next-level/prereg/europe_smallcap_filter.md`), ordered by the owner, run once by the lead. Xtrackers MSCI Europe Small Cap in euro, 3 January 2022 to 30 November 2026,
after 25 basis points. The fund held made +3.5% a year with a largest loss of -32.6%. Result: `next-level/results/europe_smallcap_filter/RESULT.md`.

| Form | Growth a year, largest loss | Share of the fund's loss | Reading |
|---|---|---|---|
| **Present filter (primary)** | +2.2%, -31.3% | 0.96 | **AGAINST**: it insured next to nothing (at most two thirds was required) |
| `page_hinkley` (second; the toolkit rule's pick) | -3.4%, -27.2% | 0.84 | **AGAINST**: 6.9 points a year behind, invested 42% of the time, every exit bought back higher |
| `kalman` (third; named with hindsight) | -1.2%, -27.8% | 0.85 | **NOT SHOWN** |
| beside: 10-day against 50-day mean | -4.1%, -23.6% | 0.72 | no verdict; 13 exits |
| beside: vote of seven tools | -0.1%, -19.1% | 0.59 | no verdict |
| beside: plain 10-month rule | +0.5%, -19.5% | 0.60 | no verdict |

- In 2022 the present filter lost 23.8% against 22.1% for the fund.
- **Against the same average share held all the time no form was better on both growth and loss.**
- Much the same with the sister fund as signal, at double cost and on the other small-company fund lines.

**What follows, by the plan:** the present filter on small-company funds is closed, and `page_hinkley` is closed on these funds. No paper proposal follows. The prices of European funds from 2022 on are spent for filter
questions; a new test needs months after November 2026. Limits: one fund market, about five years with one large fall (2022) and no second one; the test was not blind to the general course of 2022; the faster forms were
chosen on development data to 2021; not rebuilt by a second person.
