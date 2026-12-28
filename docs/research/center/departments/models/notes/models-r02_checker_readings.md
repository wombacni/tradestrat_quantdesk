# models-r02, checker: how I read the plan `ml_coin_week_rank` (before the freeze)

28 December 2026. Read: the plan, its settings file and the code it names by import. Not read: the skeptic's note, the
round page, `scripts/research/center/models/week_rank/`. No return of the ranking, spread, rank correlation with later
returns or performance was computed; nothing dated 2025 or later was opened. Loaded for shapes and counts: the dev
tables, `forecasts.npz`, and memberships of fifths under different tie rules (forecasts, volatility and beta only).
"Plan n" = line n of the plan. "Much / little / none" = could it move a figure that decides.

## A. Open readings, ordered by what they could move

1. **"Published spread" and "published outcome" are not defined** (plan 101, 102; settings 31). Open: spot or perpetual
   outcome; `eb` or `f`; fifths taken among all eligible coins and then cut to those with a perpetual, or ranked
   among perpetual coins only; beta mean over which coins; 00:00 only (plan 67 says so) or six hours. The plan
   names no code for "on coins with a perpetual" (`evaluate.spread` takes a `use` mask, `Judge.spread` does not
   pass one). (a) spot outcomes of `make_grid` (`g.f`, `g.eb`): "published by crypto_models", plan 59. (b) perpetual
   fill-to-fill less funding: plan 43. For 9.2 I take (b): only (b) can agree with the book within 0.5 bp a day, since
   (a) has no funding and another price. For 9.1 I cannot choose: **ask**. MUCH (hurdle 9, verdict SUSPECT or not).
2. **"Within 0.5 bp a day, on average"** (plan 102; settings 26). (a) |mean over parts of (gain - outcome)| / 7;
   (b) mean over parts of |gain - outcome| / 7; (c) by day, not by part. Also: gain per dollar of intended E/42 or per
   dollar really filled; unfilled coins left out of both sides or not; the outcome subtracts the sum of funding rates,
   the book rate x close/fill price. I take (a), per dollar really filled long and short separately, the same coins on
   both sides, the leftovers listed. MUCH ((b) is many times stricter than (a)).
3. **"Her trees"** (plan 93-94; settings 32). The only named function, `crypto_tree.tree_book` (lines 54-55), scores
   `z(equal weights) + z(trees)` and moves half way only. (a) that sum; (b) trees alone. "Daily" is not in the named
   code (I read it as `banded` rate 1, so plain `weights`). I take (a). For D0: one panel at hour 00 (`crypto_panel`
   default), not the four hours 00/06/12/18 of `crypto_books.books`; second reading: four hours averaged.
   MUCH (D0 check within 0.02; C - D against 0.5).
4. **Filled 24 hours later** (plan 104). (a) entry and exit both 24 h later (open of h+25, exit 7 days after);
   (b) entry 24 h later, exit unchanged (6 days). Both keep 6/7 = 86% of a seen week. I take (a).
   MUCH for hurdle 9.4 (b earns about one seventh less, against a floor of 60%).
5. **Leak test dates contradict** (plan 96-97; settings 25). Noise "from 8 January 2024, 00:00 on" but the forecasts
   of "1 to 8 January at all six hours" must be exact: the decisions of 8 January from 00:00 (with >=) or 04:00
   (with >) on read noisy rows. Reading (a): noise on rows with bar end >= 8 Jan 00:00, compare decisions 1 Jan 00:00
   to 7 Jan 20:00. (b): noise from 9 Jan 00:00, compare all of 8 January. I take (a). No figure, but by plan 98
   "nothing is frozen" if it fails, and as written it fails. Must be mended.
6. **The sister's books marked hourly** (plan 114). `book()` works on daily weights without drift. My reading: per
   hour, P&L = weight x (close_t - close_(t-1)) / fill price, where fill = close of the bar ending h+1; cost and new
   weight in that bar; funding = weight x rate at each stamp in (fill, next fill] (as `funding_held`); part weights
   scaled by `crypto_books.scaled`; four hours 00/06/12/18 each a quarter; day = 00:00 to 00:00 of these hourly sums
   over 1. Second reading: her daily series on her own clock (d 01:00 to d+1 01:00, or later hours), labelled d.
   LITTLE to much for the regression constant.
7. **Weeks at the edges and "half"** (plan 114, 150). Whole Monday-to-Monday weeks only (10 Jan 2022 to 30 Dec 2024,
   155 weeks) or with the two stubs (157). "Half of the main form's return": constant x 365/7 against mean daily x 365
   over 1,089 days, or constant against mean weekly return of the same weeks. Newey-West with or without small-sample
   factor. I take whole weeks, x 365/7 against 1,089 days, Bartlett weights 1 - k/5, no factor (as
   `crypto_signals.nwt`). LITTLE, but t has a floor of 2.0.
8. **The 4% cap** (plan 72). Net short "at the closes of h": (a) all 42 parts held at h, the one about to close
   included; (b) without that one. I take (a), as written ("all parts"). The cap does bind: a coin in the worst
   fifth all week is about 42 x 1/42/19 = 5% of E. LITTLE (safe form).
9. **Forced closing** (plan 73-74). Open: is the fill bar itself "an hour after the fill"; mean entry price updated
   on the net change of a fill or closes first then opens; what is booked when the bar gaps through the level; does a
   part decided before but filled after the closing still enter. I take: fill bar included (fill at its open, then
   high/low of that bar); net change only; the position's value change is set so that its total loss against mean
   entry is exactly 40% of |units| x mean entry; the later-filled part enters. LITTLE.
10. **What "cap alone" and "forced closing alone" contain** (plan 123). Is the 90% scaling in either? I take: cap alone
    = cap only; forced alone = mean entry price + forced closing, no scaling; safe = cap, forced, scaling.
    LITTLE (forms 7, 8 only).
11. **E for limits** (plan 72, 75). E marked at h (known when the order is sent) or at the fill. I take E at h for
    size, cap and the 90%. Second reading could bind on another day. LITTLE.
12. **Units** (plan 58, 60). Units = money / fill price, or money / close at h. I take the fill price (only then is
    9.2 a clean identity). LITTLE.
13. **Ladder B and E** (plan 93-94). B: keep the final score of A and cut fifths among the common coins (mine), or
    run step 3 again over the common coins. E: her tree score through step 3 (mine: ranked, neutralised on our
    volatility and beta over the common coins) or fifths on her score as it is. z of her score over her 60 (mine for
    D, as `tree_book`) or over the common coins (mine for C, where our forecasts have nothing else). No hurdle; LITTLE
    to MUCH for which ladder step is named largest.
14. **Rank test of 9.3** (plan 103). "Our rank correlation": mix of step 2 (mine, it is what C uses) or final score.
    "Next seven days": perpetual fill-to-fill less funding (mine), or also less beta as in plan 140. Test: per decision
    at 00:00, Spearman ours - Spearman trees over common coins; mean per week; circular blocks of 4 weeks, 10,000
    draws, seed 20261228; p = share of bootstrap means <= 0. C and D = Sharpe ratios over 8 Jan 2022 to 29 Dec 2024.
    Only matters if C - D > 0.5. LITTLE.
15. **Ranking by year** (plan 140, 153). Decisions from 1 January 2022 (mine, "every day") or 8 January; years by
    decision time; decisions without a full week inside the tables dropped; ended coin at its last close without
    costs; no trade in the fill bar = coin left out. Hurdle 8 mean of 2022 and 2023 = mean of the two yearly means.
    LITTLE.
16. **A coin that stops trading** (plan 64). Booked (a) once, for the net position, in the first bar after its last
    trade (mine), or (b) part by part at the scheduled exits (more cost, funding stamps in between). "Within these
    tables" I take literally: no later trade, however close to the end (`Bars.ended` uses 5 days instead). Funding
    rows do go on after some last trades. LITTLE.
17. **One book or a mean of six** (plan 67 "mean of the six hours" against plan 61 "all 42 parts in a coin are one
    position"). I take one book with one equity. At one fill only the parts of one hour change, so the traded value
    is nearly the same either way; common equity differs, and in the safe form cap, margin and forced closing differ.
    LITTLE (main), LITTLE to MUCH (safe).
18. **"Before trading costs"** (plan 104, 139): price plus funding (mine, as `crypto_signals.book` and 9.2) or price
    alone. LITTLE.
19. **Three best coins** (plan 156): coin = asset (mine) or contract; contribution = sum over judged days of
    (price + funding - its share of netted costs) / E at 00:00; subtract those daily amounts, mean x 365.
    Ten best days: drop them, mean of the other 1,079 x 365, strictly above 0. NONE to LITTLE.
20. **60 largest** (plan 78): 30 blocks of 24 hours ending at h, hours without bar = 0 volume, median of the 30
    (mine), or calendar UTC days, or median of the days that exist for young coins. Then fifths among the 60 with the
    main form's final score (not re-neutralised). The filled hole hours have no volume ("nothing else is filled").
    LITTLE (hurdle 4).
21. **Exact ties** (plan 52-54). The code's way (`ranks` returns float32, mean in float32, as `with_mix`) finds only
    some exact ties: 30% of coin-rows share a sum of ranks, 19% stay equal in float32, 8% in float64. Changed fifth
    members against float32: float64 0.5%, exact ties 0.4%, distinct ranks in random order 0.8%. I take float32,
    then `evaluate.neutral` once on the whole table. LITTLE, but it keeps two programs from reaching 0.99 exactly.
22. **Signals at six hours** (plan 110-111). Panel of `crypto_panel` per hour (day ends at h), rolling windows and
    least days of `signals`, filter replaced by "coin of step 4", ranks by `features.ranks` over step-4 coins,
    missing = 0. Known part: sum of the eight ranks (missing 0) / 8 (mine) or mean of those present. LITTLE.
23. **Figures "beside"** (plan 139): which series is "the coin trend" (the sister's `trend` of `crypto_books`, or the
    desk's coin trend book), and SPY on calendar days (weekends 0, root of 365; mine) or trading days. **Ask**.
    No hurdle.
24. **Worst fifth** (plan 133): fell 30% in the 7 and 28 days **before** h (mine, "no returns") or after. No hurdle.
25. **Half-spread in the holes** (plan 50). The table already has a value in every hole hour, differing from the last
    one before by 0.4-0.6 bp (median, max 4). "Last one known": overwrite (mine) or keep. NONE.
26. Missing decision, beta clip order, two contracts: see steps 1, 3, 4. NONE.

## B. Step by step, as I would program it

Index: hourly row r = bar ending at `times[r]`; decision h = row r, `times[r]` hour in {0,4,...,20}; fill bar = row
r+2 (begins h+1), its open; "last row before the fill" = r+1; scheduled exit = open of row r+2+168.

- **0 Holes.** Spans by bar end: 26 Feb 2022 01:00 to 1 Mar 00:00, 1 Apr 01:00 to 3 Apr 00:00. A contract belongs to
  a span if it has no trade in any hour of it, traded in the hour before and after: 48 and 49, as the plan says
  (checked; each has its spot coin trading every hour). k = perp close / spot close at the row before the span (all
  traded there). open/high/low/close = spot x k; hs = perp hs at that row; trades = 1; quote, buy stay 0; funding
  unchanged (stamps are there). Spot column = the asset's column that trades in the span.
- **1 Forecasts.** Use `times`, `m`, `i`, `yearly M0/M1/M2` column 2 (HOURS = 4, 24, 168). Rows = `make_grid`'s use
  (checked equal for 2022-2024: 720,184). Columns = 468 spot coins of `tables.load` (trimmed; names equal). One
  decision from 2022 is missing (24 Mar 2023 12:00, exchange standstill): that part is empty, its money idle, older
  parts close as planned. `tables.load(fine=False)` has no standstill marks and yields 13 rows more than the file
  (1 in 2022-2024): take decisions from the file or load with `fine=True`.
- **2 Mix.** For each model `features.ranks` over the coins of step 1 (float32, ties share the mean rank); mean of the
  three in float32.
- **3 Neutral.** One table: all decisions of the six hours 1 Jan 2022 to 31 Dec 2024 in time order (6,575 rows from
  the file) x 468 columns. `neutral(mix, use1, usual_takes(g, rows, use1))`, which calls `ordered` itself, seed
  [20261225, 77, 0]. Missing beta rank = 0. Vol: std of hourly log returns of the ffilled level, 720 h, at least 240,
  x sqrt(24), at row r. Beta: universe beta of the last midnight at or before h (60 days, 4-hour returns, at least 120
  values else 1; clipped to 0-3, then a quarter of the way to 1: range 0.25 to 2.5; plan 55 could be read the other
  way, only ranks are used). The published-spread check needs its own call (the code draws its ties per holding time
  on the midnight table, `evaluate.py` 240-245), so not the same tie order.
- **4 Perpetual.** `Perp(w, rows)`: live = a trade in rows r-23..r; contract = first live contract of the asset in
  table order (`Perp.place` falls through value by value; 0 cells differ from "first contract"). Keep if step 1 and
  hs of that contract at row r is finite. Counts per decision 34 / 95 / 227 (min / median / max).
- **5 Fifths.** `readings.outer(final, step4)`: ascending rank k of n, group floor(5k/n); 0 worst, 4 best; needs n >= 20
  (always met).
- **6 Size.** E = cash + positions at close of row r (all fees, funding booked up to r). Each best coin gets
  E/42/n_best, each worst coin -E/42/n_worst, in money; fifths may differ by one coin.
- **7 Fill.** Units = money / open of row r+2 of the chosen contract (fixed at entry, the same contract to the end).
  trades = 0 there: not entered, nothing redistributed (long and short side of the part then differ).
- **8 Holding.** Exit at open of row r+170; if no trade there, open of the next row with a trade.
- **9 Netting.** Per contract and fill bar: du = units entering - units leaving; traded = |du| x open. A late exit is
  netted only with what fills in that same bar.
- **10 Costs.** traded x (5 bp + hs[contract, fill row - 1]); hs not finite: traded x (5 + 20) bp, no carrying forward.
- **11 Funding.** For every row t from r+2 to r+169 (stamps in (h+1, h+1+7d]): -units x close_t x rate_t, close
  carried if no trade; on netted units. The table puts a stamp at time T into the bar ending T.
- **12 Ended.** See A16: at the last close, cost 3 x (5 bp + hs at the last traded row, else 20 bp) x |net units| x
  close; all parts lose the coin; no funding after.
- **13 Marks.** E_t = E_(t-1) + units before the fill x (open_t - close_(t-1)) + units after it x (close_t -
  open_t) - costs + funding (no fill or no trade: units x change of the carried close). Day d return = E(d+1 00:00)/E(d 00:00) - 1, the row
  ending 00:00 belongs to the day before. Start E = 1 at 1 Jan 2022 00:00, flat. Judged days 8 Jan 2022 to 31 Dec
  2024 (1,089, checked). Parts are decided up to 31 Dec 2024 20:00; nothing is closed at the end; idle money 0.
- **Single hour.** Only that hour's decisions, E/7 of that book's own equity each side, rows of the big table of step 3.
- **Safe form.** Per contract keep net units N and mean entry P. At h: for each worst coin, room = 0.04 E - max(-N x
  close_r, 0) + max(N x close_r, 0); short money = min(E/42/n_worst, max(room, 0)); the money cut over all coins is
  taken evenly from the long names. Nothing held is reduced by the cap. At a fill: apply exits and entries, net;
  same sign and larger |N|: P = units-weighted mean with the open; smaller: P unchanged; sign change: P = open.
  Margin = sum 0.4 |N| P. If after the fill margin > 0.9 E: largest k in [0, 1] for the new part (both sides) that
  brings it to 0.9 E, k = 0 if none does; count the day. Each later bar: short and high >= 1.36 P, or long and
  low <= 0.64 P: close, total loss against P = 0.4 |N| P, no fee, all parts' units of that coin = 0. No funding at
  that bar's end. Share bound in margins = margin / E, largest and mean over all hours.
- **Words.** Return a year = mean daily net x 365. Volatility = std (ddof 1) x sqrt(365). Sharpe = their ratio.
  Largest loss: compounded from 1 at the start of the judged span. Mean coin: day d, equal mean over the step-4 coins
  of the 00:00 decision of d of (close at d+1 00:00 / close at d 00:00 - 1 - sum of rates of stamps in between).
  Own beta: OLS slope of daily return before costs on the mean coin.
- **Leak test.** A5. "Prices" etc.: every column of the spot, perpetual and 5-minute tables on the noisy rows; refit
  with the January 2024 fit code; "exactly" = bit for bit for ridge and trees; (d): last known row of any training
  outcome <= row of 1 Jan 2024 00:00 - 24.
- **Rest book.** Steps 1, 2, 4; `neutral(mix of step 2, step4, [v, v^2, beta rank, s1..s8])`, ranks over step-4 coins,
  on the one table of step 3 (same shape, same draws); then 5-13. Its own book and equity.
- **Regression.** y = weekly sum of main form net daily returns; x = same sums of sister neutral net, sister trend
  net, mean coin (no costs), constant; OLS; Newey-West 4 lags (A6, A7).

## C. The 28 forms

1, 2 published spread yearly / monthly, all and by year (A1). 3 main. 4 fee 10 bp (ended coins 3 x (10 + hs)).
5 fee 10 bp and 2 x hs (I double the 20 bp fallback too). 6 safe. 7 cap alone. 8 forced alone (A10). 9 monthly
forecasts, everything else the same, same draws. 10-15 hours 00, 04, ..., 20 alone. 16 60 largest, six hours.
17 rest book. 18 known part. 19 B (00:00 single hour on common coins). 20, 21 C daily and half way. 22, 23 D daily and
half way. 24, 25 D0 daily and half way (unfilled, her 60, 2 Jul 2021 to 29 Dec 2024). 26 E. 27 24 hours later (A4).
28 M1 alone: step 2 = rank of M1. All of B-E at 00:00, 5 bp, 8 Jan 2022 to 29 Dec 2024, filled tables; common coins =
her `ok` (60 largest, 10 million, 60 days, on the panel of hour 00) and step 4. C: `z` of the step-2 mix over the
common coins, `weights(score, her vol, her beta, common)`, `book()` on her fills (close of bar h+1); half way =
`banded(w, common, 0.5, 0)` from the first day of the panel. A (form 10) is also printed to 29 Dec for the ladder.
"Beside, no further form": long and short side and size classes from the main book's own P&L by coin and sign of the
part's position (netted costs shared in proportion to each part's units); without the holes: drop days 26 Feb to 8 Mar
and 1 to 11 Apr 2022 from the series; stress: each hour, largest single short value / E, maximum per day, loss = 2 x
that; print the largest and the mean of the daily figures.

## D. Hurdles (all on unrounded values, >= or <= as worded)

1: Sharpe(form 3) >= 1.6 and Sharpe(form 4) >= 1.2. 2: form 6 return a year >= 0.20 and largest loss <= 0.30.
3: Sharpe of form 3 on the days of 2024 >= 0.8. 4: Sharpe(16) >= 0.8. 5: regression constant t >= 2.0 and constant
>= half of form 3's return; form 17 return >= half of form 3's and Sharpe >= 0.8. 6: A19. 7: forms 10-15 each
>= 0.8. 8: rank correlation > 0 in 2022, 2023, 2024 and 2024 >= 0.5 x mean(2022, 2023). 9: the four of section 3
(A1-A4, A14): D0 within 0.02 of 0.55 and 0.71; spreads within 1.0 bp a week of 88.026 and 106.691.

## E. Figures of section 6, per form

Return a year; volatility; Sharpe; largest loss; before costs (A18) a year; cost (fee + hs) and funding a year = mean
daily amount / E at 00:00, x 365; traded a day = mean of traded value / E at 00:00; 2022 (from 8 Jan), 2023, 2024: I
print return and Sharpe for each (the plan does not say which); Newey-West t, 10 lags, as `crypto_signals.nwt`. Main
form: 95% interval of the Sharpe ratio, circular blocks of 28 days, 10,000 draws, seed 20261228, percentiles 2.5 and
97.5 (block type not stated; LITTLE). Ranking by year: A15, Spearman of the final score with (perpetual fill-to-fill
less funding - spot beta x mean over the step-4 coins of the same quantity).

## F. Contradictions

1. Plan 96-97 against itself (noise from 8 January, forecasts of 8 January exact). Settings 25 repeats it.
2. Plan 106 (suspect if the main form reaches 1.6 and hurdle 9 fails) against plan 170 (SUSPECT whenever hurdle 9
   fails, whatever the others say) and plan 28 (STOP).
3. Plan 67 "mean of the six hours" against plan 61 (one position over 42 parts) and settings 8.
4. Plan 53-55 (one table of ties for all six hours) against the published figure's code, `evaluate.py` 240-245
   (per holding time, midnight): the code check cannot share the tie order.
5. Plan 93-94 "her trees" against `crypto_tree.py` 54-55 (half trees, half equal weights; half way only).
6. Plan 93 ladder ends 29 December, plan 65 the main form 31 December, plan 125 calls the 00:00 form A.
7. Settings 16 (20 bp replaces the half-spread, 25 in all) settles plan 62, which could be read as 20 in all.
8. Plan 178: step 2 decides up to 16 December 2026 and is judged to 24 December: the book runs down in its last week,
   unlike step 1 ("open positions are marked"). Say if that is meant.

## G. What I could not program without asking

- The published spreads (A1): the computation behind 88.026 and 106.691. Put it in the plan in two lines (outcome,
  coin set at which step, hours, years) or name the script by import.
- "Her trees", daily variant and D0's hour (A3).
- "The coin trend" and SPY "beside" (A23).
- The sister's books "by their own plan": that plan is not among the named documents; I built from `crypto_books`,
  `crypto_signals`, `crypto_panel` alone.
