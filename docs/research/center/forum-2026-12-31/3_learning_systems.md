# 3. A builder of learning systems

**My trade's standard answer fails here, and the failure shows what to build.** "Run hundreds of rules forward, let a bandit move the money": I tried it on made-up returns first. The chance that a rule which is truly good is recognised at an honest 5%:

| True Sharpe ratio | Alone, 1 / 2 years | One of 200, 2 / 3 years | One of 1,000, 2 / 3 years |
|---|---|---|---|
| 0.5 | 5% / 8% | 0 / 0 | 0 / 0 |
| 1.5 | 22% / 43% | 3% / 7% | 1% / 3% |
| 3 | 73% / 97% | 56% / 85% | 41% / 75% |
| 3.8 | 91% / 100% | 89% / 99% | 80% / 98% |

- **Days to come cannot pick a Sharpe ratio of 1 out of a crowd.** The bandit's textbook promise is too loose to mean anything at a hundred weekly decisions.
- **But a thousand candidates cost little if each can be judged quickly.** A fast measure is missing, not ideas.
- **The desk has a fast measure and does not learn on it.** Saved figures of `crypto_models`, 2022 to 2024: the mixed ranking one day ahead has t 6.5 as *skill* (best against worst fifth, before costs), a Sharpe ratio of about 3.8. Its long-only *book* after costs has t 2.2, about 1.3. Evidence grows with the square: skill speaks some eight times faster than money.

**Learn on skill, pay costs once, judge the machine and not its rules.**

## Method 1. One book, many voices

**1. Idea.** Every simple rule is a voice that ranks all coins; none has its own account. Each day each voice is marked on how well it ranked *all* coins, before costs, and its say in one common ranking rises or falls slowly, pulled towards equal say. Only the common ranking is traded, held a week in overlapping parts, so opposite wishes cancel and the bill is paid once. Who pays: holders of crowded, stretched coins.

**2. What is different.**
- `ml_setting_persistence` chose one of seven near-twins once a year. Here unlike voices are weighted, none is chosen.
- `models-r09` and `ml_small_occasions`: each rule brought its whole bill. Here there is one.
- `ml_signal_crowd`: published stock signals, equal say, nothing after costs. Not again in shares (method 3).
- `idea_w2_10`: timing *between* strategies by their money. This weights by skill inside one book.
- Nearest is `ml_coin_week_rank_v2`: trees, ridge and network, refitted each January. Its lesson: mixing and cheap holding did it, not a clever signal. Open is whether faster learning helps: monthly against yearly fits gave +1.8 bp a day, p 0.15, undecided.

**3. Money, on 25,000 dollars.** Base: the desk's fair 6.5% for the week ranking, swing about 13%. On made-up worlds (12 families of voices, merit that partly lasts) slow weighting beat equal say by 0.2 to 0.3 of Sharpe ratio, by 0.05 to 0.15 if merits are small or fade fast. 0.2 × 13% = 2.6 points; half is 1.3. **About 8% a year, 2,000 dollars; largest loss 15 to 25%, 3,750 to 6,250.**

**4. Killing experiment, one evening.** Years 2022 to 2024 only, already seen, so it can kill and not confirm. Voices: the stored coin inputs and the three stored forecasts. Compare daily skill of (a) equal say, signs fixed on earlier years, (b) learned say, (c) the present mix of three. One learning speed, fixed before.
**Dead if** (b) does not beat (c) in skill by 0.3 of Sharpe ratio, or if the gain disappears without 2022, or if the same machine "gains" when the voices' names are shuffled from month to month.

**5. Against it.** The trees already do this and are the harder rival; one chance in four. Only 31 to 35 coins were eligible in December 2026 against about 100 before, so evidence may come at a third of the speed (my guess). And skill is not money: the day ranking died of its bill.

## Method 2. A breeder with a purse of evidence

**1. Idea.** A program invents rules without end by crossing and changing simple ones, and all run forward on paper from their first day. Each starts with a small share of a fixed purse of evidence and bets it on its own skill; the purse *as a whole* is the test. If no rule has anything, the purse grows twentyfold with a chance of at most 5%, however many were bred, however alike they are, whenever one looks.

The price of selection in one line: **a newcomer with a share of 1/1,000 needs 20,000-fold evidence of its own, not 20-fold.** Shares for later generations are set aside on day one.

(Averages of such bets stay valid under any dependence: [Vovk and Wang, cited here](https://arxiv.org/pdf/2402.09698); for single verdicts in a stream: [e-LOND](https://proceedings.mlr.press/v238/xu24a/xu24a.pdf). Search summaries only.)

**2. What is different.** The desk counts trials afterwards and spends a locked period once. `x_paper_stop_rules` judged single books by money: many undecided after ten years; my table agrees. New: the common purse, skill instead of money, and judging on days that did not exist when the rule was born. The desk's machine searches ran once on a dead past: `discovery` (shares; 19 of 21 finds kept their sign in the second period, the rules made -5.7 to +1.2 points in the last), `crypto_models` (10 finds, none confirmed).

**3. Money.** None in the first year. Later it feeds voices to method 1; I guess 0 to 2 points a year, **0 to 500 dollars**.

**4. Killing experiment, one evening.** Plant, in made-up coin markets with 33 and with 100 names, 5 true rules among 1,000, with skill like the best simple signals on file (19 bp a day between the fifths). **Dead if** with 33 names the purse passes in fewer than half of the worlds within two years, or in more than 5% of the worlds without any true rule.

**5. Against it.** Bred rules are cousins: a thousand rules on hourly coin prices may be ten ideas, and the ten known ones are voices already. And skill of 3 may exist only where the bill eats it.

## Method 3. First measure where merit lasts, then search there

**1. Idea.** Before anyone looks for a rule in a market, measure one thing: do rules that ranked well there last year rank well there this year? If not, no search and no learning from the past can help. If so, the half-life says how fast a learner must forget.

**2. What is different.** The desk asks this of each rule, never of a ground. The head's line of chances says whether we could *see* an effect, not whether effects *stay*. `ml_setting_persistence` asked it for two rules' look-backs. I counted from saved tables, no new return computed:

| Ground (saved table) | Cells | Rank link of merit between years | Same sign |
|---|---|---|---|
| Coins, before costs (`crypto_map`) | 114 in 21 families | year to year 0.3; 2021-23 to 2024: **0.51** | 70%; one cell a family 16 of 21 |
| Coins, cells with costs charged | 34 | **0.98** | 88% |
| US shares, filters (`x_rs_filter_map`) | 142 | 0.08, two halves* | 54% |
| US shares, onsets (`x_rs_onset_map`) | 467 | -0.19, two halves* | 38% |
| US shares, short side (`x_rs_short_map`) | 135 | about 0, all pairs of years | |

*Halves of two-year blocks in turn, not earlier against later.

**The owner's doubt about shares has a figure:** in these maps merit in some years says nothing useful about other years. And what lasts most surely is the bill.

Limits: overlapping cells, one coin cycle, few share families, merit scaled by the whole span's error.

**3. Money.** None directly, 0 dollars. It saves rounds on barren ground.

**4. Killing experiment, one evening.** The same for grounds with long files, to 2021: 153 factors in 21 countries, 49 futures, 49 industries, currencies. Merit by cell and year, link by distance of one to five years, error by blocks of years; the same on shuffled years. **Dead if** the link does not differ between grounds by more than its error, or if a ground's link in its first half does not foretell the one in its second half.

**5. Against it.** Persistence may not persist. [Bajgrowicz and Scaillet](https://bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Bajgrowicz_Scaillet.pdf) (search summary) found that nobody could have picked the later winners among technical rules in advance. And where merit lasts it may be impossible to collect.

## The smallest version for 2 January

The depot's daily run already computes the 58 input columns and three forecasts. **Beside it, the depot untouched, a log:** each voice's ranking stored before the outcome, its skill, its say, the purse. Two paper books: equal say frozen on day one, and learned say. Only their *difference* is judged; common luck falls out. Needed: one small program. A depot on the site needs the owner's yes. The purse opens with some 50 voices; the breeder joins only if its trial passes.

**It will not** prove money within a year; in one to two years it can show whether skill is there.

## My ranking

1. **Method 3:** cheapest, and tells the others where to dig.
2. **Method 1:** the only one that may earn, a little.
3. **Method 2:** the right price for selection, but only for fast skill.

**Tonight:** the experiment of method 3.

*Simulations and counts are mine, unchecked.*
