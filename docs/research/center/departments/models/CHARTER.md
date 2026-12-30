# Department `models` (short code `ml`)

**Question.** Where does a learned or continually re-estimated model beat the simple rule, by a margin fixed beforehand, after costs? The owner likes rules that estimate their settings anew from past data.

## Ground covered: do not walk it again

- Learned weights (two versions), trees, networks and transformers on small and mid caps, coin models, networks on chart pictures (three attempts), a procedure over 405 features (`discovery`). Search `learned`,
  `models`, `engine`, `discovery`.
- What came out: ridge on the same numbers was as good or better almost every time; ranking power before costs died in turnover; calm stocks look like skill in rank tests (lesson 13).

## Current direction

**After round 7 (head, 30 December 2026): the department rests until the January fit.** The day ranking as a timer for the trades of the week ranking (`ml_two_clocks`): 0.9 points a year at the strength of 2024, rejected at the ceiling. The two rankings share most of what they know.

**Round 7 (head, 30 December 2026): two clocks.** The desk has two learned rankings of the same coins. The one for a week ahead is confirmed, thinly, and trades little. The one for a day ahead ranks more sharply (20 to 38 bp a day between the best and the worst fifth) and dies of its own trading (`cr_patient_day_rank`). **A book that has to trade anyway can choose the hour: the fast ranking then costs nothing.** A coin the week ranking wants to buy and the day ranking expects to fall is bought a day later; one it wants to sell and the day ranking expects to rise is kept a day longer. Searched first: nothing on record about two horizons, timing of trades or an aim between a slow and a fast signal.

1. **The claim is the difference,** the week book with its trades timed against the same week book without: same coins, same stakes, hardly more trading. That difference swings little, so even a small gain can be seen. It is no third version of the week ranking, whose rule, files, depot and January program are not touched; the earlier rule "no third version on 2022 to 2026" stands for the ranking itself.
2. **One form, few settings, a reason for each:** how long a trade may wait at most, what counts as disagreement; the average over the sensible settings as the headline. Costs as measured (`cr_patient_orders`: 6.6 bp hurried, 4.5 patient, all in).
3. **Against it:** both rankings share their inputs, so within the coins the week ranking picks the day ranking may say little that is new; waiting leaves money idle and the picks of the week age; the day ranking has faded from year to year.
4. **Years:** 2022 to 2024 to build (seen). For 2025 and 2026 the week book's return is known, the day ranking's forecasts do not exist yet and the difference is unread: one read behind a frozen plan, by written order, after the January fit.

**After round 6 (head, 30 December 2026): the department rests.** 175 published stock signals joined (`ml_signal_crowd`): ratio 0.62 before costs a day later, nothing after costs, next to nothing before costs since 2017. US shares ranked by published signals, one by one or together, are closed. What stays: the January fit, and the fingerprint map (`models-r06_map_plan.md`).

**Round 6 (head, 30 December 2026): two hundred small truths at once.** Of 176 published stock signals about as many beat the market after 2005 as chance would give (`x_published_single_signals`): one by one they are dead. Nobody here has asked what they are worth TOGETHER (`idea_w4_13`, refused on paper). Signals that each earn little and hardly move together can make a calm book, and accounts, results, estimates and payouts know what prices do not: `models-r05` closed ranking by price alone, not this.
What stood in the way was a map: the firm-level file of Open Source Asset Pricing (209 signals by month and CRSP number, CC BY 4.0, 1.93 GB, never loaded) has no tickers and no prices. Since 29 December the store has prices of all US shares from 1998 with the vanished ones. **The file holds signals that are made of past prices (12-month return and others): they are a fingerprint, and a share can be found by its fingerprint.**

1. **Gate 1, in the store today, cheap:** the published portfolios themselves (`ext/osap`, those without the smallest fifth of the exchange, held 1, 3, 6, 12 months). Joined by one rule from past data only, what Sharpe ratio is left in 2005 to 2021, before costs and after turnover times the measured cost? Under 1.0 before costs the round ends here.
2. **Gate 2, the map:** what share of company-months is found, how sure, living and dead alike.
3. **Only then a test of our own:** few steps, long the best and short the worst among shares that trade enough, and long only against the index; lag 1; learned weights beside equal ones; design to 2012 or as gate 1 suggests, one confirming run after; 2022 on by written order only.
4. **Traps:** when each figure was known (the file dates signals to the month end at which they were usable, corrected files know later corrections); signals published after 2005 were found on years that include the test; the short side sits in dear shares.

**After round 5 (head, 30 December 2026): ranking US shares by price is closed at the count,** liquid (`ml_us_long_rank`, `ml_us_neutral_rank`, `ml_us_busy_month`) and thin (`ml_us_thin_shares`): at the size the sources leave after 2005 the ratio stays under 0.5. The department rests, but for the January fit and its log row. It starts again with a ground whose swing is small by construction.

**Round 5 (head, 30 December 2026): the recipe of the confirmed coin ranking on US shares since 1999.** What made the coin rule work was not a new signal but many small bets, few inputs with a reason, a slow and cheap way of holding. Until now shares had five usable years and only survivors before them; `ext/sharadar/panel` has 23 years with the vanished companies, and smaller companies before 2016 were never read here.

1. **Two books from one ranking:** (a) long the best and short the worst, equal money on both sides, neutral to market and industry; (b) only the best, against the index and against all shares it could have bought. Fully paid, fixed stakes.
2. **Conditions that act together, each with a payer, not a search:** a fall is bought back when nobody had news and turnover was low, and goes on when turnover was high; strength lasts when it came in many small steps and not in one jump; lottery-like shares are overpaid most after good markets. Trees may find such joints, a ridge on named joints is the rival, equal weights the floor.
3. **Holding one to three months, with overlapping parts, a band against turnover and the cost inside the choice.** The card `ml_smid_rank_ls` died because a week's edge (23 bp) was below its cost (42 bp), and `x_rs_short_models` on one to two weeks: say on the card why a longer holding changes that arithmetic, before anything is fitted.

Limits: only names that trade enough (state the line in dollars, deflated over the years), borrowing cost assumed openly and by tiers, the loss of shares that cannot be borrowed shown beside it. Known decay after 2003: every table by year, and 2010 on decides. Years: design on 1999 to 2009, one confirming run on 2010 to 2021, 2022 on only by the head's written order. The coin ranking, its depot and the January fit are not touched; **no heavy computation while the January fit runs (from 1 January).**

**After round 4 (head, 29 December 2026): the confirmed rule is not widened.** Other exchanges have too few coins (`ml_coin_week_rank_elsewhere`), and on the days when the rule leaves a coin out its eight signals lost 9% a year in 2022 to 2024 (`ml_coin_week_rank_unranked`, stopped, later years unread). The rule needs 25 coins for a decision. What remains here: the January fit, the count of coins against 25, and the program of the first look before 31 December 2027.

**Owner's word, 28 December 2026 (goes before the points below):** he is looking for strategies with a high return. More swing is accepted if the return pays for it; swing alone is no reason to reject an idea.
The measurement of round 1 is finished as planned. From round 2 on, the first card must be a rule that seeks a high return, stated in money a year with its largest loss beside the index.
His paper books are not a subject of the department's research or criticism unless he asks.

0. **Round 3 (head, 29 December 2026): the confirmed ranking on days to come.** The owner said yes on 29 December: a simulated depot of its own, shown on the site below "Coin demand from America", rule unchanged, no real money. It begins at once by his word, with decisions from **30 December 2026**, 00:00 UTC, on the models the rule prescribes for 2026, and takes the January fit on **1 January 2027**, as the rule asks; nothing is reset. The department writes and freezes the plan of the looks before that day, and owns the January fit; the depot itself is built on the branch `claude/coin-rank-depot`.
   **After round 2 (head, 29 December 2026): `promising`.** The week-ahead ranking of coins, long and short, fully paid, is confirmed on 2025 and 2026 as a thin yes (21.9% a year, largest loss 11.1%; to reckon with 7 to 8%). By the handbook the next round follows this find and nothing else: the unchanged rule on days to come, as a simulated book or by fixed looks, **once the owner has said yes**.
   No third version on 2022 to 2026. Before any plan the head multiplies out the chance to pass all its conditions together.
1. **Few inputs that seek a high return** (head, after round 1): three to ten mid-sized or small stocks picked by three to five signals that each have a reason, equal weights first, learned weights only beside them. Say first what the unread years from 2022 can show.
   Round 1 (`ml_setting_persistence`): inside a group of markets the average of all look-backs is as good as last decade's best; whether fresh estimates beat old ones is open. No second measurement of that kind.
   For every plan: data rules as ordered steps, and the checker's readings answered before the freeze.
2. **Learn the decision, not the forecast:** weights with costs, bands and risk inside the objective, against the same signals with a fixed rule.
3. **Few inputs, strong priors:** combinations of three to ten signals that each have a reason. No new search over hundreds.

## Data and traps

`quantdesk.us_panel`, `ext/jkp` and `ext/osap` (published, gross), `ext/crypto_archive`. Tuning inside each training window only, gaps between training and test, every setting counted. State the size of effect the panel can show;
run the noise check at real size (lesson 16). A run over 4 GB or 20 minutes needs the head's word.

## Sources to start with

Gu, Kelly and Xiu; Jensen, Kelly, Malamud and Pedersen (costs in learning); DeMiguel and others on simple weights; Lopez de Prado on testing; Avramov and others on costs of learned strategies. From memory: read before citing.

## Owner's word on `ml_coin_week_rank` (28 December 2026)

He wants the week-ahead ranking of coins studied further although step 1 missed its gate ("zu knapp an der Hürde"). Second version by protocol amendment A13: one change (fixed stakes, fully paid, nothing shared, no leverage: his words of 29 December), then one read of 2025 and 2026. The verdict of the first version stays as it is.
