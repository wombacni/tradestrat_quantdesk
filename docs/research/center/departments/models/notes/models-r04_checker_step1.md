# models-r04, checker: step 1 of `ml_coin_week_rank_unranked` rebuilt (2022 to 2024)

29 December 2026. Sections 1 to 3 were written **before** the builder's result, list or daily returns were opened. Nothing dated 2025 or later was opened; no locked read. Code: `scripts/research/center/models/check/r04_step1_rebuild.py`.

## 1. Own code and what was called

Own: the two holes, the list with all conditions but size, the eight signals, ranks, the neutral score, fifths, hand checks.
Called as the parent's: `crypto_base.world.universe` (size eligibility of the perpetuals, and their beta, which it computes with `slopes`), `evaluate.ordered`.
Book: the engine of an earlier second person, written from the parent's plan (`check_week_rank_v2/ck_engine.py`), imported unchanged.

## 2. Choices where the text leaves something open

| Point | Taken |
|---|---|
| **"nothing with fewer than 20 coins"** against `readings.outer`, which the parent's plan names and which asks for 5 coins in each fifth, so empties a part with 20 to 24 coins | the parent's function (primary); the sentence as written beside it. 192 decisions, all in 2022 |
| Parent's step 1 in late 2021 | read from the forecast file (the text: every decision from h - 168 h). 102 places differ from a reading that starts in 2022 |
| Seeded order of equal scores | one call, 6,575 decisions x 395 perpetuals of the development tables |
| Filled hours | trades set to 1, dollars 0 |
| Parent's world for `universe` | spot: the forecast file's 468 coins; bars from June 2021 |

## 3. Own figures, 8 January 2022 to 31 December 2024 (mean daily net x 365)

| | Primary (parent's function) | "20 coins" as written |
|---|---|---|
| Return a year | **-8.97%** | -9.39% |
| 2022 / 2023 / 2024 | -26.23 / -18.64 / +17.56% | -27.50 / -18.64 / +17.56% |
| Without 2022 | **-0.52%** | -0.52% |
| Largest loss | 42.15% | 43.92% |
| Volatility / Sharpe | 14.73% / -0.61 | 14.87% / -0.63 |
| Long / short part before costs | +21.74 / -25.94% | +14.57 / -19.06% |
| Cost / funding paid | 4.76 / -4.12% (received) | 4.89 / -4.20% |
| Stakes lost | 45, all short | 45, all short |
| **Word** | **STOPPED** | **STOPPED** |

List: 492,652 places (decision x coin) at 6,575 decisions, 261 contracts. Middle day at 00:00 by quarter: 29, 33, 56, 70, 60, 79, 103, 92.5, 81, 109, 107, 109 (the plan's table).

**Could a wrong sign, hour or list turn it round?**
- Signs: for each of the eight signals the best fifth ranks above the worst (funding +0.30/-0.27, mom +0.37/-0.34, lowvol +0.07/-0.12, max +0.08/-0.12, crowd +0.43/-0.40, top +0.32/-0.35, oi +0.21/-0.21, flow +0.41/-0.41).
- Two longs (API3 15 June 2022, ZEC 1 September 2023) and two shorts (KSM 3 March 2023, MASK 5 November 2024): entry and exit bars equal the raw exchange files; hand arithmetic with fee, half-spread and funding equals the engine to 1e-8; the funding signal agrees with the raw funding files.
- Without the engine, without costs, funding and lost stakes: best less worst fifth from fill to fill, at this size, -19.8% (2022), -10.2% (2023), +22.3% (2024), -2.6% over all. The sign of the failure is in the prices, not in the book.
- 74 of 194,742 orders had no trade in the entry bar; none lacked a half-spread; no threefold move after a pause in 2022 to 2024.
- A book with the sides swapped would not be a success either: it pays the same costs and the funding this book received.

(a) fails by 9 points, so the word does not hang on any choice above. (b) is near zero (-0.52%).

## 4. Comparison, made after sections 1 to 3 were written

**The two agree.** `result.json`, `list.parquet`, `daily.parquet` (form `stakes`, column `net`), first figures (primary):

| Measure of the plan | Asked | Found |
|---|---|---|
| Same coins at the list's places | 99.9% | **100%** (492,652 of 492,652, none on one side only) |
| Daily correlation, 1,089 days | at least 0.999 | **0.9999999** (largest day 0.7 bp) |
| Return a year | within 0.5 points | **-8.968 against -8.972%** (0.004 points) |
| Word | the same | **STOPPED** both |

Without 2022: -0.515 against -0.517%. Largest loss 42.15 against 42.16%. Sharpe -0.609 both. Stakes lost 45 both, the same coin, hour and side.

**Causes, each found.**
1. *Scores, 2,704 of 492,652 places at 29 decisions (largest 0.035, one step of a rank):* single against double precision. The builder has signal values, their daily sums of funding, dollars and purchases, and the logs of the volatility in single precision (as `crypto_panel.py`, `wr_sister` and `make_grid` make them); my first version in double. Which sums of eight ranks tie, and which of two near volatilities is larger, then differ. With `--single`, added **after** seeing their figures, all 492,652 scores are equal to the last bit, the daily series differ by at most 0.00007 bp and the return is -8.9718% both. Neither precision is the right one; the plan does not say.
2. *Long and short parts (mine +21.74 / -25.94, theirs +23.55 / -27.76):* attribution. I give a gain to the side of the net position, the builder to the parts' own longs and shorts; the sum is the same. Counted by parts I get +23.30 / -27.51; the last 0.25 lies in how the loss of a closed stake is shared among the parts (read in `v2_engine.lose`, not recomputed). The builder's name "long parts" says what it is.
3. *Money of the stakes lost (0.16618 against 0.16590 of equity, sum over three years):* 37 of 45 equal to 1e-11. The other 8 were closed in the hour of a fill; the builder takes the worth after the fill, the engine used here the worth before it. Description only.

**One finding against the text.** The plan says "nothing with fewer than 20 coins" (in both plans). The program, the parent's `readings.outer`, asks for 5 coins in each fifth, so a part with **20 to 24 coins is empty too: the real floor is 25**. 192 decisions of 2022 (the program's 270 empty orders = 78 below 20 + 192). The parent never had so few coins. As the sentence is written: return -9.39%, daily correlation with the builder **0.9925**, below the 0.999 asked; word unchanged, 2023 and 2024 unchanged. I count the parent's function as what the plan means ("the parent's", which names it) and chose it before seeing the builder's figures. The result page should say 25.

Not checked here: the builder's proof with the parent's list, and the lines beside the book (correlations, overlaps, other forms).
