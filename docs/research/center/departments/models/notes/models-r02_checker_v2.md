# models-r02: the second person's check of ml_coin_week_rank_v2 on 2022 to 2024

29 December 2026, after the freeze (a37442dd). Own code for fill, holding, netting and steps 6 to 12: `scripts/research/center/models/check_week_rank_v2/`
(`ck_engine.py`, hand cases `test_ck_engine.py`, `ck_orders.py`, `ck_run.py`). Steps 0 to 5 imported from `week_rank/wr_inputs.py` (6,575 decisions,
no empty part, 19.2 and 20.0 coins a side). 8 January 2022 to 31 December 2024, 1,089 days. Nothing dated 2025 or later was opened.

## A. Own figures, written before the lead's result was opened

| Figure | stakes | stress | cap | dearer |
|---|---|---|---|---|
| return a year | 18.37% | 17.61% | 17.82% | 15.37% |
| volatility | 14.57% | 14.60% | 14.46% | 14.71% |
| Sharpe ratio | 1.261 | 1.206 | 1.233 | 1.045 |
| largest loss | 9.99% | 9.86% | 9.99% | 11.23% |
| before costs | 22.46% | 21.70% | 21.88% | 22.31% |
| cost a year | 4.09% | 4.09% | 4.06% | 6.93% |
| funding a year (paid positive; negative = received) | -5.38% | -5.38% | -5.27% | -5.50% |
| traded a day | 16.52% | 16.52% | 16.42% | 28.37% |
| 2022: return / Sharpe / loss | 23.72% / 1.34 / 9.99% | 23.78% / 1.34 / 9.86% | 23.52% / 1.33 / 9.99% | 21.32% / 1.21 / 9.94% |
| 2023: return / Sharpe / loss | 22.82% / 1.73 / 9.01% | 21.38% / 1.62 / 8.94% | 21.41% / 1.67 / 9.29% | 19.34% / 1.44 / 10.05% |
| 2024: return / Sharpe / loss | 8.70% / 0.70 / 8.31% | 7.82% / 0.63 / 8.21% | 8.66% / 0.70 / 8.31% | 5.61% / 0.45 / 8.95% |
| stakes lost, number | 47 | 57 | 47 | 675 |
| lost, short / long / at an open | 47 / 0 / 0 | 57 / 0 / 0 | 47 / 0 / 0 | 675 / 0 / 0 |
| positions opened; share lost | 6115; 0.77% | 6125; 0.93% | 6129; 0.77% | 258014; 0.26% |
| money lost (worth at last mark), of start equity | 0.1365 | 0.2089 | 0.1246 | 0.1364 |
| money lost over equity, a year | 3.23% | 4.91% | 2.99% | 3.48% |
| days with a scaled part; parts | 192; 717 | 194; 717 | 169; 637 | 387; 1191 |
| share left out: of a scaled part / of all money | 10.63% / 1.30% | 10.71% / 1.30% | 10.87% / 1.20% | 1.28% / 0.23% |
| free money below zero: cases; largest | 0; 0.00% | 0; 0.00% | 0; 0.00% | 0; 0.00% |
| stakes over equity, mean / largest | 0.921 / 0.996 | 0.921 / 0.996 | 0.914 / 0.996 | 0.994 / 1.033 |
| return on money at stake | 18.32% | 17.44% | 17.94% | 14.03% |
| end equity (start 1) | 1.6827 | 1.6449 | 1.6561 | 1.5379 |
| ledger: largest error | 3.7e-14 | 2.0e-14 | 1.9e-14 | 2.4e-14 |
| funding capped / closed below zero at an open | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

The ledger adds up every hour (equity from price moves, funding, costs and losses against free money plus the worth of all positions). Hand cases pass.

Readings where the text left room (none moves the three measures of agreement unless said):
- money of a lost stake: its worth at the last mark before the hour, on the position as it then stood; a position opened in that hour: its stake;
- a case of free money below zero: a fill hour that ends with free money under -1e-12;
- stakes: units times mean entry price; over equity every hour. Return on money at stake: 365 x mean daily gain over mean stake, both in money;
- cost and funding a year: daily amount over the equity at the start of the day, mean x 365;
- a position that ends is closed in the first hour after its last trade, before anything else of that hour.

## B. Stakes lost, stakes form (coin, hour = end of the bar, side, money of start equity)

| Coin | Bar ends (UTC) | Side | Money |
|---|---|---|---|
| PEOPLEUSDT/PEOPLE/0 | 2022-01-29 14:00:00 | short | 0.00692 |
| GALAUSDT/GALA/0 | 2022-02-07 10:00:00 | short | 0.00046 |
| PEOPLEUSDT/PEOPLE/0 | 2022-05-21 17:00:00 | short | 0.00155 |
| WAVESUSDT/WAVES/0 | 2022-06-01 14:00:00 | short | 0.00091 |
| FLMUSDT/FLM/0 | 2022-07-22 13:00:00 | short | 0.00407 |
| OPUSDT/OP/0 | 2022-07-28 03:00:00 | short | 0.00007 |
| UNFIUSDT/UNFI/0 | 2022-07-29 20:00:00 | short | 0.00769 |
| GALAUSDT/GALA/0 | 2023-01-08 21:00:00 | short | 0.00227 |
| APTUSDT/APT/0 | 2023-01-14 02:00:00 | short | 0.00199 |
| FETUSDT/FET/0 | 2023-02-07 06:00:00 | short | 0.00169 |
| MASKUSDT/MASK/0 | 2023-03-18 02:00:00 | short | 0.00047 |
| XRPUSDT/XRP/0 | 2023-07-13 19:00:00 | short | 0.01129 |
| BLZUSDT/BLZ/0 | 2023-10-23 23:00:00 | short | 0.01678 |
| SEIUSDT/SEI/0 | 2023-11-24 08:00:00 | short | 0.00266 |
| OPUSDT/OP/0 | 2023-12-24 06:00:00 | short | 0.00058 |
| ARBUSDT/ARB/0 | 2024-01-02 10:00:00 | short | 0.00129 |
| ENSUSDT/ENS/0 | 2024-01-11 13:00:00 | short | 0.00338 |
| WLDUSDT/WLD/0 | 2024-02-18 02:00:00 | short | 0.00423 |
| 1000PEPEUSDT/PEPE/0 | 2024-02-27 04:00:00 | short | 0.00317 |
| 1000BONKUSDT/BONK/0 | 2024-02-29 06:00:00 | short | 0.00238 |
| 1000SHIBUSDT/SHIB/0 | 2024-03-02 01:00:00 | short | 0.00685 |
| MEMEUSDT/MEME/0 | 2024-03-02 07:00:00 | short | 0.00385 |
| PEOPLEUSDT/PEOPLE/0 | 2024-03-04 05:00:00 | short | 0.00392 |
| DOGEUSDT/DOGE/0 | 2024-03-04 07:00:00 | short | 0.00076 |
| 1000PEPEUSDT/PEPE/0 | 2024-03-04 09:00:00 | short | 0.00056 |
| 1000BONKUSDT/BONK/0 | 2024-03-04 17:00:00 | short | 0.00064 |
| 1000SHIBUSDT/SHIB/0 | 2024-03-05 02:00:00 | short | 0.00041 |
| LUNA2USDT/LUNA2/0 | 2024-03-05 15:00:00 | short | 0.00312 |
| LPTUSDT/LPT/0 | 2024-03-09 09:00:00 | short | 0.00119 |
| JUPUSDT/JUP/0 | 2024-03-16 00:00:00 | short | 0.00116 |
| PENDLEUSDT/PENDLE/0 | 2024-04-01 02:00:00 | short | 0.00016 |
| XVGUSDT/XVG/0 | 2024-04-02 21:00:00 | short | 0.00025 |
| CKBUSDT/CKB/0 | 2024-04-10 12:00:00 | short | 0.00062 |
| TRBUSDT/TRB/0 | 2024-05-08 05:00:00 | short | 0.00022 |
| HMSTRUSDT/HMSTR/0 | 2024-11-10 02:00:00 | short | 0.00506 |
| TRBUSDT/TRB/0 | 2024-11-10 12:00:00 | short | 0.00499 |
| 1000PEPEUSDT/PEPE/0 | 2024-11-13 14:00:00 | short | 0.00584 |
| XRPUSDT/XRP/0 | 2024-11-16 14:00:00 | short | 0.00303 |
| OMUSDT/OM/0 | 2024-11-17 07:00:00 | short | 0.00253 |
| HBARUSDT/HBAR/0 | 2024-11-18 02:00:00 | short | 0.00095 |
| CATIUSDT/CATI/0 | 2024-11-18 21:00:00 | short | 0.00098 |
| DOTUSDT/DOT/0 | 2024-11-23 16:00:00 | short | 0.00144 |
| POLUSDT/POL/0 | 2024-12-03 05:00:00 | short | 0.00155 |
| TRXUSDT/TRX/0 | 2024-12-04 00:00:00 | short | 0.00152 |
| 1MBABYDOGEUSDT/BABYDOGE/0 | 2024-12-07 18:00:00 | short | 0.00666 |
| COWUSDT/COW/0 | 2024-12-15 20:00:00 | short | 0.00386 |
| AGLDUSDT/AGLD/0 | 2024-12-26 01:00:00 | short | 0.00055 |

Lists of the other forms: `lost_stress.csv`, `lost_cap.csv`, `lost_dearer.csv` in the scratch folder `ml_check_v2`.

## C. Rows for trials.csv (the lead enters them)

| What | Form | Period | Return a year | Sharpe | Largest loss |
|---|---|---|---|---|---|
| second person's check, own engine | stakes | 2022-01-08 to 2024-12-31 | 0.183704 | 1.2612 | 0.0999 |
| second person's check, own engine | stress | 2022-01-08 to 2024-12-31 | 0.176125 | 1.2064 | 0.0986 |
| second person's check, own engine | cap | 2022-01-08 to 2024-12-31 | 0.178193 | 1.2327 | 0.0999 |
| second person's check, own engine | dearer | 2022-01-08 to 2024-12-31 | 0.153742 | 1.0450 | 0.1123 |

## D. Comparison with the lead's figures (opened after A to C were written; nothing above was changed)

Lead: `results/ml_coin_week_rank_v2/check/result.json`, store `.../check/daily.parquet` and `lost.csv`. Code: `check_week_rank_v2/ck_compare.py`.

| Measure of the plan | stakes form | Asked | Met |
|---|---|---|---|
| daily correlation | 1.000000000000 (largest daily gap 8e-12) | at least 0.999 | yes |
| return a year, own / lead | 18.3704456% / 18.3704455% | within 0.5 point | yes |
| same positions lost (coin, hour, side) | 47 / 47, none only on one side | the same | yes |

Stress (57 / 57), cap (47 / 47) and dearer way (675 / 675): same lost stakes, daily correlation 1.000000000000, largest gap 1e-11. Return, volatility, Sharpe ratio, largest loss,
before costs, cost, funding, traded, each year, positions opened, lost by year, mean and largest stakes, free money (no case below zero) agree for all four forms.

Differences, all in described figures, each traced to a definition; no daily series and no closing is touched:

| Figure (stakes form) | own | lead | Cause |
|---|---|---|---|
| money in lost stakes | 0.1365 of start equity; 9.64% summed over equity; 3.23% a year | 9.47% summed; 3.17% a year | The lead divides by the equity at the start of the day, and for a position that the fill of the same hour changed it takes the worth after that fill at the open, else the last close (matches all 47, 57, 47, 205 loss hours to 1e-6). Own reading: the position as it stood at the last close. The lead's counts the stake that the fill added and that was lost with it, which is nearer to the money; the plan's words "worth at the last mark before" give the own one. Verdict: none |
| share left out by scaling | 1.30% (by money) | 1.16% | lead: mean of 1 - share over all 6,575 parts (own "of a scaled part" 10.63% x 717 / 6,575 = 1.16%) |
| days with a scaled part, dearer way | 387 | 386 | own count includes the first week; 386 on the judged days. Lead's days are judged days, its share left out is over all parts |
| return on money at stake | 18.32% | 19.94% | lead: mean daily return over mean share of equity at stake (own second figure 19.94%); own first figure: mean daily gain in money over mean stake in money. The plan's words fit both; the lead's does not depend on the size of the account. The page should say which |

Not rebuilt: the closings owed to an old entry price (lead: 40 of 47), the t-values and the interval, and the no-fault test against the first version's main form (lead:
largest difference 1.2e-11), which is a form this check was not to run.

## The read

29 December 2026, after the read was run once. I ran it, so the headline figures were known to me: this is a second program, not a blind one. Taken as given: the
forecast file (hash 6cf3ecf7..., checked) and the joined tables through `v2_tables.load`. Own code: `ck_read_common.py`, `ck_read_picks.py` (steps 1 to 5),
`ck_read_run.py` with `ck_engine.py` (two lines of bookkeeping added by coin and by side; no calculation changed). Written before `v2_books` was run for comparison.

Steps 1 to 5: eligibility computed from the tables equals the forecast rows exactly (333,126 rows, 0 only in the file, 0 only own);
4,194 decisions, 327,172 coins of step 4, no empty part, 15.19 coins a side on the long side.

| Figure | stakes | at 10 bp | stress | cap | dearer way |
|---|---|---|---|---|---|
| return a year | 21.92% | 19.23% | 21.83% | 19.51% | 18.94% |
| volatility | 13.45% | 13.45% | 13.35% | 12.60% | 13.96% |
| Sharpe ratio | 1.6292 | 1.4297 | 1.6347 | 1.5490 | 1.3570 |
| largest loss | 11.11% | 11.68% | 10.66% | 10.12% | 11.04% |
| 2025: return / Sharpe / loss | 27.32% / 2.06 / 8.16% | 24.73% / 1.87 / 8.30% | 26.67% / 2.01 / 8.31% | 27.33% / 2.07 / 8.16% | 23.53% / 1.68 / 9.80% |
| 2026: return / Sharpe / loss | 16.12% / 1.18 / 11.11% | 13.34% / 0.97 / 11.68% | 16.64% / 1.24 / 10.66% | 11.14% / 0.94 / 10.12% | 14.02% / 1.01 / 11.04% |
| t / one-sided p | 2.1246 / 0.01681 | 1.8644 / 0.03113 | 2.1324 / 0.01649 | 2.0160 / 0.02190 | 1.7571 / 0.03945 |
| without 10 and 11 October 2025 | 20.26% | 17.58% | 20.17% | 17.85% | 17.22% |
| without the three best coins | 9.51% | 6.90% | 9.57% | 8.76% | 6.67% |
| before costs / cost / funding paid | 25.53% / 3.61% / -0.59% | 25.53% / 6.30% / -0.59% | 25.44% / 3.61% / -0.61% | 23.04% / 3.53% / -0.35% | 25.82% / 6.89% / -0.79% |
| before costs while net long / net short | -27.73% / 53.26% | -27.73% / 53.26% | -27.71% / 53.15% | -29.74% / 52.78% | -31.46% / 57.29% |
| stakes lost (all short); positions opened | 15; 2815 | 15; 2815 | 20; 2819 | 15; 2803 | 296; 130785 |
| money lost over day-start equity, sum | 5.12% | 5.11% | 7.50% | 5.10% | 6.91% |
| days with a scaled part; free money below zero | 281; 0 | 283; 0 | 284; 0 | 230; 0 | 230; 0 |
| stakes over equity, mean / largest | 0.952 / 1.023 | 0.952 / 1.023 | 0.952 / 1.023 | 0.911 / 1.014 | 0.995 / 1.052 |
| ledger: largest error | 1.2e-14 | 1.2e-14 | 2.5e-14 | 9.3e-15 | 1.7e-14 |

**Word by the plan's order: CONFIRMED** (above zero at 5 bp; p at most 0.05; above zero without the two days). t: Bartlett weights, 10 lags, no small-sample factor, normal tail.

### Comparison with the read (made after the table above; nothing in it was changed)

`ck_read_compare.py` (picks: `v2_books.steps` and `scores`; series: the store's `read/series/daily.parquet`), `ck_read_cap.py` (cause of the one gap).

| Measure, stakes form | own / read | Agrees |
|---|---|---|
| picks, perpetual, coins of step 1 and step 4, all 4,194 decisions | identical | yes |
| daily correlation; largest daily gap | 1.000000000000; 6e-12 | yes |
| return a year | 21.9154% / 21.9154% | yes |
| positions lost | 15 / 15 (9 in 2025, 6 in 2026). The read stores no list of them; with daily series equal to 2e-11 no other closing is possible | yes |
| word | CONFIRMED / CONFIRMED | yes |

Also equal: 2025 and 2026, volatility, Sharpe ratio, largest loss, cost, without the two days (20.26%), without the three best coins (9.51%), at 10 bp (19.23%), stress (21.83%),
dearer way (18.94%), each with a daily correlation of 1.000000000000.

**Rest book** (own regression; signals by the formulas of `crypto_signals.signals` on the daily panels of `v2_books.Panels`, so the panels are not rebuilt): picks identical on all
decisions; return 11.0683% / 11.0683%, daily correlation 1.000000000000.

**Ties.** With the drawing the plan fixes (same seed, same table) no decision has other picks. In 4 decisions two scores at the edge of a fifth lie within 0.00001, so that another
drawing could have decided there. The final score differs by more than 0.0001 in 8 decisions (largest 0.016): two coins whose volatility is equal to 2 parts in a million swap
ranks (log returns in single precision in the imported code, in double precision here). No pick changes.

| Difference | own | read | Cause | Who is right |
|---|---|---|---|---|
| cap, return a year (110 days apart, at most 0.01% a day) | 19.5135% | 19.5150% | I worked the cap out at the fill, on the parts then alive and the coins that then trade; the read at the decision h, on the parts that will outlive the fill and all coins of the new part (`wr_engine.sized`, as in the first version). Run with that timing my engine gives the read's series to 6e-12 (19.5150%) | the read: sizes are fixed at h, mine used what is known only at the fill. Described form, no gate. The check of 2022 to 2024 agreed because the two came to the same there |
| one-sided p | 0.01681 (t 2.1246) | 0.01705 (t 2.1231) | the read's t divides the variance by n - 1 (own t x sqrt(691/692) equals it) and takes p from a t distribution with 691 degrees of freedom | the read: the plan names `bench.stats.mean_t`. No bearing on the word |
| long and short side before costs | -27.73% / 53.26% by the side of the net position | -29.13% / 54.65% by the side of the parts | two ways of splitting; both add up to 25.53% | the plan says "both sides" and no more; the page should say "long and short parts" |
| money in lost stakes, over the equity | 5.12% | 5.115% | worth after the fill for a position changed in that hour (as in 2022 to 2024) | as before |

Not rebuilt: known part, 60 largest, the two forms with leverage, closings owed to an old entry price, rank correlation by quarter, the figures beside (Bitcoin, coin trend, SPY),
and the tables and forecasts themselves (taken as given).

**Ruff.** The folder is clean (`ruff check` and `ruff format --check`). Line breaks, docstrings, one renamed variable, two `strict=True`, unused imports; no calculation changed.
Run again afterwards: the check of 2022 to 2024 gives an identical `figures.json` and identical picks (stakes 18.3704456%, 47 lost) and the same agreement with the lead's series; the
rebuild of the read gives the same figures and picks. `ck_engine.py` got, for the read, bookkeeping by coin and by side; with it the figures of 2022 to 2024 are unchanged.

Rows for trials.csv (second program, no new variant): "second person's rebuild of the read, own engine", forms stakes, at 10 bp, stress, cap, dearer way, rest book,
8 January 2025 to 30 November 2026: return 0.219154, 0.192336, 0.218283, 0.195135, 0.189376, 0.110683; Sharpe 1.6292, 1.4297, 1.6347, 1.5490, 1.3570, 1.0101.
