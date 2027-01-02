# Knowledge base: what the desk has tested, and what it learned

The goal of the desk is to find strategies that beat the market and to test them so that the result can be trusted
(`department-review-2026-12/DECISION.md`, section 9). This file serves that search. It records every hypothesis
the desk has tested or considered, so that a new idea starts from what is already known: what was tried, on which
data, with what result, why it failed, and what would have to be different for a retest to be worth it.

- **Data file:** [`knowledge_base.yaml`](knowledge_base.yaml), one entry per hypothesis. It is the source. YAML and
  not CSV, because an entry holds lists (data read, sources), nested fields (headline with interval, links) and
  sentences with commas, and because it can carry comments. It is plain text, so `grep` and a diff both work.
- **This page:** how to use it, the lessons that recur, what data has been read, the rules before a new test, the
  method ladder, and tables by family that are written from the data file (`python scripts/knowledge_base.py render`).
- **Kept complete by a test:** `tests/test_knowledge_base.py` fails when a research record, a result folder or a
  research line has no entry, when an id is used twice, a required field is empty or a path does not exist.
- **Rule (protocol amendment A12):** a result is not finished until its entry exists.

Every figure comes from a file in the repository, named in the entry under `sources`. Nothing here was recomputed.
Where two files give different figures, the corrected record of 22 Dec 2026 is used and the window is named.

## 1. The state in numbers

<!-- KB:counts -->
| Kind of entry | Count | Passed |
|---|---|---|
| Research records, corrected 22 Dec 2026 | 31 | 0 |
| VIX overlay tests on existing strategies | 18 | 0 |
| Pre-registered ideas, December programme | 13 | 1 |
| Pre-registered follow-up tests | 106 | 4 |
| Exploratory checks of the audit and the review (hypotheses, not findings) | 80 | n/a |
| Research lines at the evidence stage (no backtest) | 7 | n/a |
| Early strategies removed without a record | 4 | n/a |
| Ideas from the literature, never tested | 92 | n/a |
| **All entries** | **351** | **5** |
<!-- /KB -->

**Passed** means worth a live paper trade (owner's decision of 29 December 2026, `next-level/PROTOCOL.md`, amendment
A17; the list and its sources: `config/passed.yaml`). It does not mean proven: an edge was found on all the data tested in the market it trades,
and live results have to confirm it.

<!-- KB:passed -->
| Passed | What | Weak points | Paper trade |
|---|---|---|---|
| `ml_coin_week_rank_v2` | Coins ranked a week ahead, long and short with fixed, fully paid stakes: the one read of 2025 and 2026 | Three coins brought more than half of the gain of 2025 and 2026, and coins first listed in those years most of it. The ranking of the coins got weaker over 2025 and 2026. It is not shown that the learning adds anything to eight simple known signals. Tested on one exchange only. No other data repeats it. Largest loss 11%. A fair expectation is 6 to 7% a year, not the 22% of the test. Its simple signals lost 9% a year from 2022 to 2024 on the days when the rule leaves a coin out. It needs at least 25 coins to choose from and had 31 to 35 in December 2026. | A simulated depot of its own runs since 29 December 2026. |
| `coin_neutral` | Two books on coin perpetuals: eight signals between coins, long and short, and trend long and short. The trend book only | Two later years are too short to rule out luck: 2025 lost 2%, 2026 gained 24%. On 57 futures markets the same rule kept almost nothing after costs. It is not shown to be more than the trend of Bitcoin. At fees of 25 hundredths of a percent a side little is left. It needs the low fees of an exchange. Largest loss 16% in 2025 and 2026. | Runs in our simulated account since 22 December 2026, with prices of another exchange. |
| `coin_premia` | American and Korean demand between coins (Coinbase, Upbit), and spot against perpetual entered only when well paid. The book of American demand only | The signal has faded: it ranked the coins well in 2021 and hardly at all in 2026. The gain of 2025 and 2026 came from bets on falling coins in a falling market. Without its ten best days little of the later gain is left. At fees of 25 hundredths of a percent a side nothing is left. Largest loss 11% in 2025 and 2026. A fair expectation is little or no gain. | Runs in a simulated depot of its own since 28 December 2026. |
| `multi_premium` | Six frozen premium sleeves in one book | The lead over a plain mix of 60% stocks and 40% bonds is too small to rule out luck. It earned less money than the S&P 500 and than that mix in both periods. The gain is a calmer ride. The later years were partly known when the rule was written. Without gold the later years fall behind the plain mix. Largest loss 10%. About 240 orders a month, some of them short sales and coins. One part, about 8% of the book, was built to 2021 on a list that lacks vanished companies. On the full list it earned 0.7 points a year less, about 0.05 for the book. Without that part the figures are the same. | No depot: the owner decided against one on 29 December 2026. |
| `ndx_gold_mix` | Nasdaq-100 and gold, 50/50, reset once a year, plain and at 1.3 times | The lead for the risk taken is small and within luck. It earned less money than the Nasdaq-100 in both periods: 18% against 21% a year since 2019. The gain is a smaller fall. The long lead comes from the 1970s. From 1975 to 2004 the mix was behind the Nasdaq. With the broad US market instead of the Nasdaq there was no lead. The later years were publicly known when the rule was chosen. Largest loss 34% since 2004, 48% in the years before. | none |
<!-- /KB -->

No test has reached Tier A, the measure of strong proof (`next-level/PROTOCOL.md`, section 6). That is not the same as "nothing
works": Tier A rarely passes an edge of modest size (section 3, lesson 8), and several results are open rather than
dead. The entries say which.

Main reason each finished test did not pass (records and pre-registered tests; one reason each, a judgement):

<!-- KB:failures -->
| Why it did not pass (main reason) | Tests, of 134 |
|---|---|
| a simpler rule does as well (`no_better_than_simpler`) | 31 |
| no edge before costs (`no_gross_edge`) | 24 |
| the return is the benchmark's (`benchmark_beta`) | 18 |
| the sample cannot decide (`low_power`) | 15 |
| not a failure (measurement or open) (`none`) | 12 |
| faded after the first sample (`decay`) | 11 |
| costs take it (`costs`) | 9 |
| needed a price nobody could trade at (`untradable_fill`) | 7 |
| rests on a data or cost assumption (`data_or_cost_assumption`) | 4 |
| chosen with hindsight (`selection`) | 2 |
| data or market access missing (`not_testable`) | 1 |
<!-- /KB -->

## 2. How to use it

**The two-minute check for a new idea.**

1. Search by word: `python scripts/knowledge_base.py find reversal etf` prints every entry whose id, title, idea,
   family, asset class or result contains all the words. Or search the file: `grep -n -i "stop" docs/research/knowledge_base.yaml`.
2. Find the family in section 8 and read its table: tested entries first, untested ideas below.
3. Open the closest entries in the data file. The fields answer the questions in order:

| Question | Field |
|---|---|
| Was this, or something close, tested? | `status`, `idea`, `family`, `asset_class`, `horizon` |
| Why was it expected to work, and who said so? | `reason`, `idea_source` |
| On what data and period? | `data`, `period`, and `data_read` (dataset, period, what was read) |
| With what result? | `result` (sentence with interval), `headline` (number), `benchmark` |
| How was it judged? | `verdict` (test result and audit advice, or tier and criteria missed) |
| What came out, in plain words? | `plain` (one or two sentences for the owner; the site shows it first) |
| Why did it fail, in one word? | `failure_class` (section 7) |
| Is it worth watching although unproven, why, and what is missing? | `interesting` (only where the conditions below hold) |
| Is its later period still untouched? | `locked_read` |
| How many settings were looked at? | `trials` |
| What would make a retest worth it? | `reopen_if` |
| Why has it no strategy page? | `no_record` (only where a test has no daily returns of its own) |
| Where is the proof? | `links` (pre-registration, result, record, code), `sources` |

**Kinds of entry (`status`).** `record`: a research record in `history/snapshots/`, corrected on 22 Dec 2026.
`preregistered`: a test under the protocol with a frozen pre-registration and one locked read. `exploratory`:
computed by the audit or a review team without pre-registration; treat it as a hypothesis, and note that the data
it looked at is no longer unseen for that idea. `evidence`: a research line that read the literature and the data and
ran no backtest. `idea`: considered from the literature, never tested. `removed`: an early strategy that left no
record.

**Passed.** Not a field of the entry: the word stands in `config/passed.yaml` alone, with weak points and sources, and the site, the tables here
and the tests read it there. A test that may meet P1 to P6 of amendment A17 is entered there, as Passed or with the reason why not; `tests/test_passed.py`
fails when it is forgotten. A Passed test has no field `interesting`.

**Interesting, not proven (`interesting`).** Not Passed and no advice to trade. An entry gets the field only when all three hold:
(1) after costs it was ahead of its yardstick in the years it was built on and in the years after; (2) none of its own
pre-registered falsifiers was met; (3) nothing known explains the gain away: it has not faded, does not hang on one
episode, does not live on a price nobody gets, and a simpler rule does not do the same, so only the short sample is
missing (`failure_class: low_power`). `check` tests what a machine can test. The field goes when later months break the first condition.

**To add an entry:** copy a neighbour in the same group of the data file, fill every field from the result files,
with a `plain` sentence (the entry is what the site shows, [`../RESULTS.md`](../RESULTS.md), "How a result gets onto the
site"), write its strategy record or say in `no_record` why it has none, run `python scripts/knowledge_base.py check`, then `render`, and commit both files with the result.

## 3. Lessons that recur

Each lesson names the entries that support it. They are the desk's own evidence, not general truths.

1. **A fill at the price that gave the signal manufactures an edge.** Orders for the close must be in by 15:50 New
   York time, so a rule that needs the closing price trades a day later. Nine headlines fell when they did:
   `meanrev_index_etf` 0.78 to 0.30, `meanrev_etf_fresh` 0.73 to 0.00, `meanrev_etf_book` 0.59 to -0.02,
   `pairs_coint` 0.35 to 0.03, `qm_parabolic_short` 0.44 to -0.06 (`next-level/corrections.md`). Class
   `untradable_fill`.
2. **Settings chosen on the years they are judged on flatter the result, and so does the short list.**
   `mom_rot_ndx100`: 0.50 with frozen settings, 0.42 when settings are re-chosen each year from earlier years, 0.17
   when the whole design is redone each year; `dual_momentum_etf` -0.29 becomes -0.61
   (`corrections.md`, "How to read the momentum records"). The S&P 500 momentum book keeps up with SPY only on its own
   rebalance day, rank 3 of 21 (`audit_rebalance_day_luck`).
   These figures compare with settings picked in hindsight: they show that hindsight flatters, not that a yearly choice loses (lesson 39 has the fair comparison).
3. **Most of what looked like skill was market exposure.** The core book's excess return is 69% SPY
   (`x_core_hedged_residual`); the momentum books carry a market beta of 1.2 to 1.3 and a momentum beta of 0.56 and
   0.67 (`next-level/audit/AUDIT.md`, section 3). A deflated Sharpe near 1 does not mean skill: it tests against
   zero, and SPY itself scores 0.98. Read the alpha against the benchmark, not the Sharpe ratio alone. Class
   `benchmark_beta`, the most frequent reason in the table above once the 18 overlay tests are set aside.
4. **Risk reduction repeats; extra return has not.** Trend rules, inverse-volatility weights and mixing cut
   drawdowns in sample after sample (`xa_trend`, `rb_core`, `multi_premium`, `ind_trend`); their gain over the
   natural benchmark was 0.00 to 0.3 Sharpe with intervals that mostly include zero. All ten programme ideas with a
   positive development Sharpe were lower in the locked period, median ratio 0.73
   (`department-review-2026-12/teams/B_programme/REPORT.md`).
5. **The more elaborate version has not beaten the simple one.** Three time frames against plain momentum
   (`tech_momentum`: -0.25 in the locked years, interval below zero), a chart pattern against the plain trend rule
   (`trend_restart`: alpha -0.2% a year), a risk layer against holding less (`risk_layer`), 18 VIX overlays against
   the unchanged strategies (none with an interval above zero), 48 industries against one signal on the whole market
   (`ind_trend`), a yearly choice per market against the equal mix (0.82 against 0.88, `trend_restart`). Class
   `no_better_than_simpler`. Section 6 says what a more sophisticated method would have to show.
6. **Long and short books fail in a retail account.** `xs_premia`, `loser_eom`, `stockbond_flow`, four pairs rules
   (`pairs_classic`, `pairs_coint`, `pairs_distance`, `pairs_vecm`), `resid_reversal_sp500`, `qm_parabolic_short`.
   Shorts pay borrow and their proceeds earn no interest, so the book must first earn back the T-bill rate.
7. **Stock-level results are too good, by an unknown amount.** The store lacks delisted companies: 25% of index
   members are missing in 2005 to 2021, and 72 of the 505 index members of January 2019 have no price file
   (`tech_momentum`). Even so, of 15 stock-level records 3 have an alpha above zero and the median is -0.4% a year
   (`x_alpha_by_strategy_group`).
8. **The sample decides less than it seems.** Twelve months of paper trading detect a true Sharpe of about 2.5.
   Seeing a true Sharpe of 0.5 with 80% power takes 31 years, 0.3 takes 87 (`next-level/ideas/IDEAS.md`, section 2).
   A truly good strategy with a Sharpe of 0.5 reaches Tier A 16% of the time (`bench_calibration`). So a miss is weak
   evidence against an idea and a pass alone weak evidence for it; state the power before the test, and prefer
   questions the sample can decide.
9. **Published effects decay.** `vix_term_regime` 0.92 before 2022 and 0.01 since; `crypto_trend` 1.57 then 0.54;
   `muni_cef_january` 3.13% per January then 0.61%; the variance premium 116 points in 1993 to 2007 and 0.1 in 2018 to
   2021 (`x_variance_risk_premium`); the median published stock signal earned about what chance gives after 2005
   (`x_published_single_signals`). Class `decay`.
10. **Calendar effects exist and are small.** `loser_eom` replicated abroad (t 2.7 and 2.5) and costs took it;
    `tsy_eom` earns about 1% a year recently; the pre-FOMC and turn-of-month effects are too weak or too rare to prove
    (`x_fomc_days`, `x_turn_of_month`).
11. **Unseen data is used up by looking.** The years from 2022 were read two or three times for every old record
    and again by the pre-registered tests that used the same stocks and funds. A locked period that others have read is a check, not a test. Section 4
    lists what is left.
12. **Costs decide intraday rules.** The opening range on QQQ reproduces the published gross result and loses about
    two thirds of it to costs (`open_us_orb`); the DAX rule breaks even at 4.3 points a round trip
    (`x_dax_opening_range_cost`); holding only overnight breaks even at 1.9 to 2.8 basis points a side
    (`x_overnight_only`).

13. **A forecast that only prefers calm stocks gets a positive rank correlation and earns nothing.** A test on ranks
    needs a volatility-neutral form, or must be replaced by a test on mean returns (`x_rs_short_models`, and the noise
    check of `chart_patterns`).
14. **"A pattern can be predicted to complete" is partly geometry.** It describes the shape of the chart and says
    nothing about later prices; early buying on that forecast did not beat waiting (`chart_patterns`).
15. **Missing dead companies flattered some records and not others.** The four momentum records were not flattered
    from 2016 to 2018 on (`reruns_wave1`). The two sector rules earn 0.6 and 1.0 points a year less with the dead
    names (`reruns_wave2`: open, and more under the harshest delisting table).
16. **A noise check must be run at the real size of the test.** In `chart_patterns` the small made-up panels without
    any effect had no find, while the check at real size had one in 5 of 40 panels (limit 6).
17. **A model that finds little in made-up data with a planted effect says little on real data.** The picture network
    of `chart_patterns` beat plain numbers in none of those panels, so its "not shown" is weak evidence.
18. **Where the result before costs is about zero or below, no cost saving rescues it.** The pairs book of
    `pairs_range` had an excess Sharpe of -0.24 before costs and -1.56 after.

Two lessons from running code:

19. **A company number can look like a date to the bench's guard.** `pairs_range` stopped while loading because company
    number 200406 was taken for a date. Pass codes and tables so that they cannot be read as dates.
20. **On an early-close day, use the exchange's real close.** The paper book's close run assumed 16:20 New York time and
    dropped the bar of 24 Dec 2026, which closed at 13:00. It now takes the close from the holiday calendar plus 20
    minutes (`config/exchange_holidays.yaml`, pull request 70).

From the crypto programme and the strategy search (26 and 27 Dec 2026):

21. **A price jump after a short halt may be a change of the unit.** Five coins swapped old tokens for new ones, up to 1,000 to 1,
    under the same symbol. The tables read it as a return; four finds of `crypto_map` appeared and three vanished once it was corrected.
    Scan for jumps between two traded bars before the first test; the loader now refuses such tables (`config/token_swaps.yaml`).
22. **A noise check cannot see a fault in the data.** Made-up markets hold only the faults somebody thought of. The token swaps passed
    every noise check and were found by a second person recomputing the result with own code. Both are needed.
23. **The path nobody tested is the one the real data take.** `crypto_models` stopped at its last step because nothing had been confirmed;
    the check on made-up data had never ended that way. Run the whole path once with no find at all.
24. **"Better than X" can mean "trades less than X".** After costs a network beat ridge at four hours although its forecasts were no better.
    Ask for a lead before costs as well (ruling N9 of `crypto_models`). In the same way "early beats waiting" in `crypto_engine` only said that the finished patterns lost more:
    show what each side makes alone.
25. **Better than its group is not the same as making money.** The three models that pass in `crypto_models` beat coins of the same size by 7 bp a
    day and lost 11% to 14% a year. State the return in money, the largest loss and double costs next to every relative figure.
26. **Recognising a pattern and earning on it are two claims.** The second chart engine is right about the shape in 69% of its calls instead of 29%
    (`crypto_engine2_stage1`), and random charts show as many clean patterns. Test the two apart.
27. **A narrow pass can hang on one month.** The one pass of `crypto_map` meets "adds something" with t 2.17; without March 2020 it is 1.28, partly
    because two comparison books were empty then. Look at every condition without its best month, and at what the comparison held.
28. **A wide search finds the best of many settings.** After about 300 ideas the leading fund rotation was the best of 45 neighbouring settings (13.1%
    a year; the middle one 10.3%, `search_etf_allocation`), and the best of 50 worthless stock rules reaches t 2.2 by luck (`search_us_stocks`). Quote the middle setting.
29. **Compare like with like in a diagnosis.** The importance table of `crypto_models` set the mean of five networks against one network and made
    even inputs that cannot matter look important.

From the read of the European fund (28 Dec 2026):

30. **A filter that looked like cheap insurance over 2000 to 2021 saved nothing in the one fall of the locked years.** In
    `europe_smallcap_filter` the present filter lost 23.8% in 2022 against 22.1% for the fund and then trailed in the recovery
    (2023: 8.7% against 13.1%). Faster forms chosen on the same development history grew less still. The speed that helped in
    2020, a fall of weeks, did not help in 2022, a slow slide with rallies. Before a timing rule is trusted, ask for a pass on
    unseen falls of both kinds, fast and slow, and a gain over the same average exposure held all the time.

From the two books on coin perpetuals (28 Dec 2026):

31. **Probes on the same years cannot say whether an effect lasts.** The neutral book of `coin_neutral` passed every one on 2021 to 2024 (other hours, more
    liquid coins, a placebo, one signal left out at a time, a second person's code) and had -0.27 in 2025 and 2026. They test the code and the
    settings. The simple trend book looked worse in development and held: prefer the rule that also works in years and markets it was not built on.
32. **Decide at several hours of the day.** The same trend rule had 0.63 decided once a day and 0.88 as four parts six hours apart: the luck of the hour averages out.
33. **Look at the ranking, not only at the profit.** The book on American demand made 1.07 in its read while its score no longer ranked the coins (0.012 against 0.039, 0.003 in 2026): the
    gain came from shorts in a falling market. Yearly rank correlations would have shown the fade in development. Put them into the plan of every book that ranks.
34. **A high Sharpe ratio on carry says little about the years ahead.** Spot against perpetual had 3.2 in development, nearly all of it in one hot year, and lost against T-bills in the read.
35. **Start a slow rule in every month before believing it.** The best stock of the year bought each January made 339 times the money, bought each April it lost nine tenths. A rule
    with one trade a year has as many histories as starting dates; show them all, and the result without the one or two names that carry it.

From the second attempt with networks (28 Dec 2026):

36. **"Sees it earlier" needs a chance level, and a contest of two readers needs neutral charts.** In `crypto_engine2_models` three models named
    6 to 11 points more of the coming breaks than the checklist, and just as many more where no break came: they name common shapes more often.
    Equal precision of first calls did not catch it. And half of the charts the owner judged were the checklist's own calls with its name on them.
    Count finds at moments without the event as well, and deal the charts of both sides without a name.

From the first round of the research center (28 Dec 2026):

37. **"Since year X" needs all first years.** `mo_narrow_or_wide` first read "the lead was made by 2005": level with SPY from 2006, 10.8% a year each. 2006 was the least favourable of sixteen first years; from 2010 it was 20.5% against 14.9%. A cut found after the yearly
    table was seen deserves distrust whether it speaks for a rule or against it. Show every first year, and the spans without the best one.
38. **Compute the expected effect for the contrast that is tested.** The same round took its expectation from the top tenth of stocks against the top three tenths and used it for the best three of 16 countries against the best five. The books were nearly the same: 0.9 points to expect, not 1.5, with 1.2 to 1.7 visible.
39. **Hold all sensible settings before you choose one.** In `ml_setting_persistence` the look-back that was best over ten years was a little better than a typical one, but holding all seven was worth twice as much: choice minus average -0.05 Sharpe (-0.11 to +0.01), a gain of 0.05 ruled out inside a group of
    markets. For all groups in one book the question is open, and so is whether a fresh choice beats an old one. A measure of how long rankings last cannot answer this: it said "choosing pays" with one bad setting and nothing gained.
40. **A plan's data rules are steps in an order.** "Weekend rows are dropped" was read in two ways (before or after returns are computed) and moved the result by more than the tolerance. Let the checker write down his readings before the freeze.
41. **Cut a first sight by year and by single case before it becomes a card.** `cr_fall_goes_on` rested on 5.6% in four days after deep falls of coins. Counted once a fall, with clean partners and all costs it was 2.7%, three collapses of 2022 carried it, and 2024 lost money.
42. **Power measured on real outcomes must be centred within each year.** In the same test a script that centred over three years showed the skeptic where the last year lay before the plan was frozen. The head then set the bar himself, without knowing the figure.
43. **Take the scatter from the event's own kind of cases.** `ef_gap_auction` planned with calm stand-ins: 3.6 bp of error, 48 chances in 100. Gap stocks gave 5.8 bp and about 29 in 100. Without such cases multiply the error by 1.5 to 2 and say so.
44. **Ask of every exclusion when it is known.** Three reasonable-looking repairs of the same test looked past the entry; dropping days with heavy trading after the auction would have added 5 bp to the result.
45. **Weigh a figure on record the way an account pays it, before it becomes a card.** A warning of -60 bp weighed by weeks was 36 bp case by case, and costs took 29 (`cr_climax_short`, dropped before any figure).
46. **For a short, the median and the share of wins say nothing about money.** `cr_new_perp_short` won 64 times in 100 with a median of +9.8% and earned nothing: the gain is bounded, the loss is the stake.
47. **Ask whether the years that judge hold the same kind of case.** In that test known coins were half of the development and 14 of 270 in the read.
48. **Test memory and running time at the real size before the freeze,** on made-up numbers. The read of `ml_coin_week_rank_v2` broke off once because a limit in frozen code was 0.1 GB too low.
49. **The way of holding decides as much as the signal.** The same eight signals lost 4.5% a year in `coin_neutral`, renewed daily, and made 5.9% in `ml_coin_week_rank_v2`, held seven days in parts; more than half of the difference was costs. Ask for both before a signal is called dead.
50. **Count the chance to pass all conditions together before the freeze.** Stacked gates would have let an unchanged strategy pass in 14 of 100 cases; one claim with four words made it 60. The read then said yes.
51. **Compare an event with others of its kind in the same hours, not only with the same one on other days.** Coins of football clubs rose 0.75% before a match, and as much where no match was played (`ca_club_coins`). A condition without an error named beside it is no condition.
52. **A gate that compares the chosen with the rest also passes when the rest is bad.** In `ma_gmx_follow` the fifty best lost money and passed because the others lost more. Ask for a gain of the chosen themselves as well.
53. **Try every gate on made-up worlds before the freeze, also on one in which few hold all the skill.** A rank correlation over all accounts would have stopped a true 20% a year in 15 of 40 such worlds.
54. **A list of past winners is no reason to follow them.** Fifty accounts with the best record, chosen from all accounts with the losers included, lost a third of the account a year for the follower.
55. **A bar must stand on what a rule can hold, not on what a day shows.** The five widest funding gaps between two exchanges stood at 72 points a year, chosen a week before at 8 (`cr_two_venues`). The largest of a hundred wild numbers is always large.
56. **Fix beforehand what an unmeasured case is charged.** Costs of small shares were measured for a fifth of the cases; the rule for the other four fifths decided the answer (0.54 to 1.04% a round trip, `idea_w4_05`). Where most cases are unmeasured, the assumption is the test.
57. **Ask the function, not the sentence.** Four plans said that the coin ranking takes 20 coins; the frozen code takes 25, because it also asks for five in each fifth (`ml_coin_week_rank_unranked`). A floor, a limit or a delay in a plan is tried on the code at its edge before the freeze.
58. **A signal's record belongs to the coins it was found on.** The same eight signals made about 15% a year where the rule looks and lost 9% where it does not, in the same three years (`ml_coin_week_rank_unranked`).
59. **A list of companies that live today flatters whoever buys the extremes of a ranking.** Of the S&P 500 members the old store could rank in 2000 to 2014, 99% were still listed at the end of 2021; of the missing ones about one in ten. In the middle of the ranking the missing did nearly as well, among the strongest 3% they earned 4.6 points less in the next half year. The best three fell from 13.0 to 3.1% a year (`best_stock_d1`). A judgement of "1 to 4 points" had stood beside the figure, and it was still quoted. Records on S&P 500 members before 2016 need the full data before anybody rests on them.
60. **Checks on known years tell whether the past was computed rightly, not whether it goes on.** `cr_low_bid` held in two halves, before a skeptic,
    in a blind recomputation with 4,181 equal fills and on single trades, and lost money on the first years nobody had read (`cr_low_bid_later`). Such
    checks take away errors and add no year. The odds given before the first look (1 in 7) were the better guide.

### Drawdown rules: what the records say

The owner's current focus is a momentum strategy with high returns and rules that limit the damage in downturns.
Five attempts are on record; the next one starts from them.

| Attempt | Entry | What it did to losses | What it cost |
|---|---|---|---|
| Trend filter on the benchmark (200-day average) and a volatility target inside momentum rotation | `mom_rot_ndx100`, `mom_rot_sp500` (first results, `docs/STRATEGIES.md` section 3f; same-close timing) | 2008 drawdown of the Nasdaq-100 book -52% unprotected, -21% with the filter, -9% with filter and target; S&P 500 book -67% to -3% | The information ratio fell in every universe: the filter sits in cash through rebounds and raises turnover |
| Three VIX overlays on six strategies | the 18 `*__ov_o1`, `_o2`, `_o3` entries | Pool drawdown 2010 to 2021 from -31.7% to between -22.6% and -24.3% (`docs/research/vix-results.md`) | Sharpe below the unchanged strategy in 16 of 18 cases from 2022; no difference with an interval above zero |
| Regime rule on the VIX term structure | `vix_term_regime` | Looked protective to 2021 | Sharpe 0.92 before 2022, 0.01 since; drawdown larger than SPY's after 2022 |
| One fixed risk layer: volatility sizing, trailing stop, less exposure in turbulent markets | `risk_layer` | Smaller largest loss in five of seven books from 2019 | A tight stop cost about four points of return a year; holding a smaller share of the same book cut losses about as well. Less exposure in turbulent markets alone: +4.7 points in 2008, -10.2 in 2020 |
| Trend rules on single stocks | `tech_momentum` | None when it mattered: -37% in 2008 against -38% for SPY | The index with a 10-month filter lost 4% in 2008; the stock-level rules added nothing to it |

What they share: the rules lowered drawdowns by lowering exposure, and the price was return. The variant that
protected was the filter on the whole market, not on single positions. A levered book makes this sharper: with the
core book's Sharpe halved, the chance of a drawdown above 30% within three years is 6% unlevered and 34% at 1.5
times (`x_core_leverage_drawdown`). The honest comparison for any new rule is the same book held smaller.

### Intraday: what is on record, and the data limit

Tested: the opening range on QQQ and on the DAX (`open_us_orb`, `open_eu_orb`, `orb_dax_futures`), the index
reversal decided at 15:40 (`meanrev_etf_opt_1540`, `index_reversal_live`, and the execution checks
`x_reversal_fill_timing`, `x_reversal_decision_minute`, `x_reversal_next_open_entry`), intraday momentum in the
last half hour (`x_intraday_momentum_us`, `x_dax_last_half_hour`), and holding only overnight (`x_overnight_only`).
Since 24 Dec 2026 the local store also holds minute bars of single US stocks and funds (Databento and Alpaca,
[`../DATA.md`](../DATA.md)); tests on them are in the entries of wave 4 and of the maps and models of 25 Dec. For the
DAX there is only the CFD. Costs stay the first number to state (lesson 12).

## 4. What data has been read, and what is still unseen

A dataset that a test has looked at is not unseen for the next test of a related idea. This table is the summary;
each entry lists its own reads under `data_read`, and `next-level/locked_reads.csv` has every locked and replication
read with its time.

| Dataset | Read by | Periods read | Still unread |
|---|---|---|---|
| Local store: US stocks, daily (index members as of each date, survivors only) | every stock record; `mom_div`, `loser_eom`, `tech_momentum`, `pairs_vecm`, `risk_layer` | 2000 to 11 Dec 2026. The years from 2022 were read two or three times by the records and again by these five tests | Nothing. The delisted companies came with the bought prices on 29 Dec 2026; seven momentum records and the best three were read on them to 2021 (`reruns_wave3`, `best_stock_d1`). New evidence comes from future months |
| Local store and `ext/etf_daily`: US-listed ETFs, daily | the ETF records; `rb_core`, `xa_trend`, `xs_premia`, `tsy_eom`, `stockbond_flow`, `index_reversal_live` (four funds), `pairs_vecm` (60 funds), `multi_premium` | Inception to 18 Dec 2026; the locked years from 2019 were read by five tests | Funds outside the lists used, but their years are the same years |
| 1-minute bars, SPY and QQQ | `open_us_orb`, `meanrev_etf_opt_1540`, `index_reversal_live`, review teams C and F | 2016 to 11 Dec 2026 | Nothing |
| Databento and Alpaca minute bars of single stocks and funds | the minute-bar tests of 23 and 24 Dec (Nasdaq-100 stocks), `x_rs_short_map`, `x_rs_short_models`, `chart_patterns` | as each entry lists; the three of 25 Dec to 2021 | For S&P 400 and 600 stocks: 2022 on. Most of the 300 funds: no test has read their minute bars |
| `ext/us_panel`, S&P 400 and 600 members, dead names included | `x_rs_smid_map`, `x_rs_short_map`, `x_rs_short_models`, `chart_patterns`, `pairs_range` (S&P 1500) | 2016 to 2021 | 2022 to 2026 |
| 1-minute bars, DAX CFD | `open_eu_orb`, `orb_dax_futures`, `index_reversal_live` (replication and two checks), team F (to 2021) | October 2013 to 11 Dec 2026 | Real futures bars are not in the store |
| `ext/futures_proxies`: 252 futures markets to March 2024 | `xa_trend` (19 markets 1984 to 2006; 46 markets 2008 to March 2024), `xs_premia` (36 markets 1990 to March 2024), `trend_restart` (48 markets, July 1984 to 2012), single contracts in `rb_core`, `tsy_eom`, `stockbond_flow`, `multi_premium`; team G | as listed | **20 markets before July 1984** (1972 to 1984; small, mostly farm goods); **43 markets never loaded** (2002 to March 2024; new markets, known years). `trend_restart` left 2013 to March 2024 closed for its own rule. Nothing after March 2024 in this set; `futures_ext` reaches September 2025 and no test has used it. Known error: SUGAR_WHITE 1989 to 1994 |
| `ext/french`: industries, momentum and factor portfolios | `ind_trend` (48 industries 1946 to October 2026), `mom_div` (size by momentum, US 1927 to 2004, other regions 1990 to 2026), `loser_eom` (momentum deciles 1963 to 1979); factor regressions of the audit | as listed | Other tables. Published portfolios are gross and not tradable |
| `ext/jkp`, `ext/osap`: published signals by country | `eq_composite` (US 2006 to 2025, 11 countries), `loser_eom` (15 countries 2000 to 2025), team G (13 themes and 176 signals, 2005 to 2021) | as listed | For a ranking of themes: 2022 to 2025. Team G's look means quality was chosen after seeing 2005 to 2021 |
| `ext/index_daily`: 54 indices | `ind_trend` (24 country indices 1995 to 2026) | as listed | Indices before 1995 (not buyable, no dividends) |
| `ext/intl_stocks`: 580 large stocks of five non-US indices, survivors only | `tech_momentum`, `risk_layer` | 2009 to 18 Dec 2026, read once on 22 Dec 2026 | Unread by any other family of rules, but no longer untouched |
| `ext/crypto_archive`: Binance spot and perpetuals, dead coins included | `crypto_map`, `crypto_models`, `crypto_engine`, the audit and stages 1 and 2 of the second chart engine (`crypto_engine2`), `search_crypto_other` | 2017 to 2024 | **2025-01-01 to 2026-12-24.** Not blind for trend rules: `crypto_trend` and `crypto_trend_slow` read other sources to December 2026. The dated futures were counted, never used |
| Development periods of nearly every set in the store | the strategy search (`line_strategy_search`), about 300 ideas | to 2021; coins to 2024 | As before: the search opened no locked period. But its candidates were chosen on these years, so only later years can test them |
| `ext/macro_vintages` | `search_portfolio` | 1962 to 1998 | Nothing |
| `ext/crypto` | `crypto_trend` | Bitcoin 2012 to 2026, Ether 2015 to 2026, eight old coins 2014 to 2026 | Nothing |
| Municipal closed-end funds (71 funds, living only) | `muni_cef_january` | 2000 to 11 Dec 2026 | Dead funds, which no free source has |
| Cboe option-strategy indices, VIX futures | review team E2 (exploratory) | to 31 Dec 2021 | 2022 to 2026 for option-selling and roll rules. VIX and VIX3M closes were read to 2026 by the VIX rules |
| `ext/fx_rates`, `ext/calendars` | review teams E and F (exploratory) | to 2021 | 2022 to 2026 for carry and calendar rules |
| `ext/cef_universe`, `ext/cef_daily` (313 living closed-end funds); `ext/sec_fundamentals` and related sets; `futures_ext`; trend benchmark funds | nobody in a test | downloaded and described only | Everything; but the closed-end fund files hold survivors only and are unfit for a test of a rule |

The short version: for US large caps and ETFs at daily frequency nothing is unseen. What is left is small or of a
different kind: the S&P 400 and 600 stocks from 2022, coins from 2025, early and fresh futures markets, the years after 2021 for the
ideas the review only explored to 2021, published portfolios in other regions, and data the desk does not have yet
(dead companies before 2016, dead funds, real futures bars).

## 5. Before you propose a test

1. **Search here first.** Name the closest entries in the proposal and say what is different this time. An idea
   whose family already has three failures of the same class needs a reason why the class does not apply.
2. **State the power line.** The smallest Sharpe ratio or effect the sample can detect at 80% power; as a rule of
   thumb the years needed are (2.8 / Sharpe) squared. If the best available sample cannot detect the size the
   literature suggests, do not run a test of the mean: find a question the sample can decide, or drop it.
3. **Name the simple thing it must beat, and write the falsifiers.** For a return-seeking rule: its index (SPY, or
   QQQ for Nasdaq-100 momentum) and a blend of that index and T-bills at the same exposure. For a momentum variant:
   plain 12-month momentum with the same number of names. For a trend variant: the plain trend rule. For an overlay
   or a risk rule: the unchanged strategy, and the same strategy held smaller. For a mix: 60/40 and `rb_core`.
   Report "beat the index in return" and "alpha" separately; they are different things.
4. **Say what data is unseen.** Which dataset and period nobody has read (section 4), and which replication set.
   If nothing is unseen, write "not blind" and accept the cap on the tier.
5. **Give the economic reason and the published evidence that is older than the test.** Who pays, and why they
   keep paying.
6. **Count every trial.** Every configuration whose performance is looked at gets a row in the register,
   hyper-parameters and abandoned versions included.
7. **Tradable timing only.** Lag 1, or a price really seen before 15:40 New York time. Costs at base and double.
8. **Wait for the owner's approval of the pre-registration.** No backtest of a new idea before it.
9. **Afterwards, write the entry.** Whatever the result.

## 6. Method ladder: what "more sophisticated" can mean here

The owner noted on 22 Dec 2026 that the technical tests so far used simple signals (moving averages, RSI and the
like) and that future research should also reach for more sophisticated approaches. This section makes that usable.
It is guidance for future pre-registrations, not a plan to run anything, and it promises nothing: on the desk's
records so far, added complexity has not paid (lesson 5). The ladder says what each step costs and what would show
that it does pay.

**The test that applies to every rung.** A more complex method counts as better only if, in a pre-registered
comparison, it beats its simple baseline on the locked period and on a replication set, by a margin stated in
advance, with a paired-bootstrap interval of the difference above zero, at double cost, and with every
hyper-parameter setting counted as a trial. "Higher Sharpe in development" shows nothing.

| Rung | What it means here | Overfitting risk and data need | What the protocol must add to keep it honest | The desk's own evidence so far |
|---|---|---|---|---|
| 1. Better-specified simple rules | The same signals with volatility scaling, regime conditioning, risk budgeting, staggered tranches, averaged grids | Low: one to three parameters each. Needs no new data | The unchanged rule and "the same book held smaller" as baselines; the grid average as headline, never the best cell | `risk_layer`, the 18 VIX overlays, the trend filter in momentum rotation: lower drawdowns, no gain in return per unit of risk. `mom_div` (30 to 100 names, four tranches): calmer than five names, no more return. `rb_core`: alpha t 1.83 against 60/40 |
| 2. Cross-sectional and multi-signal models | Ranking on several signals at once; composites; several time frames | Medium. Breadth helps only through independent bets: 48 industries are about three bets, 40 ETFs about ten (`IDEAS.md`, section 2). Stock panels need the dead companies | Each signal's own result reported; the equal-weight composite and the single best-known signal as baselines; signals fixed before the run | `eq_composite` (ten signal families): active Sharpe -0.20 in development. `tech_momentum` (three time frames): below plain momentum. `xs_premia` (value, momentum and yield on 40 ETFs): -0.71. `multi_premium` (six sleeves): the best result of the programme, 0.78 locked, alpha t 1.75 against 60/40 |
| 3. Statistical learning with strong regularisation | Ridge, lasso, elastic net, shallow trees with constraints on a fixed feature set | High: the hyper-parameters and the feature set are trials too. Needs a long, wide, survivor-free panel; gains in the literature come from small, costly stocks | Nested walk-forward (tuning inside each training window only); purged and embargoed cross-validation; a trial count that includes every hyper-parameter and feature set tried; a complexity penalty or a cap on the degrees of freedom fixed in advance; the linear equal-weight composite as the baseline to beat | `learned_weights`, `learned_weights_v2`, `chart_patterns`, `x_rs_short_models` (also larger networks): none passed; on small and mid caps every model trailed a ridge regression |
| 4. State-space and regime models | Kalman hedge ratios, hidden Markov regimes, change-point rules | High, and hard to see: few regimes mean few independent observations (`vix_spike_spy` has about 15 episodes; eight recessions for macro filters, `idea_w2_08`) | Filtered states only, never smoothed ones; first-release data for macro inputs; the number of regime switches reported as the effective sample; the static rule as baseline; a placebo on made-up data | `vix_term_regime`: 0.92 before 2022, 0.01 since. `risk_layer` R3 (less exposure in turbulent markets): +4.7 points in 2008, -10.2 in 2020. `pairs_vecm`: unrelated made-up prices pass the cointegration test as often as real pairs. Kalman hedge ratios were planned on 13 Dec and never tested |
| 5. Portfolio-level optimisation | Mean-variance, risk parity, hierarchical weights across strategies | Medium to high: weights fitted in sample concentrate on whatever looked best. Needs parts with an edge | Weights from a rule fixed in advance (already in the protocol, section 6); equal weight by family as baseline; the chosen book checked once on a period not used for choosing | `portfolio_multi`: 97% of the weight in pairs. Team D's 32 books: rank correlation of 0.13 between periods, the chosen book 1.64 then 0.49 (`x_rebuilt_books`). `audit_combinations`: no mix demonstrably better than SPY, the core book or its best part |
| 6. Alternative data | Text and filings, flows, options-implied measures, order-book data | Highest: short histories, many candidate features, and the vendor's own selection. Costs money, which the owner has ruled out for now | Point-in-time stamps for every value; the history must pass the power line before any fit; each dataset counted as a family of trials; the price-only rule as baseline | None tested. Considered and rejected: filing-text changes and 13F copying (`idea_w4_11`, faded after 2015), free options-implied signals (`idea_w2_15`, the strong results used private data), short interest (`idea_w4_09`, five years of free data), ETF flows (`idea_w2_13`, no free data) |

How to read it for the momentum focus: rung 1 is where the proposed next work sits (a drawdown rule on the
momentum book, a book with stated exposure). Rungs 2 and 3 on single stocks need a panel with the dead companies,
because without it a model learns the survivors; `quantdesk/us_panel.py` is that panel from 2016. Rung 4 needs the most care for the fewest
observations. None of this says that complexity cannot find an edge; it says what a result would have to look like
before the desk believes it.

## 7. Failure classes

One main class per entry; most tests also suffer from low power. The first six are those of the review's team B
(`department-review-2026-12/teams/B_programme/REPORT.md`, classes i to vi). Four were added, because team B
classified the December programme, where timing and selection were fixed by the protocol, and the older records
failed for reasons the protocol had already removed.

| Class | Meaning | Typical sign |
|---|---|---|
| `no_gross_edge` | No edge before costs | Negative or zero before any cost |
| `costs` | A gross effect that costs, borrow or lost interest take | Positive gross, negative at base or double cost |
| `benchmark_beta` | The return is that of the market or another known premium | High Sharpe, alpha t below 2, R-squared near 1 |
| `no_better_than_simpler` | Added: an overlay, filter or elaboration that does not beat the unchanged or plain rule | Difference to the base with an interval that includes zero |
| `decay` | Worked in the first sample, faded later | Locked period below half the development figure |
| `low_power` | The sample cannot decide an effect of the expected size | Wide interval, few events, one or two years carry the result |
| `data_or_cost_assumption` | The result rests on an assumption about data or costs that was not verified | CFD quotes for futures, one thin contract, an assumed spread |
| `untradable_fill` | Added: the published figure needed a fill at the price that gave the signal | Large drop from lag 0 to lag 1 |
| `selection` | Added: parts, settings or the trading day were chosen with hindsight | Result moves with the choice; fails when the choice is redone from earlier years |
| `tail_risk` | Added: the loss in the tail rules it out whatever the mean | Drawdown or crash-day loss beyond what the account can carry |
| `not_testable` | Data or market access is missing | No history with dead names, no instrument a German retail account can hold |
| `not_tested` | An idea that was never run | Literature verdict only |
| `none` | Not a failure: a measurement, or a question still open | |

## 8. Entries by family

Counts:

<!-- KB:family_counts -->
| Family | Records | Pre-registered | Exploratory | Evidence only | Ideas, untested | Removed | Total |
|---|---|---|---|---|---|---|---|
| Momentum (stocks and funds ranked on past return) | 3 | 23 | 10 | 1 | 10 | 1 | 48 |
| Trend (long or cash on an asset's own trend) | 1 | 7 | 5 | 1 | 2 |  | 16 |
| Index reversal (buying index funds after weak days) | 5 | 3 | 8 |  | 7 |  | 23 |
| Stock reversal | 1 | 1 |  |  | 1 |  | 3 |
| Pairs and relative value | 2 | 2 | 1 |  |  | 2 | 7 |
| Swing, breakout and pullback setups | 6 | 3 | 2 |  |  | 1 | 12 |
| Sector-relative stock rules | 5 | 4 |  |  |  |  | 9 |
| Opening range breakout (intraday) | 3 | 1 | 1 |  |  |  | 5 |
| Sessions: overnight, last half hour, intraday momentum |  | 6 | 10 |  | 5 |  | 21 |
| Calendar and flow effects |  | 8 | 13 |  | 13 |  | 34 |
| VIX timing rules and overlays | 21 |  |  |  |  |  | 21 |
| Volatility premium (option selling, VIX roll) |  | 1 | 7 |  | 8 |  | 16 |
| Risk rules: stops, volatility sizing, leverage |  | 2 | 1 | 1 | 4 |  | 8 |
| Diversified premia books |  | 4 |  |  |  |  | 4 |
| Combining strategies | 2 |  | 7 | 2 | 1 |  | 12 |
| Long and short premia across assets |  | 4 | 7 |  | 1 |  | 12 |
| Carry |  |  | 6 |  | 3 |  | 9 |
| Stock selection on fundamentals and published signals |  | 7 | 9 | 1 | 21 |  | 38 |
| Closed-end funds and event trades |  | 1 |  | 1 | 1 |  | 3 |
| Credit, income and other premia |  | 2 | 1 |  | 13 |  | 16 |
| Machine learning |  | 9 | 4 |  | 2 |  | 15 |
| Method: the bar, power, evidence strength |  | 2 | 17 |  |  |  | 19 |
<!-- /KB -->

Headline figures are Sharpe ratios above T-bills, net of costs, at tradable timing, unless the cell says otherwise;
for records the window is the one of the corrected record, for pre-registered tests the locked period. Full
sentences, intervals and sources are in the data file.

<!-- KB:families -->
### Momentum (stocks and funds ranked on past return)

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `mom_rot_ndx100` | Momentum rotation, Nasdaq-100 members | research record | 0.42 [-0.08, 0.93] information ratio against QQQ | no edge; audit advice: improve | the return is the benchmark's |
| `mom_rot_sectors` | Sector and industry ETF rotation | research record | -0.04 [-0.41, 0.35] information ratio against SPY | trails benchmark; audit advice: hold | the return is the benchmark's |
| `mom_rot_sp500` | Momentum rotation, S&P 500 members | research record | 0.25 [-0.16, 0.68] information ratio against SPY | no edge; audit advice: improve | the return is the benchmark's |
| `mom_div` | Diversified large-cap momentum, 30 to 100 names | pre-registered test | 0.37 [-0.33, 1.08] excess Sharpe (locked) | Tier C; criteria missed: 3, and 6 only in part (US yes, non-US no); falsifiers 1 and 2 met (mechanical tier w… | the return is the benchmark's |
| `tech_momentum` | Technical momentum on three time frames, large US stocks | pre-registered test | 0.29 [-0.32, 0.88] excess Sharpe (locked) | Tier C, falsified (two of its own falsifiers met) | a simpler rule does as well |
| `mom_fill` | Measurement: when the Nasdaq-100 momentum book is filled (decision day, next open, or a d… | pre-registered test | 5.00 [-2.80, 13.60] same-day ranking minus day-before ranking, points of return a year | Not decided: no fill differs beyond chance; the falsifier of "timing does not matter" did not fire. No change… | not a failure (measurement or open) |
| `ndx_leaders` | Nasdaq-100 leaders board, ten names ranked by their own move against the index, with a 10… | pre-registered test | -0.02 [-0.38, 0.33] excess Sharpe minus QQQ's (locked) | Tier C. Criteria missed: 3 (alpha t 1.03 against QQQ, needed 3.0) and 6 (no set that can count passes); 9 not… | the sample cannot decide |
| `line_crypto` | Research line: coins from minutes to weeks, with signed volume and dead coins (programme… | evidence stage, no backtest | All three plans were run on 27 Dec 2026. Map: one of 154 price tests passes, narrowly (coins held only above their price of 28 days ago: 24% a year,… | All three plans finished, no tier. The common list holds the 28-day trend rule, then three models without the… | not a failure (measurement or open) |
| `crypto_map` | Crypto map: trend, strength, drawdown rules, the balance of buyers and sellers, small-coi… | pre-registered test | 5.60 gain in bp a day of T1, 28 days, over the same coins at the same average exposure, before costs, 2018-2024 | Exploratory, no tier. One narrow pass that waits for crypto_models and crypto_engine; 153 price tests and 12… | costs take it |
| `audit_rebalance_day_luck` | Rebalance-day luck in the momentum rotation books (audit, team 1A) | exploratory | Total-return Sharpe 0.62 on the month-end day against a median of 0.49 over 21 possible days (rank 3 of 21) in 2005-21; in 2022-26 the same day was n… | The S&P 500 book keeps up with SPY only on its own rebalance day | chosen with hindsight |
| `x_momentum_rebalance_timing` | Momentum rotation: rebalance day around month end (review team C) | exploratory | Information ratios by offset: Nasdaq-100 0.61, 0.69, 0.48, 0.56, 0.64; S&P 500 0.44, 0.45, 0.36, 0.18, 0.17, in sample; no return difference signific… | tradable as tested; edge over the index unproven | not a failure (measurement or open) |
| `x_momentum_vs_qqq_factor` | Is Nasdaq-100 momentum more than QQQ plus the momentum factor (review team A, D) | exploratory | A: mom_rot_ndx100 alpha against QQQ plus momentum 4.2% a year, t 0.86 (from 2022: 5.4%, t 0.47); against the academic six factors 10.8%, t 2.1. Core… | not demonstrably more than QQQ plus momentum | the return is the benchmark's |
| `x_rs_onset_map` | When a stock starts to beat its sector and the market (exploratory map) | exploratory | -0.00 [-0.01, 0.00] relative return over 6 months after a 3-month onset, minus the same momentum fifth, 2005-2018, before costs | Both falsifiers met (onset adds nothing to momentum; the rising line adds nothing provable). Exploratory, no… | no edge before costs |
| `x_rs_filter_map` | What separates the later winners from the rest (second exploratory map, filters and learn… | exploratory | 0.02 [0.00, 0.04] share of later winners in the top 5% of scores, decision trees minus momentum only, test years 2011-2020 | All three falsifiers met. Exploratory, no tier, no rule proposed; advice against using the locked years in la… | a simpler rule does as well |
| `x_rs_smid_map` | Relative-strength onsets, levels and the three open hints on smaller companies (third exp… | exploratory | 0.03 [-0.03, 0.09] relative return over 126 sessions after a 3-month onset minus a random member (test S4), 2017-2021, before costs | Five of five open, none confirmed, refuted or contradicted; the owner's claim is not shown. Exploratory, no t… | the sample cannot decide |
| `x_rs_short_map` | Relative strength over one to four weeks on smaller companies, read from minute bars (fou… | exploratory | 0.00 [-0.00, 0.00] mean over the 24 cells of family A2 (stock and sector both lead), return per holding period of 5 to 21 sessions, 2017-2021, before costs | All five falsifiers met. Exploratory, no tier. By the plan the line is closed for one to four weeks and the l… | no edge before costs |
| `first_momentum_books` | First momentum books (sector rotation and multi-asset trend, daily Yahoo build) | removed early, no record | No result was recorded. Both were removed the same day in release 0.7.0 when pullback and opening strategies replaced them; the reason is written now… | Removed on 13 Dec 2026 without a recorded result | not a failure (measurement or open) |
| `state_switch` | Five Nasdaq-100 momentum names above the 200-day average, 15:40 dip buying in SPY and QQQ… | pre-registered test | -0.05 [-0.34, 0.22] excess Sharpe minus the momentum names always held (locked) | Tier C (capped at B: not blind). Criteria 2, 3, 4 and 7 missed; 6, 8, 9 not shown. Falsifiers fired: largest… | a simpler rule does as well |
| `turnover_continuation` | One-month continuation in heavily traded S&P 500 stocks | pre-registered test | -0.00 [-0.01, 0.01] locked mean monthly book return minus the equal weight of the same heavily traded stocks, 10 bp | Tier C, falsified. Both falsifiers met: the rank correlation difference is not positive and the book is not a… | no edge before costs |
| `ath_trend` | Buy an S&P 500 member at a new all-time high and hold it until a wide trailing stop | pre-registered test | -0.35 [-0.84, 0.14] excess Sharpe minus SPY's (locked) | Tier C. Falsifiers 1, 3 and 4 met, 2 not. Criteria failed: 3 and 4; 6, 8, 9 not shown. | a simpler rule does as well |
| `slope_rank` | Stocks on the Move, S&P 500 names ranked by regression slope times R-squared, sized by av… | pre-registered test | -0.02 [-0.09, 0.06] locked mean return a year minus SPY with T-bills at the frozen exposure, double cost | Tier C by its own falsifier (by the nine criteria B, cap B). Falsifier 1 met, falsifier 2 not. Criteria 3 (al… | a simpler rule does as well |
| `search_de_stocks` | Strategy search, German shares: indices and published portfolios only | exploratory | No return of a single German share was computed: 249 of 526 companies have prices, the dead ones are missing. January in mid caps (DE08) is a small c… | Screened, in-sample; no tier. DE08 is a small candidate; DE01 is first in line once dead companies have prices | data or market access missing |
| `mom_rot_ndx100_d1` | Rerun of mom_rot_ndx100 on data with the dead names | pre-registered test | 0.54 [-1.67, 2.83] points a year, mean net return with the dead names minus without | Unchanged; the claim that missing dead names flattered the record is falsified for 2016-08 to 2026-12. No tie… | not a failure (measurement or open) |
| `mom_rot_sp500_d1` | Rerun of mom_rot_sp500 on data with the dead names | pre-registered test | 0.03 [-4.12, 4.00] points a year, mean net return with the dead names minus without | Unchanged; the claim that missing dead names flattered the record is falsified for 2016-08 to 2026-12. No tie… | not a failure (measurement or open) |
| `mom_div_d1` | Rerun of mom_div on data with the dead names | pre-registered test | -0.43 [-1.08, 0.24] points a year, mean net return with the dead names minus without | Unchanged; still trails SPY. The claim that missing dead names flattered the record is falsified for 2017-02… | not a failure (measurement or open) |
| `ndx_leaders_d1` | Rerun of ndx_leaders on data with the dead names | pre-registered test | 1.57 [-0.44, 3.69] points a year, mean net return with the dead names minus without | Open by the reading rule: better under by_reason_v1 (within chance), unchanged under flat_30 and strict_v1. N… | not a failure (measurement or open) |
| `reruns_wave1` | Reruns on better data, wave 1: did missing dead names flatter four momentum records | pre-registered test | Three records unchanged (mom_rot_ndx100, mom_rot_sp500, mom_div: +0.5, +0.0 and -0.4 points a year). ndx_leaders open: better under the main delistin… | The claim that missing dead names flattered the record is falsified for all four, only in the windows tested.… | not a failure (measurement or open) |
| `europe_momentum_oos` | Europe, published size-by-momentum portfolios: did the winners among smaller companies be… | pre-registered test | 2.00 [-4.40, 8.40] points a year, winners less own size group, second size fifth, before costs, 2022-01 to 2026-10 | NOT SHOWN: not shown, consistent with a smaller effect or none. By the plan the share-book form of the area i… | the sample cannot decide |
| `best_stock` | Buy the best S&P 500 stocks of the past months and hold them for months (the picture "10K… | pre-registered test | 1.05 t of the monthly log lead of the claim book over SPY, 2015 to 2026 | Not shown, Tier C. The picture is the luckiest of twelve starting months. The half-year form with three names… | the sample cannot decide |
| `best_stock_d1` | Rerun of the best three S&P 500 stocks of the past half year on data with the companies t… | pre-registered test | -9.93 [-18.13, -2.32] points a year, June 2001 to 2014, all companies less the old data mended | Flattered. Condition P4 of Passed is missed (Sharpe ratio 0.392 against 0.464, June 2001 to 2021), so best_st… | rests on a data or cost assumption |
| `mo_narrow_or_wide` | The three strongest of the winners against the whole group of winners, in stocks, US indu… | exploratory | 3.10 [0.90, 5.30] points a year, best three less the strongest third, US industries 1927 to 2021, after costs | Screened, no tier. The lead of the three strongest stocks holds over most spans and is not proven: twenty yea… | the sample cannot decide |
| `mom_rot_sp500_d2` | Rerun of mom_rot_sp500 on the bought prices with the companies that vanished | pre-registered test | -3.35 [-11.74, 4.81] points a year, 2002-02-01 to 2016-07-29, all companies less the old data | Weaker: lower on the full data, within chance. The missing companies take nearly all of it (-3.2). Best of te… | the sample cannot decide |
| `mom_rot_ndx100_d2` | Rerun of mom_rot_ndx100 on the bought prices with the companies that vanished | pre-registered test | -3.67 [-11.12, 3.63] points a year, 2007-04-02 to 2016-07-29, all companies less the old data | Weaker, within chance; on the full data the lead over QQQ per unit of risk is gone in the years judged. No ti… | the sample cannot decide |
| `mom_div_d2` | Rerun of mom_div on the bought prices with the companies that vanished | pre-registered test | -0.85 [-2.47, 0.70] points a year, 2005-01-03 to 2017-02-01, all companies less the old data | Stands by the plan's limits, but its lead over SPY is gone, and that missing companies flattered it is not re… | the return is the benchmark's |
| `ndx_leaders_d2` | Rerun of ndx_leaders on the bought prices with the companies that vanished, Nasdaq-100 an… | pre-registered test | 1.33 [-1.92, 4.62] points a year, 2007-03-02 to 2018-02-01, all companies less the old data | Stands, higher within chance, on the Nasdaq-100; stands and trails SPY on S&P 500 members. That missing compa… | the sample cannot decide |
| `slope_rank_d2` | Rerun of slope_rank on the bought prices with the companies that vanished | pre-registered test | 0.97 [-0.63, 2.57] points a year, 2002-01-03 to 2018-12-31, all companies less the old data | Stands; that missing companies flattered it is refuted (their own effect +1.3, -0.3 to 2.8). The falsifier me… | a simpler rule does as well |
| `reruns_wave3` | Reruns on better data, wave 3: seven momentum records on the bought prices with the compa… | pre-registered test | Full data less old, points a year: five names S&P 500 -3.3 and Nasdaq-100 -3.7 (weaker, both within chance), mom_div -0.9, ndx_leaders +1.3 (0.0 on t… | Two of seven records weaker, five stand, none flattered beyond chance; that missing companies flattered them… | the sample cannot decide |
| `mo_foreign_exchange` | Count: is there a foreign share market whose own files we may use, large and cheap enough… | exploratory | 37.00 Warsaw shares trading over a million dollars a day in 2021 (28 in 2016, 37 in 2011; 100 were asked) | No market passes. Closed before any price file was opened or any return computed. Says nothing on whether sim… | data or market access missing |

Considered and never tested: Short-term momentum (high-turnover winners) and reversal-timed entry (`idea_b17`: reserve); 52-week high (`idea_b10`: reject); Sector-neutral vs industry momentum; factor momentum (`idea_b13`: reject); Frog in the pan / trend clarity (`idea_b15`: reject); All-time-high entry, wide trailing stop, single stocks (`idea_x3c`: reject); Long winners among coins (`idea_t23`: reject); Beta-targeted momentum (index exposure added when the winners are low-beta) (`idea_hb_beta_target`: withdrawn by all fi…); Momentum when it is paid (winners in favourable market states, the index otherw… (`idea_hb_state_momentum`: reject); Day and night momentum (ranking on the past intraday return) (`idea_hb_day_night`: reserve); Momentum in European and German mid caps (own book or a Europe momentum fund) (`idea_hr_europe_momentum`: Own share book clos…).

### Trend (long or cash on an asset's own trend)

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `dual_momentum_etf` | Dual momentum, global equity ETFs with a bond switch | research record | -0.29 [-0.95, 0.13] information ratio against SPY | trails benchmark; audit advice: improve | the return is the benchmark's |
| `crypto_trend` | Bitcoin and Ether trend, long or cash | pre-registered test | 0.54 [-0.52, 1.45] excess Sharpe (locked) | Tier C; criteria missed: 5 (locked period: 0.54, needed 0.79); neither falsifier met | faded after the first sample |
| `ind_trend` | Trend on 48 US industries, long or cash | pre-registered test | 0.55 [-0.11, 1.17] excess Sharpe (locked) | Tier C; criteria missed: none failed outright (8 not shown; 3 met only by the diversifier route); falsifier 2… | the return is the benchmark's |
| `xa_trend` | Trend ensemble on 31 asset-class ETFs, long or cash | pre-registered test | 0.46 [-0.18, 1.14] excess Sharpe (locked) | Tier C; criteria missed: 3, 4; falsifier 2 met (no gain to a SPY and T-bill mix in development); criteria alo… | the return is the benchmark's |
| `trend_restart` | Buying an uptrend again after a correction, at the close above the last swing high | pre-registered test | 0.85 [0.46, 1.26] excess Sharpe (development) | Tier C, stopped after development (all three falsifiers met) | a simpler rule does as well |
| `line_futures_trend_carry` | Research line: futures trend and carry | evidence stage, no backtest | Published trend Sharpe: 0.90 in 1990-2008, 0.13 in 2009-2022 (43 markets); SG Trend index 0.21 in 2010-2019. With 40 years of futures data the smalle… | Group verdict, accepted by the owner on 22 Dec 2026 (no further research into this area for now): trend is an… | the sample cannot decide |
| `x_futures_trend_check` | Trend on futures (desk record quoted by the scan) (review team G) | exploratory | Sharpe 0.41 (95% -0.18 to 0.99), long or cash. D, for the ETF trend book: falls 0.05 times as much as SPY on the worst 5% of SPY days. | worth a pre-registration (futures trend plus carry, long and short) | not a failure (measurement or open) |
| `crypto_trend_slow` | Bitcoin and Ether trend without the two fastest channels, second version of crypto_trend | pre-registered test | 0.57 [-0.50, 1.46] excess Sharpe (locked) | Tier C (cap B). Criteria missed: 5 (locked 0.57 against 1.58) and 6 (replication t 0.64); 8 and 9 not shown.… | faded after the first sample |
| `search_etf_allocation` | Strategy search, funds: 57 allocation and rotation ideas | exploratory | No candidate left. EA36 looked best (13.1% a year, Sharpe 0.76, funds 2008 to 2021), but it was the best of 45 neighbouring settings; the middle one… | Screened, in-sample; no tier. No candidate; EA34, EA52, EA03, EA12, EA21 and EA26 kept as interesting | chosen with hindsight |
| `search_crypto_other` | Strategy search, coins outside the crypto programme: 35 ideas, 20 screened | exploratory | One candidate, as risk reduction only: co09 b made 101% a year with a largest loss of 45% against 104% and 88% for half Bitcoin, half Ether (t 3.3),… | Screened, in-sample; no tier. co09 b kept as a loss limiter; it rests on two falls (2018 and 2022) | the return is the benchmark's |
| `trend_toolkit` | Trend and turning-point toolkit: 53 tools for leaving large falls early, one setting each… | exploratory | 1.38 [-0.23, 3.18] gain of the picked form against the same average share held, points a year | In-sample; no tier. The evidence picks a family (trend over a few weeks to half a year) and not a tool. Choic… | chosen with hindsight |
| `europe_smallcap_filter` | A real European small-company fund behind three market filters, one read from 2022: did t… | pre-registered test | -1.20 [-6.70, 4.40] points a year, present filter less the same average share held, after 25 bp, 2022-01 to 2026-11 | Primary (present filter) AGAINST: it insured next to nothing, or cost more than twice the bearable price. Sec… | a simpler rule does as well |
| `coin_neutral` | Two books on coin perpetuals: eight signals between coins, long and short, and trend long… | pre-registered test | 0.81 [-0.61, 2.01] Sharpe ratio of the trend book on the locked years, after costs and funding | Neutral book: against. Trend book: not shown on two years, but it held nine tenths of its development figure;… | passed |
| `ma_coin_trend_step` | The coin trend rule split by the size of the price step | exploratory | 0.35 [-0.34, 1.04] Sharpe ratio of the large-step half less that of the other half, after costs (value plus and minus 1.96 errors) | Bar fixed before the look missed. Closed; no tier. | the sample cannot decide |

Considered and never tested: Hold managed-futures ETFs (DBMF, KMLM, CTA) as a sleeve (`idea_t02`: reserve); Breadth of the Nasdaq-100 members as a dial for index exposure (`idea_hb_breadth_dial`: reject as a rule).

### Index reversal (buying index funds after weak days)

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `meanrev_etf_book` | Index ETF reversal, 20 funds in one account | research record | -0.02 [-0.42, 0.40] Sharpe above T-bills | loses; audit advice: retire | needed a price nobody could trade at |
| `meanrev_etf_fresh` | Index ETF reversal, unchanged rule on new ETFs | research record | -0.00 [-0.38, 0.40] Sharpe above T-bills | loses; audit advice: retire | needed a price nobody could trade at |
| `meanrev_etf_opt` | Index ETF reversal, settings re-chosen every year | research record | 0.79 [0.27, 1.33] Sharpe above T-bills | not proven; audit advice: retire | needed a price nobody could trade at |
| `meanrev_etf_opt_1540` | Index ETF reversal, decided at 15:40 (SPY and QQQ) | research record | 0.80 [0.25, 1.38] Sharpe above T-bills | not proven; audit advice: improve | the return is the benchmark's |
| `meanrev_index_etf` | Index ETFs, buy after a weak close | research record | 0.30 [-0.05, 0.73] Sharpe above T-bills | no edge; audit advice: retire | needed a price nobody could trade at |
| `index_reversal_live` | Buying SPY and QQQ after a weak day, price seen before 15:40 | pre-registered test | 0.59 [0.14, 1.09] excess Sharpe (locked) | Tier C; criteria missed: 3, 4, 6, 7; no falsifier met (falsifier 2 avoided by 0.02) | the return is the benchmark's |
| `dip_overlay` | Nasdaq-100 held always, extra exposure on the days the 15:40 reversal signal is on | pre-registered test | 3.23 [-0.46, 6.91] overlay minus constant leverage, return a year in points (locked) | Tier C: every sign positive and no falsifier met, but criteria 2, 3 and 7 missed; 2020 supplies 77% of the de… | the sample cannot decide |
| `audit_reversal_event_study` | Event study: index ETFs after a weak close (audit, team 1A) | exploratory | After a weak close the four ETFs gain 18 bp more than on other days (t 4.1, 1,749 distinct days). Waiting for the next close loses it. With the 15:40… | Real but almost untradable a day late; the 15:40 form is the audit's first idea to improve | the sample cannot decide |
| `x_reversal_fill_timing` | Index reversal: same close, 15:40 decision and lag 1 (review team C) | exploratory | Excess Sharpe: same close (impossible) 1.01 [0.52, 1.52], 38 bp a trade; 15:40 decision with close fill 0.78 [0.36, 1.22], 32 bp; lag 1 0.54 [0.02, 1… | tradable with changes; mostly market exposure, alpha unproven | not a failure (measurement or open) |
| `x_reversal_decision_minute` | Index reversal: decision minute (15:38 against 15:40) (review team C) | exploratory | Development Sharpe: 0.60 at 22 minutes before the close (15:38, the live job), 0.80 at 20 minutes, 1.41 at 12. Decisions in the last 14 minutes all s… | the live job is not quite the tested rule; do not pick the best point | the sample cannot decide |
| `x_reversal_next_open_entry` | Index reversal: read the official bar and enter at the next open (review team C) | exploratory | SPY+QQQ 2016-2021 Sharpe 0.79 [0.00, 1.71] against 0.38 for lag 1 at the close on the same days; four ETFs from 2000: 0.67; filled at 09:35: 0.83; al… | pre-register one next-open form and shadow it | not a failure (measurement or open) |
| `x_reversal_exit_variants` | Index reversal: overnight or session, and selling at the next open (review team C, F) | exploratory | C: on held days 6.6 bp overnight (all days 5.4) and 15.8 bp in the session (all days 2.9; standard error 5.3); buy the close and sell the next open:… | keep the close-to-close exit; do not move to a next-open exit | no edge before costs |
| `x_reversal_history_decay` | Index reversal: has it decayed, and where do gains come from (review team C) | exploratory | Four ETFs at lag 1: Sharpe 0.65 (2000-07), 0.25 (2008-21), 0.64 (2022-26); trend per trade flat (t 0.55). 36 of 569 trades with VIX above 30 average… | no visible decay, but weak evidence of alpha | the sample cannot decide |
| `x_reversal_alpha_ex_2020_2022` | Index reversal alpha with and without 2020 and 2022 (review team A) | exploratory | Sharpe 0.78 [0.39, 1.18], alpha 2.0% a year (t 1.6). It earned 96% of its alpha in 2020 and 2022; without them alpha is 0.06% a year (t 0.07) and the… | alpha unproven | the return is the benchmark's |
| `reversal_open_funds` | Next-day reversal in 24 equity funds, filled at the next open | pre-registered test | -0.74 [-1.50, -0.04] excess Sharpe minus that of the funds held at the frozen exposure (locked) | Tier C: all three falsifiers fired; criteria 3, 4, 5 and 6 missed, 8 and 9 not shown. | faded after the first sample |
| `search_intraday` | Strategy search, minutes to a few days: 46 ideas in funds and liquid stocks | exploratory | One small candidate: IN42, buy the S&P 500 fund for three days when 8 of 9 sector funds are under their 10-day mean in an uptrend: 3.5% a year at 9%… | Screened, in-sample; no tier. IN42 is a small candidate; IN24 and IN28 are the known reversal signal | a simpler rule does as well |

Considered and never tested: Negative index serial dependence (indexing, derivative and leveraged-ETF hedgin… (`idea_a1`: reject); IBS thresholds, RSI(2), trend filter and exit rules (`idea_a4`: reserve); Fade country ETF moves that only copy the US day (`idea_t24`: reserve); Condition the reversal on volatility or liquidity (VIX) (`idea_a3`: reject); Replication on international index ETFs and foreign indexes (`idea_a5`: reject); ETF cross-section reversal and multi-day drawdown dip buying (`idea_a7`: reject); Cross-market lead-lag (US leads other countries) (`idea_x4_21`: reject).

### Stock reversal

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `resid_reversal_sp500` | Weekly reversal of single-stock moves, S&P 500 | research record | -0.49 [-1.29, 0.15] Sharpe above T-bills | loses; audit advice: retire | costs take it |
| `reversal_lowturn` | Industry-relative one-month reversal among quietly traded S&P 500 stocks, earnings days t… | pre-registered test | -0.00 [-0.00, 0.00] locked mean monthly book return minus the equal weight of the same quiet stocks, 10 bp | Tier C, falsified. Falsifier 2 (book not above the quiet stocks at double cost) met by 0.003 points a month;… | no edge before costs |

Considered and never tested: Short-term composite, factor momentum, industry-relative reversal (`idea_w4_10`: reject).

### Pairs and relative value

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `pairs_coint` | Pairs trading, pairs picked by a statistics test | research record | 0.03 [-0.32, 0.39] Sharpe above T-bills | no edge; audit advice: hold | needed a price nobody could trade at |
| `pairs_distance` | Pairs trading, pairs picked by closest price paths | research record | -0.89 [-1.36, -0.53] Sharpe above T-bills | loses; audit advice: retire | costs take it |
| `pairs_vecm` | Cointegrated stock pairs with error correction, repaired version of a 2025 master's thesis | pre-registered test | -0.66 [-1.23, -0.11] excess Sharpe (locked) | Tier C, did not pass | no edge before costs |
| `pairs_classic` | Classic pairs on hand-picked pairs (rolling hedge ratio) | removed early, no record | Sharpe -0.04 with 5 round trips in 20 years: the combined entry gate almost never opens. First published figure; no corrected record exists because p… | Replaced by pairs with discovery on 13 Dec 2026; kept in the config for comparison | chosen with hindsight |
| `etf_basket_arbitrage` | ETF against its fitted constituent basket (XLK, XLE) | removed early, no record | No result was recorded. Removed the same day in release 0.7.0; the reason is written nowhere. | Removed on 13 Dec 2026 without a recorded result | not a failure (measurement or open) |
| `pairs_range` | Stock pairs with an economic tie, in ranges and outside them, with the companies that dis… | pre-registered test | -1.56 [-2.45, -0.64] excess Sharpe, industry pairs, grid average, net, 2017-2021 | Tier C, did not pass; both routes to a locked read closed | no edge before costs |
| `ca_pref_sisters` | Holding of each issuer the preferred share that is cheapest against its sisters | exploratory | Lead over the sisters +1.50 points a year (error 0.63) at 0.41% a change, +2.29 before costs, +0.72 at twice the spread, +0.15 (error 0.56) at the ha… | Screened, no tier. None of the four drop lines fired, the hard fill only by 0.15 points, which is luck. Recom… | data or market access missing |

### Swing, breakout and pullback setups

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `pullback_stocks_st` | Buy leading S&P 500 stocks on a dip, rest in SPY | research record | -0.16 [-0.52, 0.20] information ratio against SPY | trails benchmark; audit advice: retire | the return is the benchmark's |
| `qm_breakout` | Buy strong stocks breaking out of a pause | research record | -0.33 [-0.80, 0.08] Sharpe above T-bills | loses; audit advice: retire | no edge before costs |
| `qm_episodic_pivot` | Buy after a big price jump on heavy trading | research record | -0.21 [-0.70, 0.26] Sharpe above T-bills | loses; audit advice: retire | needed a price nobody could trade at |
| `qm_parabolic_short` | Short a stock after a very steep rise | research record | -0.06 [-0.50, 0.33] Sharpe above T-bills | loses; audit advice: retire | needed a price nobody could trade at |
| `swing_ndx100` | Swing trades in strong Nasdaq-100 stocks after a jump | research record | -1.04 [-1.49, -0.64] information ratio against QQQ | trails benchmark; audit advice: retire | no edge before costs |
| `swing_sp500` | Swing trades in strong S&P 500 stocks after a jump | research record | -0.57 [-1.07, -0.18] information ratio against SPY | trails benchmark; audit advice: retire | no edge before costs |
| `crypto_engine` | Crypto, part three: chart patterns, price levels and the chart engine on coins, with the… | pre-registered test | -23.70 bp in 20 hours of the engine's best fifth of the coins in a range against their size class, 4-hour bars, after 10 bp and the half-spread a side, 2022-2024 | Exploratory, no tier. No price test passes, all six falsifiers met; no book, no rule, the locked years stay u… | no edge before costs |
| `chart_patterns` | Chart patterns by rule, networks that read charts, and an engine that forecasts forming p… | pre-registered test | 0.00 [-0.01, 0.01] tight base, the most frequent pattern, against a random stock of the same liquidity third over 10 sessions, 2017-2021, before costs | No test on later prices passes; eight of nine falsifiers met. Not met is 'patterns cannot be seen coming', wh… | no edge before costs |
| `first_pullback_and_opening_momentum` | Long-term index pullback and opening intraday momentum (removed after an hour) | removed early, no record | No result was recorded. pullback_indices_lt, open_us_momentum, open_eu_momentum and the intraday_momentum mode were removed in release 0.7.1, about 5… | Removed on 13 Dec 2026 without a recorded result | not a failure (measurement or open) |
| `crypto_engine2_stage1` | Chart engine, second version, stage 1: does it recognise what a chart reader would accept | exploratory | 69.00 [65.00, 73.00] % of 470 fresh calls clean to a strict reader (first version: 29) | Exploratory, recognition only. Fewer than half of the kinds reach the target, so a stage 2 would cover nine a… | not a failure (measurement or open) |
| `crypto_engine2_context` | Chart engine, second version: does a pattern go on in the direction of the impulse before… | exploratory | 0.60 [-1.70, 2.90] points more often in the impulse's direction than after the same impulse and a pause without a pattern, 4-hour bars | Exploratory, descriptive, nothing frozen. The general claim is not shown; the downward half is a hint from on… | a simpler rule does as well |
| `crypto_engine2` | Chart engine, second version, stage 2: a reading aid. Is the pattern there, does what sur… | pre-registered test | 2.80 [-0.70, 6.30] points more often in the direction of a strong, loud impulse than after the same impulse and a pause without a pattern, 4-hour bars (D1) | Exploratory, no tier. Reading aid without a direction: the engine may describe, it shows no arrow and no perc… | the sample cannot decide |

### Sector-relative stock rules

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `sector_rel_high_leaders` | Stocks near their 52-week high within their sector | research record | 0.75 [0.21, 1.42] Sharpe above T-bills | trails benchmark; audit advice: retire | the return is the benchmark's |
| `sector_rel_resid_mom` | Stocks that beat their own sector over the past year | research record | 0.82 [0.36, 1.41] Sharpe above T-bills | trails benchmark; audit advice: retire | the return is the benchmark's |
| `sector_rel_reversal_conditioned` | Buy laggards, sell leaders, in selected stocks only | research record | 0.04 [-0.38, 0.40] Sharpe above T-bills | trails benchmark; audit advice: retire | no edge before costs |
| `sector_rel_reversal_event` | Buy stocks that fall far behind their sector, hedged | research record | -0.31 [-0.85, 0.21] Sharpe above T-bills | loses; audit advice: retire | no edge before costs |
| `sector_rel_reversal_monthly` | Monthly: buy sector laggards, sell sector leaders | research record | -0.27 [-0.81, 0.26] Sharpe above T-bills | loses; audit advice: retire | no edge before costs |
| `sector_rel_resid_mom_d1` | Rerun of sector_rel_resid_mom on data with the dead names | pre-registered test | -0.56 [-1.11, -0.01] points a year, mean net return with the dead names minus without | Open by the reading rule: unchanged under by_reason_v1 and strict_v1 (lower beyond chance, below the size the… | not a failure (measurement or open) |
| `sector_rel_high_leaders_d1` | Rerun of sector_rel_high_leaders on data with the dead names | pre-registered test | -0.96 [-1.61, -0.32] points a year, mean net return with the dead names minus without | Open by the reading rule: unchanged under by_reason_v1 (lower beyond chance, just under the size the plan cal… | not a failure (measurement or open) |
| `sector_rel_resid_mom_d2` | Rerun of sector_rel_resid_mom on the bought prices with the companies that vanished | pre-registered test | -0.94 [-1.98, 0.10] points a year, 2001-03-02 to 2017-02-01, all companies less the old data | Stands, by a hair short of weaker. That missing companies flattered it is not refuted. No better than all mem… | the return is the benchmark's |
| `sector_rel_high_leaders_d2` | Rerun of sector_rel_high_leaders on the bought prices with the companies that vanished | pre-registered test | 0.92 [-0.60, 2.48] points a year, 2001-03-02 to 2017-01-03, all companies less the old data | Stands; that missing companies flattered it is refuted for 2001 to 2016 (their own effect +0.9, -0.5 to 2.2),… | the return is the benchmark's |

### Opening range breakout (intraday)

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `open_eu_orb` | Opening range breakout, DAX | research record | 0.51 [-0.10, 1.14] Sharpe above T-bills | no edge; audit advice: hold | costs take it |
| `open_us_orb` | Opening range breakout, Nasdaq 100 fund (QQQ) | research record | -0.28 [-1.10, 0.56] Sharpe above T-bills | loses; audit advice: retire | costs take it |
| `orb_dax_futures` | Opening range breakout, DAX at futures costs | research record | 0.49 [-0.10, 1.09] Sharpe above T-bills | no edge; audit advice: hold | rests on a data or cost assumption |
| `orb_in_play` | Opening-range breakout on the Nasdaq-100 members busiest at the open, long and flat, gone… | pre-registered test | 2.30 [-0.40, 5.20] net excess return a year, locked, percent | Tier C (cap B). Criteria missed: 2, 3, 4, 5, 6, 7, 8; 9 not shown. No falsifier fired on the locked period. | rests on a data or cost assumption |
| `x_dax_opening_range_cost` | DAX opening range: cost break-even (review team C) | exploratory | Gross 4.0 bp a trade (about 5.5 points), cost takes 29%, break-even 4.3 points a round trip; round trip about 1.2 points (FDAX), 1.3 (FDXM), 1.8 (FDX… | not tradable on present evidence | costs take it |

### Sessions: overnight, last half hour, intraday momentum

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `intraday_band` | Noise-band intraday trend on SPY and QQQ, long and flat, gone by the close | pre-registered test | 0.03 [-0.01, 0.09] excess return a year minus that of the funds held at the same average exposure (locked) | Tier C: none of the three locked falsifiers fired, but criteria 2, 3, 4, 6 and 7 missed, 8 not shown, 9 not c… | the sample cannot decide |
| `band_stocks` | Noise-band intraday trend on Nasdaq-100 stocks, slots to the strongest signals, long and… | pre-registered test | -25.60 [-35.20, -16.00] net excess return a year minus that of the members held at the same average exposure (locked), percent | Tier C (cap B). Criteria missed: 2, 3, 4, 5, 6, 7, 8; 9 not shown. Two falsifiers fired on the locked period… | costs take it |
| `night_day` | Nasdaq-100 momentum winners held only overnight (night or session, chosen in development) | pre-registered test | -11.20 [-36.50, 13.80] night only minus the same names held all day, locked, points of return a year | Tier C (cap B). Criteria missed: 2, 3, 4, 7; 6 and 9 not shown. No falsifier fired on the locked period; not… | a simpler rule does as well |
| `x_overnight_only` | Holding only overnight (review team F) | exploratory | 2010-2021, gross a year overnight/intraday: SPY 10.0%/5.4%, QQQ 14.2%/6.6%, IWM 14.6%/-0.3%. Net Sharpe at 2 bp a side: SPY -0.06, QQQ 0.30, IWM 0.30… | no research line | costs take it |
| `x_intraday_momentum_us` | Intraday momentum on SPY and QQQ (last half hour) (review team F) | exploratory | First half hour signal: SPY -0.6 bp a trade gross, QQQ +0.7 bp; net Sharpe -1.21 and -0.56. Rest-of-day signal: 1.0 and 1.7 bp gross (t 1.2 and 1.6). | nothing | no edge before costs |
| `x_dax_last_half_hour` | DAX last-half-hour momentum (review team F) | exploratory | Rest-of-day signal: 2.6 bp gross (t 4.8). Net Sharpe filled one minute later: 0.83 [0.10, 1.55] at 1.5 points, 0.51 without 2020, -0.07 at 3 points;… | at most one pre-registered test, only if the owner will trade futures | costs take it |
| `ef_gap_auction` | Orders in the opening auction against an overnight move, closed in the closing auction | pre-registered test | -13.40 [-24.70, -2.20] lead of both legs over like stocks after cost, bp a day (95% interval) | AGAINST by the frozen plan; Tier C. All five conditions for a read missed. Excludes a lead above about 5 bp b… | no edge before costs |
| `mo_semis_close` | Semiconductor shares into the close on days when the triple semiconductor funds had to tr… | exploratory | -0.10 [-4.70, 4.50] size slope, bp for an average order, before costs | Gate closed: two of four conditions fixed before the run were missed, both because of the size slope. The run… | a simpler rule does as well |
| `ma_band_true_cost` | What the desk's cost assumption did to rules on the four largest index funds, and the noi… | exploratory | 0.35 [-0.92, 1.35] Sharpe ratio of the band before costs since May 2024 (95% interval) | No verdict changes. A break at publication is suggested, not shown (a true ratio of 1.2 gives so poor a stret… | faded after the first sample |
| `ef_close_limit` | Count: does a limit order in the closing auction catch the push of those who must trade t… | exploratory | 0.50 per cent of fills at a limit of 1% in which at least half of the fall came in the auction itself (113 of 21,310) | The order cannot tell a push from a fall before the close. Closed before any return; the source's finding its… | needed a price nobody could trade at |
| `mo_results_auction_short` | Shares down on bad results with heavy trading before the open, sold short in the opening… | exploratory | 26.50 [-2.50, 55.50] lead over like shares after 7 bp of cost, every day counted once, bp | Stopped: the bar was missed. It is not shown that heavy trading adds anything. The NYSE cannot be judged from… | the sample cannot decide |
| `mo_results_auction_short_later` | Bad results sold short in the opening auction, on the years 2022 to 2026 that nobody had… | pre-registered test | -30.30 [-53.70, -6.90] lead over like shares after cost and deduction in the read, every case the same weight, bp (95% interval) | AGAINST by the frozen plan; Tier C. The rule does not carry over to 2022 to 2026, and the account lost money.… | no edge before costs |
| `ef_halt_reopen` | Count: how often does the exchange pause a falling share for five minutes, and could a ru… | exploratory | 49.00 days with a pause after a fall, 2016 to 2021 without February to April 2020 (101 pauses; 300 on 100 days were asked for) | Not decidable in large and middle-sized shares, now or with the later years. Closed before any return. | the sample cannot decide |
| `mo_minutes_ground` | The dollar's day by the minute: do the hours around reference rates and interest booking… | exploratory | 1.40 [0.20, 2.60] best of six legs, basket of four in 2014, 2016, 2018, 2021, bp a day before cost (range 95%); cost 1.0 | Dropped as a strategy of its own: the one leg left brings about 2% a year. It went into mo_day_timetable, hel… | costs take it |
| `mo_day_timetable` | A timetable of fixed hours: share indices abroad sold by day, euro and franc sold before… | pre-registered test | -4.90 [-16.00, 6.20] return above three-month bills after cost in the read, % a year (range 95%, from the swing of 12.7% over five years) | AGAINST by the frozen plan; Tier C. The timetable is closed on 2001 to 2021, also in smaller bundles. Of its… | no edge before costs |
| `ef_large_day_kind` | After a large day in a currency, an index abroad or oil: does the way the day was made te… | exploratory | 0.06 [-0.03, 0.15] move turned round by the next evening, all large days, in usual days of the market (range 95%); a large day is 2.7 of them; before cost | Ended by its own line at the third look. The joint guess of six borrowed directions is closed. Whether the ma… | no edge before costs |

Considered and never tested: Overnight versus intraday part of the reversal (overnight drift) (`idea_a2`: reject); Trade the last 30 minutes in the direction of the day (`idea_t15`: reject); End-of-day momentum from hedging and leveraged-ETF rebalancing flows (`idea_w2_11`: reject); Buy at the close, sell at the open (index ETFs, or a stock long-short) (`idea_t16`: reject); Day-end reversal, closing-order imbalance, last half hour (`idea_a6`: reject).

### Calendar and flow effects

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `loser_eom` | Short momentum losers against SPY before month-end | pre-registered test | -0.11 [-0.82, 0.65] excess Sharpe (locked) | Tier C; criteria missed: 2, 3, 4, 5, 6, 7, 8; falsifier 2 met (negative at double cost) | costs take it |
| `stockbond_flow` | Trading ahead of 60/40 rebalancing flows | pre-registered test | -0.05 [-1.13, 0.95] excess Sharpe (locked) | Tier C; criteria missed: 2, 3, 4, 5, 7; falsifiers 2 and 3 met, and the locked-period ruling | costs take it |
| `tsy_eom` | Long Treasuries over the last sessions of the month | pre-registered test | 0.44 [-0.15, 1.04] excess Sharpe (locked) | Tier C; criteria missed: 6; falsifier 1 met, falsifiers 2 and 3 not met (tier program alone gives B) | rests on a data or cost assumption |
| `season_sectors` | Cyclical sectors in winter, defensive sectors in summer | pre-registered test | -0.06 [-0.27, 0.16] excess Sharpe minus the all-year mix's (locked) | Tier C (capped at B: not blind). Criteria 3, 4 and 6 missed (alpha t 1.89 against the mix; deflated Sharpe 0.… | faded after the first sample |
| `same_month_stocks` | Stocks that did well in the same calendar month of past years | pre-registered test | -0.00 [-0.02, 0.01] monthly rank correlation of the same-month signal with the next month's return (development) | Tier C, falsified in development, all three registered falsifiers met. The premium existed on long history an… | faded after the first sample |
| `x_turn_of_month` | Turn of the month (review team F) | exploratory | SPY 2010-2021: 8.0 bp a day against 5.5 on other days, t of difference 0.5, net Sharpe 0.47; buy and hold 0.88. | closed; no research line | no edge before costs |
| `x_fomc_days` | FOMC day and the night before it (review team F) | exploratory | SPY 2010-2021: FOMC day 15.9 bp against 5.6 other days (t 1.0, net Sharpe 0.32); with press conference 31.1 against 5.5 (t 2.0, net Sharpe 0.58). FOM… | closed; too rare to prove | the sample cannot decide |
| `x_macro_release_days` | Jobs report and CPI days (review team F) | exploratory | SPY 2010-2021: jobs day 12.0 bp against 5.6 other days (t 0.7, net Sharpe 0.27); CPI day -1.8 against 6.3 (t -1.0, net Sharpe -0.21). | nothing | no edge before costs |
| `x_weekday_effects` | Day-of-week effects (review team F) | exploratory | No weekday stands out. | nothing; closed | no edge before costs |
| `x_option_expiry_week` | Option-expiry week (review team F) | exploratory | SPY 2010-2021: 3.1 bp a day against 6.8 on other days, t of difference -0.9, net Sharpe 0.18; buy and hold 0.88. | nothing; closed | no edge before costs |
| `search_events` | Strategy search, events and calendar: 60 ideas on single stocks and funds | exploratory | Two candidates. ev20: 12.2% a year, Sharpe 1.05, largest loss 13% in 2009 to 2021 (TLT held 4.5%, 23%); 0.4 to 0.8 after counting looks, about half o… | Screened, in-sample; no tier. ev20 and ev25 are candidates for a pre-registered test; both are parts of the p… | chosen with hindsight |
| `ca_club_coins` | Holding a football club's coin over the two days before its match | exploratory | 1,781 matches in 179 weeks. Net of 5 bp a side and the measured half-spread +0.75% a case (error 0.41 by weeks, one-sided p 0.033); 2021 +2.77%, 2022… | Screened, no tier. Passed the two conditions written beforehand, thinly, and fell in the attack: the gain bel… | the return is the benchmark's |
| `ef_expiry_friday` | Bitcoin after the weekly option expiry, every Friday from 08:05 to 09:30 UTC | exploratory | 9.66 [-7.80, 27.20] look D in 2024, mean a Friday before costs, bp (range 95%); 11 were asked | Not met: the calendar form is closed. What was measured in 2024 is no larger than the cost, and a few single… | costs take it |
| `ma_week_a_year_ago` | Shares that fell in the same week a year ago, bought and sold at the close, held five ses… | exploratory | -7.60 [-15.60, 0.40] lead over like shares in five sessions before costs, bp, both spans together | Dropped, all five conditions fixed before the look missed. Not of the size once seen; half of that size is ex… | chosen with hindsight |
| `cr_funding_minute` | Coin perpetuals in the minutes in which shorts pay a large funding rate: hold through the… | exploratory | 86.00 [79.00, 94.00] share of the payment that the price gives back between 5 minutes before and 1 minute after, percent (range 5 to 95%) | Dropped, both forms. Form 1 missed five of six rules fixed beforehand: the price gives back too much to pay t… | costs take it |
| `ca_pay_day` | High dividend shares held for the one day on which the dividend is paid out and reinvested | exploratory | -0.40 [-12.80, 12.10] lead over like shares on the pay day after costs, bp a case (range 5 to 95%, errors by day) | Dropped: all six rules fixed beforehand were missed. For this group more than 12 bp after cost (15 with days… | no edge before costs |
| `ef_gotobi_fix_later` | The dollar before the Tokyo fixing on the days on which Japanese importers pay: the uncha… | pre-registered test | 5.67 [2.80, 8.50] move on payment days less other days in 2015 to 2021, 3:00 to 9:55, bp a trade (range 95%) | HELD ON THE LATER YEARS by the frozen plan; the sources had read 2015 to 2020, so not proven. It did not last… | faded after the first sample |
| `ef_gotobi_fix_now` | The dollar before the Tokyo fixing on Japanese payment days, 2022 to October 2026: first… | pre-registered test | 44 of 199 asked days of 2023 have no price, 10 would have been allowed. 2022, 2024, 2025 and 2026 passed every check; the clock of the files is right… | No word, neither for nor against the rule. The plan is ended by its own terms; a new plan needs a new freeze… | data or market access missing |
| `ef_gotobi_fix` | Does the dollar rise against the yen into the Tokyo fixing on the days on which Japanese… | exploratory | 5.50 [2.90, 8.10] move on payment days less other days, 3:00 to 9:55, bp a trade (range 95%); 3.0 were asked | Worth one check on 2015 to 2021, no more. A part for a mixture, not a strategy that beats the market: the sou… | faded after the first sample |
| `ef_gotobi_fix_now2` | The dollar before the Tokyo fixing on Japanese payment days since 2022: the unchanged rul… | pre-registered test | 1.15 [-3.00, 5.30] move on payment days less other days, 3:00 to 9:55, bp a trade (range 95%) | WEAKER by the frozen plan: no depot, no other form. Nearly all of the gain is gone since 2022. That it is dea… | faded after the first sample |
| `ca_paper_life` | The life of a 25-dollar paper: buy a new preferred share or small bond before the index f… | exploratory | 0.32 [-0.12, 0.76] lead over older papers in % a case, close of session 1 to the index day, before cost; range of two errors | Workshop on half of the papers, exploratory, no tier. Selling to the index funds is closed: by the line writt… | costs take it |

Considered and never tested: Long equity index ETF around month-end (and the settlement-clock variant) (`idea_t07`: reject); Cross-sectional same-calendar-month seasonality across asset classes and countr… (`idea_t20`: reserve); Short duration before note/bond auctions, long after (`idea_t10`: reject); Rank S&P 500 stocks by their return in the same calendar month in past years (`idea_t19`: reject); (extra) End-of-month return predicts next month's S&P 500 (flow reversal) (`idea_a18`: reserve); Equities November-April, bills May-October (`idea_t17`: reject); Long SPY from the close before a scheduled FOMC day to the announcement (`idea_t11`: reject); Hold equity (and/or duration) on scheduled macro news days (`idea_t12`: reject); January, day-of-week, dividend month (`idea_t21`: reject); Long large caps in the week of the monthly option expiry (incl. triple witching… (`idea_t14`: reject); Hold the market on the day before exchange holidays (`idea_t18`: reject); Hold equities in even weeks of the FOMC cycle (`idea_t13`: reject); Market-wide dividend-payment price pressure (something extra) (`idea_w4_14`: reject).

### VIX timing rules and overlays

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `vix_spike_spy` | Buy the S&P 500 after a VIX spike | research record | 0.06 [-0.22, 0.53] Sharpe above T-bills | trails benchmark; audit advice: retire | the sample cannot decide |
| `vix_term_regime` | S&P 500 or cash, by the VIX term structure | research record | 0.93 [0.45, 1.38] Sharpe above T-bills | not proven; audit advice: retire | faded after the first sample |
| `vix_vrp_spy` | S&P 500 or cash, by the volatility premium | research record | 0.39 [0.02, 0.90] Sharpe above T-bills | trails benchmark; audit advice: retire | the return is the benchmark's |
| `dual_momentum_etf__ov_o1` | VIX term structure (VIX over VIX3M) overlay on dual_momentum_etf | research record | -0.06 [-0.36, 0.20] difference in Sharpe against the unchanged strategy | trails benchmark; audit advice: retire | a simpler rule does as well |
| `dual_momentum_etf__ov_o2` | VIX percentile overlay on dual_momentum_etf | research record | -0.01 [-0.19, 0.16] difference in Sharpe against the unchanged strategy | trails benchmark; audit advice: retire | a simpler rule does as well |
| `dual_momentum_etf__ov_o3` | volatility targeting overlay on dual_momentum_etf | research record | 0.02 [-0.19, 0.20] difference in Sharpe against the unchanged strategy | no edge; audit advice: retire | a simpler rule does as well |
| `meanrev_etf_opt__ov_o1` | VIX term structure (VIX over VIX3M) overlay on meanrev_etf_opt | research record | -0.22 [-0.62, 0.14] difference in Sharpe against the unchanged strategy | trails benchmark; audit advice: retire | a simpler rule does as well |
| `meanrev_etf_opt__ov_o2` | VIX percentile overlay on meanrev_etf_opt | research record | -0.03 [-0.20, 0.16] difference in Sharpe against the unchanged strategy | trails benchmark; audit advice: retire | a simpler rule does as well |
| `meanrev_etf_opt__ov_o3` | volatility targeting overlay on meanrev_etf_opt | research record | -0.04 [-0.13, 0.08] difference in Sharpe against the unchanged strategy | trails benchmark; audit advice: retire | a simpler rule does as well |
| `mom_rot_ndx100__ov_o1` | VIX term structure (VIX over VIX3M) overlay on mom_rot_ndx100 | research record | -0.09 [-0.30, 0.13] difference in Sharpe against the unchanged strategy | trails benchmark; audit advice: retire | a simpler rule does as well |
| `mom_rot_ndx100__ov_o2` | VIX percentile overlay on mom_rot_ndx100 | research record | 0.02 [-0.14, 0.18] difference in Sharpe against the unchanged strategy | no edge; audit advice: retire | a simpler rule does as well |
| `mom_rot_ndx100__ov_o3` | volatility targeting overlay on mom_rot_ndx100 | research record | 0.01 [-0.14, 0.16] difference in Sharpe against the unchanged strategy | no edge; audit advice: retire | a simpler rule does as well |
| `mom_rot_sectors__ov_o1` | VIX term structure (VIX over VIX3M) overlay on mom_rot_sectors | research record | -0.07 [-0.33, 0.19] difference in Sharpe against the unchanged strategy | trails benchmark; audit advice: retire | a simpler rule does as well |
| `mom_rot_sectors__ov_o2` | VIX percentile overlay on mom_rot_sectors | research record | -0.03 [-0.17, 0.10] difference in Sharpe against the unchanged strategy | trails benchmark; audit advice: retire | a simpler rule does as well |
| `mom_rot_sectors__ov_o3` | volatility targeting overlay on mom_rot_sectors | research record | -0.03 [-0.16, 0.07] difference in Sharpe against the unchanged strategy | trails benchmark; audit advice: retire | a simpler rule does as well |
| `mom_rot_sp500__ov_o1` | VIX term structure (VIX over VIX3M) overlay on mom_rot_sp500 | research record | -0.13 [-0.42, 0.12] difference in Sharpe against the unchanged strategy | trails benchmark; audit advice: retire | a simpler rule does as well |
| `mom_rot_sp500__ov_o2` | VIX percentile overlay on mom_rot_sp500 | research record | -0.06 [-0.20, 0.07] difference in Sharpe against the unchanged strategy | trails benchmark; audit advice: retire | a simpler rule does as well |
| `mom_rot_sp500__ov_o3` | volatility targeting overlay on mom_rot_sp500 | research record | -0.05 [-0.14, 0.05] difference in Sharpe against the unchanged strategy | trails benchmark; audit advice: retire | a simpler rule does as well |
| `portfolio_core__ov_o1` | VIX term structure (VIX over VIX3M) overlay on portfolio_core | research record | -0.19 [-0.51, 0.11] difference in Sharpe against the unchanged strategy | trails benchmark; audit advice: retire | a simpler rule does as well |
| `portfolio_core__ov_o2` | VIX percentile overlay on portfolio_core | research record | -0.03 [-0.18, 0.13] difference in Sharpe against the unchanged strategy | trails benchmark; audit advice: retire | a simpler rule does as well |
| `portfolio_core__ov_o3` | volatility targeting overlay on portfolio_core | research record | -0.01 [-0.07, 0.05] difference in Sharpe against the unchanged strategy | trails benchmark; audit advice: retire | a simpler rule does as well |

### Volatility premium (option selling, VIX roll)

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `x_buy_write_funds` | Option selling: buy-write funds and put-write and buy-write indices (review team E, E2) | exploratory | E (funds): excess Sharpe PBP 0.32 (-0.10 to 0.83) against SPY 0.58, alpha -2.8% a year (t -1.7); XYLD 0.62 (0.02 to 1.41) against SPY 0.94, alpha -3.… | not worth it as a source of alpha; no pre-registered test proposed | the return is the benchmark's |
| `x_iron_condor_index` | Defined-risk option selling: iron condor index (review team E2) | exploratory | 2007-12-28 to 2021: gross Sharpe -0.08 (-0.55 to 0.42), after haircut -0.21, max loss -20% (equal-beta blend -8%), beta 0.15, alpha -2.2% a year (t -… | not worth it; no pre-registered test proposed | no edge before costs |
| `x_protective_put_index` | Buying protective puts (PPUT index) (review team E2) | exploratory | Gross Sharpe 0.65 (0.19 to 1.09), after haircut 0.63, against SPY 0.58; beta 0.65; alpha +1.6% a year (t 0.7); alpha 2018-21 +5.0% (t 1.0); alpha 201… | no hidden winner | the return is the benchmark's |
| `x_variance_risk_premium` | Implied minus realised variance over time (review team E) | exploratory | VIX squared minus next-21-day realised variance: 116 variance points in 1993-2007 (t 6.9), 83 in 2013-2017 (t 4.1), 0.1 in 2018-2021 (t 0.0); the med… | supports not pursuing option selling for alpha | faded after the first sample |
| `x_vix_roll_futures` | VIX futures roll (short volatility) (review team E, E2) | exploratory | E (VIXY, conditional): net Sharpe 0.74 (0.22 to 1.29), gross 0.80, double cost 0.67, alpha +0.25% a year (t 0.4), 2018-2021 0.38, max loss -4.2%, wor… | not worth it, more firmly on real contracts; no pre-registered test proposed | the return is the benchmark's |
| `x_coin_variance` | Selling 30-day variance on Bitcoin and Ether | exploratory | Implied volatility above later realised by 10.3 points on Bitcoin and 6.8 on Ether. Sharpe before costs 1.11 and 0.35; after 2.5 points of cost 0.64… | Screened, no tier. Dropped; the premium is real and mostly eaten by costs, the tail is large | costs take it |
| `x_coin_straddle` | Selling 30-day straddles on Bitcoin and Ether at a measured cost, hedged daily with the p… | exploratory | With the volatility at the money 2.7 and 2.6 points below the index: both 0.83 (t 1.8), Bitcoin 1.13 (t 2.4), Ether 0.43. With 3.8 and 5.5 points 0.3… | Screened, no tier. Missed its own bar (0.8 with t above 2) on t; 2025 and 2026 left closed | the sample cannot decide |
| `coin_options` | Selling hedged straddles on SOL, XRP, BNB and on Bitcoin, Ether at the volatility sellers… | pre-registered test | 0.02 [-1.39, 2.19] Sharpe ratio of the small-coin book, after costs | Small coins not shown, Bitcoin and Ether against. The premium was gone in 2025 and 2026 and small coins paid… | faded after the first sample |

Considered and never tested: Short-volatility carry with VIX ETPs, filtered by term structure (and VRP) (`idea_w2_01`: reserve); Term-structure spread: short front-month vs long mid-term VIX exposure (`idea_w2_03`: reserve); Timed long volatility as a hedge or diversifier (`idea_w2_02`: reject); Option-writing ETFs as a way to get the variance premium (`idea_x4_16`: reject); Free options-implied timing signals (SKEW, put-call, VIX9D/VIX, VVIX) (`idea_w2_15`: reject); Variance risk premium as a predictor of equity returns (SPY in/out) (`idea_w2_04`: reject); Shorting both sides of leveraged/inverse ETF pairs (decay harvest) (`idea_w2_12`: reject); Dealer gamma and dark-pool indices (SqueezeMetrics GEX, DIX) (`idea_w2_16`: reject).

### Risk rules: stops, volatility sizing, leverage

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `risk_layer` | One fixed set of risk rules on seven strategies (volatility sizing, trailing stop, less e… | pre-registered test | -0.04 [-0.24, 0.19] change of excess Sharpe (locked) | Tier C, falsified (falsifier 2 met: negative abroad); not recommended for any live book | a simpler rule does as well |
| `turning_point_lev` | Turning-point leverage on the index (more after calm rising months, less after falling on… | pre-registered test | 1.60 [-1.40, 5.00] compound growth minus constant leverage at equal exposure, SPY development, points a year | Pre-registered loss claim falsified (5 of 10 series, 6 needed; sign test p 0.12, 0.05 needed). Growth undecid… | the sample cannot decide |
| `line_high_beta` | Research line: strategies with a market beta above 1 (index leverage and a Nasdaq-100 lea… | evidence stage, no backtest | Published: constant 2x on the S&P 500 1928-2015 returned 13.7% a year against 9.1% with a largest loss of -98.8% and a lower Sharpe ratio (0.27 again… | Panel verdict of 23 Dec 2026, waiting for the owner: three proposals (P0 Nasdaq-100 at a constant 1.3 times a… | not a failure (measurement or open) |
| `x_core_leverage_drawdown` | Leverage on the core book: drawdown simulation (review team D) | exploratory | P(drawdown over 20% / 30%): estimated Sharpe 0.86: 21% / 2%; halved 0.43: 34% / 6%; halved at 1.5x: 79% / 34%; halved at 2x: 94% / 67%; SPY estimated… | drawdown is what rules leverage out | the loss in the tail rules it out |

Considered and never tested: Volatility-managed / volatility-targeted equity exposure (market only) (`idea_w2_05`: reject); Credit and macro regime filters for equity exposure (EBP, HYG trend, yield curv… (`idea_w2_08`: reject); Timing between strategies; meta-portfolio drawdown stops (`idea_w2_10`: reject); Long-dated deep in-the-money index calls in place of a leveraged fund (`idea_hr_index_calls`: parked as a holding…).

### Diversified premia books

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `multi_premium` | Six frozen premium sleeves in one book | pre-registered test | 0.78 [0.19, 1.42] excess Sharpe (locked) | Tier C; criteria missed: 3 (adds something) and, under ruling C23, 6; neither falsifier met. RESULT.md states… | passed |
| `rb_core` | Inverse-volatility core of stocks, Treasuries, gold, commodities | pre-registered test | 0.65 [0.03, 1.32] excess Sharpe (locked) | Tier C; criteria missed: 3, 4; falsifier 1 met (not above 60/40 in both older samples); criteria alone give T… | the return is the benchmark's |
| `tech_energy_barbell` | Technology and energy, 50/50, reset once a year | pre-registered test | 0.10 [-0.27, 0.52] excess Sharpe minus SPY's (locked) | Tier C (capped at B: not blind). Criteria 2, 3 and 4 missed (interval includes zero; alpha t 0.54 against SPY… | chosen with hindsight |
| `ndx_gold_mix` | Nasdaq-100 and gold, 50/50, reset once a year, plain and at 1.3 times | pre-registered test | 0.13 [-0.27, 0.53] excess Sharpe minus QQQ's (locked) | Tier B (capped at B: not blind), unproven. Criterion 3 missed (alpha t 1.52 against QQQ, needed 2.0); 9 not s… | passed |

### Combining strategies

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `portfolio_core` | Core book: momentum and ETF reversal (inverse volatility) | research record | 0.99 [0.49, 1.53] Sharpe above T-bills | not proven; audit advice: improve | the return is the benchmark's |
| `portfolio_multi` | Strategy book: momentum, reversal, DAX and pairs | research record | 1.15 [0.62, 1.68] Sharpe above T-bills | not proven; audit advice: retire | chosen with hindsight |
| `line_high_return` | Research line: high-return strategies beyond a leveraged index fund (second round of the… | evidence stage, no backtest | No engine with evidence of a high return was found other than holding more of the market. No live stacked fund beat its index (PIMCO StocksPLUS 10.70… | Panel verdict of 23 Dec 2026, waiting for the owner: one combined book (leaders board 30% to 40%, index fund,… | not a failure (measurement or open) |
| `line_strategy_search` | Research line: open search for strategies, about 300 ideas screened in-sample in nine are… | evidence stage, no backtest | Few ideas survived their first looks: the filtered momentum book, the Treasury calendar (ev20), newsy months (ev25), the breadth washout (IN42), a sm… | A catalogue and a draft of 26 Dec 2026, waiting for the owner; nothing is pre-registered or live | not a failure (measurement or open) |
| `audit_combinations` | Nine rule-based combinations of the existing strategies (audit, team 1A) | exploratory | Six live books, equal capital: Sharpe 0.81 (0.28 to 1.42) in 2011-21 and 0.64 (-0.11 to 1.45) in 2022-26. All 23 streams, inverse volatility: 0.52 an… | No combination is demonstrably better; combining cuts drawdowns because it cuts exposure | the return is the benchmark's |
| `x_core_vs_naive_blends` | Core book against index and T-bill blends (review team D) | exploratory | Sharpe 0.99 [0.44, 1.54] (2010-21), 0.53 (2022-26), 0.86 (2010-26). Sharpe difference 2010-21: SPY and bills +0.03 [-0.36, 0.39], QQQ and bills -0.14… | not distinguishable from naive books; smaller drawdown | the return is the benchmark's |
| `x_core_hedged_residual` | Core book with market beta hedged out (review team D) | exploratory | SPY-hedged residual Sharpe 0.38 [-0.13, 0.88] (2010-21), 0.36 [-0.49, 1.21] (2022-26), 0.41 [-0.02, 0.85] (2010-26). Beta to SPY 0.65; SPY explains 6… | no edge shown; the portfolio layer is still the most sensible place to work | the sample cannot decide |
| `x_independent_bets` | How many independent bets the books hold (review team D) | exploratory | Three core parts hold 1.9 bets, five single paper books 2.2 (average daily correlation 0.55), ten broader streams 5.8 (0.18). On the worst 5% of SPY… | count momentum once | not a failure (measurement or open) |
| `x_rebuilt_books` | Rebuilt fixed-rule books chosen on data to 2021 (review team D) | exploratory | Chosen book (core plus 4 December streams, risk parity): Sharpe 1.64 (2010-21), 0.49 (2022-26), 1.23 (2010-26), max drawdown -4%, beta 0.06, 0.21 in… | no better return per unit of risk shown; equal weight by family, no target, no leverage | chosen with hindsight |
| `x_core_plus_one_stream` | Core book plus one extra stream (review team D) | exploratory | Sharpe gain 2010-21: crypto +1.01 [0.43, 1.58], muni funds +0.20, Treasury month-end +0.18, trend -0.15; in 2022-26 all four lie between -0.06 and +0… | volatility and drawdown fall; a better return per unit of risk is not shown | the sample cannot decide |
| `search_portfolio` | Strategy search, from records to a book: gates, sleeves, weights and the first portfolio… | exploratory | The filter lost nothing in return and cut the largest loss from 84% to 68% on published winners since 1928 (t 2.0 at equal exposure), with no gain on… | Screened, in-sample; no tier. Portfolio A is a draft for the owner, not live, not pre-registered; no expected… | chosen with hindsight |

Considered and never tested: Stacked book (index exposure through futures or a 2x fund, the freed capital in… (`idea_hr_stacked_book`: parked by all six p…).

### Long and short premia across assets

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `xs_premia` | Market-neutral value, momentum and yield on 40 ETFs | pre-registered test | -0.42 [-1.19, 0.50] excess Sharpe (locked) | Tier C; criteria missed: 2, 3, 4, 5, 6, 7, 8; falsifier 2 met (negative development mean), falsifier 1 not met | no edge before costs |
| `x_futures_premia_check` | Value, momentum and yield on futures (desk record quoted by the scan) (review team G, E) | exploratory | G: Sharpe 0.38, 0.15 at double cost, 1990 to March 2024. E: the same replication faded to 0.12 after October 2012. | G: fund futures trend plus carry, expect a diversifier. E: futures carry worth a test only after buying data,… | not a failure (measurement or open) |
| `coin_premia` | American and Korean demand between coins (Coinbase, Upbit), and spot against perpetual en… | pre-registered test | 1.07 [-0.19, 2.35] Sharpe ratio of the America book on the locked years, after costs and funding | America: not shown by a narrow margin, and the signal faded: rank correlation with the next five days 0.070 i… | passed |
| `coin_america_fade` | What faded in the book on American coin demand | exploratory | Rank correlation with the next five days by year 2021 to 2024. Price gap 0.046, 0.002, 0.017, 0.004 (all 0.015, t 1.9). Volume share 0.054, 0.024, 0.… | Exploratory, no tier. Shown: the volume share ranked coins to 2024. Not shown: that it still does, that the p… | faded after the first sample |
| `coin_america_market_filter` | Less long in a falling market, less short in a rising one, on the book of American coin d… | exploratory | 2021 to 2024 after 5 bp, main form (EMA 20/200, 4% band, half size): 24.4% a year with a largest loss of 21.9% against 20.2% and 9.4% unchanged; Shar… | Exploratory, no tier. NO USE by the reading fixed beforehand: no form beats the unchanged book for its risk,… | a simpler rule does as well |
| `cr_fall_goes_on` | Shorting a coin after a deep fall, against five coins like it | pre-registered test | 0.74 [-0.13, 1.68] Sharpe ratio of the main form on 2022 to 2024 after costs (90% interval of the mean over the deviation) | Stopped in development: one of seven conditions fixed beforehand failed, 2024 alone above zero. Refutes the s… | the sample cannot decide |
| `cr_new_perp_short` | Shorting a coin in the week after its first perpetual, against the ten most traded coins | pre-registered test | 0.05 [-1.37, 1.47] Sharpe ratio of the account in the read, after costs (95% interval); the claim itself is +0.14% a case, 95% interval -5.3 to +5.5% | NOT SHOWN by the frozen plan; Tier C. More than 5.0% a case before costs is excluded, the 3.9% assumed is unl… | the sample cannot decide |
| `ca_shared_owners` | Map - coins that share their owners, and whether losses elsewhere could push a coin | exploratory | 0.60 rank correlation of the links of one month with those of the next, size and age of the coins taken out (0.20 asked; no return) | The map is real, the rule was not tested. By a bill the push is smaller than the cost, so the planned check o… | costs take it |
| `ef_deposit_rank` | Do coins fall behind in the week after many holders have sent them to an exchange? | exploratory | -0.05 [-0.52, 0.42] mean week after cost on the 162 new weeks, % of the account (range 95%) | Dead by lines fixed before the load, closed for good. An effect of the size seen on the old weeks is excluded… | no edge before costs |
| `ca_position_changes` | Goods futures whose price rose although funds sold, against those that fell although fund… | exploratory | 0.23 ratio after all cost on the seven years of the check (error 0.38; 0.4 was asked); recounted blind 0.25 | First check missed, closed. It is not shown that positions hold anything beyond last week's price; whether th… | no edge before costs |
| `ef_linked_coins` | A coin that rose alone falls back, a coin that rose with the coins of the same owners doe… | exploratory | 0.19 yearly ratio after all cost on the eight quarters left alone (0.7 was asked); recounted blind 0.46 | Word of the plan: CIRCLE HINTED, MONEY MISSED. Two of five lines missed, both on money, in two programs. Whet… | costs take it |

Considered and never tested: Country-only composite (value + momentum + yield, 19 country ETFs) (`idea_x1_04`: reject).

### Carry

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `x_fx_carry` | Currency carry (G10 rates and currency funds) (review team E) | exploratory | G10 3 long 3 short on reference rates: Sharpe 0.35 (-0.08 to 0.79) from 2002-07, 0.18 from 2010. Six currency ETFs, 2 against 2: -0.28, alpha t -2.7. | not worth it | the sample cannot decide |
| `x_treasury_curve_carry` | Treasury curve carry: hold IEF only when the curve slopes up (review team E) | exploratory | IEF when the curve is upward: Sharpe 0.52, against 0.56 for holding IEF. | not worth it | the return is the benchmark's |
| `x_futures_eight_signals` | Eight published signals on 57 futures held together: carry, momentum, basis momentum, ske… | exploratory | Half and half 1.10 net in 2000 to 2012 and 0.42 (t 1.2) in 2013 to 2021. The seven neutral signals 0.71 and 0.00, before costs 0.93 and 0.28; trend 0… | Screened, no tier. Dropped; the premia between markets faded, trend is what is left | faded after the first sample |
| `x_coin_venues` | Funding between Binance and Bybit, long the cheaper perpetual and short the dearer | exploratory | Entry at 30%, 7 days: Sharpe 4.0 and 4.0% a year on the money, 10.8% in 2021, 0.7%, 0.5% and 4.1% after. At double costs 1.5. Lower entry thresholds… | Screened, no tier. Shelved; nearly nothing in calm years, below T-bills on the margin in three of four years | faded after the first sample |
| `ma_pool_house` | Holding the pool that takes the other side of all traders on a coin exchange, short the c… | exploratory | 6.30 points a year above T-bills in 2024 after costs and 3 points for total loss, middle reading of the bill with exact fees (no interval; 3.3 without a pay-out that ended in August 2024) | Closed at the bill, no curve. The bill for 2024 passed the line of 4 points fixed before (6.3), so the plan o… | faded after the first sample |
| `ca_staked_hedge` | Own a coin that pays for being locked, sell its perpetual: what is left of the reward? | exploratory | 0.48 [0.16, 0.80] points of funding lost for each point of reward, between coins, before cost | Missed by lines fixed before each look; exploratory, no tier. Closed as a steady, fully paid holding of two d… | costs take it |

Considered and never tested: Carry (slope) plus trend on Treasury duration (IEF/TLT versus bills) (`idea_t04`: reserve); Currency carry and dollar carry through ETFs (`idea_t05`: reject); Commodity term-structure carry, and roll-optimised ETFs (`idea_t06`: reject).

### Stock selection on fundamentals and published signals

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `eq_composite` | Composite of ten stock signal families, long only | pre-registered test | 0.23 [-0.54, 1.04] excess Sharpe (locked) | Tier C; criteria missed: 2, 3, 4, 5, 7, 8 (6 not counted); falsifiers 1 and 2 met, falsifier 3 not met | no edge before costs |
| `earn_reaction` | Earnings-reaction book, the strongest price reactions to earnings on heavy volume, bought… | pre-registered test | -0.04 [-0.07, -0.00] mean return a year minus the equal-weight baseline, locked, 15 bp a side | Tier C. Criteria failed: 3 (alpha t -0.45), 4 (deflated Sharpe 0.51), 5 (locked 0.01 against 0.75) and 7; 9 n… | faded after the first sample |
| `line_smallcap_quality` | Research line: small-cap quality, long-only | evidence stage, no backtest | Published long-only small-cap quality earned 0% to 1.9% a year net over its benchmark in sample (1963-2012); a fair forward figure is 0% to 1%. The b… | Group verdict, accepted by the owner on 22 Dec 2026 (no further research into this area for now): no return t… | the sample cannot decide |
| `x_factor_theme_quality` | Factor theme: Quality (review team G) | exploratory | 2005-2021, gross: Long-short Sharpe 0.62 (t 2.5); long leg minus market Sharpe 0.65 (t 2.7), +1.6% a year. chart_factor_themes.csv: long-leg alpha 2.… | hypothesis for new data, not a finding; small-cap quality ranked to fund next | the sample cannot decide |
| `x_factor_themes_other` | Twelve other published factor themes after publication (review team G) | exploratory | 2005-2021, gross, long leg minus market, Sharpe (t; t of the long leg's alpha): accruals 0.48 (t 2.0; alpha t 1.3); seasonality 0.45 (t 1.9; alpha t… | none stood out on long leg minus market; low risk and profitability show a long-leg alpha t above 3 | the sample cannot decide |
| `x_published_single_signals` | Single published stock signals after 2005 (review team G) | exploratory | OSAP value-weighted deciles: median long-short Sharpe 0.118; median top decile trailed the market (Sharpe -0.04); 5 of 176 beat it with t of 2 or mor… | about what chance gives (OSAP top deciles) | faded after the first sample |
| `short_term_mix` | Four short-term signals in one score (reversal, industry momentum, seasonality, low own r… | pre-registered test | -0.00 [-0.01, 0.00] locked mean monthly book return minus the equal weight of all eligible stocks, 10 bp | Tier C, falsified. Falsifier 2 (book not above the equal weight at double cost) met; falsifier 1 (rank correl… | no edge before costs |
| `pre_announce` | Stocks due to report earnings where trading bunches around reports, held for the month | pre-registered test | -0.04 [-0.09, 0.03] mean return a year minus the equal-weight baseline, locked, 15 bp a side | Tier C. Falsifiers 2 and 3 met, 1 and 4 not. Criteria failed: 2, 3 (alpha t -2.06), 4 (deflated Sharpe 0.38)… | a simpler rule does as well |
| `earn_react_intraday` | Earnings-reaction book bought during the day after the reaction instead of at its close | pre-registered test | 0.00 [-0.00, 0.00] difference in net return per event against the closing fill, locked, grid average | Tier C. No falsifier fired; criteria failed: 2, 3, 4, 5 and 7; 6, 8 and 9 not shown. | the sample cannot decide |
| `search_us_stocks` | Strategy search, US stock selection: 42 ideas, weekly to monthly books of 10 to 50 names | exploratory | One candidate for lower risk, none for return: US23 c (cash profit among calm small companies) made 20.9% a year against 15.8% for the equal weight,… | Screened, in-sample; no tier. One candidate for lower risk (US23 c); nothing to pre-register: five years dete… | chosen with hindsight |
| `earn_reaction_d1` | Rerun of earn_reaction on the checked panel, reused tickers cut | pre-registered test | 0.75 [-0.59, 2.15] points a year, mean net return on the checked panel minus on the old data | Unchanged under every delisting table. Still trails equal weight and SPY. The reused-ticker fault is negligib… | not a failure (measurement or open) |
| `pre_announce_d1` | Rerun of pre_announce on the checked panel, reused tickers cut | pre-registered test | 0.82 [0.23, 1.63] points a year, one-year cell, reused tickers cut minus not cut | Unchanged in the headline cell; the average of both cells is open (better or unchanged by delisting table, wi… | not a failure (measurement or open) |
| `ef_results_fall_short` | Short sale of stocks down a tenth on bad results, with a waiting order | exploratory | 31.10 [-3.60, 65.80] return a signal after 7 bp of cost, a signal not filled counts as zero, bp | Dropped: three of six conditions fixed before the run were missed (31 a signal against 50, 21 by day against… | needed a price nobody could trade at |
| `ef_deal_pins` | Takeover targets recognised from price and volume alone, held to the payment | exploratory | 0.42 [-0.03, 0.87] form A, gain a month over T-bills after costs on the whole account, % | Not dropped, not shown: all five conditions fixed before the run were met, the Sharpe ratio of 0.75 asked for… | the sample cannot decide |
| `ml_signal_crowd` | Published US stock signals joined into one book, each counted from the year after its pap… | exploratory | Before costs, 2005 to 2021: 1.7% a year at 2.4% swing, Sharpe ratio 0.73 (a day later 0.62; 95% range with blocks of six months 0.02 to 1.22), 0.79 a… | Screened, no tier. Closed at the first gate by a table fixed before the figures. Form A was rebuilt by a seco… | costs take it |
| `ca_merit_map` | Map - on which ground do simple rules that ranked well in one year rank well in later yea… | exploratory | 0.30 rank link between the order of nine grounds in 1991-2005 and in 2006-2021 (0.5 needed) | No order of grounds, no direction. We could not tell the grounds apart; that is not proof that they are alike… | the sample cannot decide |
| `ma_insider_picture` | Everything officers and directors do with their own shares, read together as one score | exploratory | 3.60 points a year before cost, bought less sold over like shares, learning half (error 0.9); recounted blind 3.7; freed of market and swing 4.4 (error 1.1) | Ends by the words written beforehand: no account (4.4 of 6.4 points needed; bought side 1.5 of 4.7), and pric… | costs take it |

Considered and never tested: Country value or long-term reversal alone (CAPE, 5-year losers) (`idea_x4_03`: reject); Long-term reversal across industries (`idea_x4_04`: reject); Global small value and profitability through ETFs (`idea_x4_09`: reserve); Quality-screened small caps (S&P 600 against Russell 2000) (`idea_x4_10`: reserve); Low risk within countries or sectors through minimum-volatility ETFs (`idea_x4_11`: reject); Equal weight against cap weight (`idea_x4_12`: reject); ETF form (equal mix of factor ETFs, optionally hedged) (`idea_x2_03`: reject); Betting against beta / defensive equity in ETF form (`idea_w2_14`: reject); Earnings-announcement premium (`idea_w4_02`: reject); Post-earnings-announcement drift in large caps (`idea_w4_01`: reject); Composite long, market hedged (`idea_x2_02`: reject); Buy the premia in a wrapper (funds or ETFs) (`idea_x1_03`: reject); Spin-offs, splits, special dividends, dividend month, ex-dividend (`idea_w4_08`: reject); Dividend and dividend-growth strategies (`idea_x4_13`: reject); Filing-text change ("Lazy prices") and 13F copying (`idea_w4_11`: reject); Insider purchases (Form 4) (`idea_w4_05`: needs data); Index additions, deletions, reconstitution flows (`idea_w4_06`: reject); Short interest (`idea_w4_09`: reject); Customer-supplier and cross-stock lead-lag (`idea_w4_12`: reject); Quality, payout and momentum in large US stocks (reserve file) (`idea_quality_payout_mom`: reserve); Earnings-reaction book in small US stocks (`idea_hr_earnings_small`: book parked by the…).

### Closed-end funds and event trades

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `muni_cef_january` | January rebound of municipal closed-end funds | pre-registered test | 0.48 [-0.67, 1.54] excess Sharpe (locked) | Tier C; criteria missed: 5 (8 not shown); falsifiers 1 and 2 met, falsifier 3 not met | faded after the first sample |
| `line_cef_discounts` | Research line: closed-end fund discounts | evidence stage, no backtest | Published, gross and hedged: 0.65% a month at discounts of 10-15%, 2.12% at 25-30% (1985-2001); 14.9% a year for a long-short sort (1984-2011). No te… | Group verdict, accepted by the owner on 22 Dec 2026 (no further research into this area for now): park behind… | data or market access missing |

Considered and never tested: Merger arbitrage, closed-end fund discounts, SPACs (`idea_w4_07`: reserve).

### Credit, income and other premia

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `ma_gmx_follow` | Following each month the 50 accounts with the best record on GMX, a few minutes later at… | pre-registered test | -28.60 [-45.60, -11.50] lead over the book's usual positions in the read, per cent of the account a year after costs (95% interval, whole weeks) | AGAINST by the frozen plan; Tier C. A true lead of zero or more is ruled out. Shown is that following does no… | no edge before costs |
| `cr_low_bid` | Resting buy orders 15% under the price on 25 coin perpetuals drawn by lot, filled only in… | exploratory | 3.25 [1.74, 4.66] mean net gain per event in 2023 and 2024, percent, on five-minute bars and if the orders were served (range 5 to 95%); 2021 and 2022 4.30 (2.62 to 5.81) | All three lines fixed beforehand held in both halves; the first is carried by 2021. Trades went through the p… | faded after the first sample |
| `cr_low_bid_later` | Low standing buy orders for a coin crash, on the years 2025 and 2026 that nobody had read | pre-registered test | -1.73 [-8.59, -1.71] mean net gain per event in the read, percent (5 to 95%; rests on two joined units and says little) | AGAINST by the frozen plan, both forms, with and without October 2025; Tier C. The rebound within four hours… | no edge before costs |

Considered and never tested: Commodity producer shares against the commodity (GDX/GLD, XLE/oil) (`idea_x4_19`: reject); Emerging-market sovereign bonds in US dollars (EMB, PCY) (`idea_x4_07`: reserve); Short-duration and low-risk credit, including AAA CLOs (`idea_x4_06`: reject); Currency and commodity value through ETFs (`idea_x4_22`: reject); Catastrophe bond ETF (ticker ILS) (`idea_x4_17`: reserve); Fallen angels (ANGL, FALN) (`idea_x4_05`: reserve); Time gold (GLD) with real yields or the dollar (`idea_t25`: reject); Preferred stock (PFF, PFXF) (`idea_x4_14`: reject); Timing credit spreads or credit factors (`idea_x4_08`: reject); Reversion of ETF premiums and discounts (`idea_x4_20`: reject); Convertibles and convertible arbitrage by ETF (`idea_x4_15`: reject); Tax-exempt municipal spread (`idea_x4_18`: reject); ETF flow pressure and reversal (`idea_w2_13`: reject).

### Machine learning

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `learned_weights` | Learned weights on five of the dashboard's price metrics, against their equal-weight mix | pre-registered test | 0.98 mean rank correlation of the least-shrunk learned forecast with the equal-weight composite (stop above 0.9) | Stopped at the first falsifier: registered outcome "learning changes nothing". No tier (no return path). The… | not a failure (measurement or open) |
| `learned_weights_v2` | Learned weights on five price metrics, signs learned from the data (second version) | pre-registered test | -0.00 [-0.07, 0.07] locked mean monthly rank correlation, learned minus equal-weight mix | Tier C. Falsifiers 2 (locked difference and own correlation not positive), 3 (nothing after momentum) and 4 (… | no edge before costs |
| `crypto_models` | Crypto, part two: learned models that rank coins, a search for signals nobody named, and… | pre-registered test | 7.60 [2.40, 13.00] bp a day of the trees' long-only book over the coins of the same size class, 24 hours, after 10 bp and the half-spread a side, 2022-2024 | Exploratory, no tier. Three passes at 24 hours relative to the class, none with the owner's measure; no propo… | costs take it |
| `x_rs_short_models` | Learned models (trees, a large network, a transformer on half-hour bars) on smaller compa… | exploratory | 0.01 [-0.00, 0.03] weekly rank correlation of the volatility-neutral forecast, network M2 (the best of the four learned models), 2019-2021 | All six falsifiers met. Exploratory, no tier. By the plan the line of learned models on this universe is clos… | no edge before costs |
| `path_shape` | A small learned model on the shape of the past year's price path | pre-registered test | 0.01 [-0.03, 0.04] locked mean monthly rank correlation, learned minus 12-1 momentum | Tier C. Falsifier 4 (abroad) met, by a hair over the whole period; the stop (1) and the locked falsifiers 2 a… | no edge before costs |
| `trend_factor` | Trend factor on moving averages of 3 to 1,000 days among S&P 500 members | pre-registered test | -0.01 [-0.03, 0.01] locked mean monthly rank correlation of the forecast | Tier C. Falsifiers 1, 2 and 3 met, 4 and 5 not. Criteria failed: 2, 3, 4; 6, 8, 9 not shown. Confirmatory p 0… | no edge before costs |
| `crypto_engine2_models` | Chart engine, second version, model stage: does a neural network see patterns better than… | pre-registered test | -37.70 [-44.50, -31.00] points of agreement with the owner's eye, network less checklist, 220 charts of his second round (R1) | Exploratory, no tier. The checklist stays the recogniser; the network names nothing by itself. R5 and R6 (ear… | a simpler rule does as well |
| `ml_coin_week_rank` | Coins ranked a week ahead by three learners, long the best fifth and short the worst on p… | pre-registered test | 1.38 [0.47, 2.37] Sharpe ratio, main form, net, 2022 to 2024 | SUSPECT by the frozen plan (four of nine hurdles missed); without the error check, and by a second person's f… | a simpler rule does as well |
| `ml_coin_week_rank_v2` | Coins ranked a week ahead, long and short with fixed, fully paid stakes: the one read of… | pre-registered test | 1.63 [0.33, 2.94] Sharpe ratio of the fully paid book on the locked years, net | CONFIRMED by the frozen plan, Tier C, a thin yes: the form made money after costs in years it had not seen. N… | passed |
| `ml_coin_week_rank_unranked` | The confirmed coin rule's eight signals on Binance perpetuals on the days when the rule l… | pre-registered test | -0.61 [-1.98, 0.81] Sharpe ratio, net, fully paid, 2022 to 2024 | STOPPED by the frozen plan (more than zero was asked, with and without 2022). The loss is within chance (t -1… | no edge before costs |
| `cr_patient_orders` | Measurement: what a patient order costs on coin perpetuals, and whether the day-ahead ran… | exploratory | 4.51 [4.05, 4.95] cost of a trade in all, bp, one hour at the best price, cautious queue, USD 1,000 (range 5 to 95%); gate 4.3 | Gate not met, narrowly: 4.5 against 4.3, the range holds the gate. No book, cr_patient_day_rank closed with i… | costs take it |
| `cr_usdc_day_rank` | First look: the day-ahead ranking of coins on the 35 most traded perpetuals, at the cost… | exploratory | 35.00 [21.30, 48.80] best less worst fifth, bp a day before trading costs, funding counted, 2022 to 2024 (95% range) | The look holds as a description of 2022 to 2024, not as a forecast. The skeptic expects about 15 bp in 2025 a… | the sample cannot decide |
| `ef_people_teacher` | Can a machine taught by the people on one exchange read from public Binance series how ma… | exploratory | 0.23 [0.08, 0.37] rank correlation of the read with the true state after the returns of 1, 7 and 28 days, on coins left out (0.5 asked) | Dead by the lines fixed before the fit; the second line alone is missed by less than one error. No price was… | a simpler rule does as well |

Considered and never tested: Machine-learning composites of published signals (`idea_w4_13`: reject); Learned weights on the dashboard's price and volume metrics (ridge towards equa… (`idea_hr_learned_weights`: tested on 23 Dec 20…).

### Method: the bar, power, evidence strength

| Id | What | Kind | Headline | Verdict | Main reason |
|---|---|---|---|---|---|
| `bench_calibration` | Calibration of the Tier A bar on simulated strategies (team 2A) | exploratory | Complete Tier A without the overfitting-probability gate: no edge 0 of 3,000 (95% interval 0.00 to 0.13%), market exposure without alpha 4 of 3,000 (… | The bar does not pass noise; it rejects most true effects of the size the ideas list expects | not a failure (measurement or open) |
| `x_records_power_and_multiplicity` | How long to prove the best records, and how many trials they must survive (review team A) | exploratory | Years to prove alpha at the estimate: reversal 27, DAX 16, core 36, multi 18, ndx100 71, sp500 77, sectors reversal 73, VIX regime 199. Twelve months… | none is proven; continuing is a judgement | the sample cannot decide |
| `x_paper_stop_rules` | Simulated stop and promotion rules for paper books (review team A) | exploratory | No-alpha book: stopped 28% of the time within 3 years, promoted 4% within 10. Good book (alpha ratio 0.5): wrongly stopped 10% within 3 years, promot… | proposed rules; continuing is a judgement, not a result | the sample cannot decide |
| `x_bar_power_simulation` | Can the pass bar detect a modest edge (synthetic simulation) (review team B) | exploratory | Tier A pass rate at true Sharpe 0.5/0.6/0.7: 11%/21%/34% uncorrelated, 4%/10%/20% with 0.6 market correlation (upper bounds); no edge 0.0%, market ex… | the bar is not calibrated for true Sharpe 0.5-0.7 | not a failure (measurement or open) |
| `x_alpha_by_strategy_group` | Where alpha sits: stock-level, ETF or futures, and combined books (review team B) | exploratory | Stock level (n 15): 3 with alpha above zero, median -0.4% a year, 0 with t 1.5 or more. ETF, index, futures (n 14): 7, +0.4%, 2 (both DAX breakout).… | the better corner is ETF or portfolio level, long-only, low turnover, mainly from cheap premia | not a failure (measurement or open) |
| `x_expected_programme_passes` | Expected passes of the December programme if its priors were true (review team H) | exploratory | Expected Tier A count among the 12 ranked ideas at most 0.51 (0.30 with 10 years); chance of zero passes 59% (74%). | the programme could not have told a good research direction from a bad one | not a failure (measurement or open) |
| `x_effort_audit` | Where the desk's effort went (review team H) | exploratory | Of 350 non-merge commits: testing ideas 49%, infrastructure, data and dashboard 27%, method and corrections 14%, paper 3%, generated 7%. | the balance is defensible; nothing was spent on survivorship-free data | not a failure (measurement or open) |
| `x_cost_check` | Quoted half-spreads against the desk's cost assumptions (exploratory measurement) | exploratory | 2.36 median quoted half-spread of the S&P 500 / Nasdaq-100 draw, all times, bp a side | Most assumptions are conservative or about right; 2 bp for intraday single stocks is too low for S&P 500 name… | not a failure (measurement or open) |
| `x_r2_check` | Rule R2 (split repair) checked against the checked US panel (exploratory data check) | exploratory | 0.08 largest direct effect on a headline, points of return a year | No verdict of the six tests (learned_weights_v2, ath_trend, path_shape, reversal_lowturn, slope_rank, trend_f… | not a failure (measurement or open) |
| `search_literature` | Strategy search, literature: 45 published ideas read, five screened | exploratory | No candidate. No second key beats the plain trend filter: each keeps the money invested longer, earns a little more and loses more in falls (abroad 1… | Screened, in-sample; no tier. No candidate; LT01 to LT45 stay as a ranked list | a simpler rule does as well |
| `reruns_wave2` | Reruns on better data, wave 2: two sector rules with the dead names, and the reused-ticke… | pre-registered test | Both sector rules open (-0.6 and -1.0 points a year under the main delisting table, flattered under flat_30). earn_reaction unchanged, fault 0.02 poi… | No tier change. Open point 11 is measured: small for earn_reaction, above the stated 0.5 points for pre_annou… | not a failure (measurement or open) |
| `ml_setting_persistence` | Does choosing a rule's look-back from past data beat holding all look-backs at once | pre-registered test | -0.05 [-0.11, 0.01] Sharpe ratio, yearly choice minus average of all settings, net, mean over groups held alone | Take the average, inside a group of markets: a gain of 0.05 Sharpe or more from choosing is ruled out on aver… | a simpler rule does as well |
| `cr_forced_map` | Measurement: can the prices at which borrowed coin positions are closed by force be estim… | exploratory | -0.04 open interest gone in the hour, % of open contracts, thick bands less equal hours (t -1.4; needed +0.08 and t 3) | The map is a drawing of past prices. Stopped before any look at returns; both claims, a move going on through… | a simpler rule does as well |
| `ml_door_lot` | Twelve rejected ideas drawn by lot, one look each | exploratory | One pass of twelve, not marked as found on the same years; a second fell when its hedge had to pay for its trades. Leads a year after costs: the stro… | Exploratory, no tier. One pass means "no sign that the door is too narrow" by the words fixed before the draw… | not a failure (measurement or open) |
| `cr_weekend_twins` | Measurement: are the weekend gaps of currencies and gold traded against a dollar coin lar… | exploratory | 3.00 pairs of twelve whose upper fifth of weekend gaps exceeds twice the round trip (needed 4) | Dead at the bill, narrowly and only at the ordinary fee. Stopped before any look at returns; whether the gaps… | costs take it |
| `ma_fund_kinds` | Which kinds of strategy have beaten their plain substitute as US-listed funds run with re… | exploratory | -1.20 points a year, plain average of the leads of 29 kinds on the narrow menu (-1.6 on the wide one; no interval computed) | No kind passes the rule fixed before the run; stopped there. A lead of 2 points or more on the worse menu is… | a simpler rule does as well |
| `ml_wall_list` | Count: behind which walls that keep large money out does a gain lie that a private accoun… | exploratory | 0.00 walls of eighteen that pass the line with the data at hand | No card for a test. Three of the walls need something only the owner can give: an account and a file for Hong… | data or market access missing |
| `cr_whose_hours` | Measurement: does it last from week to week in whose hours a coin makes its gains, and ar… | exploratory | 15.00 place of American hours among 24 eight-hour windows by how well the split lasts to the next week, 2021 and 2022 (needed 6 or better) | Stopped before any look at returns. No sign that American hours mark a group of their own; connected parts of… | a simpler rule does as well |
| `ca_own_record` | What did our rules that held have in common before we knew? 59 rules of the desk, traits… | exploratory | -0.08 [-0.29, 0.17] rank link between a score of five traits on the idea card and the t of the later lead (0 nothing, 1 perfect) | No guide from the idea card, and none from the way of working. The first figure is a hint by the words fixed… | the sample cannot decide |
<!-- /KB -->
