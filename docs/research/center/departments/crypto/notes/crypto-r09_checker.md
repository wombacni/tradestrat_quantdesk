# crypto-r09: checker

## 1. Own figures (saved before the lead's files were opened)

Code: `scripts/research/center/crypto/r09_check.py`. Choices where the page is open: one stamp per symbol and hour; threshold ">="; tradable = 288 bars ending at the stamp >= USD 1m and last bar >= USD 100k; cap of five taken among the stamps at the threshold, ties by name; receiving side of a negative rate = long; calm stamp = any funding row 2020-24.
Rows 2,821,716; without copies 2,821,714 (no ...SETTLED folder; two double hours in CATUSDT 2026). Off the full hour: at most 1.0 s.

A/B, stamps / days / contracts
| from | 2021-24 all | neg | pos | 2025-26 all | neg | tradable all | neg | pos |
|---|---|---|---|---|---|---|---|---|
| 0.1% | 23510/1362/355 | 8763/1256/317 | 14747/446/292 | 45864/699/585 | 40774/699/557 | 17704/1320/326 | 7225/1228/295 | 10479/291/260 |
| 0.2% | 8715/1030/288 | 4156/959/271 | 4559/166/142 | 21484/698/532 | 20526/696/505 | 7078/988/268 | 3752/935/256 | 3326/106/125 |
| 0.3% | 4162/832/258 | 2731/785/248 | 1431/79/121 | 13456/689/504 | 13054/685/474 | 3534/797/247 | 2531/762/239 | 1003/46/111 |
| 0.5% | 1801/577/213 | 1643/562/209 | 158/24/59 | 7152/657/429 | 7016/656/413 | 1661/554/204 | 1558/545/202 | 103/10/47 |
| 1.0% | 555/236/97 | 552/236/97 | 3/3/3 | 2414/544/324 | 2376/542/309 | 525/226/91 | 525/226/91 | 0 |

Negative tradable stamps by year 2021/22/23/24: 0.1% 1145/1932/2196/1952; 0.2% 534/894/1274/1050; 0.3% 376/585/860/710; 0.5% 238/353/556/411; 1% 12/87/266/160.
Middle USD before/after (neg): 0.1% 873,515/1,724,441; 0.2% 1,364,826/2,865,488; 0.3% 1,947,585/3,895,533; 0.5% 2,765,866/5,709,006; 1% 5,997,401/12,889,570.

C, sd % / error by day % (windows -5+5, +5+15, +5+35, +5+65, -30-5); sd with own random signs
| cut | n | -5+5 | +5+15 | +5+35 | +5+65 | -30-5 |
|---|---|---|---|---|---|---|
| 0.3 all 21-23 | 1821 | 2.277/.0775 | 2.331/.2453 | 3.535/.1786 | 4.517/.3776 | 3.281/.2899 |
| 0.3 all 2024 | 710 | 1.763/.0901 | 1.650/.0596 | 2.531/.0968 | 3.577/.1263 | 2.378/.0862 |
| 0.3 all 21-24 | 2531 | 2.147/.0612 | 2.169/.1773 | 3.284/.1314 | 4.274/.2740 | 3.055/.2100 |
| 0.3 max5 21-23 | 1667 | 2.356/.0808 | 2.177/.0671 | 3.578/.1041 | 4.358/.1532 | 3.098/.0889 |
| 0.3 max5 2024 | 709 | 1.764/.0903 | 1.651/.0597 | 2.531/.0964 | 3.578/.1261 | 2.380/.0863 |
| 0.3 max5 21-24 | 2376 | 2.198/.0628 | 2.035/.0503 | 3.301/.0785 | 4.141/.1139 | 2.902/.0675 |
| 0.5 all 21-23 | 1147 | 2.651/.1177 | 2.573/.3219 | 3.967/.1848 | 5.001/.4616 | 3.655/.3534 |
| 0.5 all 2024 | 411 | 2.025/.1377 | 1.852/.0852 | 2.736/.1321 | 3.954/.1777 | 2.815/.1350 |
| 0.5 all 21-24 | 1558 | 2.504/.0939 | 2.411/.2380 | 3.683/.1404 | 4.747/.3430 | 3.452/.2626 |
| 0.5 max5 21-23 | 1052 | 2.748/.1266 | 2.410/.0844 | 4.075/.1322 | 4.898/.2006 | 3.558/.1345 |
| 0.5 max5 2024 | 411 | as all 2024 | | | | |
| 0.5 max5 21-24 | 1463 | 2.567/.0989 | 2.267/.0652 | 3.747/.1020 | 4.651/.1526 | 3.367/.1039 |

D: tradable stamps from 0.2%: 7078; with a calm stamp 6934 (6744 if the calm stamp must itself be tradable). Negative 3752: 3608 (3441).
Coverage: 752 stamps from 0.1% in 2021-24 belong to 23 symbols with no bar row (never "tradable").

## 2. Comparison with the lead's three note files (opened after section 1 was saved)

| figure | lead | checker | cause |
|---|---|---|---|
| rows / without copies | 2821716 / 2821714 | same | |
| A 2021-24, B all cells (also by year, middle USD) | | identical | |
| A 2025-26 from 0.1% all / neg | 45862 / 40772 | 45864 / 40774 | CATUSDT has two rows in two hours (rate 0, then 1 s later not 0); lead keeps the zero row, I the larger |
| A 2025-26 from 0.2% all / neg | 21483 / 20525 | 21484 / 20526 | same (one of the two rows) |
| latest offset from the full hour | 0.047 s | 1.002 s | same two rows |
| C: stamps, days, contracts, n (60 cells) | | identical | |
| C: error of a mean by day (60 cells) | | largest gap 0.05 bp | rounding |
| C: sd (60 cells) | 204 (worst cell) | 202.5 | random signs; with the lead's draw I get 203.5 |
| D from 0.2%, with calm stamp | 6934 (controls.csv) | 6934, same calm stamp each | |
| D negative -0.3% / -0.5% | 2423 / 1485 | 2423 / 1485 | |

Store bars against the published 5m zips: 2400 bars at 400 drawn stamps (-0.3% or lower), open, close and dollars, 0 mismatches.
No difference moves a figure of 2021-24.

## 3. Faults and open points

1. **Data gap, in both runs (same source):** the archive has no funding files for the first listing of ICP
   (bars 2021-05 to 2022-06), TLM (2021-07 to 2022-06) and BNX (2022-04 to 2023-01): 1015 full trading days.
   Their stamps are missing from 2021-2023 counts; "ended ones included" is not complete. Size of the gap unknown.
2. **Latent bug, no effect today:** `r09_scatter.py` (`names = {symbol: i}`) and `spread()` in `r09_scatter2.py` keep
   only the last bar row of a relisted symbol (BNX, ICP, TLM). `r09_count.py` handles both. Harmless only because of 1.
3. **Filter known late:** for -30..-5 and -5..+5 the entry lies before the last five minutes are complete, and before
   the rate is final. The page says "shown apart" for the five minutes, but the note has no count without them:
   with the 24-hour condition alone, negative from 0.3% are 2624 stamps (2531 with both); all from 0.1% 22750 (17704).
4. 752 stamps from 0.1% (104 from -0.3%) of 23 symbols without bars are never "tradable" (lead shows "with bars 97%").
5. Page leaves open: two rows of one symbol in one hour; order of the random signs; whether the cap of five is taken
   among tradable stamps at the threshold (both did); whether a calm stamp must be tradable (if so: 6744, not 6934).
6. No mean, median or sign of a price move in either program; bar offsets of the five windows are right; no double count.
