# models-r01, the quant: final code of `ml_setting_persistence`, on made-up data only

28 December 2026, second version, to the repaired plan. No mean, Sharpe ratio, sign, ranking, chosen setting, D, F or K of the real books was printed, stored or looked at. Looked at on real data (counting data): first years, members, volatility, correlations, turnover, cost of each setting's own book.
Nothing committed or frozen; register, plan and config untouched.

**State.** Code follows the repaired plan; 17 tests and `ruff` pass; every made-up case, every path of both questions, random prices and the table of chances are run. Next: head freezes, then the real run.

## Table of chances: choosing pays / average / undecided, in per cent

1,500 worlds a cell, final code, rule Sharpe ratio 0.3. Spread and level are planted as true Sharpe ratios after costs.

| Spread between settings | constant, own ranking | constant, one for all | new every 20 years, own | new every 10 years, own | new every 10 years, one for all | new every 5 years, own |
|---|---|---|---|---|---|---|
| 0.00 | 0 / 96 / 4 | 0 / 97 / 3 |  |  |  |  |
| 0.05 | 0 / 92 / 8 | 0 / 90 / 10 | 0 / 94 / 6 | 0 / 95 / 5 | 0 / 94 / 6 | 0 / 96 / 4 |
| 0.10 | 1 / 64 / 35 | 3 / 55 / 42 | 0 / 78 / 22 | 0 / 88 / 12 | 0 / 83 / 17 | 0 / 93 / 7 |
| 0.15 | 19 / 15 / 67 | 27 / 14 / 60 | 5 / 37 / 58 | 0 / 71 / 29 | 1 / 57 / 42 | 0 / 88 / 12 |
| 0.20 | 75 / 0 / 25 | 71 / 1 / 28 | 35 / 5 / 60 | 5 / 35 / 60 | 8 / 26 / 66 | 0 / 78 / 22 |
| 0.30 | 100 / 0 / 0 | 96 / 0 / 4 | 99 / 0 / 1 | 65 / 1 / 34 | 44 / 2 / 53 | 4 / 39 / 58 |
| *true gain (D) at 0.10, 0.20, 0.30* | -0.03, +0.10, +0.24 | -0.02, +0.12, +0.27 | -0.04, +0.05, +0.16 | -0.06, +0.00, +0.08 | -0.05, +0.01, +0.09 | -0.07, -0.04, -0.00 |
| *F shown at 0.10, 0.20, 0.30* | 4, 5, 5 | 5, 5, 5 | 16, 65, 94 | 14, 56, 94 | 13, 47, 72 | 9, 24, 48 |

| Sharpe ratio of the rule | -0.30 | -0.15 | 0 | 0.1 | 0.3 | 0.5 |
|---|---|---|---|---|---|---|
| no spread | 5 / 2 / 93 | 4 / 21 / 75 | 1 / 55 / 43 | 0 / 75 / 25 | 0 / 96 / 4 | 0 / 100 / 0 |
| *true gain (D)* | +0.06 | +0.02 | -0.01 | -0.04 | -0.08 | -0.13 |
| constant 0.20, own | 100 / 0 / 0 | 100 / 0 / 0 | 98 / 0 / 2 | 97 / 0 / 3 | 75 / 0 / 25 | 32 / 6 / 62 |
| *true gain (D)* | +0.24 | +0.20 | +0.17 | +0.14 | +0.10 | +0.05 |
| *no spread: D above zero, but the choice does not pick well* | 45 | 11 | 0 | 0 | 0 | 0 |
| *no spread: "earned nothing after costs"* | 100 | 99 | 43 | 3 | 0 | 0 |

The second table has every setting's own cost already taken off the level. All 83 truths with verdict shares before and after the repetitions, true gains, sizes and volatility ratio: `chances.csv`.

- **Wrong verdicts.** Where the true gain is zero or below, "choosing pays" comes out in at most 5.6% of worlds (new every 5 years, one for all, 0.30). Where it is 0.05 or more, "take the average" comes out in at most 6.9% (steady slope, 0.18).
- **K does its work.** A rule that loses, without any spread: D is truly +0.06 at -0.30, yet "choosing pays" stays at 5%; in 45% the page says "not because the choice picks well".
- **A losing rule with a spread of 0.10** gives "choosing pays" in 55% (-0.30) and 49% (-0.15), nearly always with "earned nothing". That is right by the plan: the choice does pick well there.
- **The repetitions** withdraw a verdict mostly where they should: spread in futures only 52%, in industries only 32%, one fixed ranking whose one-month setting is poor 74%. Without the one-month setting is the most frequent cause (2.7% on average), then futures (2.4%).
- **"Better, but by less than is worth having"** never came out in 124,500 worlds: it needs an error below 0.0145, the real one is about 0.034. Walked with artificial even noise.
- **Volatility** of the choice is 1.24 times that of the average, in every truth (1.23 to 1.24). Dividing it out brought the error of D back from 0.046 to about 0.034.

## Size of the interval: how often each end misses, in per cent (nominal 5)

| | against the truth of the same picks: 83 truths, lowest to highest | against the rule's mean gain: 25 truths that are the same in every world |
|---|---|---|
| D, lower end above / upper end below | 0.5 to 6.1 / 1.3 to 6.8 | 4.2 to **10.9** / 4.1 to **13.5** |
| F | 0.9 to 6.3 / 1.6 to 6.7 | 3.5 to 6.1 / 4.4 to 6.5 |
| K | 0.7 to 5.9 / 0.9 to 7.5 | 4.2 to **11.3** / 5.3 to **14.9** |

The four rankings held fixed over all worlds, against the mean gain (lower / upper): 0.15, first draw: D 10.5 / 12.9, F 5.3 / 5.5, K 10.9 / 14.3; second draw: D 7.9 / 10.8, F 5.4 / 5.8, K 7.9 / 11.3. 0.30, first draw: D 5.7 / 8.3, F 5.2 / 5.9, K 6.1 / 8.1; second draw: D 8.4 / 8.5, F 3.8 / 5.7, K 9.3 / 8.9.
Worst: lower end of D "one good setting" 0.18 (10.9), upper end of D "steady slope" 0.18 (13.5), K at the same two (11.3 and 14.9).

**What this means.** The interval is right for the picks that were made. It is too narrow, up to three times the stated rate, for "what this rule gains on average in such a market" when all units share one ranking, because then all units pick rightly or wrongly together. Without any spread both readings agree (4 to 7%). F does not suffer: its mean is zero there.

## Random prices without any predictability (250 worlds each)

Real calendars, gaps, volatilities and correlations; fat tails. "Drift": every market rises with a Sharpe ratio of 0.4.

| | no cost | cost | drift, no cost | drift, cost |
|---|---|---|---|---|
| Sharpe ratio of the average | -0.001 | -0.064 | +0.183 | +0.123 |
| **D** (standard error of the mean 0.002) | +0.001 | +0.006 | -0.021 | -0.004 |
| **F** (0.003) | 0.000 | 0.000 | +0.006 | +0.006 |
| **K** (0.002) | 0.000 | 0.000 | +0.022 | +0.035 |
| lower end above zero: D, F, K, % | 5, 6, 5 | 10, 5, 6 | 2, 6, 16 | 8, 6, 30 |
| pays / average / undecided, % | 2 / 33 / 64 | 5 / 32 / 63 | 2 / 62 / 37 | 4 / 43 / 53 |
| D above zero, not picked well, % | 2 | 4 | 0 | 0 |
| "earned nothing after costs", % | 50 | 91 | 0 | 0 |

- "Choosing pays" is 2 to 5% in all four forms (it was 7% with costs under the first plan). Not blind luck alone: with drift K is above zero in truth, since long look-backs are long more often and fast ones cost more. K alone is therefore no sign of skill; item 3 of section 5 stands beside it for that.
- F stays near zero everywhere; with a drift it is +0.006, two standard errors.

## Command for the real run (after the freeze, with the code in the frozen commit)

```
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
$PY scripts/research_center.py run -- $PY scripts/research/center/models/persistence/run.py --real --series <new folder of the store>
```

`--series` may be left out; it accepts only a new folder with `store` in its path. A few seconds.

## Files (`scripts/research/center/models/persistence/`)

| File | What |
|---|---|
| `books.py` | data by the config (cut at the end of 2021 while read), signals to F-1, weights, equal risk, drifted turnover; the gate `real_units` |
| `measure.py` | average, yearly, old, once, all past, shrunk; volatility one; D, F, K, error, repetitions, both verdicts, section 5 |
| `madeup.py` | planted truths on demeaned books; random daily prices |
| `run.py` | `--made-up <case>` and `--real`, one path to `result.json`, `figures.csv` (every estimate with interval), `units.csv`, `agreement.csv`, `years.csv` |
| `chances.py` | 83 truths; `prices`: 250 random-price worlds in four forms. Output kept as `chances.csv`, `prices.csv` |
| `test_persistence.py` | the tests; no store needed |

**Gate.** `real_units(cfg)` demeans every setting's gross series before it returns and hides the share of time long. `frozen=True` stops unless `require_frozen` passes, config, this folder and `loaders_xasset.py` equal the frozen commit, and no new file lies there.
Limit: the demeaned object still holds positions in private fields, because turnover needs them; the gate stops accidents, not intent. Its refusal is tested in a temporary repository only. (In the first version I had put a `--real` call into one command to see it refuse; it was blocked before anything ran and was not repeated.)

**Register.** 33 rows through `registry.record_many`, after the computation and before anything is saved or printed: D and F, whole and without each of five parts, and K, at both costs (26); one for each block of section 5 (7). `result_sharpe` stays empty, since these are differences; the figure stands in the note. A second real run is refused.

**Checks.** Look-ahead: prices from the fill day on changed, weights to that day do not move; December's fill-day return changed, the choice does not move; both probes react to earlier changes. By hand: months, weights, turnover, costs, choice, tie, volatility one, error, every branch of both verdicts.
A second version with plain loops, from daily prices to the yearly, old and once-made choice, the average and D, F and K, agrees. The whole `--real` path was rehearsed on made-up prices in a temporary repository. `run.py` walks each path once and stops if another comes out.

## Readings that are still mine

1. *Lower end of D above 0, upper end below 0.05, K not above 0:* the table says verdict 2, the sentence on K says verdict 3. I follow the sentence. Practically out of reach (needs an error below 0.0145).
2. *D by period, and 12 months minus average outside 1985 to 2009:* both books are brought to volatility one again over just those months ("exactly the months compared"). So the periods do not add up exactly to D. D by family and by unit are parts of the same D.
3. *"Earned nothing":* Sharpe ratio of the average by unit over the months of D, mean by unit-years, not above zero. The words change no verdict.
4. *Old choice:* bought from cash at its first date, ten years after the yearly choice; F has 417 unit-years, D 557.
5. *Without the one-month setting, F too:* six settings in the fresh and in the old choice.
6. *Turnover* is shown a year for a book at 10% realised volatility.
7. *Item 3 of section 5:* a reading for each distance, no overall one; units without years that far apart are left out there. *All past* counts every month since the unit's history began.
8. *Long-only industries:* ranked by total return, paid the return minus T-bill.
9. *Largest loss:* each unit at volatility one, mean over the units alive, the whole path scaled to 10% afterwards, compounded.
10. *An estimate of exactly 0.025* fails the repetition. The verdict stands on single cost.
11. *Presence:* the code reads it as the text now says (row before the fill day for signal and count; both fill days for the volatility). No contract has duplicate dates.
12. Slip in the plan's text, (c): "it speaks and about these two rules only".

## Superseded: the first version

Average scaled a second time, no volatility one, second question E (yearly minus once). Constant 0.20, own: 57 / 1 / 43; ten years 0.30, own: 44 / 1 / 55; no spread 0 / 92 / 8. The average ran at volatility 1.25 against 1.16 for the choice, the error of D was 0.046. The repaired plan removed all three causes. Its first random prices, with one common factor a group, overstated costs twofold and were replaced before this version.

## Run times

One case 2 to 3 s; table of chances 4.5 minutes, random prices 3.6 minutes (two processes); tests 5 s. Made-up output: `/private/tmp/claude-501/s/348917095205/scratchpad/ml_persistence/<case>/`.
