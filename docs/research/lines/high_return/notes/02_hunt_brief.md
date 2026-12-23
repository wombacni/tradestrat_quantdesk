# Strategy hunt: brief for the search agents (lead, 23 Dec 2026, third step of the day)

## Why this search exists

Two rounds of research and panel discussion ended in holdings and checks, not in trading strategies. The owner's
feedback, in his words as closely as paraphrase allows:

- He is disappointed: what was suggested are "not proper trading strategies". He had hoped that more research
  papers were analysed and that sophisticated or other ways to make money were suggested.
- Many strategies already seem to make money although they do not beat the market in their first test.
  **Strategies should not be dismissed after their first run if their underlying thinking still catches something
  good.** They may be improved, also with training (learned models).
- He also wants simple strategies tested, for example one he heard of: hold only the technology and the energy
  sector, 50/50, rebalanced once a year.
- He asked for other suggested strategies and for proper backtests of them, with the data retrieval they need, and
  the first results on the site.

So this search is **generative**. Your job is to bring back concrete trading strategies that are worth a backtest.
The backtest will judge them, not you and not a panel. Do not reject an idea because its edge is unproven, because
a similar rule failed once, or because the sample cannot prove it. Do say what is known, in one or two sentences,
and then specify the rule.

## What counts as a strategy here

A rule a single person can run with daily data: what is bought, when, how much, when it is sold. Long-only or long
and cash; leverage up to about 1.5 times the account is allowed; shorts only as an index hedge. Instruments: US
stocks and ETFs (the test instruments; a German account uses UCITS equivalents for funds), index funds, crypto
spot. Orders for the close must be in by 15:50 New York time, so a signal uses data through the previous close
and fills at today's close (lag 1), or uses a price seen before 15:40 on the same day where 1-minute bars exist
(SPY and QQQ only). No speed, no paid data.

## Data the desk has (local store, free)

- Daily bars (open, high, low, close, volume) for about 6,600 US tickers from 2000, survivors, plus a partial set
  of delisted stocks from 2011 (complete from 2019); S&P 500 members as of each date from 2000, Nasdaq-100 members
  from February 2007.
- 1,454 US-listed ETFs from inception (sector funds from December 1998), 54 indices (S&P 500 from 1928, Nasdaq-100
  from 1985, 46 non-US indices), 580 large stocks of five non-US indices from 2009.
- 1-minute bars for SPY and QQQ from 2016 and a DAX CFD from 2013.
- Bitcoin and Ether daily and hourly from 2011; T-bill rates from 1954; VIX family and Cboe strategy indices; FRED
  macro series; calendars (FOMC, CPI, jobs, expiries, month ends).
- Published portfolios: French (industries from 1926, factors, momentum sorts), AQR, OSAP (212 published signals
  as decile portfolios, monthly and daily, to December 2025), JKP by country.
- An earnings calendar with 262,402 releases from 2009 (time of day, EPS, revenue, a surprise value from 2013),
  results announcements from filings since August 2004, company fundamentals from filings since 2009. No test has
  used these.
- Not available: options history, intraday bars for single stocks, analyst estimates, short interest history,
  prices of delisted stocks before 2011, non-US delisted stocks.

## What the desk has already tested (do not hand back the same rule; a changed version is welcome)

Search before you propose: `/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python scripts/knowledge_base.py find <words>`
in `/Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/determined-lovelace-e779e9`, and read the
family tables in section 8 of `docs/research/KNOWLEDGE_BASE.md`. Tested families: top-N momentum on Nasdaq-100,
S&P 500 and sector funds with eight signals; dual momentum; three-time-frame technical momentum; breakout,
pullback, gap and swing setups; next-day reversal in index funds (the best single rule: Sharpe about 0.8 when
decided at 15:40); weekly residual reversal in stocks; pairs; opening range breakout; VIX timing rules and
overlays; trend on funds, industries and futures; crypto trend; a diversified premia book; calendar effects (turn
of month, FOMC, month-end Treasuries, January in municipal funds). If your idea is close to one of these, name the
entry and say exactly what is different.

## What to hand back

Write one note (the file named in your task, at most about 1,800 words). **Four to six strategies**, each with:

1. A name and one sentence: what it does and why it should make money (who is on the other side).
2. The source: paper, book or published practitioner test, with author, year, venue, URL, the figures it reports
   (period, universe, gross or net) and how much of it you read. More than one source where they exist, including
   any later out-of-sample check. If the idea is your own combination, say so and give the sources of its parts.
3. **The exact rule**, complete enough to code without questions: universe and eligibility, signal with its
   lookbacks, entry, exit, number of positions, weights, rebalancing dates, cash rule, leverage if any. Fix every
   parameter from the source; where the source gives a range, name one value and at most one small grid.
4. The data it needs from the list above, the period a test could cover, and the simple thing it should be
   compared with (the index, equal weight of the same universe, or the plain version of the same rule).
5. What you expect: a rough return and risk from the sources, the main way it can fail, and what a second version
   would change if the first run disappoints.

Then your ranking, best first, by how much you would want to see the backtest. No backtest and no performance
number of your own; nothing is downloaded; only your note file is written; no commit. Public pages only, no
accounts, no personal details.
