# Panel round 1: the return-seeking portfolio manager (23 Dec 2026)

Nothing was run. Figures come from the notes in this folder; "mine" marks arithmetic on them.

## Votes

| | Vote | Reason | Change required |
|---|---|---|---|
| C1 Leaders board | ADVANCE-IF | It is what the owner asked for and extends the one book the desk calls tradable (beta 1.31). Evidence that the score beats 6-1 is weak. | Score on 126- and 252-session own moves only; 5 and 21 sessions shown, not scored. About 10 names. Claim: no worse than plain 6-1, less turnover. |
| C2 Beta-targeted | ADVANCE-IF | The only candidate with a stated beta above 1, not one drifting from about 0.9 to 1.4 (Daniel and Moskowitz). No published test; benefit unproven. | A layer on C1. Judged on beta control and rebounds, not Sharpe. Gross cap 1.6x. |
| C3 Conditional leverage | ADVANCE-IF | The only candidate with long, partly unread history (S&P 500 1928 to 1994). As written it goes to T-bills and lands near beta 0.87. | Floor at 1x: 2x in a calm uptrend, 1x otherwise. Cash state reported as a variant. |
| C4 State-conditional | REJECT | The effect sits in the losers; for winners it is small and not significant. | None. |
| C5 Day and night | ADVANCE-IF | The one signal few people run; clear sign, data from 2008. No large-cap size, nothing net. | One fixed definition, replicated on S&P 500 members first. |
| C6 Levered calm winners | PARK | Financing at T-bill plus 2.5% eats a modest large-cap low-beta premium. | Revisit with the risk framework. |
| C7 Breadth dial | PARK | Anecdote; two neighbouring measures failed retests. | Show breadth on the dashboard. No exposure rule. |
| C8 Earnings-backed | PARK | Drift in large stocks is reported gone since 2006. Dates unchecked. | Show the last earnings reaction on the board, unscored. |
| C9 Volume-conditioned | REJECT | The life-cycle form excluded Nasdaq stocks. The short-term form already waits as `idea_b17`. | None. |

## Ranking

**0. New candidate: the yardstick book, Nasdaq-100 at 1.3.** Mechanism: the equity premium on more exposure, less financing and variance drag. Source: Gayed and Bilello's constant-leverage rows (return rises, Sharpe falls from 0.30 to 0.27 at 2x); Peters puts optimal leverage near 1, so this is risk, not edge. Baseline: QQQ. Holds: about 70% plain Nasdaq-100 UCITS fund and 30% Amundi 2x (LQQ), rebalanced on a band. Every rule below is shown next to it; the owner holds it if they all fail.

**1. Leaders board at a stated beta (C1, then C2 on top).**
- Holds: 10 point-in-time Nasdaq-100 names from a 25-name watch list. Enter in the top 10, leave below rank 25. Weekly check, monthly changes, 15% cap a name. Then index fund, 2x fund or T-bills so that ex-ante beta is 1.3 (Welch's estimator).
- Must beat: plain 6-1, 10 names, equal weight; the same board at constant leverage with the same average beta; the yardstick.
- Drop the score if its Sharpe is below plain 6-1 in both development and locked years, or turnover is not lower. Drop the beta layer if realised 126-day beta leaves 1.15 to 1.45 in more than a quarter of windows, or if it trails the constant-leverage board in the rebounds of 2009, 2020 and 2023.
- Not blind. Members are complete only from 2018. Tier B at best.

**2. Trend-conditioned leverage on the index (C3).**
- Holds: two funds. 2x when the index is above its 200-day average and volatility is calm, 1x otherwise. About five switches a year. Gayed's rule betas are 0.43 per unit of leverage (0.54/1.25, 0.87/2, 1.30/3), so beta is about 1.43 on the S&P 500 (mine). On Alpaca paper QLD and QQQ stand in; they cannot be bought live.
- Must beat: constant leverage at the same average exposure, on growth and worst loss, at lag 1, with T-bill plus 2.5% on borrowed money and switching costs.
- Drop if growth and worst loss are no better than constant leverage in the unread years, or the gain disappears at neighbouring average lengths.
- The 1x floor takes the index drawdown in full. German tax on each switch must be costed.

**3. Intraday-formation momentum (C5), as a challenger.** Holds nothing yet. Rank on the past open-to-close return, 12-1, hold close to close. Must beat plain 12-1 with the same number of names. Drop if the top-minus-bottom quintile on S&P 500 members, 2008 to 2026, is not positive with t of 2.

## Where I expect to disagree most with the statistician

He will say that no stock-level candidate can show alpha, that nothing is blind, and that C1 and C2 should wait.

A Sharpe difference of 0.3 needs 87 years. A truly good rule reaches Tier A 16% of the time. Superiority over plain momentum on 100 names cannot be shown, so demanding it is a veto, not a standard.

The owner did not ask for alpha. He asked for a book with beta above 1 that he can run and watch. So I ask what the sample can answer. Does the book hold its beta? A one-year single-stock beta has an error near 0.18 (Welch); ten names give about 0.06 if errors were independent (mine), more in practice. A year of paper trading can measure that. Does hysteresis cut turnover? Is the rule worse than the simple one in both periods? `mom_div` was judged that way.

I concede the label: "Nasdaq-100 at beta 1.3, momentum tilt, alpha unproven". If the board does not match the yardstick after costs, he holds the yardstick.
