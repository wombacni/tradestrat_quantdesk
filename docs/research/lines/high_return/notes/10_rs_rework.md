# Relative strength, reworked: short horizons, how the move was earned, small and mid caps

24 December 2026. Written by the lead on the owner's order of that evening: rework the strategy before it is
tested again; test it with intraday data, on shorter horizons, on single stocks, above all the less liquid small
and mid caps, in several combinations. **Nothing here has been run.** This is the concept for the owner to read;
the pre-registration follows his answer.

## What the three maps said, and what that means for the design

1. *When* a stock starts to beat its sector and the market carries no information over six months, on large or
   small companies (`x_rs_onset_map`, `x_rs_filter_map`, `x_rs_smid_map`). Outside 2020 the onset earned nothing.
2. *How strong* it has been over six months carries a little: about 2 points per half-year beyond plain momentum,
   seen three times, never confirmed.
3. All three maps asked about a holding time of three to twelve months. With five years of small-cap data that is
   nine independent half-years: too few to show anything. **A horizon of one to four weeks gives 60 to 250
   independent periods on the same data.** The owner's wish for shorter periods is also the statistically better
   question.
4. On short horizons the published evidence is two-sided, and the design has to respect it:
   - A stock that beat its **sector** over the last one to four weeks tends to give part of it back (short-term
     reversal), most of all in illiquid stocks.
   - A **sector** that beat the market over the last month tends to go on (industry momentum).
   - The reversal turns into continuation when the move came with **heavy trading** (short-term momentum in
     high-turnover stocks, knowledge-base idea `idea_b17`, never tested here), with **news** (earnings), or
     **in many small steps** instead of one jump.
   So "beats sector and market" at short horizons mixes a part that continues with a part that reverses. The
   earlier definition could not tell them apart. The rework does.

## The reworked rule, in building blocks

**A. Two lines, kept apart.** Sector against market (S/M) and stock against sector (X/S), each measured over
5, 10, 21 and 42 sessions. The old rule required both at once; the new one asks what each contributes.

**B. How the stock's lead was earned** (the new part; each is a yes/no or a rank known at the close):

| Block | Measure | Data | Why it could matter |
|---|---|---|---|
| B1 steady | share of days (and of half-hours) on which the stock beat its sector; largest single day's share of the whole lead | daily; minute bars | the owner's "line that keeps rising"; a lead from one jump reverses more |
| B2 traded | turnover and dollar volume against the stock's own last three months | daily | continuation is published for heavily traded winners, reversal for the quiet ones |
| B3 in the session | part of the lead earned between open and close against the part earned overnight | daily open and close | buying through the day against gaps on news; published momentum profits sit in one of the two parts |
| B4 into the close | lead in the last 30 and 60 minutes against the rest of the day, over the window | minute bars | where funds that must buy do their buying |
| B5 news | an earnings release inside the window, yes or no | SEC filings in the store | separates the earnings drift from a move without news |
| B6 room | distance to the 52-week high; own volatility fifth | daily | controls: the earlier maps showed volatility explains much |

**C. Entry.** Signal on data to the close of day t, bought at the close of t+1 (the desk's rule). With minute bars
two more forms are measured, not chosen: bought at the open of t+1 and at 10:00, each at the measured spread of
that time of day.

**D. Exit**, three forms side by side: fixed 5, 10, 21 sessions; the stock's line against its sector falls back
below its 10-day average; a band (the line gives back more than k times its usual daily swing from its high). The
question "not too early, not too late" is answered by what each form leaves on the table against the fixed hold.

**E. Adapting the settings.** Short horizons give enough months for this for the first time: window lengths and
thresholds re-estimated yearly, quarterly and monthly on a rolling past, against fixed values, walk-forward only.

**F. Universe and costs.** S&P 400 and S&P 600 members as public on the day, with the companies that disappeared;
split into three groups by dollar volume, because the effect and the cost both depend on it. Costs per trade by
group from the measured spreads (`docs/research/notes/cost_check.md`), and every result shown before and after
costs: at one to four weeks a rule trades 12 to 50 times a year, so costs decide.

## What is tested, and how the combinations are kept honest

- Stage 1, daily data only (ready now): blocks A, B1 (days), B2, B3, B5, B6, exits, adapting. Each block alone,
  then each block combined with A, then the pairs of blocks: about 150 to 200 cells, all written down before the
  run, judged with the tools of the earlier maps (month as unit, placebo and block-bootstrap p-values, the
  stricter of the two, false-discovery control over the whole family, results inside volatility fifths).
- Stage 2, minute bars (needs a download for about 1,580 small and mid caps): B1 by half-hours, B4, the entry
  forms. Run only on the cells of stage 1 plus these, with the same rules.
- Development years 2017 to 2021 only. 2022 to 11 December 2026 stays locked for both stages. The development
  years have been read by the third map at 63, 126 and 252 sessions; the plan says so and counts it.
- Written down before the run: the direction expected for every block, what would refute it, and the three
  comparisons every result must beat: a random member, the same one-month-return fifth (plain short-term
  reversal or momentum), and the sector fund alone.
- Low hit rate with few large winners is accepted: results are also given as the share of the whole gain that
  comes from the best tenth of trades, and the loss side is always shown beside.

## What I expect, stated before any run

Most likely: the stock-against-sector lead alone reverses over one to two weeks in the less liquid third and is
flat in the most liquid; the sector line continues weakly; "steady" and "heavily traded" turn the sign for part of
the cells; after costs little is left below the middle liquidity group. Chance that at least one combination
survives the family control and its costs in development: about one in four. That is a prior, not a result.

## Open for the owner

1. Is the split into the two lines and the "how it was earned" blocks the rework you had in mind, or is a block
   missing?
2. Stage 2 needs minute bars for about 1,580 more companies (the estimate of size and time follows from the data
   step that is being prepared).
