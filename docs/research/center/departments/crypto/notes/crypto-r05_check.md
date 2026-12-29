# crypto-r05, checker: the rank correlations of point 3

29 December 2026. Own code, from the holdings and the raw files of Binance: [r05_check.py](../../../../../../scripts/research/center/crypto/r05_check.py). Written from the sections "The measure" and "Definitions of the count" alone; the other member's code and figures were not opened. No price and no return was read (klines: stamp and quote volume only), no holding joined to a price.

## Outcome

- **No series of the list comes near 0.8.** Highest middle of the absolute daily correlation of the main form: (i) 0.246, then (b) 0.240. Cleaned of noise: 0.254 and 0.247. No other set or reading computed lifts the middle over the whole span above 0.33; the highest single quarter is (b) in 2026Q3 at 0.356.
- **Split half:** the two halves rank alike, 0.891 (Spearman-Brown 0.942); second split 0.889; second form 0.986.
- **Coins a day:** at 100 effective votes and 10 million there are at least 45 on every day from 2025-09-30 to 2026-12-25 (452 days; middle 63, most 84, least on 2025-10-11). No day under 20. 28 and 29 Sep 2025 lack three pictures; 26 to 28 Dec 2026 cannot be counted (raw daily files of Binance end 24 Dec).

Correlations are Spearman between the coins of the set, day by day, over 452 days ((c), (d): 427, December funding missing). 131 coins are in the set on some day. Coin-days of the set with a value: (a) 1.000, (c) 0.945.

## Main form

| Against | middle of abs | middle | mean | p10 | p90 |
|---|---|---|---|---|---|
| (a) accounts long over short, all | 0.100 | 0.059 | 0.054 | -0.121 | 0.216 |
| (b) top traders' accounts less all | 0.240 | 0.240 | 0.220 | 0.024 | 0.416 |
| (c) funding Binance 7 days | 0.194 | 0.194 | 0.181 | -0.007 | 0.340 |
| (d) funding Binance last day | 0.138 | 0.130 | 0.121 | -0.051 | 0.293 |
| (e) Hyperliquid rate in the picture | 0.161 | 0.156 | 0.152 | -0.010 | 0.311 |
| (f) change of open interest, 7 days | 0.103 | -0.066 | -0.051 | -0.219 | 0.121 |
| (g) open interest in dollars | 0.093 | 0.057 | 0.061 | -0.094 | 0.240 |
| (h) open interest to dollars traded | 0.104 | -0.093 | -0.104 | -0.282 | 0.047 |
| (i) top traders by money | 0.246 | 0.246 | 0.257 | 0.122 | 0.408 |

Where the middle is near zero the middle of the absolute values stays near 0.1 by chance alone ((a), (f), (g), (h)): the line of 0.8 is far either way.

Middle of the daily figures (signed) by quarter; 2025Q3 is one day.

| | 2025Q3 | 2025Q4 | 2026Q1 | 2026Q2 | 2026Q3 | 2026Q4 |
|---|---|---|---|---|---|---|
| (a) | +0.314 | +0.163 | +0.079 | +0.045 | -0.006 | +0.003 |
| (b) | +0.114 | +0.056 | +0.141 | +0.277 | +0.356 | +0.299 |
| (c) | +0.274 | +0.171 | +0.281 | +0.227 | +0.103 | +0.221 |
| (d) | +0.060 | +0.127 | +0.189 | +0.154 | +0.052 | +0.119 |
| (e) | -0.005 | +0.132 | +0.175 | +0.183 | +0.129 | +0.141 |
| (f) | +0.198 | -0.032 | -0.043 | -0.075 | -0.057 | -0.103 |
| (g) | +0.092 | +0.198 | +0.132 | -0.012 | -0.003 | +0.001 |
| (h) | -0.304 | -0.281 | -0.019 | -0.067 | +0.012 | -0.126 |
| (i) | +0.175 | +0.231 | +0.172 | +0.274 | +0.265 | +0.334 |

### Without the five largest coins of the day's set

Largest by median dollars traded (chosen); beside it by open interest in dollars.

| Against | middle of abs | middle | mean | p10 | p90 | by open interest: middle of abs |
|---|---|---|---|---|---|---|
| (a) accounts long over short, all | 0.087 | 0.036 | 0.040 | -0.119 | 0.211 | 0.098 |
| (b) top traders' accounts less all | 0.214 | 0.214 | 0.203 | 0.033 | 0.359 | 0.213 |
| (c) funding Binance 7 days | 0.203 | 0.203 | 0.196 | 0.010 | 0.359 | 0.209 |
| (d) funding Binance last day | 0.140 | 0.134 | 0.127 | -0.042 | 0.304 | 0.142 |
| (e) Hyperliquid rate in the picture | 0.156 | 0.154 | 0.159 | -0.019 | 0.333 | 0.153 |
| (f) change of open interest, 7 days | 0.105 | -0.055 | -0.050 | -0.220 | 0.143 | 0.106 |
| (g) open interest in dollars | 0.138 | 0.134 | 0.128 | -0.033 | 0.305 | 0.144 |
| (h) open interest to dollars traded | 0.115 | -0.107 | -0.113 | -0.276 | 0.043 | 0.107 |
| (i) top traders by money | 0.242 | 0.242 | 0.243 | 0.089 | 0.389 | 0.248 |

## Second form, by heads

| Against | middle of abs | middle | mean | p10 | p90 |
|---|---|---|---|---|---|
| (a) accounts long over short, all | 0.170 | 0.170 | 0.181 | 0.042 | 0.330 |
| (b) top traders' accounts less all | 0.272 | -0.272 | -0.262 | -0.483 | -0.046 |
| (c) funding Binance 7 days | 0.203 | 0.198 | 0.191 | 0.001 | 0.374 |
| (d) funding Binance last day | 0.153 | 0.127 | 0.114 | -0.112 | 0.318 |
| (a) accounts long over short, all, without 5 | 0.124 | 0.118 | 0.130 | -0.047 | 0.310 |
| (b) top traders' accounts less all, without 5 | 0.255 | -0.255 | -0.255 | -0.435 | -0.061 |
| (c) funding Binance 7 days, without 5 | 0.204 | 0.200 | 0.192 | -0.005 | 0.378 |
| (d) funding Binance last day, without 5 | 0.160 | 0.137 | 0.120 | -0.103 | 0.329 |

By quarter.

| | 2025Q3 | 2025Q4 | 2026Q1 | 2026Q2 | 2026Q3 | 2026Q4 |
|---|---|---|---|---|---|---|
| (a) | +0.122 | +0.113 | +0.164 | +0.165 | +0.269 | +0.147 |
| (b) | -0.070 | -0.095 | -0.275 | -0.392 | -0.414 | -0.272 |
| (c) | +0.038 | +0.148 | +0.163 | +0.241 | +0.231 | +0.243 |
| (d) | -0.146 | +0.115 | +0.083 | +0.153 | +0.074 | +0.185 |

**Main form against second form**

| Against | middle of abs | middle | mean | p10 | p90 |
|---|---|---|---|---|---|
| second form | 0.448 | 0.448 | 0.429 | 0.244 | 0.586 |

By quarter: 2025Q3 0.462, 2025Q4 0.577, 2026Q1 0.437, 2026Q2 0.413, 2026Q3 0.251, 2026Q4 0.472.

## Split half (own random split: splitmix64 of the account number, the same half every day)

| Halves | split 1: middle | p10 | p90 | split 2: middle |
|---|---|---|---|---|
| main form, each half with its own middle holding (chosen) | 0.891 | 0.843 | 0.926 | 0.889 |
| main form, middle holding of all holders | 0.892 | 0.846 | 0.926 | 0.889 |
| second form | 0.986 | 0.975 | 0.991 | 0.987 |

By quarter, main form: 2025Q3 0.943, 2025Q4 0.902, 2026Q1 0.876, 2026Q2 0.885, 2026Q3 0.904, 2026Q4 0.890.

Cleaned figure = middle of abs / root of reliability. Reliability: half against half 0.891; lifted to the whole measure 0.942 (chosen).

| Against | cleaned (chosen) | with the unlifted half figure | day by day, then middle |
|---|---|---|---|
| (a) | 0.103 | 0.105 | 0.104 |
| (b) | 0.247 | 0.254 | 0.246 |
| (c) | 0.200 | 0.206 | 0.201 |
| (d) | 0.143 | 0.147 | 0.142 |
| (e) | 0.166 | 0.171 | 0.167 |
| (f) | 0.107 | 0.110 | 0.107 |
| (g) | 0.096 | 0.099 | 0.096 |
| (h) | 0.108 | 0.111 | 0.108 |
| (i) | 0.254 | 0.261 | 0.254 |

## Coins a day

Line of 100 effective votes and 10 million, by month.

| Month | least | middle |
|---|---|---|
| 2025-09 | 70 | 70 |
| 2025-10 | 45 | 62 |
| 2025-11 | 59 | 64 |
| 2025-12 | 63 | 64 |
| 2026-01 | 61 | 63 |
| 2026-02 | 57 | 60 |
| 2026-03 | 57 | 60 |
| 2026-04 | 55 | 57 |
| 2026-05 | 60 | 63 |
| 2026-06 | 57 | 61 |
| 2026-07 | 59 | 63 |
| 2026-08 | 54 | 56 |
| 2026-09 | 57 | 72.5 |
| 2026-10 | 72 | 80 |
| 2026-11 | 64 | 69 |
| 2026-12 | 59 | 64 |

Other lines.

| Dollars traded / effective votes | least | middle | most | days under 20 |
|---|---|---|---|---|
| 10 million / 50 | 56 | 73 | 91 | 0 |
| **10 million / 100** | 45 | 63 | 84 | 0 |
| 10 million / 200 | 21 | 45 | 68 | 0 |
| 5 million / 50 | 66 | 86 | 108 | 0 |
| 5 million / 100 | 45 | 68 | 94 | 0 |
| 5 million / 200 | 21 | 47 | 73 | 0 |
| 10 million / 100 on each of the three days | 44 | 61 | 83 | 0 |
| rankable by the confirmed rule / 100 (to 30 Nov) | 24 | 43 | 62 | 0 |

Middle of the absolute daily correlation of the main form on those sets.

| Set | (a) | (b) | (c) | (d) | (e) |
|---|---|---|---|---|---|
| 10m_100 (chosen) | 0.100 | 0.240 | 0.194 | 0.138 | 0.161 |
| 10m_50 | 0.079 | 0.220 | 0.137 | 0.107 | 0.139 |
| 10m_200 | 0.109 | 0.329 | 0.173 | 0.136 | 0.150 |
| 5m_100 | 0.101 | 0.182 | 0.185 | 0.127 | 0.152 |
| votes_all3 | 0.102 | 0.236 | 0.193 | 0.131 | 0.154 |
| rankable_100 | 0.132 | 0.281 | 0.206 | 0.150 | 0.177 |

## Hand check: BIO, set of 15 June 2026

Plain loops over the rows of three pictures, apart from the vectorised code. A full vote = holding at or above the coin's middle holding. Every holder's vote is divided by his number of coins before adding.

| Picture | holders | middle holding (coins) | long full: holders / weight | long part | short full | short part | weight long | weight short | crowd | effective votes |
|---|---|---|---|---|---|---|---|---|---|---|
| 13 Jun | 411 | 5,378 | 113 / 60.31 | 115 / 11.39 | 93 / 8.57 | 90 / 1.84 | 71.69 | 10.40 | +0.7466 | 100.3 |
| 14 Jun | 394 | 5,311 | 103 / 60.90 | 120 / 10.87 | 94 / 7.17 | 77 / 1.57 | 71.78 | 8.74 | +0.7829 | 97.2 |
| 15 Jun | 400 | 3,949 | 116 / 70.31 | 109 / 4.90 | 89 / 7.12 | 86 / 2.81 | 75.21 | 9.94 | +0.7666 | 101.7 |

- 15 June: (75.21 - 9.94) / (75.21 + 9.94) = 0.7666. Measure = (0.7466 + 0.7829 + 0.7666) / 3 = **0.7654**; the vectorised code gives the same to 16 places.
- The coin is in the set (101.7 on day d). Asked on all three days it would be out (97.2 on 14 June).
- By heads on 15 June: 225 long, 175 short.
- Binance side of the same coin and day, checked against the source lines: the last stamp used is 23:55 of the day before on all three days; median dollars traded over 16 May to 14 June and both funding figures recomputed from the raw files agree. No value is repeated here (terms of the archive).

## Checks

- Snapshot: every value used is stamped 23:55, five minutes before 00:00; the one-hour limit never binds.
- The raw metrics files are **not sorted by time** inside; a reader that takes the last line gets a wrong stamp. Mine sorts.
- Alignment: Hyperliquid's rate (e) against Binance's funding of the last day (d) ranks the coins of the set at 0.46 (middle of daily figures).
- Names: kX to 1000X through `r04_names.canon` (which also pairs kNEIRO with NEIROUSDT, **doubtful**, never in the set). Renamings and double tickers from the same file: LITUSDT counts only from 20 Dec 2025; TON and GRAM are two names on both exchanges and both are used. Without a partner in the raw store: APEX, BLAST, CASHCAT, LAUNCHCOIN, MNT, PURR, XTEN, YZY (PAXG and USTC are no coins). Where two contracts of one name had a bar on a day, the one with more dollars traded. That a ticker is the same coin on both exchanges was **not tested** (no price).

## Where the plan can be read in two ways

"Chosen" is what the tables above use. Figures are the middle of the absolute daily correlation, main form.

| Question | Chosen | Other reading | What changes |
|---|---|---|---|
| Effective votes on which pictures | day d | each of d-2, d-1, d | least coins 45 to 44, middle 63 to 61; (a) to (e) within 0.007 |
| "Split-half reliability" | lifted by Spearman-Brown, 0.942 | half against half, 0.891 | cleaned figures up to 0.007 higher |
| Middle holding inside a half | of the half | of all holders | split half 0.891 to 0.892 |
| Five largest coins | by dollars traded | by open interest in dollars | at most 0.011 ((a)) |
| "Mean daily funding" | sum of a day's settlements | mean rate a settlement | (c) 0.194 to 0.158, (d) 0.138 to 0.117 |
| Settlement stamped 00:00 | belongs to the day that ends | to the day that begins | (c) 0.194 to 0.194, (d) 0.138 to 0.140 |
| (a), (b), (i): three days or one | mean of 3 days (the text says so for (a), (b); taken for (i) too) | last day only | (a) 0.100 to 0.098, (b) 0.240 to 0.225, (i) 0.246 to 0.247 |
| Gold and stable token in an account's number of coins (PAXG, USTC) | left out | counted | within 0.001 |
| "By quarter" | middle of the signed daily figures | of the absolute ones, or the mean | not computed |

Also chosen without a second run: at least 5 coins for a day's figure; 3-day means need all three days, 7-day funding all seven; December funding missing; the 30 days are d-30 to d-1; the 60 bars are counted from January 2025 on; "age at most an hour" counted from 00:00.
