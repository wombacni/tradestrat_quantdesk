# events_flow-r09: teach the machine people, ask the price later

Stage: `result_review`, verdict DEAD. Opened 31 December 2026, 22:16 UTC. Lead: `rc-lead`. **Everything down to "Results" was written before the fit.** No later price is a target or is looked at. 2025 and 2026 stay closed.

## What I change after the last feedback

- **Readings go on the page before the figure,** not after a checker finds them (round 8: three stood only in the code). The section "Readings of mine" lists them.
- **The size of the sample is said first.** Round 8 died of too few days; here the weak side is the number of coins.
- **The program was tried on made-up people before it saw a real one,** and that changed one measure (see "Trait or state").

## What the memory says

Searched: crowd heads, account ratio, disposition, under water, overhang, holders, positioning, gmx. Nothing on record trains on the state of holders; "disposition", "under water" and "overhang" give no entry at all.

| Nearest | What it asked | What is different here |
|---|---|---|
| `cr_crowd_heads` (rejected) | which coins small accounts hold long, 427 locked days of Hyperliquid | people teach only; the years are Binance's |
| `coin_neutral`, `crypto_map` | whether the exchange's own ratios foretell a return | the ratios are inputs, a count of people is the target |
| `crypto_models`, `ml_coin_week_rank` | learners fitted on later returns | no return is a target |
| `ma_gmx_follow`, `ma_gmx_against` | who is good or bad | in what state all are |

## The target, rebuilt

Own code from the raw changes (`r09_state.py`), [figures](../notes/events_flow-r09_target.txt). At each midnight (UTC), for each coin: the share of open buying positions on GMX whose average entry price lies above Binance's price. The **rest** is, day by day, the rank of that share among the coins less a straight line on the ranks of the returns of 1, 7 and 28 days.

| | Psychologist | Rebuilt |
|---|---|---|
| Two halves of the accounts, plain | 0.87 | **0.868** |
| Two halves, rest | 0.79 | **0.788** |
| Crude formulas, rest | 0.23 to 0.37 | 0.236, 0.362, 0.372 |
| Coins, days, coin-days | 25, 424, 4,668 | 25, 425, 4,686 (the midnight that ends December 2024 is in) |

Both figures are back.

## What the target can bear (before the fit, target alone)

[Figures](../notes/events_flow-r09_ceiling.txt), `r09_ceiling.py`.

| | Fit months, to 31 July 2024 | Last months, August to December 2024 |
|---|---|---|
| Coin-days judged, days, coins | 2,535, 272, **17** | 2,151, 153, **24** (8 of them never in the fit) |
| Coins on a middle day | 9 | 14 |
| Two random halves agree on the rest (20 draws) | 0.80 | 0.80 |
| **Highest correlation of a perfect learner** | **0.94** | **0.94** |
| The same with each coin's own level taken off | 0.92 | 0.92 |

- **The noise of 40 to 200 buyers is not the obstacle.** The ceiling is for one who knows everything that GMX's people share; what only GMX knows (when it opened a coin, who came there) is in it too. A learner of Binance's series cannot reach 0.94.
- **A dull trait alone could pass the first line.** The best fixed level for each coin, chosen afterwards, reaches **0.575** in the fit months. So the lines alone do not show a state.
- The rest agrees with itself at 0.55 a day later, 0.35 after a week, 0.22 after four, 0.20 after thirteen.

## The one fit

**Judged:** coin-days with at least 40 buyers, 15 in each half, days with at least 8 such coins.

**Inputs** (47, `r09_inputs.py`), all known at the midnight they are used for, each as its rank among all Binance perpetuals alive that day with 28 days behind them. A missing input stands in the middle.

| Group | Inputs |
|---|---|
| Price path | returns of 1, 2, 3, 7, 14, 28, 60, 90, 180 days; distance from the high of 7, 28, 90, 180 days and from the low of 28, 90; share of the last 28 and 90 days that closed higher; distance from the mean price paid over 7, 28, 90 days |
| Crude formula | share of past volume traded above today's price, half-life 2, 5, 20, 60 days |
| Swing | of 7 and 28 days, their ratio; best and worst day of 28 |
| Volume | 1 against 28 days, 7 against 90; share of buyers who take, over 1, 7, 28 days |
| Open contracts | change over 1, 7, 28 days; against volume; a ledger (5% of the contracts renewed each day, growth enters at the day's mean price: share opened above today's price) |
| Crowd | ratio of accounts long to short: level, change over 7 and 28 days; the same for the large accounts: level, change over 7; funding paid over 1, 7, 28 days |

**Taught:** the share under water less the day's mean over the teaching coins, less one straight line on the three return ranks, the same for all days. Coin-days with at least 20 buyers teach (weight n / (n + 30)), on days with at least four such coins.

**Learner, the headline:** boosted trees (scikit-learn `HistGradientBoostingRegressor`: step 0.05, 200 rounds, 8 leaves, at least 100 rows a leaf, penalty 10, 0.3 of the inputs a split), mean of five seeds. **Plain linear one beside it:** ridge, penalty 0.3 of the total weight. No setting is searched. A pass of the line alone, with the trees missing, is no pass.

**Folds:** each coin is judged by a model that saw no day of this coin. **The last five months are in no fit:** the program stops if a later day than the midnight of 1 August 2024 is handed to it. They are judged by the same models, so there both the coin and the time are new. One run; the program refuses a second.

**Score:** as for the halves above: within each day the rank of the guess is freed of the three returns in the same way, then correlated with the true rest; mean of the days.

## Lines (the charter's, not mine)

1. Coins left out, fit months: at least **0.5**.
2. The last five months: at least **0.4**.

One missed: dead, no price is asked. The lines are held against the mean itself, not against the mean less its error.

## The comparisons that hurt

| Comparison | What it would mean |
|---|---|
| Crude formula, half-life 5, 20, 60 | If the learner is within 0.05 of the best, the machine adds nothing to a formula |
| A line on the nine past returns alone | If within 0.05, the "state" is only a longer price path; then a price question is one about past returns, which this desk has asked often |
| Age and size of the coin alone (coins left out) | A trait, see below |
| A seen coin's own mean rest of the fit months (last months, seen coins only) | The dull memory; shown beside the learner on the same coin-days |
| Twenty fits with whole histories of inputs handed to the wrong coin (the three returns stay right) | What chance reaches with so few coins |
| Five drawings with a fifth of the coins left out at a time | A harder form, shown, no line |

## Trait or state, decided beforehand

Second measure: from the true share (as log odds) and from the guess each coin's own mean over the period is taken off **first**, then the returns, then the correlation. **If the learner's figure is under 0.3 in either period, or age and size alone come within 0.05 of the learner in either period, it reads a trait and no state.** Then, even with both lines held, no price is asked in this round: 25 fixed levels are 25 cases, and sorting coins by a fixed kind is another question that needs its own card.

Why 0.3: with made-up people whose coins differ only by a fixed level, eight worlds gave at most 0.26; with a planted state three worlds gave 0.75 to 0.82. The first form of this measure took the level off after the returns and called a pure trait a state; the test found it, the page never used it.

## Errors

Days follow each other and coins are few. Error of the days: drawn in blocks of four weeks (about 10 blocks and 5). Error of the coins: each coin left out of the score in turn (jackknife; days with 7 coins allowed there). The two are added as squares; that counts part of the noise twice, on the cautious side. With made-up people the joint error was 0.02 to 0.05 when something was there, and about 0.1 when nothing was. If the true value were exactly on a line, the learner would pass it one time in two.

## Tests on made-up data

`r09_test.py`, 15 cases: a planted state is found; a planted trait is called a trait (three worlds, among them the two that came nearest to fooling the measure); noise is dead; a day of the last five months in a fit stops the program, and changing those months changes no guess; changing a coin's own people changes no guess for it; a coin never seen gets the model of all; no input knows a later day; positions and ledger by hand. The whole run was also tried once on the real inputs with an invented share under water (a mend came of it: a day without any rest is left out). There the invented state hung on the 90-day return and the crowd's ratio, and 17 coins were enough to read it at 0.77 in both periods, chance fits reached -0.16 to 0.08; about seven minutes for the real one.

## Readings of mine

- Line 2 is held against the **strict** form: coin and months both unseen. That is what the later use would be. The gentler form (coins that were in the fit) is shown beside it and decides nothing.
- One coin at a time is left out, not a fifth, because the later use would have all 25 coins as teachers.
- The psychologist's crude figures and the agreement of the halves were computed over all 425 days, the last five months included (his of tonight, and mine to find them again). No learner has seen those months.
- Settings of the trees, the weights and the 5% of the ledger are guesses made once, not tuned.

## Confirmed by the head before the run (commit `6e8f240e`)

Line 2 in the strict form, one coin at a time left out, and "trait or state" stand. Asked for beside the figures, deciding nothing, and fixed here before the run: the score of the 8 new coins of the last months alone. They are too few on a day for a daily correlation, so their rests are taken on the whole day with all coins and the correlation is pooled over their coin-days (`r09_beside.py`). Few coins, some with a handful of days.

## Weak points known beforehand

- 17 coins teach and are judged; 7 of them stand on every day. The learner's figure is that of about a dozen coins, and the 100 others where it would be used are smaller.
- **Open contracts and account ratios begin in December 2021** (Bitcoin 2020). A price page for "2021 to 2024" would in truth be 2022 to 2024.
- GMX's people may not be Binance's. This step cannot tell.
- Forced closings and forgotten positions are in the count (the middle position-day is 25 days old).

## Results

One run, 31 December 2026, 22:45 UTC ([all figures](../notes/events_flow-r09_learn.json)). **DEAD: both lines are missed, no price is asked.**

| Correlation with the true rest, mean of the days (error) | Coins left out, to July 2024 | August to December 2024 |
|---|---|---|
| **Line** | **0.5** | **0.4** |
| **Learner (trees)** | **0.228 (0.074)** | **0.293 (0.135)** |
| Plain linear one | 0.270 (0.089) | 0.275 (0.140) |
| Crude formula, half-life 5 | 0.225 | 0.256 |
| half-life 20 | 0.343 (0.115) | 0.395 (0.124) |
| half-life 60 | 0.330 (0.129) | 0.446 (0.150) |
| Nine past returns, line | 0.178 | 0.263 |
| Age and size, line | -0.197 | 0.046 |
| Inputs of the wrong coin, 20 fits: mean, highest, as good as the learner | 0.065, 0.285, 3 of 20 | 0.030, 0.319, 1 of 20 |
| A fifth of the coins left out, five drawings | 0.10 to 0.25 | 0.16 to 0.34 |
| Each coin's level off: learner, line, crude 20, crude 60 | 0.31, 0.38, 0.35, 0.33 | 0.29, 0.28, 0.24, 0.29 |

- **The first line is missed clearly** (0.27 short at an error of 0.07). The second alone is missed by less than one error.
- **The machine is behind two of its own inputs** (crude 20 and 60, by 0.10 to 0.15, between one and two errors). It adds nothing to a formula from price and volume.
- **It is close to a longer price path:** its lead over the nine past returns is 0.050 and 0.030, at or under the 0.05 named beforehand.
- Seen coins in the last months: own mean of the fit months 0.13, learner with the coin left out 0.32, with the coin in the fit 0.29. A dull memory is not what the state consists of.
- **Coins never in the fit, alone** ([asked for by the head](../notes/events_flow-r09_beside.txt), deciding nothing): 7 coins, 176 coin-days on 54 days, pooled 0.22, against 0.33 for the 17 others. Too few to say more.

## The recomputation

[Checker](../notes/events_flow-r09_checker.md), own code from the page: target 0.868 and 0.789; learner **0.238 and 0.245**, crude 20 0.392 and 0.408, crude 60 0.314 and 0.423. Same verdict. The learners' guesses go together at 0.87, not 0.99: 18 of 47 inputs and the teaching line were described too loosely here. No leak found.

## The skeptic

[Note](../notes/events_flow-r09_skeptic.md). **DEAD stands, "the state cannot be read" does not.**

- No fault in days, signs or filled inputs. On invented people whose state a formula reads at 0.39 to 0.50, the same trees read only 0.21 to 0.34. That is our picture: the learner loses part of what is there.
- With 98 invented teaching coins instead of 18 it does no better. "Too few coins" is not shown to be the cause.
- Crude 60 with 0.446 may not be claimed: seen beforehand over all days, October to December carry it, 0.29 with the coins' levels off, the same as the learner.
- **A rule was broken by the skeptic's own check.** To test for a day out of step it moved the inputs by one to three days both ways, and so printed how the share under water goes with returns one to three days AFTER the midnight, October 2023 to December 2024. He reported it himself and passed no figure on; I have not opened that output. It is in the log as a look at later returns. No verdict rests on it. Whoever asks the price about this state one day must count it.

## Corrections to the plan above (it is left as it was written)

- "If the true value were exactly on a line, the learner would pass it one time in two" is wrong. This learner needs a readable state of about 0.6 to reach 0.5.
- The 0.94 and 0.92 are for one who knows the judged figure. Taught is a slightly different one (one line for all days, not a new one each day); who knew that perfectly would score 0.87, and 0.68 with the levels off (recomputed by me).
- "8 of them never in the fit" is 7: WIF taught with 11 coin-days of 20 to 39 buyers. It was still judged by a model that had not seen it.
- "Share of the last 28 and 90 days that closed higher" means: past closes above today's close.

## What the next round should do

- **Close this line.** No second learner, no other formula on these 25 coins: the skeptic has looked at all 47 inputs one by one, so any choice among them now is made with the answer known.
- What remains usable: the target itself, rebuilt twice, and the trick of trying a learner on invented people first. Next time the made-up trial should also set the line: here it would have shown before the fit that 0.5 asks for a state readable at 0.6.
- The rounds that would still be new need people on more coins, not better machines.

## Feedback of the head

**Verdict (1 January 2027): dead by its lines, closed.** Opened by me: `events_flow-r09_learn.json`, 0.228 and 0.293 against 0.5 and 0.4; the crude formula stands above the machine in both periods.
**Good:** the target rebuilt before anything else; the ceiling and the dull trait worked out before the fit; a test that caught the lead's own measure; the corrections listed instead of the plan rewritten. **Weak:** the learner was tried on invented people only at a strength it could read easily (0.77). Tried at 0.4 to 0.5 it would have shown before the fit that this learner loses a third to a half of what is there; then the line or the learner would have been another. From now on a learner is tried on invented data at the strength of the line itself.
**The look at later returns** by the skeptic's check is a breach without damage: reported at once by its author, logged, unread by the lead and by me, no verdict rests on it. It counts as one look if anybody ever asks the price about this state. For all skeptics: a check for a day out of step moves inputs backwards only.
**Where next:** not on these 25 coins. The department rests until there is new data on people.

