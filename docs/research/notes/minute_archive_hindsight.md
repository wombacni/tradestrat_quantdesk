# The minute archive was collected with hindsight: what is biased, and which results it touches

27 Dec 2026. Audit of one data fault, ordered after a warning in `docs/research/lines/high_return/search/areas/discovery.md`. The measurement covers
4 April 2016 to 31 December 2021; no price or bar dated 2022 or later was read. The earlier tests were judged from their code and result files; none was rerun.

## Answer

- **The warning is right, the cause is narrower than it sounds.** The archive (`ext/alpaca_minutes`) does hold dead companies. What it holds too much of is **future members**:
  companies that were still outside the S&P 500, 400 and 600 and joined later. Companies get promoted after they have risen.
- **Having minute bars "earned" 9.6 bp a month** (t 4.5) from April 2016 to 2018 and 12.5 bp (t 3.2) from 2019 to 2021. Nearly all of it comes from Russell 2000 companies that joined an S&P list later.
  Among members of the day the figure is about 1 bp or less.
- **Safe use:** S&P 500 and Nasdaq-100 members of the day from January 2016, S&P 600 from January 2017, S&P 400 from February 2017 with a small gap (below).
  **Never** as a sample of the Russell 2000 or Russell 1000, from no date on.
- **No finished result has to be withdrawn or rerun.** Every pre-registered test that selected stocks took members of the day first. Two screens of the strategy search did not:
  the first build of `discovery`, already voided and repeated by its agent, and a side check in `intraday_stocks`, marked there as hindsight and negative.
- **A second, smaller fault was found:** six former S&P 500 companies lose their bars when they leave the S&P 500, although they went on in the S&P 400 or 600. Five of the six were in decline.

## 1. How the archive was chosen

Code: `quantdesk/minute_archive.py` (`member_spans`, `plan_stocks`, `plan_smid`), settings in `config/minute_archive.yaml`. All lists were read as they stood at the pull, 24 and 25 December 2026.

| Group | Series | Rule | Lean |
|---|---|---|---|
| `stock` | 763 | every company in the S&P 500 or Nasdaq-100 **at any time** since January 2016, dead ones included; bars from 2016 on, so also from the years before it joined | future members are in |
| `smid` | 1,587 | every company on the S&P 400 or 600 lists **at any time since 1 February 2017**, if not in the first group; bars from its first to its last traded day | future members are in; members of 2016 that left before February 2017 are out |
| `etf` | 300 | the most traded funds of December 2026 | survivors only (already stated in `docs/DATA.md`) |

- **Delisted and renamed companies:** the provider serves both. Each symbol is asked for with the date on which it was valid, so FB comes back as META. One miss: Delphi Automotive (DLPH, now APTV) has no bars before December 2017.
- **Where the bars stop:** a stock of the first group keeps its bars after leaving the index only if a daily series proves that the symbol is still the same company. Without that proof the bars end with the membership.
  This guards against reused symbols, and it causes the second fault.

## 2. Coverage

Share of member-months with at least one minute bar, in %. Members are those public on the day, dead companies included. "Stayed" = still on the list at the end of 2021, "left" = off the list but still trading then,
"delisted" = no longer trading then. A company known under two symbols counts as covered under either.

| List | Year | All | Stayed | Left | Delisted |
|---|---|---|---|---|---|
| S&P 500 | 2016 | 99.5 | 99.7 | 97.9 | 100.0 |
| S&P 500 | 2017 | 99.8 | 99.8 | 100.0 | 100.0 |
| S&P 500 | 2018 | 100.0 | 100.0 | 100.0 | 100.0 |
| S&P 500 | 2019 | 100.0 | 100.0 | 100.0 | 100.0 |
| S&P 500 | 2020 | 100.0 | 100.0 | 100.0 | 100.0 |
| S&P 500 | 2021 | 100.0 | 100.0 | 100.0 | 100.0 |
| S&P 400 | 2016 | 95.4 | 100.0 | 98.0 | 82.3 |
| S&P 400 | 2017 | 98.7 | 100.0 | 99.0 | 94.3 |
| S&P 400 | 2018 | 98.8 | 100.0 | 98.2 | 94.0 |
| S&P 400 | 2019 | 99.1 | 100.0 | 98.6 | 92.6 |
| S&P 400 | 2020 | 99.7 | 100.0 | 99.2 | 96.5 |
| S&P 400 | 2021 | 100.0 | 100.0 | 100.0 | 100.0 |
| S&P 600 | 2016 | 95.2 | 100.0 | 95.1 | 85.3 |
| S&P 600 | 2017 | 100.0 | 100.0 | 100.0 | 100.0 |
| S&P 600 | 2018 | 99.8 | 100.0 | 99.7 | 99.0 |
| S&P 600 | 2019 | 99.7 | 100.0 | 99.0 | 98.6 |
| S&P 600 | 2020 | 99.8 | 100.0 | 98.5 | 99.1 |
| S&P 600 | 2021 | 100.0 | 100.0 | 98.9 | 100.0 |
| Russell 2000 | 2016 | 50.5 | 64.9 | 45.1 | 30.4 |
| Russell 2000 | 2017 | 51.3 | 63.1 | 40.7 | 33.5 |
| Russell 2000 | 2018 | 49.8 | 60.2 | 34.0 | 32.7 |
| Russell 2000 | 2019 | 48.7 | 57.4 | 27.5 | 32.2 |
| Russell 2000 | 2020 | 47.2 | 55.3 | 20.0 | 28.1 |
| Russell 2000 | 2021 | 45.6 | 50.2 | 12.2 | 30.8 |
| Nasdaq-100 | 2016 | 99.5 | 100.0 | 98.6 | 100.0 |
| Nasdaq-100 | 2017 | 100.0 | 100.0 | 100.0 | 100.0 |
| Nasdaq-100 | 2018 | 100.0 | 100.0 | 100.0 | 100.0 |
| Nasdaq-100 | 2019 | 100.0 | 100.0 | 100.0 | 100.0 |
| Nasdaq-100 | 2020 | 100.0 | 100.0 | 100.0 | 100.0 |
| Nasdaq-100 | 2021 | 100.0 | 100.0 | 100.0 | 100.0 |

- **From when is it complete?** S&P 500: 99.2% in January 2016, 100% from November 2017. Nasdaq-100: 100% from April 2016. S&P 600: 100% from January 2017, 99.6% or more since.
  S&P 400: 98.5% to 99.7% from February 2017, 100% only from August 2020.
- **The agent's date (February 2017, S&P 1500) is right as a rule**, with 0.4% of the S&P 400 and 600 member-days still missing: 4,618 of 1,201,372. Six names make up 91% of them.
- **Russell 2000:** about half, falling from 52% to 46%. Outside the S&P 400 and 600 only 18% of the member-days are covered. Russell 1000 (not in the table): 85% to 89%; outside the S&P 1500 about half.

**The second fault.** Without bars although members of the S&P 400 or 600, February 2017 to 2021, in member-days: DO 900, LM 881, FTR 770, CHK 546, ESV 543, MNK 542, WCG 240; the remaining 196 days are short holes in seven other names.
Diamond Offshore, Frontier, Chesapeake, Ensco and Mallinckrodt all fell heavily; Legg Mason was bought. WellCare (WCG) is the reverse case: its bars start only when it joined the S&P 500 in January 2018. What is missing leans to losers, so what is left looks slightly too good.

## 3. The lean, measured and split

Same figure as in `discovery` (its code: `scripts/research/search/discovery/dlib.py`): return over 21 sessions, bought one day after the signal, less the mean of all eligible stocks of the same list on the same days. Bp per 21 sessions, t in brackets.

| Stocks | Share of all | Apr 2016 to 2018 | 2019 to 2021 |
|---|---|---|---|
| **All with bars** (the warning; `discovery` had +10, t 4.8, for 2016 to 2018) | 80 to 83% | **+9.6 (4.5)** | **+12.5 (3.2)** |
| All without bars | 17 to 20% | -44.7 (-4.7) | -45.2 (-3.2) |
| S&P 1500 members of the day with bars | 72 to 73% | +0.1 (0.1); from Feb 2017 +1.1 (2.3) | +0.4 (1.4) |
| S&P 1500 members of the day without bars | 0.4 to 0.6% | from Feb 2017 -242 (-2.1) | -83 (-1.2) |
| Russell 2000 outside the S&P 1500, with bars | 8 to 10% | **+83.8 (5.1)** | **+125.0 (3.1)** |
| of these: joined an S&P list or the Nasdaq-100 later | 8 to 10% | +82.3 (4.9) | +126.5 (3.3) |
| Russell 2000 outside the S&P 1500, without bars | 17 to 20% | -45.8 (-5.5) | -44.2 (-3.2) |

**Which of the three explanations is it?**

- **Future members: yes, nearly all of it.** They are 10% of the covered rows and carry the whole gain. The effect is strongest in the last three months before joining in the first window (+183), and still +77 to +210 more than a year before.
- **Dead companies missing: no.** The missing names that died had done *better* than their list (+166 and +229, takeovers are paid at a premium). The missing names that lived did worse (-81 and -72): nobody ever promoted them.
- **Liquidity: no.** Against stocks of the same list and the same tenth of dollar volume the gain is +9.1 (4.1) and +11.3 (2.6).

**Before February 2017 the S&P 400 and 600 lean the other way**, if at all: members with bars -3.1 (-1.1) and -3.6 (-1.0). The missing ones were mostly taken over. This is not a clear effect.

**How large can it get in a book?** Best tenth of four simple rankings. "Extra" = the result when only names with bars may be chosen, less the result when all may. Bp per 21 sessions, first window / second window.

| Ranking | Names with bars instead of all | S&P 1500 members with bars instead of all S&P 1500 members | Russell 2000 rest with bars instead of all of it |
|---|---|---|---|
| 12-1 momentum | +9 / +10 | -0 / +2 | +125 / +262 |
| 63-day strength | +20 / +5 | -0 / +1 | +185 / +132 |
| 20-day strength | +11 / +2 | -1 / +1 | +120 / +52 |
| 5-day losers | +13 / +24 | +2 / +1 | +134 / +191 |

So the bounds used below are:

- **Everything with bars taken as the universe:** +10 to +13 bp a month for the whole list, up to +24 for a sorted book. That is 1.2 to 1.5 and up to about 3 points a year.
- **Russell 2000 names with bars:** 50 to 260 bp a month. Nothing built on that sample could be believed.
- **S&P 1500 members of the day from February 2017:** at most about +2.5 bp a month, 0.3 points a year. For the S&P 400 and 600 as a whole +1.3 (t 1.9) to 2018 and +0.5 (t 1.5) after.

The rankings are only a ruler for the fault. Taking the future members out of the full list would itself be hindsight and is not a test of momentum.

## 4. The results, one by one

"Members first" = the stocks were chosen from the lists public on the day, dead companies included; minute bars only added figures for them.

| Result | How the stocks were chosen | Fault applies? | Bound | Verdict |
|---|---|---|---|---|
| `x_rs_smid_map` (**S3** +2.1, **S4** +3.4 points in six months) | `us_panel`, S&P 400 and 600 members first; reads no minute bar | no | 0 | **unaffected**; "open" stays for the reasons given there |
| `x_rs_onset_map` | no minute bar read | no | 0 | unaffected |
| `x_rs_filter_map` | S&P 500 members first; members missing in the daily store are added from the archive on their member days only | no | S&P 500 coverage 99.5% in 2016, then 100% | unaffected |
| `x_rs_short_map` (135 cells) | S&P 400 and 600 members first; the blocks marked M need bars | second fault, blocks M only | 0.005 to 0.013 points in 21 sessions for the average stock, 0.025 for a sorted tenth | **conclusion stands:** nothing passed, an upward lean cannot cause that |
| `x_rs_short_models` | same members; bars are inputs of M3 and M3+ and do not decide who is ranked | second fault, inputs only | as above | conclusion stands: nothing passed, the top tenths lost after cost |
| `chart_patterns` | same members; only the half-hour pictures (L3) need bars | second fault, L3 only | as above | conclusion stands: L3 top tenth -0.27 points a week after cost |
| `pairs_range` | Russell 1000, S&P 400 and 600 members first; only T7 (decide at 15:30) is limited to stocks with bars | **yes, T7 only:** Russell 1000 names outside the S&P 1500 with bars beat all such names by +19 (t 1.8) and +46 bp (t 3.8) a month | falls out of T7, which compares two clocks on the *same* stocks | headline unaffected. T7 stands as "not established". Do not quote the level of either T7 book |
| `r2_check` | reads corporate actions and closes of named stocks | no | 0 | unaffected |
| `cost_check` | drawn from the daily store's members, not from the archive | no (its own survivor limit is stated there) | 0 | unaffected |
| `orb_in_play`, `band_stocks`, `night_day`, `mom_fill`, `earn_react_intraday` | the other archive (Databento). The first four use Nasdaq-100 members of the day; the last bought bars for trades already chosen | no | 0 | unaffected. That archive was collected the same way (Nasdaq-100 at any time since May 2018), so the same rule holds for it |
| Area `intraday`, funds (`IN24`, `IN28`, `IN42`) | funds; `IN42` uses daily bars | no | 0 | unaffected |
| Area `intraday`, 50 stocks (IN06, IN07, IN12, IN13, IN20) | the 50 most traded of the archive in the first quarter of 2016, traded from April 2016 | in principle; in fact all 50 were S&P 500 or Nasdaq-100 members on 1 April 2016 | 0 | unaffected; all dropped anyway |
| Area `intraday_stocks` (`IS02 C`) | S&P 500, Nasdaq-100, S&P 400, S&P 600 members of the day, from February 2017 | second fault | under 0.2 bp a day | conclusion stands. `IS02 C` is a short sale: missing losers make it look worse, not better |
| the same, "wider list" of `IS01` | every name of the archive, marked there as hindsight | **yes** | about 1 to 1.6 bp a trade (26% of the trades, 4 to 6 bp a day each) | conclusion stands: Sharpe -1.89 after cost in spite of the lean |
| Area `pressure` | the same members; the archive-wide figures describe data, not returns | second fault | under 2.5 bp in 21 sessions | conclusion stands: no candidate. `P05 short` as `IS02 C` |
| Area `news_clock` (**`NC09 D`** +61 bp a trade; avoid list `NC10`) | the same members of the day | second fault | under 0.2 bp for one night, under 1 bp for five sessions | conclusion stands; the open question there stays the evening spread |
| Area `discovery`, first build | every eligible stock with bars, 2016 to 2018 | **yes** | +10 bp a month | void, and marked so there. 0 rules passed even with the lean |
| Area `discovery`, after its fix | S&P 1500 members of the day from February 2017 | second fault, minute features only | +0.8 bp a month (measured there) | conclusion stands: nothing passed; none of the five final rules uses minute bars |
| Areas `smid_weekly` (`SW14 c`), `us_stocks` (**the calm and profitable book, US23**), `second_looks`, `holdings`, `events`, `portfolio`, `risk_budget` | no minute bar read | no | 0 | unaffected |
| Areas `volatility`, `etf_allocation`, `literature`, `breadth_gates` | bars of single named funds | no | 0 | unaffected |

**In doubt: none.** No code behind a candidate of the search catalogue chooses stocks by their minute bars (searched for every reader of the archive under `scripts/nl/` and `scripts/research/`).

One doubt about `discovery` was checked by rebuilding: its models ran after noise runs that had used the faulty tables, so an old copy could have been left in use. One month's forecast (ridge, 21 sessions, June 2017),
refitted from the corrected tables, equals the stored one to seven decimals. The noise check of the models was not repeated after the fix, as its author says.

## 5. What to do

- **Reruns needed: none.**
- **If one of these is ever taken further**, limit the stocks to members of the day and report the members without bars: `x_rs_short_map` blocks M, `chart_patterns` L3, `pairs_range` T7 (S&P 400 and 600 only).
- **Repair (needs the network and the keys, so not done here):** pull CHK, DO, ESV, FTR, LM and MNK again for the time after they left the S&P 500, WCG for the time before it joined, and DLPH for January 2016 to December 2017. In the plan, a series of the
  `stock` group should run from the first to the last traded day of its panel label if it is on the S&P 400 or 600 before or afterwards.

**The guard, as text for "Open points" in `docs/WORKPLAN.md`** (proposal, not entered; the owner decides):

> **Minute bars only for members of the day (added 27 Dec 2026).** Stocks are in the minute archives because they were index members at *some* time up to December 2026, so having bars is a hint about the future
> (+10 to +13 bp a month, `docs/research/notes/minute_archive_hindsight.md`). Change: one loader, `minute_store.member_bars(lists, start, end)`, becomes the only way a test may read stock bars. It takes index names, not tickers;
> returns only stock-days of members public on that day; returns the member-days *without* bars as a second table, never dropped silently; stops if a list is not covered (Russell 1000 and 2000 always, S&P 400 and 600 before
> February 2017) or if more than 1% of the member-days of a month are missing, unless the plan names the gap. `minute_store.tickers()` and `coverage()` no longer serve as a universe: a test in `tests/` fails if research code uses them so.
> `alpaca_minutes.py prepare` writes `member_coverage.parquet` (list, month, members, with bars, split by stayed, left, delisted) beside the bars, and the loader reads its limits from it.
> One more check for every new data set: does merely *having* a value earn something against the list? If yes, find out why first.

## 6. Limits

- "Joined later" up to 2021 comes from the lists. For names that had not joined by the end of 2021 it is inferred from the rule by which the archive was filled, not looked up.
- To describe the archive, dates of lists and of first and last bars after 2021 were seen (`manifest.csv`, `membership.parquet`). No price, bar or return after 2021 was loaded.
- S&P 400, 600 and Russell lists are quarterly, and before September 2019 they are reconstructed (`us_smid_universe.md`). An error in the reconstruction would be a separate fault; it was not examined.
- The eligible stocks are those of `discovery`: price from 5 dollars, 3 million dollars traded a day. In smaller stocks the lean may be larger.
- The bounds for single trades are the monthly figure divided by its 21 sessions, not measured on the events themselves.

## Appendix: members with bars / members, by month

| Month | S&P 500 | S&P 400 | S&P 600 | Russell 2000 | Nasdaq-100 |
|---|---|---|---|---|---|
| 2016-01 | 499/503 | 366/395 | 542/592 | 951/1916 | 103/105 |
| 2016-02 | 499/503 | 366/393 | 542/588 | 951/1908 | 104/106 |
| 2016-03 | 502/506 | 366/392 | 542/585 | 951/1897 | 104/106 |
| 2016-04 | 503/506 | 374/397 | 553/591 | 952/1895 | 107/107 |
| 2016-05 | 504/507 | 374/393 | 553/587 | 951/1885 | 107/107 |
| 2016-06 | 502/505 | 374/393 | 553/585 | 951/1878 | 108/108 |
| 2016-07 | 501/503 | 380/398 | 568/594 | 968/1940 | 105/105 |
| 2016-08 | 501/503 | 380/397 | 569/592 | 969/1927 | 104/104 |
| 2016-09 | 504/506 | 381/396 | 569/588 | 969/1910 | 104/104 |
| 2016-10 | 503/504 | 389/398 | 587/598 | 980/1918 | 105/105 |
| 2016-11 | 503/504 | 389/398 | 587/595 | 979/1909 | 104/104 |
| 2016-12 | 505/506 | 389/395 | 588/596 | 980/1902 | 108/108 |
| 2017-01 | 504/505 | 394/398 | 599/599 | 990/1920 | 104/104 |
| 2017-02 | 504/505 | 394/398 | 600/600 | 991/1914 | 105/105 |
| 2017-03 | 509/510 | 391/396 | 595/595 | 983/1901 | 105/105 |
| 2017-04 | 505/506 | 391/396 | 598/598 | 982/1901 | 105/105 |
| 2017-05 | 503/504 | 387/392 | 593/593 | 975/1888 | 104/104 |
| 2017-06 | 508/509 | 386/391 | 588/588 | 970/1876 | 105/105 |
| 2017-07 | 508/509 | 391/396 | 598/598 | 985/1940 | 104/104 |
| 2017-08 | 505/506 | 389/394 | 598/598 | 985/1934 | 104/104 |
| 2017-09 | 505/506 | 387/392 | 597/597 | 982/1926 | 104/104 |
| 2017-10 | 505/506 | 388/394 | 597/597 | 981/1933 | 105/105 |
| 2017-11 | 505/505 | 388/394 | 593/593 | 977/1923 | 104/104 |
| 2017-12 | 505/505 | 387/393 | 592/592 | 976/1911 | 109/109 |
| 2018-01 | 505/505 | 388/392 | 596/597 | 972/1916 | 103/103 |
| 2018-02 | 505/505 | 388/392 | 593/594 | 969/1909 | 103/103 |
| 2018-03 | 509/509 | 386/390 | 591/592 | 966/1900 | 103/103 |
| 2018-04 | 506/506 | 385/390 | 595/596 | 964/1917 | 103/103 |
| 2018-05 | 506/506 | 385/390 | 596/597 | 966/1914 | 103/103 |
| 2018-06 | 510/510 | 385/390 | 595/597 | 965/1907 | 103/103 |
| 2018-07 | 505/505 | 385/390 | 596/597 | 959/1945 | 104/104 |
| 2018-08 | 506/506 | 383/388 | 592/593 | 953/1934 | 103/103 |
| 2018-09 | 506/506 | 380/385 | 590/592 | 951/1928 | 103/103 |
| 2018-10 | 506/506 | 383/388 | 593/594 | 958/1966 | 103/103 |
| 2018-11 | 507/507 | 382/387 | 591/592 | 954/1951 | 105/105 |
| 2018-12 | 506/506 | 379/384 | 589/591 | 950/1943 | 109/109 |
| 2019-01 | 506/506 | 383/388 | 590/591 | 952/1952 | 103/103 |
| 2019-02 | 507/507 | 382/387 | 588/589 | 949/1941 | 103/103 |
| 2019-03 | 505/505 | 381/386 | 586/587 | 947/1932 | 103/103 |
| 2019-04 | 506/506 | 384/387 | 588/590 | 942/1926 | 103/103 |
| 2019-05 | 505/505 | 382/385 | 587/589 | 940/1920 | 103/103 |
| 2019-06 | 506/506 | 382/385 | 585/587 | 937/1912 | 103/103 |
| 2019-07 | 506/506 | 384/387 | 587/589 | 932/1920 | 103/103 |
| 2019-08 | 507/507 | 384/387 | 583/585 | 928/1911 | 103/103 |
| 2019-09 | 507/507 | 384/387 | 581/583 | 926/1906 | 103/103 |
| 2019-10 | 506/506 | 384/387 | 575/577 | 920/1894 | 103/103 |
| 2019-11 | 506/506 | 396/399 | 589/591 | 914/1903 | 104/104 |
| 2019-12 | 510/510 | 383/385 | 576/578 | 909/1887 | 109/109 |
| 2020-01 | 506/506 | 382/384 | 573/575 | 906/1878 | 103/103 |
| 2020-02 | 505/505 | 398/400 | 591/593 | 909/1896 | 103/103 |
| 2020-03 | 506/506 | 386/388 | 570/572 | 898/1879 | 103/103 |
| 2020-04 | 508/508 | 386/388 | 569/571 | 897/1872 | 105/105 |
| 2020-05 | 508/508 | 385/387 | 569/570 | 896/1867 | 103/103 |
| 2020-06 | 508/508 | 394/396 | 577/578 | 898/1875 | 104/104 |
| 2020-07 | 505/505 | 387/388 | 569/570 | 889/1855 | 104/104 |
| 2020-08 | 505/505 | 406/406 | 589/590 | 930/2064 | 104/104 |
| 2020-09 | 508/508 | 388/388 | 574/574 | 886/1902 | 103/103 |
| 2020-10 | 507/507 | 388/388 | 573/573 | 886/1896 | 104/104 |
| 2020-11 | 505/505 | 401/401 | 591/591 | 894/1935 | 103/103 |
| 2020-12 | 506/506 | 390/390 | 578/579 | 886/1912 | 109/109 |
| 2021-01 | 507/507 | 388/388 | 578/579 | 886/1908 | 102/102 |
| 2021-02 | 506/506 | 396/396 | 588/589 | 893/1946 | 102/102 |
| 2021-03 | 509/509 | 389/389 | 577/577 | 890/1932 | 102/102 |
| 2021-04 | 506/506 | 389/389 | 575/575 | 889/1928 | 102/102 |
| 2021-05 | 506/506 | 402/402 | 581/581 | 884/1954 | 102/102 |
| 2021-06 | 506/506 | 389/389 | 573/573 | 880/1938 | 102/102 |
| 2021-07 | 506/506 | 385/385 | 571/571 | 877/1933 | 103/103 |
| 2021-08 | 506/506 | 396/396 | 586/586 | 922/2197 | 103/103 |
| 2021-09 | 508/508 | 387/387 | 578/578 | 886/1891 | 102/102 |
| 2021-10 | 506/506 | 386/386 | 575/575 | 883/1884 | 102/102 |
| 2021-11 | 505/505 | 398/398 | 585/585 | 887/1947 | 102/102 |
| 2021-12 | 509/509 | 386/386 | 574/574 | 882/1920 | 108/108 |

The S&P 500 count is above 500 because of second share classes and names that changed within the month. The scripts of this audit were one-off and are not in the repository; the definitions above are enough to rebuild it with `dlib.py`.
