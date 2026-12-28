# Area `holdings`: signals from the holdings reports of institutions (13F) and funds (N-PORT)

Search catalogue under `../BRIEF.md`. Everything here is **screened in-sample at most** (nothing after 2021-12-31 was read). Code and
`trials.csv`: `scripts/research/search/holdings/`. State: 27 Dec 2026, first agent. 12 ideas, 29 variants, 64 logged rows with checks
(12 of them published portfolios, 6 void after a mistake of mine, see the end).

## Read this first: what was learned

1. **The data are good, the signals are not. No candidate.** 99% of the panel's stocks can be matched, filing days are there, prices implied by the reports
   agree with the panel. But of 27 variants on six years none beats its size group with a t of 2; the best (`HO01 b`) has 1.5.
2. **No calm book came out.** The largest loss of every book was 33% to 54% (SPY 34%). The calm versions of best ideas and patient consensus earned less than SPY at the same loss.
   Stocks with the most stable owners were among the worst (-7.9 points a year against their group, t -2.8), against the published "patient capital" story.
3. **Two things are worth remembering, neither proven:** stocks sold by funds that lose money (`HO11 b`, only 22 months, a retest of the same cause on 13F data
   over six years found nothing), and best ideas that few others hold (`HO01 b`, +5.1 points, t 1.5, only in small companies).
4. **It is slow by nature.** Reports come once a quarter, 45 to 60 days late: four trading dates a year. The one form that trades on many days (`HO12`, about 75 filing days a
   year, bunched in four short seasons) earned nothing. This does not fit the owner's wish for frequent trading.
5. Luck: the best of 29 worthless rules reaches t 2.0 in the middle case and 2.9 in one case of twenty.

## The data (step 1: counts and dates)

| | 13F (`ext/sec_13f`) | N-PORT (`ext/sec_nport_holdings`) |
|---|---|---|
| Quarters used here | June 2013 to September 2021 | reports from September 2019 to 2021 (nine filing quarters) |
| Size | 3,400 to 6,000 managers a quarter; 0.8 to 1.6 million long positions | 8,600 to 11,500 funds a quarter, about 1 million US share positions |
| Public when | median 40 to 44 days after the quarter end; 94% to 99% within 47 days (December 2014: 73%) | median 57 days; I count a report from the later of its filing day and day 60 |
| Date quality | day, not hour (0.3% have the hour): counted from the end of that day | day only |
| Changes later | about 5% of reports are amended, median 50 to 130 days later; each version has its own date, so the book of a day can be rebuilt | 1% to 3% amendments beside the original: take the first, or shares count twice |
| Panel stocks matched | **99.1% of index members in 2016, 100% in 2020 and 2021**; of the tradable ones 99.0% to 100% have ten holders or more | 89% (2019) to 94% (2021) of the companies |

- **Matching:** by the CUSIP in the index lists, then company number and symbol, then symbol in the same quarters, then the company's most held line. With the first two alone
  97% of 2016 matched, and the missing ones were mostly companies that later died: the last steps matter.
- **Values:** the price implied by a report (value / shares) is within 1% of the panel's price in 99.5% of the stocks, off by more than 10% in 0.3%. This is the first check of this file against another source.
- **N-PORT carries flows and net assets.** Each report has three months of sales and redemptions. Only the last month of a fund's quarter is public, so a fund shows one portfolio a quarter.
- **What the data cannot carry:** short positions, options (left out), cash, anything bought and sold inside a quarter, who inside a large firm decided; a stock history before 2016 with dead names
  (the reports go back to 2013, the panel does not); fund flows over more than 22 months. Positions held back by confidential treatment appear months later.
- Universe of all screens: Russell 1000, Russell 2000, S&P 400 and 600 members of the day, price from USD 5, dollar volume from USD 5M: about 1,840 stocks, half of them large.

## Table

Net of 5 / 15 / 20 bp a side by dollar volume, a year, February 2016 to 2021 (HO11 a and b: March 2020 to 2021). "Group" = eligible stocks with the same mix of dollar volume.
Same days: equal weight 17.6%, loss -41%; SPY 18.7%, -34%. 50 names, quarterly, unless stated.

| Id | Idea | Status | Headline |
|---|---|---|---|
| **HO11** | Stocks sold by funds with outflows | interesting, not proven | b: +18.6 points on its group (t 3.0; 2.4 on eight quarterly figures) in **22 months only**; the same cause on 13F, six years: +0.8 (t 0.2) |
| **HO01** | Best ideas of concentrated managers | interesting, not proven | b (few others hold it): 22.9%, loss -45%, +5.1 (t 1.5), alpha to SPY +1.0 (t 0.2); a: -2.0 (t -0.8); c, calm: 16.8%, -35%, -1.7 |
| HO08 | New positions opened at 2% of the book | interesting, weak | a: 20.8%, loss -35%, +2.0 (t 1.2), without five large technology names +0.5; b: +1.5 (t 0.8) |
| HO03 | Managers with a good record | dropped | a: +5.0 (t 1.1), -1.1 without the best year; b: -0.4 |
| HO02 | Patient, concentrated managers agree | dropped | a: -0.3, b: -0.1, c, calm: -1.1; loss -33% to -38% |
| HO09 | Horizon of the owners | dropped | a, stable owners: -7.9 (t -2.8); b, bought by hasty managers: +6.5 (t 0.9), vol 28%; c, calm: -5.9 (t -1.5) |
| HO07 | Ownership beyond what size explains | dropped | a, volatile stocks: +2.6 (t 0.3), loss -54%; b: -1.0; c, calm: -6.4 (t -2.0) |
| HO05 | Crowding | dropped | a, most crowded: -4.5 (t -1.5); b, least: +1.9 (t 0.5); c, all but crowded names being sold: 0.0 |
| HO06 | Persistent selling and buying | dropped | a, sold four quarters: +1.0 (t 0.3); b, bought: +3.2 (t 0.5), first half -4.3 |
| HO04 | Breadth of ownership, new forms | dropped | a, concentrated managers: +0.6 (t 0.2); b, all managers: 0.0 |
| HO10 | Large owner with conviction | dropped | -2.9 (t -0.9), loss -51% |
| HO12 | Copying large new positions the day after filing | dropped | a, 20 sessions: -4 bp an event (t -0.1); b, 60 sessions: +20 bp (t 0.6); 5,900 events |

## Entries

### HO11: stocks sold by funds with outflows            status: screened, interesting but not proven
- Group: flows, reversal. Thesis: a fund that must pay out sells what it holds, not what it dislikes; the price recovers later.
- Edge: paid by the clients who leave the fund. It would stop when others stand ready to buy, or if funds meet outflows with cash.
- Evidence: Coval and Stafford 2007 (from memory); Lou 2012, expected flow-driven buying helps for a year, then reverses
  ([abstract, search summary](https://researchonline.lse.ac.uk/id/eprint/46328)). Known criticism of the older measures: they divide by trading volume and so pick up past
  returns (Wardlaw, from memory); I divide by shares held. Knowledge base: no entry.
- Rule (b): per stock, shares sold since the report a quarter earlier by funds whose three-month flow is below -5%, divided by the shares all funds held; at least 10 funds; the 50 highest;
  first session 62 days after the quarter end, filled at the next close. a: flow of the owners weighted by holdings, highest 50. c: like b on 13F reports, a manager with net sales above 5% of his book counts as having outflows.
- Screen, March 2020 to 2021: b 51.0% (equal weight about 33%), vol 35%, loss -34%, turnover 3.3, double cost +17.6; against stocks of the same size half and past return +17.7 (t 3.9);
  control, sold by funds **without** outflows +3.9 (t 0.4). a: -12.0 (t -1.0).
- By rebalance against the equal weight, points: +12.8, +3.0, +7.2, +6.5, +6.3, +1.3, -1.5, -2.0. Without March 2020 +13.2 (t 2.4). Without the five best names (Novavax, Overstock and others) +8.1 (t 1.5).
- **The retest speaks against it:** c, 24 quarters: +0.8 (t 0.2), against the past-return match -0.4; in the same months as b -1.1. It is a rougher measure (net sales may be a choice), so it does not refute b.
- Reading: one rebound after one crash, fading since the middle of 2021, one of 29 variants. It must not be read as 18 points a year.
- Instruments: 50 US shares, four dates a year, about 44 out and 44 in each time (some 350 orders a year). Median dollar volume 32 million, lowest tenth 7. Whole shares leave 14% idle at 10,000 dollars, 6% at 25,000, 3% at 50,000.
- Verdict: interesting, **not a candidate**: 22 months cannot hold in sub-periods.
- Next step: the only idea here for which the store has unread years (2022 to 2026, 18 quarters). A read would detect about 11 points a year at 80% power; a realistic 2 to 4 would not show. The owner decides.

### HO01: best ideas of concentrated managers            status: screened, interesting but not proven
- Group: following skill. Thesis: a manager's few largest bets carry his knowledge, the rest is filler. Other side: funds judged against an index, who cannot hold them.
- Evidence: Antón, Cohen, Polk, draft of 2021 ([paper](https://personal.lse.ac.uk/polk/research/BestIdeas.pdf), search summary read): 2.8 to 4.5% a year; an earlier version says strongest in unpopular stocks. Variant b was fixed from that.
- Managers: 10 to 100 panel stocks, these at least 70% of the book, book from USD 100M (about 1,150 to 1,360 a quarter). Judged from reports then public, so no choice by later fame.
- Screen: b 22.9%, vol 23.4%, loss -45%, turnover 2.2, double cost +4.4, 5 of 6 years, halves +8.1 and +2.3. Large companies only +0.3 (t 0.2), small only +3.1 (t 0.8). Same past return +3.9 (t 1.2).
  Filled 27 days later +4.1 (t 1.2). Without the five best names +1.6 (t 0.5). Control, simply the least held stocks of these managers -3.3 (t -0.4).
- Reading: the right sign and the published size, but inside chance, with a market beta of 1.22 and a larger loss than the market. The famous form (a), the ideas everybody shares, trailed.
- Instruments: 50 names, four dates a year, about 27 out and 27 in. Idle money in whole shares 9% at 25,000 dollars, 4% at 50,000.
- Verdict: interesting, not a candidate. Next step: none before a longer stock history with dead names; the reports themselves start in 2013.

### HO08: new positions opened at 2% of the book or more            status: screened, weak
- a: large companies +2.1 (t 1.5), small +3.0 (0.7), filled 27 days later +2.2 (1.1), same past return +2.4 (1.1); without Amazon, Microsoft, Netflix, ServiceNow and Alphabet +0.5 (t 0.3).
  Alpha to SPY +0.3. Reading: what everybody buys are the large technology companies of these years.

### Dropped, one line each
- HO02: patient managers agree on the well-known large companies; the book is the market (alpha to SPY -1.4 to -0.6). Evidence was Cremers and Pareek 2016
  ([summary](https://econpapers.repec.org/RePEc:eee:jfinec:v:122:y:2016:i:2:p:288-306), 2.2% a year before costs); not seen here.
- HO03: one year makes the figure; following what they buy (b) gives nothing.
- HO04: `US09` had tested breadth in smaller companies; the wider universe and the concentrated managers do not change it. Published breadth: +2.9 a year for the best tenth from 1999 to 2021, t 1.3.
- HO05: crowded names trailed, but not reliably, and leaving them out changes a wide book by nothing. Crowding as a tail risk: Brown, Howard, Lundblad 2022
  ([abstract](https://ideas.repec.org/a/oup/rfinst/v35y2022i7p3231-3271..html)).
- HO06: Dasgupta, Prat, Verardo 2011 ([paper](https://personal.lse.ac.uk/VERARDOM/papers/InstitutionalTradePersistence_JF11.pdf), summary read): sold stocks do better later, mostly small ones. Here +1.0 (t 0.3), beta 1.33 to SPY.
- HO07: in the published portfolios the best-owned volatile stocks beat other volatile stocks after the paper as well (2004 to 2021 +4.2 a year, t 2.3). In our stocks t 0.3 with a loss of -54%: an avoid rule for volatile names at most, not a book.
- HO09: buying by hasty managers has one half of +10.6 and a volatility of 28%; stable owners lagged in five of six years.
- HO10: large owners sit in troubled companies.
- HO12: the price has moved, or there was nothing to move. A year with many filing days is not a year with many chances.

## For the owner

Nothing here should go into the portfolio. All forms trade four times a year, with 50 names and 25,000 to 50,000 dollars for whole shares, and none loses clearly less than the market.

## For the next agent

1. Do not repeat consensus, breadth, crowding, ownership level or horizon on 2016 to 2021.
2. A longer stock history with dead names back to 2013 (see `../DATA_US_HISTORY.md`) would add ten quarters to every 13F idea; `HO01 b` is then the one to rerun, unchanged.
3. Not screened: holdings as an input to other books (for example a check of `US23 c` for ownership), bond holdings in N-PORT, index-fund share of a company.
4. The files are ready to use: `build_13f.py` (25 seconds), `build_features.py` (80 seconds), `s04_copy_and_flows.py reduce` (15 seconds) write small tables to the scratch folder.

## How the numbers are made, and what went wrong

- Ideas and variants were written into the head of `build_features.py` before any stock return was looked at; only the published portfolios (`s02_published.py`) had been seen. HO11 c was added after b, as its retest.
- A signal uses reports public up to the end of its day and is filled at the close of the next session. 13F signals: first session 48 days after the quarter end. The panel's marked closes of March 2020 are not used for signals or as eligibility.
- Shares are adjusted for splits by the median change over all holders. Dead names with `by_reason_v1`. Ownership (HO07, HO10) uses the share counts of the `us_stocks` build.
- t values are monthly with three lags. In `HO11` they rest on 22 months; the plain figure over eight rebalances is 2.4.
- **Mistake, corrected:** the first N-PORT table counted amended reports filed in the same quarter twice. Six rows are marked VOID; the corrected figures differ by less than a point. The two rows of a still earlier run with the same fault were replaced, not kept.
- **Limits:** one early run took 7.3 GB of memory for half a minute, against the 3 GB allowed; it was rebuilt to read in pieces (now 1.9 to 3.2 GB at the peak, one 13F check 3.7). Nothing ran longer than 80 seconds.
