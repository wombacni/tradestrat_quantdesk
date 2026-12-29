# models-r04: checker's recount (counts only; no price or return read)

Code: `scripts/research/center/models/check/r04_recount.py`. The figures below were saved before the lead's note
and programs were opened.

## Own figures (median / highest / days with at least 20)

Days: A 20 May 2023 to 2024 (592), B and D 2021 to 2024 (1,461), Mondays 100.

| Floor | A Hyperliquid | B Bybit | D A+B+spot | A Mondays |
|---|---|---|---|---|
| 5 m | 0 / 1 / 0 | 1 / 12 / 0 | 3 / 18 / 0 | 1 / 3 / 0 |
| 2 m | 0 / 1 / 0 | 4 / 23 / 31 (2.1%) | 6 / 26 / 32 (2.2%) | 1 / 3 / 0 |
| 1 m | 0 / 2 / 0 | 8 / 26 / 85 (5.8%) | 10 / 28 / 100 (6.8%) | 1 / 5 / 0 |
| 0.5 m | 0 / 4 / 0 | 13 / 33 / 266 (18.2%) | 14 / 34 / 277 (19.0%) | 2 / 5 / 0 |

Months with at least 20 (days):
- B 2m: 2024-12 (31). D 2m: 2024-11 (1), 2024-12 (31).
- B 1m: 2024-07 (6), 08 (24), 10 (19), 11 (5), 12 (31). D 1m: 2024-07 (6), 08 (24), 10 (27), 11 (12), 12 (31).
- B 0.5m: 2022-07 (3), 08 (6), 2023-02 (5), 03 (10), 04 (10), 2024-05 (18), 06 to 12 (all but one day of June to Dec).
- D 0.5m: 2022-07 (3), 08 (10), 2023-02 (5), 03 (15), 04 (10), 2024-05 (20), 06 to 12 (the same).

E (Bitget cache, 160 files, last bar 27 Dec; "living at Binance" = a bar in the 5 days to 24 Dec):

| Floor | coins | without a living Binance perpetual in the local files |
|---|---|---|
| 5 m | 25 | 1: O |
| 2 m | 50 | 1: O |
| 1 m | 66 | 2: O, PI |
| 0.5 m | 104 | 4: BGB, CT, O, PI |

## The finding that matters more than any of these figures

`scripts/research/coin_premia/fetch_bybit.py` asked Bybit only for the symbols in the Binance perpetual table of
`crypto_base/dev/coins.csv` (388 asked, 362 files). So the Bybit data hold **no coin that Binance never listed by
2024**: none of the 362 is "never on Binance". A coin counts in B only before Binance listed it, after Binance ended
it, or in a gap (at 1 m: 7,428 coin-days before listing, 2,977 after the end, 1,635 gap). B and D are therefore lower
bounds on a set chosen with later knowledge. "No day with 20 coins at 5 million" and "8% of days at 1 million" cannot be
concluded from these data; the true counts can only be higher, by an unknown amount.

Second, smaller: the Binance download leaves out perpetuals marked `new_perpetual_not_a_known_coin`
(`ext/crypto_archive/plan/universe.csv`). The listing shows OUSDT (from June 2026) and CTUSDT (from October 2026) as
Binance perpetuals to 24 December. If these are the same coins as Bitget's O and CT, E is 0, 0, 1 (PI), 2 (BGB, PI).
I did not settle their identity (no price read). Only USDT perpetuals are in the archive; BUSD and USDC ones are not.

## Choices where the question was open (effect at 1 m on D's 100 days)

- Size at day d: median of the last 30 living days up to d, any number of them. To d-1: 97. At least 15 or 30: 100.
- Holes of up to 5 days count as living on every exchange, not at Binance only. No filling anywhere: 105, and D at 5 m
  then has 5 days with 20 (highest 43). This is the one choice that changes "on no day at 5 million".
- Age: day minus first day at least 30; first day on the data's first day counts old. Without the age rule: 178.
- Spot eligibility: rules 1 to 3 of `eligible` (without the spread and made-volume filters). With them: 100.
- The spot-added coins need no age at the other exchange. With age: 98.
- Ticker pairs: LUNA before 28 May 2022 = LUNC; LIT from October 2025 = Lighter. Renamings: see `RENAMES` in the code.
- E: a coin must be living in the 5 days to 24 December; no age rule (all qualifying coins have 30 full days).
- Mondays: the first three Mondays of 2025 have no size (four of five needed); with December 2024 put in front, same figures.

## Comparison with `models-r04_counts.md` (added after the figures above were saved)

**Agrees.** With the lead's two readings (size and age run per coin through a renaming; holes filled at Binance only)
my code gives the lead's figures: days with 20 and highest equal in every cell of A, B, D and the Mondays, daily
counts identical except one day at 2 m (correlation 0.99998 or higher).

| Cell (days with 20) | own first figure | lead | cause |
|---|---|---|---|
| B 1 m | 85 (5.8%) | 97 (table: 7%) | renamed contracts: I restarted age and size at the new symbol (-17); I filled holes off Binance (+5 once per coin) |
| D 1 m | 100 (6.8%) | 120 (8%) | the same (-23 per contract; +3 hole filling) |
| A, B and D at 5 m, 0.5 m; A Mondays | as the lead | | none |

Right: the lead on age and size (the plan says "since the first day on that exchange", of a coin). Holes off Binance are
open in the question; either reading is fair. TON/GRAM is a name only.

E: not in the counts note; the lead's program gives 25, 50, 66, 104 coins and 1, 1, 2, 4 without Binance (O; O; O, PI;
BGB, CT, O, PI), the same names as mine. The OUSDT and CTUSDT question above applies to it.

**The sentence handed to me** ("no day 20 coins at 5 million; 8% of days at 1 million, all from July 2024; Hyperliquid
never above 5") holds as a statement about the stored files. 1 m: 6.8% to 8.4% across readings (178 days, 12%, without
the age rule, which the question does not allow). The lead's note already says the Bybit file was asked only for Binance
names; "no source ever has 20" should read "no stored source", since B and D are lower bounds.

Raw values checked by hand: one Hyperliquid coin-day against the state file, first Binance day of POPCAT against the
archive, Bybit's end-of-day label against the fetch program. Unclear in the question: age and size per contract or per
coin; holes off Binance; "eligible" with or without the spread and made-volume filters (no effect); age for the
spot-added coins (D 1 m: 6 days); BUSD and USDC perpetuals (not stored).
