# models-r05, extension: thin shares, cost and count

30 December 2026, lead. Programs `scripts/research/center/models/r05_thin.py` (measured) and `r05_thin_chances.py` (arithmetic). **No return of a rule or signal was computed.** Returns after a decision day enter only in books drawn by lot, each year's mean taken out.

**The lines.** 0.1 to 2 million dollars a day (middle of 63 sessions, prices of 2021): below 0.1 a stake of 1,000 dollars is more than 1% of a day; above 2 the first count begins. From 2 dollars: half a cent, the least half spread, is then at most a quarter of a per cent. Other conditions as in `models-r05_counts.md`. The lines were not counted a second way.

**How the cost was measured.** Estimate of Abdi and Ranaldo from high, low and close, share by share and year. It runs high after 2001 and swells with volatility (2008), so each period is scaled by trade data over estimate, both as the middle of all listed shares. That assumes the same relative error in thin shares, which nobody has checked. **The scaled figures are therefore the kind reading.** The desk's own closing auctions and minute bars of 2016 to 2021 gave 0.22 to 0.25% a side under 0.5 million where covered, 0.79% charged where not (97% of the cases); 0.42% over the band is the careful reading.

## Half spread a side in per cent, by dollars a day in prices of 2021 (price from 2 dollars)
Scaled = estimate times (median from trade data over median estimate, both over all listed shares of the period).

| Years | all listed: estimate | trade data | ratio | 0.1 to 0.25 m: median / mean -> scaled | 0.25 to 0.5 m: median / mean -> scaled | 0.5 to 1 m: median / mean -> scaled | 1 to 2 m: median / mean -> scaled | 2 to 5 m: median / mean -> scaled |
|---|---|---|---|---|---|---|---|---|
| 1999-2000 | 0.74 | 0.840 | 1.14 | 1.06 / 1.17 -> 1.22 / 1.33 (tick 0.06) | 0.76 / 0.83 -> 0.87 / 0.95 (tick 0.05) | 0.52 / 0.62 -> 0.59 / 0.71 (tick 0.04) | 0.32 / 0.48 -> 0.37 / 0.55 (tick 0.03) | 0.25 / 0.38 -> 0.29 / 0.43 (tick 0.02) |
| 2001-2002 | 0.65 | 0.630 | 0.96 | 0.86 / 0.93 -> 0.83 / 0.89 (tick 0.06) | 0.66 / 0.71 -> 0.63 / 0.68 (tick 0.05) | 0.60 / 0.64 -> 0.58 / 0.61 (tick 0.04) | 0.46 / 0.51 -> 0.44 / 0.49 (tick 0.03) | 0.29 / 0.37 -> 0.28 / 0.36 (tick 0.03) |
| 2003-2007 | 0.36 | 0.155 | 0.43 | 0.61 / 0.64 -> 0.26 / 0.28 (tick 0.06) | 0.54 / 0.54 -> 0.23 / 0.23 (tick 0.05) | 0.48 / 0.47 -> 0.21 / 0.20 (tick 0.04) | 0.45 / 0.44 -> 0.19 / 0.19 (tick 0.04) | 0.34 / 0.35 -> 0.15 / 0.15 (tick 0.03) |
| 2008-2011 | 0.57 | 0.125 | 0.22 | 0.94 / 1.05 -> 0.21 / 0.23 (tick 0.08) | 0.83 / 0.90 -> 0.18 / 0.20 (tick 0.07) | 0.75 / 0.83 -> 0.16 / 0.18 (tick 0.06) | 0.65 / 0.71 -> 0.14 / 0.16 (tick 0.05) | 0.49 / 0.52 -> 0.11 / 0.11 (tick 0.03) |
| 2012-2015 | 0.24 | 0.090 | 0.38 | 0.62 / 0.64 -> 0.23 / 0.24 (tick 0.07) | 0.44 / 0.45 -> 0.17 / 0.17 (tick 0.05) | 0.36 / 0.37 -> 0.14 / 0.14 (tick 0.04) | 0.28 / 0.29 -> 0.11 / 0.11 (tick 0.04) | 0.22 / 0.24 -> 0.08 / 0.09 (tick 0.03) |
| 2016-2021 | 0.27 | 0.090 | 0.33 | 0.71 / 0.80 -> 0.24 / 0.27 (tick 0.07) | 0.54 / 0.63 -> 0.18 / 0.21 (tick 0.05) | 0.44 / 0.53 -> 0.15 / 0.18 (tick 0.05) | 0.34 / 0.44 -> 0.11 / 0.15 (tick 0.04) | 0.24 / 0.33 -> 0.08 / 0.11 (tick 0.03) |

## Names

| Year | from 2 dollars | from 5 | from 1 | gone by 2021 | gone within a year | of these badly | over the counter within a year | days without trade | middle price | under 5 dollars | middle, million a day |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1999 | 2179 | 1872 | 2236 | 78.3% | 11.8% | 1.6% | 0.4% | 0.2% | 12.1 | 14% | 0.42 |
| 2000 | 1902 | 1541 | 1994 | 76.0% | 11.2% | 2.8% | 0.5% | 0.2% | 10.7 | 19% | 0.45 |
| 2001 | 1525 | 1262 | 1620 | 72.1% | 7.1% | 1.6% | 0.4% | 0.2% | 11.8 | 17% | 0.46 |
| 2002 | 1410 | 1135 | 1496 | 69.2% | 4.8% | 0.5% | 0.8% | 0.1% | 11.6 | 20% | 0.48 |
| 2003 | 1463 | 1187 | 1536 | 67.9% | 5.8% | 0.2% | 0.7% | 0.1% | 11.7 | 19% | 0.46 |
| 2004 | 1351 | 1098 | 1442 | 67.2% | 6.2% | 0.4% | 1.1% | 0.2% | 12.0 | 19% | 0.54 |
| 2005 | 1264 | 998 | 1355 | 65.9% | 5.5% | 0.2% | 1.1% | 0.2% | 11.2 | 21% | 0.55 |
| 2006 | 1196 | 948 | 1276 | 66.1% | 7.3% | 0.3% | 1.1% | 0.2% | 10.9 | 21% | 0.55 |
| 2007 | 1074 | 833 | 1164 | 65.9% | 7.4% | 0.7% | 1.4% | 0.2% | 10.1 | 23% | 0.54 |
| 2008 | 932 | 650 | 1040 | 61.2% | 4.8% | 1.0% | 1.6% | 0.1% | 7.7 | 31% | 0.61 |
| 2009 | 971 | 656 | 1098 | 55.1% | 5.2% | 0.3% | 0.5% | 0.1% | 7.2 | 33% | 0.60 |
| 2010 | 1024 | 743 | 1116 | 52.1% | 7.8% | 0.3% | 1.2% | 0.1% | 8.4 | 28% | 0.63 |
| 2011 | 946 | 698 | 1032 | 48.4% | 6.5% | 0.6% | 1.2% | 0.0% | 8.9 | 26% | 0.64 |
| 2012 | 966 | 738 | 1038 | 44.4% | 5.9% | 0.4% | 0.5% | 0.0% | 9.8 | 24% | 0.60 |
| 2013 | 941 | 742 | 1014 | 41.9% | 6.5% | 0.4% | 0.8% | 0.1% | 11.3 | 21% | 0.59 |
| 2014 | 885 | 702 | 976 | 38.2% | 6.1% | 0.6% | 0.7% | 0.1% | 11.6 | 21% | 0.65 |
| 2015 | 829 | 658 | 910 | 35.6% | 6.2% | 0.9% | 1.1% | 0.0% | 10.8 | 21% | 0.64 |
| 2016 | 886 | 695 | 970 | 32.7% | 7.0% | 0.3% | 0.8% | 0.0% | 10.3 | 22% | 0.59 |
| 2017 | 872 | 660 | 967 | 26.8% | 7.3% | 1.0% | 1.0% | 0.0% | 10.6 | 24% | 0.61 |
| 2018 | 807 | 616 | 908 | 19.3% | 5.1% | 0.8% | 0.7% | 0.0% | 10.8 | 24% | 0.60 |
| 2019 | 813 | 613 | 914 | 13.4% | 4.5% | 0.8% | 0.8% | 0.0% | 10.5 | 25% | 0.58 |
| 2020 | 834 | 595 | 956 | 8.4% | 4.7% | 0.4% | 0.3% | 0.1% | 9.0 | 29% | 0.60 |
| 2021 | 931 | 694 | 1022 | 2.9% | 2.9% | 0.2% | 0.1% | 0.0% | 10.0 | 25% | 0.65 |

## Spread a year of long-only books of 150 names by lot (each year's mean taken out)

| Span | months | unhedged | less the thin list | less IWM, one to one | best ratio (known only afterwards) | less IWM at that ratio | thin list less IWM |
|---|---|---|---|---|---|---|---|
| 2003-2009 | 84 | 25.4% | 4.0% | 7.2% | 1.07 | 7.0% | 6.0% |
| 2010-2021 | 143 | 22.9% | 4.0% | 7.1% | 0.99 | 7.1% | 5.9% |
| 2003-2021 | 227 | 23.9% | 4.0% | 7.1% | 1.02 | 7.1% | 5.9% |

## Turnover and make-up, thin list

Bought a month as a share of the side (the same is sold), all inputs with equal weights, 1999 to 2009

| Way of holding | long side | short side |
|---|---|---|
| plain | 53% | 55% |
| band 10/30 | 23% | 23% |
| band 10/50 | 15% | 17% |
| three parts, each held three months | 22% | 23% |

Rank against the month before (Spearman)

| Input | link |
|---|---|
| strength of 12 months less the last | 0.88 |
| the same, even path | 0.85 |
| last month x busy | -0.01 |
| calm over a year | 0.98 |
| largest days x good market | 0.42 |
| near the year's high | 0.83 |
| all, equal weights | 0.75 |
| fallen in years 2 and 3 | 0.94 |
| same month of earlier years | -0.02 |

What the outer tenths are

| Side | rank 1-500 | -1000 | -2000 | beyond | under three years on file | under 10 dollars | swing a year, middle share |
|---|---|---|---|---|---|---|---|
| best | 0% | 0% | 5% | 95% | 13% | 27% | 39% |
| worst | 0% | 0% | 3% | 97% | 16% | 84% | 80% |

## Chances (`r05_thin_chances.py`)

```
2003-2009 full kind     gross  8.8 cost 0.6 hedge 0.3 -> +7.8 | swing 7.1: seen in  90%, Sharpe +1.10, 0.75 shown in  82% | swing 9: seen in  74%, Sharpe +0.87, 0.75 shown in  62%
2003-2009 full careful  gross  8.8 cost 1.5 hedge 0.3 -> +6.9 | swing 7.1: seen in  83%, Sharpe +0.98, 0.75 shown in  73% | swing 9: seen in  65%, Sharpe +0.77, 0.75 shown in  52%
2003-2009 half kind     gross  4.4 cost 0.6 hedge 0.3 -> +3.4 | swing 7.1: seen in  36%, Sharpe +0.48, 0.75 shown in  24% | swing 9: seen in  26%, Sharpe +0.38, 0.75 shown in  16%
2003-2009 half careful  gross  4.4 cost 1.5 hedge 0.3 -> +2.6 | swing 7.1: seen in  25%, Sharpe +0.36, 0.75 shown in  15% | swing 9: seen in  19%, Sharpe +0.29, 0.75 shown in  11%
2010-2021 full kind     gross  5.3 cost 0.6 hedge 0.3 -> +4.3 | swing 7.1: seen in  68%, Sharpe +0.61, 0.75 shown in  31% | swing 9: seen in  51%, Sharpe +0.48, 0.75 shown in  17%
2010-2021 full careful  gross  5.3 cost 1.5 hedge 0.3 -> +3.4 | swing 7.1: seen in  51%, Sharpe +0.49, 0.75 shown in  18% | swing 9: seen in  37%, Sharpe +0.38, 0.75 shown in  10%
2010-2021 half kind     gross  2.6 cost 0.6 hedge 0.3 -> +1.7 | swing 7.1: seen in  20%, Sharpe +0.24, 0.75 shown in   4% | swing 9: seen in  16%, Sharpe +0.19, 0.75 shown in   3%
2010-2021 half careful  gross  2.6 cost 1.5 hedge 0.3 -> +0.8 | swing 7.1: seen in  11%, Sharpe +0.11, 0.75 shown in   1% | swing 9: seen in   9%, Sharpe +0.09, 0.75 shown in   1%
2022-2026 full kind     gross  5.3 cost 0.6 hedge 0.3 -> +4.3 | swing 7.1: seen in  38%, Sharpe +0.61, 0.75 shown in  38% | swing 9: seen in  28%, Sharpe +0.48, 0.75 shown in  27%
2022-2026 full careful  gross  5.3 cost 1.5 hedge 0.3 -> +3.4 | swing 7.1: seen in  28%, Sharpe +0.49, 0.75 shown in  28% | swing 9: seen in  21%, Sharpe +0.38, 0.75 shown in  21%
2022-2026 half kind     gross  2.6 cost 0.6 hedge 0.3 -> +1.7 | swing 7.1: seen in  13%, Sharpe +0.24, 0.75 shown in  13% | swing 9: seen in  11%, Sharpe +0.19, 0.75 shown in  11%
2022-2026 half careful  gross  2.6 cost 1.5 hedge 0.3 -> +0.8 | swing 7.1: seen in   8%, Sharpe +0.11, 0.75 shown in   8% | swing 9: seen in   7%, Sharpe +0.09, 0.75 shown in   7%
Lead after costs that a Sharpe ratio of 0.75 needs: {7.1: 5.3, 9: 6.8}
```

"150 names by lot" swing 7.1% against IWM: the least a real choice can have. 9% is assumed for a choice that leans to strong or calm shares. The unhedged spread is measured from the day after one month end to the day after the next; IWM alone has 22% on those days and 19% from month end to month end.
