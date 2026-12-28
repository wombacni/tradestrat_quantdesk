# models-r01: when does re-estimating a setting help at all?

Stage: result handed in, 28 December 2026. Department `models`. Up to the section "Results" no figure of a rule's performance had been computed: every figure there is on record in this repository, quoted from a source, or a
second moment or simulation (marked).

## What I change after the last feedback

First round, so there is none. How I read the charter: the product is a measurement other departments can rely on, not a strategy. It has to say when to re-estimate a setting, when to
average and when to leave it alone, and it must be able to say "the data cannot tell". Three things I would do otherwise than the task suggests:

1. **"Choice against average" mixes two effects.** The average of several settings swings less than one setting, so its Sharpe ratio is better even if all settings are equally good. That is arithmetic
   and does not say whether the choice knows something. I split it: choice against the *typical single setting* (does it know anything?), and typical setting against average (free smoothing).
2. **"Persistence explains where choice helps" is nearly true by definition** when both are measured on the same years. It is a claim only if the persistence is measured on earlier years than the gain.
3. **The desk's own "fixed against yearly" figures are unfair to the choice:** in all four rotation books the fixed setting was picked on the years it is judged on (group A below).

## Inventory: what the desk's record says

Paths under `docs/`; "results" is `research/next-level/results`. "Fair": neither side was picked with the years it is judged on.

| # | Rule, data | Comparison | Leans | Fair? | File |
|---|---|---|---|---|---|
| A1 | `mom_rot_ndx100` | information ratio: fixed 0.50, yearly 0.42, whole design redone yearly 0.17 | against | no. The yearly figure was 0.27 before a data fix changed one choice, and is 0.36 without 2010 | `research/next-level/corrections.md` |
| A2 | `mom_rot_sp500` | fixed 0.33, yearly 0.25, redone 0.07 | against | no | same |
| A3 | `mom_rot_sectors` | fixed 0.13, yearly -0.04, redone -0.21 | against | no | same |
| A4 | `dual_momentum_etf` | fixed -0.17, yearly -0.29, redone -0.61 | against | no | same |
| B1 | `trend_restart`, 48 futures, 1995 to 2012 | Sharpe, yearly choice minus equal mix: -0.11 (one for all), -0.05 (per class), -0.05 (per market); all intervals hold zero | against | yes | results`/trend_restart/RESULT.md`, question 4 |
| B2 | `x_rs_smid_map`, five years | yearly minus fixed, points: 1.7, 2.9, 3.6, -1.0; "five years cannot answer" | open | yes | results`/x_rs_smid_map/SMID_MAP.md` |
| B3 | `orb_dax_futures`, 2024 to 2026 | Sharpe, yearly minus fixed: +0.19, +0.17, +0.19 in three cost cases, under three years, no interval | **for** | yes | `STRATEGIES.md`, follow-up of 14 Dec |
| B4 | `meanrev_etf_opt`, from 2022 | Sharpe: yearly 0.26, old fixed setting 0.64 | against | yes | `research/next-level/corrections.md` |
| C1 | `pairs_range` | forming monthly minus yearly: -1.19, interval below zero, worse before costs too | against *more often* | yes | results`/pairs_range/RESULT.md`, T10 |
| C2 | `crypto_models` | fits monthly minus yearly +1.8 bp a day (p 0.15), quarterly +1.5 (p 0.15) | for *more often*, not shown | yes | results`/crypto_models/CRYPTO_MODELS.md`, test 4 |
| C3 | `x_rs_short_models` | rank correlation: quarterly minus yearly 0.0000, monthly minus yearly -0.0019 | nothing | yes | results`/x_rs_short_models/RESULT.md` |
| C4 | `pairs_coint` | choice from the last three years 0.18, from all past years 0.35 (filled at the signal's close) | against *forgetting* | yes | `STRATEGIES.md`, pairs |
| D1 | `learned_weights` | fell back to equal weights in 13 of 14 yearly fits | undecided | yes | results`/learned_weights/RESULT.md` |
| D2 | `learned_weights_v2` | learned minus equal weights not positive in the locked years | against | yes | knowledge base |
| D3 | `coin_neutral` | the half scored by trees, refitted: -0.82 against -0.27 for equal weights, 2025 and 2026 | against | yes | results`/coin_neutral/RESULT.md` |
| E1 | bench, made-up data | equal settings: average far better; settings that differ much: choice level or better, clearly with 25 years | **depends on the true spread** | yes | `research/next-level/bench/VALIDATION.md`, 3.4 |
| E2 | `trend_toolkit`, 48 tools | which of two similar tools is better would take 300 to 450 years on one market | cannot be told | yes | `research/lines/high_return/trend_toolkit/RESULTS.md` |
| E3 | `x_rebuilt_books`, 32 books | rank correlation between two periods 0.13; the chosen book 1.64, then 0.49 | against | yes | `research/KNOWLEDGE_BASE.md`, section 6 |

**Reading.** The record leans against choosing and does not answer the question. The best-known figures (A) compare with hindsight, so lesson 2 shows that hindsight flatters, not that yearly choice loses. Of the fair
comparisons of a yearly choice of settings (B) two are against, one for, one open. Only B1 has the average beside it, and its intervals reach from -0.25 to +0.10. Nobody here has measured
whether the ranking of settings lasts, or split off the smoothing.

## Sources read

Notes with page references: `notes/models-r01_choice_vs_average.md` (scout A, 13 sources), `notes/models-r01_costs_in_objective.md` (scout B, 9 sources); none read in full by the scouts. I opened these myself:

| Source | Read | Content |
|---|---|---|
| Etienne and others 2025, arXiv 2510.23150v2 | parts | 23 futures, 2013 to 2025, after costs, Sharpe: equal weights on five trend lengths 0.79, re-optimised 0.72, re-optimised only where past weights were stable 0.86. Stable minus equal by three-year block: -0.05, +0.15, +0.17, +0.02. No test of the difference, thresholds set by hand, authors sell such products |
| Levy and Lopes 2021, arXiv 2106.08420 | parts | 56 futures, 1980 to 2020, after costs: selecting 1.17 and 1.23, averaging by probability 1.05 and 1.06, fixed 12 months 0.81. No equal-weight average as rival, no test of the difference |
| Vojtko and Padysak 2019, Quantpedia, "How to Choose the Best Period for Indicators" | article, read by the fetch tool | Five funds, 13 look-backs, 1997 to 2019, no costs: best three re-chosen monthly 8.5% a year, largest loss 40%; all thirteen 7.8% and 35%. No test. Scout A had reported that no clean comparison exists; this is one, on one small set |
| Bollerslev, Hood, Huss, Pedersen 2018, Risk Everywhere, RFS 31(7) | abstract | Volatility models estimated on all markets together forecast better than those that ignore the likeness of markets |

Published gap, choice minus average: **-0.07 to +0.17 Sharpe, never with a test of the gap.** No source found measures on earlier years whether the ranking of settings lasts and uses it to foretell the gain.
Not opened: Zakamulin's forward tests (403), Tu and Zhou 2011 (scan), Hsu, Taylor, Wang 2016 (403), Levine and Pedersen 2016, Allen and Karjalainen 1999, Jegadeesh and Titman 1993 (its sample years, 1965 to 1989, are from memory and must be checked before a plan).

**Costs inside the objective** (scout B's note): where the two are separated, most of the gain is trading less. Brandt, Santa-Clara and Valkanov (US stocks 1974 to 2002): a no-trade band +4.1 points a year of
certainty equivalent, costs inside the fit +0.6 to +0.7. No study found sets a learned policy against a tuned band at about 5 bp.

## What the sample can show (second moments and simulation only)

Code: `scripts/research/center/models/r01_power.py`, `r01_power_persistence.py`, `r01_power_risk.py`. Each setting's series is demeaned first, twelve-month blocks get a random sign that is the same for all units, then true
Sharpe ratios are planted. No mean and no Sharpe ratio of a rule was printed or kept. Trial setup: 18 units (relative strength, and own trend, on 49 US industries, countries, US factors and six futures classes; six by relative strength
and six by trend there), look-back 1, 3, 6, 9, 12, 18, 24 months, to 2021. "Spread" is the standard deviation of the true Sharpe ratios of the seven settings of one unit.

- Settings of one unit correlate 0.41 to 0.69 on average. The gap between one setting and the average swings 0.5 to 0.8 times as much as the book.
- **18 units count as about 6 independent ones** (5.9, from the correlation of these gaps).
- Smoothing alone gives the average +0.09 Sharpe over a typical setting, at a true Sharpe of 0.3. Long-only books, whose settings correlate more, get much less.

| Planted truth | choice minus average: expected, standard error | smallest seen at 80% | chance to find: choice above average | shrunk above average | **lasting spread above zero** | chance to exclude this spread if there is none |
|---|---|---|---|---|---|---|
| no spread | -0.08, 0.037 | 0.10 | | | | |
| 0.10, own ranking per unit | 0.00, 0.044 | 0.12 | 4% | 28% | **89%** | 83% |
| 0.10, same ranking everywhere | 0.00, 0.072 | 0.20 | 4% | 9% | **73%** | 39% |
| 0.15, own | +0.08, 0.048 | 0.13 | 44% | 70% | **100%** | 100% |
| 0.15, same | not run | | 11% | 13% | **91%** | 80% |
| 0.20, own | +0.16, 0.053 | 0.15 | 90% | 96% | **100%** | 100% |
| 0.20, same | +0.16, 0.142 | 0.40 | 18% | 19% | **98%** | 100% |
| 0.20, a new ranking every ten years | -0.03, 0.044 | 0.12 | | | not visible (+0.002, 0.0065) | |

1. **Break-even is a lasting spread of about 0.10 Sharpe.** Below it the choice loses to the average even though it knows something. It scales with the level of the rule's Sharpe (0.3 here).
2. **The expected gap (-0.08 to +0.08, published -0.07 to +0.17) is mostly smaller than what the sample can see (0.10 to 0.20).** The question "does yearly choice beat the average" cannot be the headline.
3. **The question the sample can decide is the one behind it:** does the ranking of settings last from the first half of the history to the second, by more than break-even?
4. If the ranking changes every ten years, a yearly choice from all past years loses, one from the last ten years breaks even at best (+0.02 at a spread of 0.20). The split-half test does not see such a spread. That is its blind spot.
5. Whether trust measured beforehand foretells the gain unit by unit: found only at very large differences between units (slope 0.29 expected against 0.31 needed with a spread of 0.20 in half of the units). Described, not claimed.
6. One choice for all units together: needs 0.16 to 0.41. Described at most.
7. Fixed 12 months against the average: needs 0.07 to 0.12 on all years, 0.09 to 0.14 on the years outside the study that made it famous (own ranking per unit).

*Correction of 28 December, evening:* these first figures counted some futures markets twice (mini and micro contracts) and kept countries with hyperinflation. The plan uses 14 units without either; the figures there replace the ones above.

## Ideas and decisions

Order of preference. Decisions are the head's.

| Card | In a line | My advice |
|---|---|---|
| `ml_setting_persistence` | Does the ranking of a rule's settings last by more than the break-even spread? Choice, shrunk choice, average and fixed beside it | test, with a pre-registration |
| `ml_risk_settings` | Re-estimate risk (volatility windows) instead of return settings | do not run: re-choice against fixed is too small to see |
| `ml_band_or_learned_cost` | Fixed no-trade band against costs inside the fit, three signals | do not run: at 5 bp less to win than the sample can see |
| `ml_decay_weighted_speeds` | Weight trend speeds by how long each signal lasts | do not run: +0.10 in sample, about 0.12 needed |

Dropped as repeats, no card: a learner that chooses holdings with the cost inside (N17, LT15; run once as SW15, -6.7 points a year after cost, `research/lines/high_return/search/areas/smid_weekly.md`; the charter's list does not name it);
how often to refit a model (`crypto_models`, `x_rs_short_models`, `pairs_range`); one choice per market, class or all in trend rules (`trend_restart`, question 4).

**Decision of the head (gate 1):** `ml_setting_persistence` approved as a pre-registered test with six conditions, look-back only; the other three rejected.

## Plan of each screen

No screen. The test's plan: `docs/research/next-level/prereg/ml_setting_persistence.md`, settings `config/research/ml_setting_persistence.yaml`, code `scripts/research/center/models/persistence/`.
How it got its form, all on made-up truths, before any real figure:

1. *First draft:* judged by whether rankings of years agree (pairs of years 1 to 10 apart, the only one of nine candidates that sees decade-long rankings well and has one break-even for all). It fell (see the skeptic).
2. *Second:* the gain itself, D = yearly choice minus average, errors by calendar year. Kept.
3. *Third, final:* books compared at volatility one; "choosing pays" also needs K (choice better than a typical single setting); second question F = fresh choice minus the choice made ten years earlier, which is zero for any ranking that never changes and so tests re-estimation as such.

## Results

One test, `ml_setting_persistence`, frozen at 29e4a936, run once: [`RESULT.md`](../../../../next-level/results/ml_setting_persistence/RESULT.md).

- **Verdict 2, take the average.** Yearly choice minus average of all look-backs: -0.053 Sharpe (-0.113 to +0.007), half a point a year at a swing of 10%. A gain of 0.05 is ruled out on average over 14 groups held alone. "Choosing is worse" is not shown.
- **Second question not shown:** fresh choice minus ten-year-old choice +0.018 (-0.061 to +0.097). Nothing is said against estimating anew as such.
- **Limit found afterwards:** with all groups in one book the lead of the average is gone (+0.03 for the choice, -0.06 to +0.12), and its largest loss was the bigger one, 25% against 18%.

## The skeptic

Two attacks on the plan, `notes/models-r01_skeptic_plan.md`.

- *First: falls.* The measure of persistence sees how unequal settings are, not what a choice gains: with one poor setting it said "choosing pays" in 99% of worlds with no gain. Six further faults (family rule without effect, wrong one-month wording, choice at its own fill price, a hurdle taken as known, and others). All repaired.
- *Second: stands after named repairs.* "Choosing pays" appeared without skill when rules lose money (59% at a rule Sharpe of -0.30, now 5%); the two sides carried different risk; the question "yearly or once" had a wrong error (replaced by F); wording; eleven gaps in the text. All repaired; he asked for no third attack if the final table includes rules that earn nothing and the error rates hold. They do, with the limit stated in the plan (5 to 14% for D when all groups share one ranking).
- *A fresh skeptic on the final code (ordered by the head):* own rebuild of books and measures agrees to the last digit shown; the attack on F fails; the gate holds against accident. Two faults: the real run would have stopped in `register()` because three datasets have no version entry (the rehearsal had replaced that call), and the text did not say that a member must be present
  at both ends of the look-back. Both repaired, with six minor points. F hides a ranking that changes only once; the plan and the result page say so.

- *On the result, `notes/models-r01_skeptic_result.md`:* **stands with limits.** The verdict holds for each group held alone; a few years carry the size; an upper end widened for groups that share one ranking is +0.04, still below 0.05. 54 described checks, none a better variant.

## The recomputation

`notes/models-r01_checker.md`, own code from plan and config alone. **Verdicts agree, figures do not agree within the tolerance:** D -0.041, F +0.036. One cause: Sunday rows of the futures file, dropped after (ours) or before (his) the returns are computed. The text allows both; by section 6 of the plan both are published. His order is the better one in substance.
With our order his figures equal ours.

**What I take from it:** the plan had been read by two skeptics, the quant, the head and me, and none of us saw that sentence. Data rules belong into the plan as steps in their order, and the checker's first look at the text should come before the freeze.

## What the next round should do

The owner looks for strategies with a high return and accepts swing for it. So round 2 brings **rules that seek return**, each stated in money a year with its largest loss beside the index; no further measurement. The answer of this round enters only as the way settings are set (average, or a yearly choice). Directions to scout, none tested, none promised:

1. **Exposure to a growth index between zero and two, decided by a small model.** Two or three inputs with a reason (own trend, volatility, breadth), chosen for growth of money after financing and costs, not for a forecast. Beside it: the index, and the same average exposure held all the time.
   Nearest: `turning_point_lev` (growth undecided; its record names a weekly decision as the one open change, on markets nobody has read), `dip_overlay`. The index years are read many times, so it needs other markets or the older decades.
2. **A narrow book of the strongest coins, all trend speeds at once, long and in cash** (LT07 on the untested list: the 20 largest coins, breakouts; prior medium). High return, high swing. Nearest: `crypto_trend_slow`, the `trend` half of `coin_neutral`. To be agreed with the crypto department, so that nobody counts the same trials.
3. **Three to ten stocks picked by three to five signals with a reason each**, mid and small companies included, equal weights first and learned weights only beside them. Nearest: `best_stock` (one signal; 19.0% a year against 8.9%, largest loss 71%, one of 100 variants), `learned_weights_v2` (wide book, failed). Weak point: dead companies only from 2016. The number of names belongs to `momentum`.

## Feedback of the head

28 December 2026. **Outcome: `useful_negative`.** For the look-back of a rule, inside a group of markets, picking last decade's best gives nothing worth having over holding all look-backs at once. Whether fresh estimates beat old ones stays open.

- **Good.** This is the standard for the center. The lead showed that my own headline question could not be decided as I had put it, separated free smoothing from knowledge, corrected lesson 2, and gave up his first measure when the skeptic proved that it said "choosing pays" where nothing was gained.
  The rehearsal fault that would have broken the one run was found by a reader who had not built it. The result page names what works against its own verdict: all groups in one book, five years that carry the size, the larger loss of the average.
- **Weak.** One sentence on data rules was not an order of steps, and the two versions parted on it. Before the next freeze the checker writes his readings of the plan down, and the plan answers them. The scouts opened no source in full; for a question of method that was bearable, for a rule that asks for money it is not.
- **What it means for the desk.** Where a rule has settings, the average of all sensible ones is the form to beat, for a yearly choice and for a fixed one. That is now in the handbook. It is no verdict on estimating volatility, weights or models anew, and nobody may quote it so.
- **Where next.** The owner looks for a high return. Of the three directions I prefer the third: three to ten stocks from three to five signals with a reason each, equal weights first, learned weights only beside them, among mid-sized and small companies: `us_panel` holds their dead names from 2016, and 2022 on is unread for them. Say first what those years can show.
- **Where not.** No second measurement of ways to choose. No exposure model on the S&P 500 or the Nasdaq-100: those years are used up. The coin book only after `crypto` has closed its round.
