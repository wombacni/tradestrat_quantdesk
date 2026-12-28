# models-r02: the second person's readings of ml_coin_week_rank_v2, before the freeze (29 Dec 2026)

Written by a new checker who had no part in the round. No return, spread, rank correlation or performance was computed. No file of 2025 or later was
opened, listed or hashed. Read: the two plans, the two settings, `notes/models-r02_margin_rules.md`, handbook, protocol, the imported code.
Outside the list, to identify the frozen code: `prereg/crypto_models.md` lines 315 to 415, four lines of `frozen.csv`, the head of
`tests_crypto_models_finish/finish.py`, code hashes of commit 93aa574d (unpacked in the scratchpad), and one count of missing bars on the tables to 2024.
"v2:61" is line 61 of the version 2 plan, "v1:49" of the first plan. Could move: **much** (a verdict condition), **little** (second decimal), **none** (under the second person's tolerance).

## A. Open points, choices left to the reader first

Where the reader would still choose AFTER having seen figures (or after seeing the 2025/26 data, before the figures). Each needs a sentence in the plan.

| # | Point | Reading 1 | Reading 2 | I would take | Moves |
|---|---|---|---|---|---|
| A1 | A fault found after the second program has printed (v2:100 speaks only of the forecasts) | the first figures stand; the fault is reported beside them | mend and rerun, the new figure counts | 1; both shown; the verdict is the worse of the two | much |
| A2 | Jump "booked" (v2:103): what "held through" and "booked" mean | book only: same column, the position goes on over the pause, its stake is tested on the new price; forecasts unchanged | the coin is not split anywhere: history, eligibility, forecasts, book | 1; all held jumps booked together; "held" = net units other than zero in the perpetual at its last bar before the pause. A spot jump without a perpetual jump changes no book | much |
| A3 | Rest book (v2:78 "taken out one by one") | one regression with all eight ranks as eight regressors (v1:118) | leave-one-out, or removed one after another | 1 | much (condition of CONFIRMED) |
| A4 | Rest book inputs: from which tables `crypto_signals.signals` gets close, quote, buy, funding_day, ratios, open interest at each of the six hours | a daily panel per hour cut from the new crypto_base tables (the columns of the book) | the `crypto_raw.py` panel (symbol names, other holes and jumps, data end of its own) | 1; `ok` = coins of step 4; 15-coin floor of `z` kept | much |
| A5 | Jump rule, which two prices and which bars (v2:103) | last close before the pause against the first close after (`crypto_raw.py`) | against the first open after (`crypto_swaps.scan`); hourly or 5-minute bars | close to open, hourly; pause = at least one whole hourly bar without a trade; "threefold" = ratio above 3 or below 1/3. No pause: booked | little, much if a large position |
| A6 | Holes (v2:105). On the tables to 2024 "any perpetual without a bar while spot trades" gives 20 or more in 26,302 hours (ended and not yet listed contracts) | contracts that traded before and trade again: gives exactly the two spans of v1 (48 and 49 contracts) **and one hour, the bar ending 28 Oct 2024 21:00, 270 contracts**, which v1 did not fill | also a longest gap, or a least length of span | 1, any length, only the contracts missing in the hour, counted hour by hour. The check keeps v1's two spans only | little |
| A7 | Last day. 716 days need bars to 25 Dec 2026 00:00 and funding to then; the reader may not download | the files on disk reach it | they end earlier | the person who knows the download must state the last full day now; if short, the end is that day, fixed before the freeze | little, none if complete |
| A8 | Panel comparison below 99.9%, or a fault in the tables found by it (v2:102): no consequence is stated, and the forecasts that "count" may already stand on those tables | stop, report to the head, no figure | mend, rebuild, refit, list | 1. Run the comparison before the second program; say whether before or after the first | much |
| A9 | What the comparison counts: coin-days in both or in either; `close` carried 24 hours in the panel, not in the tables; "0.01%" for funding | close relative 1e-4 on coin-days with a traded close in both; funding (sum of 24 stamps to 00:00) absolute 0.0001 | funding relative; missing on one side counts as unequal | 1, and list one-sided coin-days apart | none on figures, decides A8 |
| A10 | "Return" and "zero or less" (v2:109) | mean daily return times 365 (v1:77) | compounded money | 1 | little (only near zero) |
| A11 | Newey-West p (v2:108) | Bartlett weights, 10 lags, no small-sample factor, normal tail | `bench.stats.mean_t` with a t distribution (not on my list, unread) | 1, or name the function | little, decides a p near 0.05 |
| A12 | "Without 10 and 11 October 2025" | drop the two UTC days from the daily series | run the book without those days | 1 | little |
| A13 | "How much of the first version's Sharpe ratio is left" (v2:111) | stakes form of the read over v1's main form of 2022 to 2024 | stakes form over stakes form of the check; or v1 main form read over check | 1 (v1:193), stated with the check's stakes form beside it | none on the verdict |
| A14 | "Stakes lost (number, share, money)" | number of net positions closed; share of all net positions ever opened (flat to flat); money = value at the last mark before, over start equity | share of part-coins, or of stake paid in; money = stake | 1 | none on the verdict |
| A15 | "Rank correlation by quarter" | v1:147 (final score against fill-to-fill return less funding less beta times mean, coins of step 4, by decision time; last seven days have no outcome) | score of the forecast alone | 1 | none on the verdict |

Choices before any 2025 figure that the freeze should still close:

| # | Point | Readings | I would take | Moves |
|---|---|---|---|---|
| B1 | "Frozen code `7eb950ff3371`" (v2:99). That is commit 93aa574d (code_state 7eb950ff3371, fit_state a6a8ae4c58: checked). The tree now gives code_state dea37b9c, fit_state b6fbe5e8: commit 2677daa3 changed `costs.charged` (NaN stays NaN) and `world` (no spread, not eligible) | run 93aa574d as checked out / run today's tree | today's tree (it is what v1's check and the tables' S1/S3 assume); say so, name the commit. Equal on the tables to 2024 by S1, not shown for 2025/26 | little |
| B2 | "The same functions" refuse 2025: `tables.check_name` 57, `planned` 84, `grid` 159, `settings.refuse_locked`, `readings.signal_rows` 263, `crypto_models.yaml` walk.end 41 | patch constants in memory / copy the functions | patch `LOCKED_FROM`, `DEV_END`, `walk.end` in memory only, output to a new folder; list each patch; no other line changes | none if done well |
| B3 | History under the new tables (`worth_keeping`, `ended`, segment numbers, column order are computed over the whole series) | cut 2017 to 2026 anew in one piece / append 2025/26 to the stored tables | one piece from all raw files, then require every row up to 31 Dec 2024 to equal the stored tables (except the funding row of 1 Jan 2025 00:00, which comes from a 2025 file) | little |
| B4 | Which rows the January 2025 fit sees | the stored dev tables / the combined ones cut at its first decision | combined ones (one set of columns for one forecast file) | little |
| B5 | Rebuild of Oct to Dec 2024 "every column equal" (v2:101): 30-day spread medians, 30-day history and segment numbers need earlier files | rebuild from all files to 2024, compare the three months / from the three months alone | all files to 2024, compare Oct to Dec, all tables the read uses (hourly, funding, half-spread, 5-minute, open interest, ratios) | none |
| B6 | Who writes the two read programs and the splitter for jumps; the plan says `week_rank_v2/` holds "the code" | the builder, before the freeze, on made-up 2025 files / the reader, at the read | the builder writes and freezes them; the reader runs them. Otherwise A2 to A9 are all decided by one person with the data open | much |
| B7 | Device and reruns of the networks | mps (as first) / cpu | mps; seeds as in `walk` | little (0.835) |
| B8 | Rows of the tie-order table ("all decisions of the read") | 4,344 calendar decisions / only those with forecasts | those with forecasts (outage rows drop out, as in the check's file, if v1 did so: the builder must say) | none |

Accounting points (they change what the second person must match: "the same positions lost"):

| # | Point | Readings | I would take | Moves |
|---|---|---|---|---|
| C1 | "The part that is due leaves; then the new part comes in" (v2:58) against "only its change is traded" (v2:53) and "a renewed position keeps its mean" (v2:68) | one net change per coin per fill / two bookings (release pro rata, then average in) | one net change | little on return, moves entry prices and closings |
| C2 | Free money cannot be kept at or above zero by the new part alone: a leaving part on the other side of the net raises the net position and needs a stake; and free(s) is not monotone in s, so "halving" and "0 if none fits" do not define s | (a) s = 1 if it fits, else bisect on [0,1], 40 steps, s = 0 if the lower end never fits, free may go negative and is printed / (b) largest s on a fine grid | (a) | none (rare at half size), but it breaks the "never below zero" fault test |
| C3 | Two contracts of one coin: netting per contract or per coin | per perpetual column / per asset | per column | none |
| C4 | Ended coin: order in the hour and half-spread | before the fills, at the last close, hs of the last traded row, 25 bp if unknown, times 3 / after the fills | first | none |
| C5 | A fill (late exit) in an hour that is not a fill hour | same rules, no new part | same | none |
| C6 | Funding at a stamp in an hour without a trade | last close / skipped | last close | none |
| C7 | Dearer way: does one lost stake take the coin from all parts? free money per part? | only that stake / all parts lose the coin | only that stake; common free money (step 8) | none on any condition |
| C8 | Cap: net short measured on units after the leaving part, at closes of h; then halving | as v1:72 | as v1 | none on any condition |
| C9 | "Same positions lost" | same (coin, hour, side) / same (coin, part) | (coin, hour, side) | check only |

## B. Steps 6 to 12 as I would program them

Rows: bar t is (t-1, t]. h is a decision row. A part decided at h fills at the open of bar h+2 (begins h+1) and leaves at the same open 168 hours later.
State per coin column c: signed units q, mean entry price P, booked funding F (money), stake S = |q| P. Worth at price x: **V(x) = S + q (x - P) + F**.
State of the book: free money C; living parts (units per coin); one pending part. **Equity E = C + sum of V(last traded close).** Start C = 1, nothing held.

**Booking a net change d in coin c at price p** (cost = |d| p (0.0005 + hs), hs of the row before the fill, 0.0025 if unknown; cost always out of C):

| Case | Booking |
|---|---|
| q = 0 | q = d, P = p, F = 0, C -= |d| p |
| increase (same side) | P = (|q| P + |d| p) / (|q| + |d|), q += d, S = |q| P, F unchanged, C -= |d| p |
| decrease, share f = |d| / |q| < 1 | C += f (S + q (p - P) + F); q, S, F times (1 - f); P unchanged |
| to zero | C += V(p); q = F = 0 |
| change of side | C += V(p) (old, whole); then q' = q + d, P = p, F = 0, C -= |q'| p |

Funding share of the stake is F / S: an increase dilutes it, a decrease leaves it.

**One hour t, in this order**
1. Ended coins: in the first bar after a coin's last trade (tables' end of series), close the net position at its last close, C += V - |q| last (3 (0.0005 + hs)). All parts lose it.
2. **Open test**, coins with a trade in t: if V(open) <= 0.05 |q| open (stress 0.10), the position is gone: q = F = 0, nothing to C, no fee. All living parts drop the coin, and so does the pending part if its decision row h is earlier than t (so a closing in bars h+1 or h+2, at the open or inside, takes it; one inside bar h does not). Parts decided later may take it.
3. Fills: due parts (and late exits whose coin trades for the first time again) give units l_c; at a fill hour the pending part gives s n_c, n_c = (E_h / 84) / (coins in the fifth) / open, sign by side, only coins with a trade in t and not dropped; the others stay idle, nothing is re-spread. d_c = s n_c - l_c. Book every d_c at the open. s = the largest share in [0, 1] with C >= 0 after all releases, stakes and costs (C2). Days with s < 1 are counted. The part then lives with s n_c.
4. **High/low test**: shorts at the high, longs at the low: V(x) <= 0.05 |q| x. Same effect as 2. It applies from the hour of the fill on.
   Triggers in closed form: short x = P (2 + F/S) / 1.05 (1.905 P at F = 0); long x = P (-F/S) / 0.95.
5. Funding stamped t, surviving positions: F -= q close_t rate (longs pay a positive rate).
6. Mark at close (carried if no trade): E. At 00:00 record it. If t is a decision row: E_h = E, choose the pending part.

**What "worth becomes zero" does to the return:** equity is marked at closes only, so the hour's return holds the fall from V(last close) to 0 (for a position opened in that hour: the whole stake just paid, plus its cost). Open price against intrahour price makes no difference to equity. Daily return = E(00:00 next) / E(00:00) - 1. F can be negative; V below zero at a gapped open is cut to zero (the stake is the most that can be lost).
**When a part leaves a coin that is net on the other side:** the net position grows on that side by the leaving units: it is an increase (average in the open, new stake from C, cost), or a change of side if the new part turns it.
**Never filled hours:** a coin without a trade in t gets no booking; a due exit waits for the next bar with a trade; a due entry is lost.

## C. The check of section 4

Decisions from 1 Jan 2022 00:00, six hours, fresh book; judged 8 Jan 2022 to 31 Dec 2024 (1,089 daily returns); v1's two hole spans; open positions marked at the last row (1 Jan 2025 00:00; the funding stamp of that instant is in a 2025 file and is 0).
Return = 365 x mean daily; test **R >= 0.15**, else the figure and the return at stake (365 x mean daily gain over mean sum of stakes S) go to the head. Forms: stakes, stress, cap, dearer way.
Engine test: no closing, s = 1 always (C may go negative), E / 42 a side: the daily returns equal v1's main form to 1e-9. No fault also needs: |C + sum V - independent equity from cash flows| <= 1e-9 each hour, C >= 0 (see C2), no loss beyond a stake, hand cases, made-up markets.
Second person: daily correlation of the stakes form >= 0.999, |R1 - R2| <= 0.005, same positions lost (C9). Steps 0 to 5 are imported from `week_rank/` (v2:140), so this agreement says nothing about them; the plan asks own code for steps 6 to 12 only, and v1's steps 7 to 9 (fill, holding, netting) must be in that own code too.

## D. The read of section 5

1. Read entered (hash of the frozen plan), rehearsal on the path first. Before a 2025 file: rebuild Oct to Dec 2024 from raw and compare (B5); made-up spot file with microsecond stamps through `read_klines` 1h and 5m (`to_utc`: values at or above 1e14 divided by 1,000).
2. Program 1: tables to 2026 (bars, funding, 5-minute, half-spreads, open interest and ratios; no tier C), jump split (A5), coin list of `crypto_base.yaml` unchanged; then fits. January 2025: first decision 1 Jan 2025 00:00; January 2026: 1 Jan 2026 00:00. Sample from 1 Jan 2020, expanding. An outcome is used only if known at least 24 rows before the first decision. Choices on the last fifth of the days of that sample (ridge penalty; trees' leaves, rows a leaf, rounds; network rate and passes), then fit on all of it; ridge and trees for 168 h, network with its three horizons, seeds 1 to 5, mean; no importance, no quarterly, no monthly, no dense network. The 2026 fit learns from 2025. A broken fit is repeated and listed; finished fits on the shelf are kept. The first complete `forecasts` file: hash and time into `trials.csv`. Nothing joins it to outcomes (the choosing loss of 2025 days, printed by the walk, is an outcome figure: do not print it).
3. Panel comparison (A8, A9).
4. Program 2: steps 2 to 5 on the new forecasts (tie order: one `ordered` call, decisions x all columns of the new file), holes (A6), then the ledger. Decisions 1 Jan 2025 00:00 to 24 Dec 2026 20:00 (last fill 21:00), fresh book; judged days 8 Jan 2025 to 24 Dec 2026 inclusive = 716, last mark 25 Dec 00:00.
5. Verdict, with R and RR = 365 x mean daily of stakes form and rest book (own book, own stakes), p and p' one-sided on 716 days and on 714 without 10 and 11 Oct:
   AGAINST if R <= 0. CONFIRMED if R > 0 and p <= 0.05 and p' <= 0.05 and RR >= 0.5 R. NOT SHOWN otherwise.
6. Jumps: list all. A position held over a pause that the rule reads as a new unit: main run closes it at the last close before (step 12, triple cost, which uses that the coin never trades again under that name); second run books the jump (A2). Every figure twice; if the verdicts differ, the worse (AGAINST below NOT SHOWN below CONFIRMED).
7. Printed: money and largest loss of stakes, stress, cap, dearer way, rest book, known part, 60 largest, v1 main form at twice the size; long and short side; stakes lost; rank correlation by quarter; 2025 and 2026 apart; A13; days with s < 1. Nothing else.

## E. Contradictions and what I could not program without asking

Contradictions:
1. v2:53 says steps "7 to 9 of the first plan are unchanged", and v2:56 to 59 number stake, free money and costs as 7, 8, 9.
2. v2:58 "Free money ... is never below zero" and "0 if none fits", against netting (C2).
3. v2:58 order "leaves, then comes in" against v2:53 "only its change is traded" (C1).
4. v2:78 "taken out one by one" against v1:118 "eight separate regressors" (A3).
5. v2:99 frozen code 7eb950ff3371 against the tree (B1).
6. v2:101 "the same functions" against their date locks (B2).
7. v2:103 "no jump is judged by hand" against `tables.refuse_jumps` (610 to 622, called in `load` 625 ff.): it stops on any gap above threefold, pause or not, unless someone writes it into `config/token_swaps.yaml` `moves` (now empty); `split_coins` splits only listed swaps with exact hours. New code is needed for the rule.
8. v2:105 "filled as in step 0", while v1:49 to 50 fills "exactly these two spans" and the generic rule read literally fails (A6).
9. v2:101 rebuild equality against a funding row that a 2025 file fills (B3).
10. `crypto_panel.py`:16 is fixed to the 43,848 hours of the tables to 2024; it cannot cut the read's panel (A4).
11. v1:82 sends the small readings of steps 0 to 5 to two notes ("All else, sentence by sentence"). A second person or reader who has only the plan cannot program from it; those notes are part of the plan and should be frozen with it, or their content moved in.

Could not program without asking: A3, A4, A6, A7 (whether the data are there), B1, B6, and the content of v1:82.
