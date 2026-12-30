# momentum-r04: the count (lead, 30 December 2026)

To 31 December 2024. Counts, volumes, sizes and unsigned scatter; no return in the direction of a signal was computed or printed. Programs `scripts/research/center/momentum/r04_{funds,sizes,orders,power,known,theme,semis}.py`; output [`count_raw`](momentum-r04_count_raw.txt), [`power_raw`](momentum-r04_power_raw.txt).

## 1. The list
- From the names in `ext/sharadar`: 460 daily funds with a multiple on one share since July 2022 (the program counts AIBU and AIBD, an index, as a share "DATA"; taken out by hand to 2024). To 2024: **73 funds on 25 shares**, 10 on TSLA, 8 on NVDA. New shares with a fund: 12 in 2022, 1 in 2023, 12 in 2024, then 140 in 2025 and 104 in 2026. By name only, not every match after 2024 was checked.
- **Today's names give the wrong multiple.** Measured from the fund's own day against the share's (correlation 0.999 median): 257 of 910 fund-months differ. Direxion's bull funds were 1.5 to March 2024, NVDL and CONL 1.5 to January 2024, TSLQ -1 to June 2024. The order goes with L x (L-1): 0.75 instead of 2.
- Missing in the price file, seen in N-PORT: Defiance on RIOT and SOFI (late 2024, small).

## 2. The size day by day
- No free daily history: issuers' terms ban programs, or their site refused ([sizes](momentum-r04_sizes.md)). Rebuilt from quarter reports, monthly flows and the fund's own return.
- **Fault in the store's file:** some issuers file redemptions with a minus, and the ready column `net_flow` then adds them. Direxion to January 2024; 190,264 of 1,063,845 rows in the whole file, July 2019 to March 2024. Rebuilt here as sales + reinvestment - |redemption|.
- **Check:** rolled over three months the size misses the next report by 2.3% (median) and 33% in one of ten; over 200 million dollars 2.4 and 24%. Before the repair 8.8 and 95%.
- Spreading the month's flow evenly or by the fund's turnover changes the size by 0.6% (median), 5% in one of ten.
- **Known on the day** (reports already filed, rolled by return and turnover): misses by 27% (median), 87% in one of ten.
- Buyers of the fund: their order of the day is about a tenth of the rebalancing order (median), over half in one of ten. This rests on spreading a month's flow; the true day is unknown.

## 3. The orders, separate days

| Order over | of that day's last half hour | of the closing auction | three largest names (share-days, half hour) |
|---|---|---|---|
| 2% | 264 days (31 in 2023, 233 in 2024) | 481 (31 in 2022, 205 in 2023, 245 in 2024) | TSLA 225, COIN 217, NVDA 188 of 779 |
| 5% | 218, all 2024 | 352 (8, 111, 233) | COIN 192, TSLA 140, NVDA 129 of 548 |
| 10% | 188, all 2024 | 250 (3, 29, 218) | COIN 163, TSLA 82, NVDA 74 of 385 |
| 20% | 110 | 179 | COIN 92, MSTR 38, NVDA 16 of 157 |

- **It is a matter of 2024 from February on, and of five shares:** COIN, TSLA, NVDA, MSTR, later SMCI. Coinbase, not Tesla, leads.
- Auction: Nasdaq's own for 16 shares; for the rest the dollars of 16:00 to 16:05 on the tape, which are more (auction / tape 0.72 at the median), so their shares are too low.
- With size and move as known at 15:40, against the usual half hour: over 5% on 495 share-days, 184 days; 451 of them also by the rebuilt size.
- At 15:40 the day's move is known to 10% (median), a third in one of ten.

## 4. What the sample can show

| Trade | Separate days | Error, bp | Smallest effect seen in 80 of 100, bp |
|---|---|---|---|
| 15:40 to the auction, order over 5% | 184 | 4.0 | 11 |
| the same over 10% | 147 | 4.6 | 13 |
| late-forming orders only | 26 | 17 | 49 |
| auction to the next auction, order over 10% | 146 | 34 | 95 |
| semiconductor members, index over 2%, 2019 to 2021, less QQQ | 150 | 2.0 | 5.5 |

Hedging with QQQ lowers the error only from 3.6 to 3.2 (rebuilt sizes): these shares move on their own.

## 5. Semiconductors, the larger case
SOXL and SOXS (together 4.4 billion dollars in October 2021, 10.2 in October 2024) had to trade about 0.8 and 2.0 billion on a 3% day in 30 shares. Against the measured half hour the order was 23% (median, days over 2%, September 2019 to 2021). `power_raw` also has a rough figure with a ninth of the day's trade as the half hour (0.8 in 2021): too high, not used.
The biotech funds' orders are as large against their small members, whose spreads rule them out.

## 6. Cost
No quotes in the store. The scatter of minute prices gives a spread of 2.6 (TSLA) to 6.0 bp (MSTR) as an upper guess, the tick is under 1 bp. Half of it to enter, the auction to leave: 2 to 4 bp a round trip is my judgement, not a measurement. Short sales in these shares: assumed possible within the day.
