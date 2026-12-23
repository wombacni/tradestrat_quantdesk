---
id: night_day
title: "Night or session: Nasdaq-100 momentum winners held only for the part of the day development favours"
team: wave 4, on the owner's order of 23 Dec 2026
published_evidence:
  - "Lou, Polk, Skouras 2019, A tug of war: overnight versus intraday expected returns, JFE 134 (read: sections 3 and 4 in part, tables 1 and 4), US 1993 to 2013: momentum's abnormal profit is earned overnight; open price = volume-weighted price of the first half hour"
  - "The same, online appendix of 8 May 2018 (read: section 1, table A8): US large caps, winners minus losers, three-factor alpha 1.04% a month overnight (t 5.90), -0.24% in the session (t -0.79); large caps of nine other countries 0.81% and 0.59%; gross"
role: alpha
universe: Nasdaq-100 members as of each decision date with 253 daily closes, as-traded close above 5 USD, one share class per company
dataset: "Databento Nasdaq opening and closing cross prices and 1-minute bars (quantdesk/minute_store.py) of members in meta/ndx100_membership.csv; daily store for the ranking, dividends and splits; T-bill"
dev_start: 2018-06-01
dev_end: 2022-12-30
locked_start: 2023-01-03
locked_end: 2026-12-11
replication:
  - name: ndx_daily_opens_2008_2018
    dataset: "data/store daily stocks (open and close) and meta/ndx100_membership.csv"
    start: 2007-01-03
    end: 2018-05-31
    evaluate_from: 2008-03-03
    reason: "not unused: the parent ranked these members on closes; their overnight and session parts were never computed; survivors only, cannot count for criterion 6"
benchmark: QQQ
factors: []
headline: grid_average
grid: {names: [5, 10, 20]}
costs: {bps: 2, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: "equal slots of 1/names of equity, set anew at every entry; no leverage, no loan"
max_tier: B
falsified_if:
  - on the locked period the 95% interval of the headline's yearly net return minus that of the same names held all day, at base cost, lies wholly below zero
  - on the locked period the 95% interval of the winners' gross spread over all eligible members in the picked part, minus the same spread in the other part, lies wholly below zero
  - on the locked period the 95% interval of the headline's mean net excess return at base cost lies wholly below zero
---
# night_day: hold the winners only while they earn

**Prior.** 0.75 that development picks the night; 0.10 that the picked part beats holding all day in the locked period
at base cost; 0.03 of Tier B. Against it: overnight-only index funds lost their premium to costs
(`x_overnight_only`); the overnight drift is reported flat since 2021 (`idea_a2`). `idea_hb_day_night` (untested) ranks
on past session returns, another rule.

**Mechanism claimed.** Buyers of winners trade near the open, institutions lean against momentum later in the day.

## Costs, first

Per side, on traded value: **base 2 bp, double 4 bp**, an assumption (no quotes). Two sides a day cost about 10% a
year, double 20%. So **one part beats holding all day only if the other part loses more than about 10% a year gross**.
Labelled rows: 0.5 bp; 5 bp (the desk's stock convention). Readings: break-even cost per side against zero and against
holding all day.

## Data granularity

**Needed:** daily closes to rank; the two cross prices to fill. **Store:** as in the wave brief, not opened for
this design. Our own effect on the cross is ignored.

**Exact rule.**
- *Ranking.* F = last NYSE session of each month, d = F-1. Score = P(d-21) / P(d-252) - 1 on adjusted daily closes.
  Eligible: as in the front matter, on d. The best 5, 10, 20 (ties by ticker) are the list from the close of F until
  the next F. First F: 31 May 2018. A name leaving the index stays until the next F.
- *Night form.* Each session, F included, buy every listed name at the closing cross; sell at the next opening cross.
- *Session form.* From F+1, buy at the opening cross, sell at the same day's closing cross.
- *Size.* Shares = equity / names / last price known at the order: for the closing cross the close of the bar stamped
  15:48 (early close 12:48), for the opening cross the previous closing cross. Fractional in the headline.
- *Returns.* Split-adjusted cross to cross. A dividend belongs to the night before its ex-date.
- *Cash.* The night form holds stock overnight and earns no T-bill; the session form earns the T-bill rate. Excess
  return = net return minus T-bill, for both.
- *Missing cross.* Opening: close of the 09:31 bar. Closing: close of the last regular bar. No bar either: no entry; a
  held position waits for the next price. A held series that ends: -30%, with 0% beside it.
- *Headline.* Mean of the three cells as equal sub-accounts.

**The pick.** The developer runs both forms once on development. The favoured part is the form with the higher mean
daily net excess return of the headline at base cost; a tie means night. No other figure
counts. Part, both means, the hash of this file and the code commit go to
`results/night_day/PICK.json`, committed before the locked read. The locked and replication scripts read that
file and refuse to run without it. The pick is never repeated, even if the picked part trails holding all day.

**Data check before any return.** Share of member-days with both crosses, per year; closing cross against the daily
store's raw close. If over 1% of development member-days lack a cross, or differ by more than 0.5%, stop and report.

**Bench.** The test folder gets a two-fill simulator, a look-ahead probe (a price
changed after an order's cut-off must not change the order) and a hand-computed test with a split, a dividend, an early
close and a missing cross.

## Periods and replication

Locked data ends with the daily store and is read once. **Not blind:** the desk has read these names' close-to-close momentum to 2026, hence the cap at B; their split into parts is
unread.

No fund replication exists: ranking four funds is not this rule. `ndx_daily_opens_2008_2018`: same rule and costs,
picked part, daily open and close in place of the crosses. Yahoo's open is not the cross; survivors flatter levels.

## Comparisons (registered rows, both periods)

1. **The same names held all day:** same lists and cells, bought at the closing cross of F, drifting until the next F,
   2 bp on what is traded.
2. The other part.
3. All eligible members, equal weight, in each part, gross.
4. QQQ held all day; QQQ in the picked part at 1 bp (Arca crosses).
5. Whole shares, 100,000 USD, at least 0.35 USD an order (assumed).

**Readings.** The sort: five equal groups on the score, night and session return of each, top minus bottom. Headline
minus row 1, a year, with block-bootstrap interval (the deciding reading). Sharpe, alpha and beta to QQQ, largest loss,
year table.

**Meaning.** Supported only if the deciding interval lies above zero; across zero means "not shown", and the advice is to
hold all day.

**Power.** About 3.9 locked years: the Sharpe standard error is about 0.5, so only a Sharpe above about 1.0 differs from
zero (1.4 for 80% power). If the part left out has 25% volatility (assumed), the deciding difference has a standard
error near 13 points a year: only gaps above 25 points show. Each falsifier fires in about 2.5% of samples or fewer if
its quantity is truly zero or better.

**Trials.** At most 40 rows; both forms count in the deflated Sharpe.

**If it disappoints** (A13): rank on last month's overnight return instead, the paper's stronger sort.
