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
