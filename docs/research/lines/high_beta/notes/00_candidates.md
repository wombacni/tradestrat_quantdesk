# High-beta line: candidate list for the research agents and the panel (23 Dec 2026)

Written by the lead before any research. Nothing here has been run. No performance number of a new rule may be
computed at this stage (`docs/research/lines/BRIEF.md`).

## The owner's request (23 Dec 2026, in chat, paraphrased closely)

- Several strategies with a **market beta above 1**. Return from extra exposure is accepted and named as such.
- Strategies that capture momentum "or similar". Sophisticated, in depth, not the rules thousands of people run.
  Research papers where needed.
- In addition: an altered version of the current momentum strategy, a **model portfolio of high-momentum
  candidates**, best from the Nasdaq-100 (or the largest 100 to 200 S&P 500 stocks), with monitoring across the
  members to spot outperformers, several time frames, and possibly the technical metrics the dashboard already
  computes (sector radar: beta-adjusted own move over 5, 21, 63, 252 sessions in units of the stock's own residual
  volatility, relative volume, volatility state, distance to 50- and 200-day average, position in the 52-week range).
- A risk framework comes later, as separate work. For now the task is the return-seeking side.

## What the desk already knows (do not repeat it; say what is different)

- `mom_rot_ndx100`: top-N Nasdaq-100 momentum. Eight signals compared (12-1, 6-1, 3-1, 52-week high, residual,
  volatility-adjusted, frog in the pan, composite), top 5 to 30, equal and inverse-volatility weights, trend filter,
  volatility target capped at 1x. Information ratio against QQQ 0.42 [-0.08, 0.93]; beta 1.31; drawdown -45%;
  alpha against QQQ plus the momentum factor 4.2% a year, t 0.86. Differences between signals were inside noise.
- `tech_momentum`: three time frames that must agree, on large US stocks. Tier C, falsified: below plain momentum
  in the locked years (-0.25, interval below zero) and in five other countries.
- `swing_ndx100`, `swing_sp500`: stop-order entries on index leaders. Retired, information ratio -1.04 and -0.57.
- Drawdown rules, five attempts: they lower drawdowns by lowering exposure; only the filter on the whole index
  protected; the volatility target (capped at 1x) and VIX overlays did not improve the Sharpe ratio.
- Lessons 2, 3, 5, 7, 8 and 11 of `docs/research/KNOWLEDGE_BASE.md`: selection flatters, most "skill" was beta,
  the elaborate version has not beaten the simple one, stock data lacks delisted names, samples decide little,
  and for US stocks and ETFs at daily frequency no year is unseen.

## Candidates

Each is a hypothesis to be argued for and against. The panel may merge, change or reject them.

**C1. Nasdaq-100 leaders board (the owner's model portfolio).** A ranked candidate list of the point-in-time
Nasdaq-100 members, scored continuously (no AND gates) on the stock's own move against the index over several
horizons, each in units of its own residual volatility (the radar's measure), with hysteresis: a wider watch list,
a narrower held list, weekly monitoring, monthly or event-driven changes. Held names weighted by score and inverse
volatility. Different from `tech_momentum`: scores instead of gates, index-relative own moves instead of raw price
trend, no stock-level exit rules. Must beat plain 6-1 momentum with the same number of names.

**C2. Beta-targeted momentum.** A long-only winners book whose expected beta to QQQ is held at a target above 1
(for example 1.3) by adding QQQ exposure or margin when the winners are low-beta, and holding less when they are
high-beta. Reason: the beta of a winners portfolio varies with the market's past path (Grundy and Martin 2001;
Daniel and Moskowitz 2016): after a fall the winners are defensive names and the book misses the rebound, after a
long rise they are high-beta names and the book is most exposed at the top. Must beat the same book at constant
leverage with the same average beta, and QQQ levered to that beta.

**C3. Conditional leverage on the index.** QQQ (or SPY) exposure between 0 and 2 times, set by the index's own
trend and its volatility state: full leverage only in an uptrend with calm volatility, 1x otherwise, T-bills in a
confirmed downtrend. Reason: volatility clusters below the long moving average, so leverage costs most there
(Gayed and Bilello 2016), and volatility-managed exposure (Moreira and Muir 2017; disputed by Cederburg et al.
2020). The desk's earlier volatility target was capped at 1x and so could only cut exposure. Long index histories
exist (S&P 500 from 1928, Nasdaq-100 from 1985, other countries) and include 1929, 1987 and 2000 to 2002. Must beat
constant leverage with the same average exposure, on return and on the loss distribution. Includes the question of
the instrument for a German retail account: margin loan, UCITS leveraged fund with daily reset, micro futures.

**C4. Momentum when it is paid (state-conditional selection).** Hold concentrated winners only in states where
the literature says momentum is paid (after market gains: Cooper, Gutierrez and Hameed 2004; narrow momentum gap:
Huang 2022; calm markets: Wang and Xu 2015; high cross-sectional dispersion: Stivers and Sun 2010), and hold the
index otherwise. Always invested, beta at or above 1. Must beat always-on momentum and the index.

**C5. Day and night momentum.** Split each stock's past return into its overnight and its intraday part and rank
on the part that the literature says persists (Lou, Polk and Skouras 2019; Barardehi, Bogousslavsky and Muravyev,
on day and night signals). A formation signal that few retail systems use and that needs only open and close
prices. Must beat plain momentum with the same number of names.

**C6. Levered calm winners.** Reach a beta above 1 by leverage on winners with moderate risk, instead of by
holding high-beta, high-volatility winners. Reason: high-beta stocks are overpriced because constrained investors
buy them instead of using leverage (Frazzini and Pedersen 2014); momentum combined with low risk (Blitz and van
Vliet 2018). Must beat raw momentum at the same beta.

**C7. Breadth as the exposure dial.** Use the monitoring across the Nasdaq-100 members (share above their 50- and
200-day averages, share with a positive own move, new highs minus new lows, dispersion, average pairwise
correlation) to set index exposure between 0.5 and 2 times. Must beat the plain index trend rule of C3.

**C8. Earnings-backed momentum.** Winners whose run is confirmed by earnings news (Novy-Marx 2015; Chan,
Jegadeesh and Lakonishok 1996), measured by the return around the last earnings date. Needs earnings dates.

**C9. Volume-conditioned momentum.** Momentum life cycle: low-turnover winners continue longer, high-turnover
winners are late (Lee and Swaminathan 2000); short-term momentum in high-turnover stocks (Medhat and Schmeling
2022, `idea_b17`, reserve). Uses the radar's relative volume.

## Corrections after the research notes (lead, same day)

The four notes in this folder (`literature_leverage.md`, `literature_signals.md`, `literature_conditional.md`,
`data_access.md`) changed the candidates before the panel saw them:

- **C3.** The published "2x above the 200-day average" rule has a beta of 0.87, not above 1; only 3x reaches 1.30.
  Its figures carry no borrowing interest, no switching cost and no lag. Volatility management in real time does not
  raise the Sharpe ratio of the market (0.42 against 0.46; 0.48 to 0.51 against 0.46, not significant); thinner
  tails are well supported.
- **C4.** The sign for dispersion was wrong in the text above: high dispersion predicts a lower momentum premium.
  The state effects sit mainly in the loser leg; for winners the difference between states is small.
- **C5.** The rank variable is the past intraday (open to close) return, not the overnight return.
- **C1.** The 5- and 21-session own moves tend to reverse; only the long horizons are continuation signals. The
  radar measure is one-factor residual momentum, a known family (`resid_12_1` was one of the eight signals tested).
- **C7.** Breadth rests on practitioner anecdote; average correlation and dispersion failed published retests.
- **C2, C6.** The mechanisms are documented; no published test of the proposed construction exists for either.
- **Data.** Nasdaq-100 members with prices: 58 of 98 in 2007, 79 of 100 in 2011 with the delisted set, all from
  2018. No membership before February 2007. Index histories: S&P 500 from 1928, Nasdaq-100 from 1985, 46 non-US
  indices, mostly price indices. US leveraged funds cannot be bought by EU retail clients; UCITS 2x funds exist.

Out of reach on free data, named for completeness: stock replacement with long-dated call options (no option
history), signals from options or order flow, intraday rules beyond SPY and QQQ.
