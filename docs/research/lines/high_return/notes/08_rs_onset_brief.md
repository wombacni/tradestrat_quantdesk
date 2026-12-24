# Relative-strength onset: brief for the map and the strategy test (owner's order of 24 Dec 2026)

Read `03_test_brief.md` (two phases, granularity section, hand-back) and `05_wave3_brief.md` (general rules of a
wave); they all apply. This note adds what is special here.

## The owner's order, in his words (translated)

He wants one strategy he will keep developing. The stocks that beat the market by a wide margin did so over weeks
and months. The rule should watch each stock's strength **relative to its sector and to the market** and find,
early, stocks that (1) have started to outperform both and (2) whose outperformance is gaining speed. Not bought
at the bottom, but once the outperformance has begun; not sold at the top, but once the relative performance has
come back. He asks for: filter rules and thresholds tried out; ways to smooth the noise when judging whether the
outperformance is increasing; a multi-timeframe analysis that says which statement about outperformance is the
most reliable, in the form "stocks that beat their sector and the market for X days/weeks/months went on to rise
for Y more months on average before the relative performance came back"; bands or other professional tools where
useful; exits tested so that trades are neither closed too early nor so late that the profit is given back; and
a rule that adapts over time. The hard parts he names: screening across sectors, and deciding that a stock has
only **recently** begun to outperform.

## What the desk already knows (search the knowledge base yourself too)

- `sector_rel_resid_mom` (12-1 return above the sector median) and `sector_rel_high_leaders`: market exposure,
  alpha about -1.8% a year. `tech_momentum` (three time frames must agree): no better than plain 12-month
  momentum, falsified. `ndx_leaders` (residual move against QQQ, 10/25 band): less trading, not more return.
  `mom_div`, `mom_rot_sp500`: momentum earned the market's return. `qm_breakout`, `swing_*`: no gross edge.
- So the level of relative strength has been tested. **New here:** the onset (recently started), the change of
  speed (acceleration, second difference of the relative-strength line), the joint condition against sector and
  market, and exits driven by the relative-strength line. The test must be built so that it can tell whether
  these add anything to plain momentum with the same number of names. That comparison is the heart of it.
- Published work to find and read (cite only what you opened): acceleration and the shape of the past path
  (Chen and Yu; Ardila, Forro, Sornette "The acceleration effect and Gamma factor"; Da, Gurun, Warachka "Frog in
  the pan"); the horizon question (Novy-Marx 2012 "Is momentum really momentum?", which found the older months
  12 to 7 stronger than the recent ones and so speaks **against** "recently started"; Goyal and Wahal on that);
  industry momentum (Moskowitz, Grinblatt 1999); 52-week high (George, Hwang); practitioner tools (Mansfield
  relative strength, relative rotation graphs: ratio and its momentum, stage analysis). State the prior honestly,
  including the evidence against.

## Two steps, two ids

**Step 1, `x_rs_onset_map`: an exploratory map on the development years only.** A short frozen plan
(`docs/research/next-level/prereg/x_rs_onset_map.md`, same front matter where it applies, `max_tier: none`,
marked exploratory) that fixes, before any return is computed:

- the relative-strength line(s): stock total return over market (SPY) and over its sector (say how the sector
  return is built: sector fund, or equal weight of the universe's members of that sector; and where the sector
  labels come from and how far back they are right);
- the onset definitions on several time frames (for example the line above its own moving average for the first
  time in N sessions, a new N-session high of the line, a crossing of a band around the line, both lines at once)
  and the acceleration measures (slope of the line now against the slope before, on smoothed lines; say which
  smoothers: moving averages, exponential, regression slope, and why);
- "recent": the time since the line last met the condition, and how long it was below before;
- the forward readings per event: the stock's return minus market and minus sector over 1, 2, 3, 6, 9, 12
  months; the time until the relative-strength line "comes back" under each candidate exit (line under its
  moving average of length L, a fall of the line of k of its own volatility units from its high since entry, a
  time stop), and how much of the peak relative gain each exit keeps;
- the size of the search (every cell is counted; cap it, a few hundred cells at most) and the statistics that
  guard against reading noise: events overlap and cluster in time, so intervals come from a block bootstrap over
  months or from month-clustered errors, never from the raw event count; every table shows the unconditional
  number for a random member on the same dates beside it; the false-discovery control over the map's cells is
  stated (Benjamini-Hochberg over cells, and a check on a held-back half of the development years chosen before
  the run, for example odd against even years).

The map answers the owner's question in his own form and is a result of its own (knowledge-base entry of kind
exploratory, a page on the site). It reads **no** locked year.

**Step 2, `rs_onset`: the pre-registered strategy.** Written after the map, frozen before its first run:

- the rule taken from the map by reasoning stated in the text (plateaus, not the best cell), with a small grid
  whose average is the headline; long only, whole shares, 100,000 USD, a stated number of slots, cash at the
  T-bill; entry and exit at the close with lag 1;
- an **adaptive form as a registered row, not the headline unless the map argues for it**: the thresholds chosen
  again each year from the map recomputed on data up to that date only (walk-forward), against the fixed rule.
  The desk's `learned_weights` tests failed; say what is different here;
- the comparisons, each a registered row: SPY; the equal weight of the universe; plain 12-1 momentum with the
  same number of names and the same exit timing; the same entry with a plain time exit (does the exit add
  anything); the level-only rule without the acceleration condition (does acceleration add anything); the
  rule against the market only, without the sector condition;
- falsifiers the data can decide: at least (a) the grid average does not beat plain momentum with the same
  names after cost in the locked years (paired interval), (b) the acceleration condition adds nothing against
  the level-only row, (c) double cost turns the excess over the equal-weight universe negative;
- every cell of the map counts in the deflated Sharpe of this line. Not blind (the locked years of these stocks
  have been read by other momentum tests): `max_tier: B`.

## Data: decide in Phase A, with numbers, and hand the choice back

- Daily store: S&P 500 and Nasdaq-100 members as of each date (`meta/sp500_membership.csv`,
  `meta/ndx100_membership.csv`), `ext/us_stocks_delisted` (doubtful origin, no delisting returns: read its data
  sheet). Before about 2019 many dead members have no prices. Count, per year, the share of members with prices.
  A rule that buys stocks which just started to rise is exposed to this bias in a direction you must state.
- New since 23 Dec: `ext/alpaca_minutes` (1-minute bars from 2016 for about 1,060 stocks and 300 funds, dead
  names included; the stock download is still running, do not start or stop it; read what is finished only, and
  say how many names are there). Daily closes built from it could give a universe with the dead names from
  2016. Say whether it is usable now and for what (the main set, or a robustness row).
- Sector labels: find what the store has (`meta/universe.csv`, the iShares labels used by
  `quantdesk/strategies/sector_relative.py`, `config/member_names.yaml`, SEC SIC codes in `ext/sec_fundamentals`)
  and say how many members each covers per year, and that today's labels are used for the past where that is so.
- Periods: propose them with reasons. Default development 2005 to 2018, locked 2019 to 11 Dec 2026. If the
  coverage argues for another split, say so; the lead decides.
- Replication sets for step 2, to be named already now and **not opened in step 1**: `ext/french` industry
  portfolios from 1926 (industry against market: the market leg of the rule only), `ext/intl_stocks` (five
  countries, survivors; say whether sectors exist there), and whatever else you find unused.
- Timing: decisions on closes through t-1, filled at the close of t (lag 1). Nothing intraday is needed; say so
  in the granularity section. Costs 5 bp a side for index members, double as the second headline.

## Work plan and hand-backs

1. Phase A for the map: write the plan, no return computed. Hand back (at most 300 words): the data choice with
   the coverage numbers, the cell count, the two or three decisions you want the lead to rule on.
2. After the lead's "frozen": build `scripts/nl/tests_x_rs_onset_map/` (config in
   `config/research/rs_onset.yaml`, results in `docs/research/next-level/results/x_rs_onset_map/`, raw outputs
   in `data/store/nl_results/x_rs_onset_map/`), with a look-ahead test and a test on simulated data where the
   answer is known (a planted persistence effect must be found, pure noise must give nothing after the
   false-discovery control). Run it. Write `MAP.md` (plain language, at most 900 words, the owner's sentence form
   with numbers and intervals, the tables, what is noise). Hand back (at most 350 words).
3. Phase A for `rs_onset`: the pre-registration from the map. Hand back. Then development after "frozen", with
   the commit protocol of the wave brief; the locked read and the replication are done by an independent reader.

Rules as always: no commit, no push, no workflow, never the broker, no keys, no downloads beyond public papers
you read; at most 2 processes and 4 GB (a download and a cost measurement are running on this machine); write
only your own files; plain English in every document, numbers with intervals, failures reported as they are.
