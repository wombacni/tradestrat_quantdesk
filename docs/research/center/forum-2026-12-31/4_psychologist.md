# 4. The psychologist: who cannot stop, who gives up, who can bear it

Three ways of working, not three signals. Tonight I counted people, not gains: GMX from August 2023 to December 2024 (43 coins, 150,546 accounts), no locked month.

| Common belief | Count |
|---|---|
| A heavy loss calls for revenge | Mostly no. After losing 10% or more, 27 in 100 open again within a day, 44 stay silent for 30 days. After losing 0.5 to 2%, 70 are back within a day |
| Winners grow careful | No. Of those back within a day after a gain above 10%, 48 in 100 stake at least half as much again; after a like loss 32 |
| At some point despair makes all sell | Not seen. Buyers 15 to 30% under water for one to two weeks leave at 9 in 100 a day, those as far in gain at 5. After 60 days about 1 in 100 leaves, whatever the price did |
| People get out when "even again" | Not seen: just below and just above the entry price they leave equally often |

People leave by the **age** of a position more than by its pain. What remains is forgotten. (Bots are included, forced closings cannot be told from chosen ones.)

**A thought I dropped:** "buy the strategy just fired in disgrace". In 25 of the desk's own records with both figures, the earlier and the later ratio go together (rank correlation 0.57). Of 11 that were negative first, 3 were positive later. Bad stayed mostly bad. The records overlap.

## Method 1: Teach the machine people, ask the price once

**Idea.** Our learners were trained on later returns, which are nearly all noise. Train one on something that is really there, the state of the holders: how many are under water, how long, how many are new. One exchange shows it person by person for 17 months; the learner finds its traces in Binance's public series (price path, volume, open interest, account ratios, funding), then draws the state of the crowd for over 100 coins and four years, and only then one question is put to the price.

*Who pays:* those who hold because selling makes the loss real, and those who come because others have won.

**What is new.** `cr_crowd_heads` had the people but only 15 locked months; `coin_neutral` the years but only the exchange's ratios; `crypto_models` and `ml_coin_week_rank` learned from returns; `ma_gmx_follow` and `ma_gmx_against` asked *who* is good or bad, not in *what state* all are. Here a short, rich record calibrates a long, poor one, and training uses up no price history.

**First half of the test, done tonight.** Share of buyers under water, by head; 25 coins, 424 days, 4,668 coin-days with at least 40 buyers:

| Question | Rank correlation between coins, mean of the days |
|---|---|
| Do two halves of the accounts show the same state? | 0.87 |
| Also without what the returns of 1, 7 and 28 days explain? | **0.79**: a shared state exists |
| Does a crude formula from price and volume find that rest? | 0.23 to 0.37 |
| Does the rest last? | 0.37 a week later, 0.27 four weeks later |

**Money, a guess.** Nearest source: coins whose past looks attractive to a gambler earn 0.71% a week less for each standard deviation (Chen and others 2022, 1,573 coins, 2014 to 2020, [abstract](https://eprints.soton.ac.uk/458065/), costs not checked). Best against worst fifth is about 2.8 deviations: 2% a week, 1% on fully paid money. I believe a quarter: 13% a year, less about 7 for costs = 6%, **1,500 dollars**. At half of that gross nothing is left. Worst loss about 25%, **6,000 dollars**. Better as a ninth voice in a new version of the weekly ranking, where it adds little cost.

**The experiment that kills it, one evening, no return.** Fit with whole coins left out. The learned state must reach 0.5 with the true rest on coins it has not seen, and 0.4 in the last five months, kept out of the fit. If not: dead, no price year spent. If yes: freeze one direction (sell coins whose holders are under water longer than the price path explains) and look once at 2021 to 2024.

**Against it.** GMX people may not be Binance people. The shared rest may be a dull trait of each coin (old coins, old holders). And my own table speaks against the usual reason why it should pay: nobody rushes out when "even again".

## Method 2: Choose by the kind of pain, not by the ratio

**Idea.** A premium stays where holding it is unbearable, but there are two kinds. *Ruin* (rare, sudden) is feared by all and paid for by the known premia. *Shame* (years under water, boredom, being laughed at) hurts most those who answer to a boss or a client. This account has no boss, so each candidate gets a pain sheet before its return is seen, and we collect what is high in shame and low in ruin.

**What is new.** The desk ranks by Sharpe ratio and largest loss, the taste of the fund manager, so we fish where he fishes. `x_factor_theme_quality` and `x_factor_themes_other` asked which published themes still pay; `multi_premium` mixes six known ones. Not asked, as far as I found: **which trait of a premium tells beforehand that it will live on.**

**The sheet, measured only in the original paper's years.** Shame: longest time under water, share of losing months, worst three years against the index. Ruin: lean of the big months towards crashes, loss in the index's ten worst months.

**Money, a guess.** Published signals keep about half after their sample (53%, slides of Chen, Lopez-Lira, Zimmermann, search excerpt). If shame finds those that keep three quarters, a mixture with a ratio of 0.5 at 10% swing earns 5 points above T-bills, **1,250 dollars**; at half, 600. Worst loss 25%, 6,000 dollars, and perhaps five years under water: that is the price, not an accident.

**The experiment that kills it, one evening.** In the store: 212 published signals, 171 with at least 15 years after publication. Does shame in the sample go with the share that survived, at equal ratio in the sample? Rank correlation under 0.15, or no better than ruin: dead. The sheet is frozen first; signals count by family, perhaps 30 separate ones.

**Against it.** The same authors find that signals explained by risk do *worse* later. [Lempérière and others](https://arxiv.org/abs/1409.7720) find pay for crash risk; I know of none shown for shame. A long time under water is also what a dead signal looks like. Most of these signals are before costs and on small shares.

## Method 3: Sealed envelopes

**Idea.** The hardest thing is not to look. The account buys many small tickets, each fully paid, writes an opening day on the envelope (three years on) and has no rule for selling before. A loser costs only its stake, the rare winner is not sold early, and trading costs are paid once in three years.

*What goes in:* the **abandoned**. Not what is falling (`cr_fall_goes_on`), but what is down 80%, has been down for over a year and has gone *quiet*: swings and trading at least 40% lower than a year before. The hopeful have left.

**What is new.** Most entries hold for days to months. `ef_october_losers` and `ef_five_dollar_line` buy after a fall for weeks or a season; `idea_x4_04` (industries) was never tested. New are the unit of judgement (an envelope, not a daily curve), the missing exit, and silence instead of depth.

**Counted tonight,** US companies with the vanished ones, first case each, 2001 to 2009, nothing after the day of choice looked at: 2,847 down 80%, **794 of them quiet**. Middle case: 4.23 dollars a share, 750,000 dollars traded a day, enough for tickets of 250 dollars.

**Money, a guess.** One study has past losers 53.7 points ahead of the market after 36 months, 1983 to 2003 (Clements and others 2009, search excerpt, definition not checked), some 15 a year. Half is 7; after costs and doubt 3 to 5 points above the index, **750 to 1,250 dollars beside the index's own gain**. Worst loss 60 to 70%, **16,000 dollars**, without permission to act. I expect more than half of the tickets to lose.

**The experiment that kills it, one evening.** First the calendar, no return: 528 of the 794 cases lie in 2001 to 2003, 152 in 2009. That is two crowds of envelopes. If 2010 to 2021 bring fewer than four further separate waves, it cannot be decided and is dead. Only then one frozen comparison: quiet against equally deep but loud, same month.

**Against it.** From memory: companies near failure have long earned *too little*; quiet may be the quiet of the hospice. Silence comes in waves after crashes, so it may be nothing but "buy after a crash". And the owner doubts shares.

## My order

1. **People as the teacher.** Half its test is passed, the other half costs an evening and no price year.
2. **The pain sheet.** Cheap, and it helps all departments to choose.
3. **Envelopes.** The largest promise, the weakest proof. Perhaps best used to seal what already passed, so that nobody switches it off after its first bad year.

**Tonight I would do** the second half of the test of method 1: whole coins left out, target 0.5.

*Counts: own programs on `ext/ma_gmx_accounts`, Binance bars and `ext/sharadar`, not recomputed by a second person. Ten web searches.*
