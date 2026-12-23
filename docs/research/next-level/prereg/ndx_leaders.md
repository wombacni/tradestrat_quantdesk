---
id: ndx_leaders
title: "Nasdaq-100 leaders board: ten names ranked by their own move against the index, bought in the best 10, sold outside the best 25"
team: "lead, on the owner's idea (line_high_beta P2, 23 Dec 2026); in the line of mom_rot_ndx100 (amendment A13)"
published_evidence:
  - "Jegadeesh, Titman 1993, JF"
  - "Blitz, Huij, Martens 2011, Residual momentum, J. Empirical Finance 18; read by the line as the thesis chapter, https://repub.eur.nl/pub/22624/EPS2011225F&A9789058925687.pdf (winner decile: Sharpe 0.79 for residual and for plain momentum, 1930 to 2007, gross)"
  - "Chaves 2016 (excerpt, as in lines/high_beta/notes/literature_signals.md): a market-only residual"
  - "Novy-Marx, Velikov 2016, A taxonomy of anomalies and their trading costs, RFS (excerpt): buy and hold bands"
  - "Hoffstein, Faber, Braun 2020, https://blog.thinknewfound.com/2019/11/the-dumb-timing-luck-of-smart-beta/"
role: alpha
universe: Nasdaq-100 members as of each decision date with 505 closes, as-traded close above 5 USD, one share class per company
dataset: "data/store daily stocks and meta/ndx100_membership.csv, with ext/us_stocks_delisted for member intervals without a store file; QQQ from ext/etf_daily"
dev_start: 2013-02-01
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-11
warmup_days: 520
replication:
  - name: ndx_survivors_2007_2012
    dataset: "data/store daily stocks and meta/ndx100_membership.csv, the years before the delisted set can be scored"
    start: 2005-01-03
    end: 2013-01-31
    evaluate_from: 2007-03-01
    reason: "not unused: the parent's research ranked these members on eight signals from March 2007, a residual signal among them; survivors only (57 to 66 of about 100 members); it adds 2008 for the readings and cannot count for criterion 6"
  - name: sp500_members_2002_2026
    dataset: "data/store daily stocks, meta/sp500_membership.csv and ext/us_stocks_delisted; SPY in place of QQQ"
    start: 2000-01-03
    end: 2026-12-11
    evaluate_from: 2002-02-01
    reason: "not unused: every stock record of the desk, mom_div and tech_momentum read momentum on these members; this score and band were never run on them; a broader universe and eleven more years, cannot count for criterion 6"
  - name: large_stocks_five_countries
    dataset: "ext/intl_stocks, members as of each date of FTSE 100, DAX, CAC 40, Nikkei 225, S&P/TSX 60, daily bars; score against each index's equal-weight basket"
    start: 2006-01-02
    end: 2026-12-18
    evaluate_from: 2008-02-01
    reason: "read once, by tech_momentum and risk_layer (trend rules, from 2009); no rank on a move against the index and no rank band was run on it, and February to December 2008 was read by no test; survivors only"
    costs: text
    cash: text
  - name: osap_residual_momentum_1930_2025
    dataset: "ext/osap ports_decilesvw: ResidualMomentum and Mom12m, portfolio 10, monthly; market from ext/french (Mkt-RF plus RF)"
    start: 1930-06-30
    end: 2025-12-31
    reason: "no test of the desk read this signal's portfolios by themselves; team G read 176 OSAP top deciles together for 2005 to 2021 and eq_composite a composite from 2006; 1930 to 2009 is the paper's own sample, 2010 to 2025 lies after it"
    ppy: 12
    grid: {}
    costs: text
    lag: 0
    skips_month: true
benchmark: QQQ
factors: [mkt_rf, smb, hml, rmw, cma, mom]
headline: grid_average
grid: {form: [single_date, four_tranche]}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: ten names at 10% each at every decision, weights drift in between; four_tranche is four sub-accounts of 25%; fully invested, no leverage, no loan
alpha_t: 3.0
max_tier: B
falsified_if:
  - the yearly turnover of the headline is not below that of plain 12-1 momentum with ten names in the same two forms; it must be lower in the development period and in the locked period
  - the 95% interval of the daily return difference to plain 12-1 momentum, at double cost, over the development and locked periods together, lies below zero
---
# ndx_leaders: the Nasdaq-100 leaders board

**Why this test.** The owner's idea: a model portfolio of the Nasdaq-100 names with the strongest own move, with a
watch list across the members. Two panels settled the design (`lines/high_beta/PROPOSAL.md` section 6,
`lines/high_return/PROPOSAL.md` section 3). Claimed: lower turnover than plain momentum and a beta nearer its
forecast. Not claimed: more return. Closest entries: `mom_rot_ndx100` (eight signals, a 12-1 residual among them,
five names), `mom_div` (four tranches, 30 to 100 names), `tech_momentum`, `sector_rel_resid_mom` (move against the
sector). New: the score, the 10/25 band, the readings.

**Prior.** Turnover below plain momentum's 0.85; smaller beta error 0.55; a return difference to plain momentum
with an interval off zero 0.05; alpha t of 3 against QQQ 0.03. Sharpe near QQQ's, beta 1.1 to 1.2. Criterion 3 is
expected to fail: the likely verdict is a measured book without proven skill.

**Mechanism.** Prices react slowly to company news. Taking out the index's move and dividing by the stock's own
noise ranks steady company runs above volatile index-driven ones; the band keeps a holding through small rank
changes. The published form is a monthly three-factor 12-1 residual. This score is not it, so no published support
is claimed (alpha t 3.0).

**Exact rule.**
- *Days.* Fill day F: session 1 of each month (`single_date`); sessions 1, 6, 11, 16 (`four_tranche`); planned NYSE
  calendar. Decision day d = F-1; orders fill at the close of F.
- *Returns.* Per stock, over the sessions on which it has a close: y = log return between consecutive adjusted
  closes, x = QQQ's log return over the same span.
- *Score.* For h = 126 and 252: Y and X are the sums of the last h values of y and x through d; beta and s are the
  slope and the residual standard deviation (n - 2) of the regression with intercept of y on x over the 252 values
  before those h; z_h = (Y - beta X) / (s sqrt(h)). Score = (z_126 + z_252) / 2. No month is skipped. On a series
  without gaps this is `risk_metrics.excess_move`, the radar's measure, with QQQ for the sector fund.
- *Eligible on d.* Index member on d (wrong-company series out, recoveries in); a close on d and 505 closes in the
  last 510 sessions; as-traded close above USD 5; of GOOGL/GOOG, FOXA/FOX, LBTYA/LBTYK, DISCA/DISCK, LMCA/LMCK,
  BATRA/BATRK, LILA/LILAK (S&P set: also NWSA/NWS, UAA/UA) only the first.
- *Lists.* Rank by score, ties by ticker. Watch list: ranks 1 to 25. A held name stays while eligible and on the
  watch list, else it is sold; free places up to ten go to the best-ranked names not held (these always rank in
  the best 10). This is `momentum_rotation.select_holdings(n=10, buffer=2.5)`. All ten are set to 10%.
- *Forms.* `single_date`: one book. `four_tranche`: four sub-accounts of a quarter, each with its own fill session
  and held list; the form's return is their mean. Every sub-account buys its first list on the first fill day.
  Headline: the average of the two forms, each shown.
- 5 bp a side, also doubled. Missing price: hold. A held series that ends: -30%, with 0% beside it.
- If a falsifier is met, the board stays a display and the book is plain momentum.

**Data and periods.** Store closes with the corrections and excluded ranges of `mom_div`'s panel. Member intervals
without a usable store file take the delisted set's symbol of `member_identity` (verdicts same, other price basis,
not testable; never GEN, WTW, GOLD): total return from raw closes, splits and dividends; earlier history of the
symbol only without a hole above 20 sessions. In these series a day move beyond 40% without a split row is listed
before any return is computed and, within 1% of a whole-number split ratio, set to zero. That set starts 3 Jan
2011, so its names have a score from January 2013. Members with a score at year ends: 57 to 66 of about 100 in 2007
to 2012; 81, 85, 88, 93, 97 in 2013 to 2017; 100 of 103 in 2018; 97 to 101 of 101 to 103 after (the gap is new
listings). Development therefore starts 1 Feb 2013, not 2011; the survivor years are a registered set. Not blind.

**Data granularity.**
- *Decided:* daily closes of the stocks and QQQ through d and membership as of d. No open, high, low, intraday
  price or announcement time.
- *Filled:* close orders placed by 15:50 New York on F; the official close stands for the auction.
- *In the store:* daily closes for every period used (stocks from 2000, delisted set 2011, foreign bars 2006).
  Nothing in the main test is coarser than the rule needs; no result depends on an intraday path.
- *Coarser.* Membership counts from the effective day, not the announcement about a week earlier: a new member is
  ranked late (small, against the rule). The delisted set ends on or one session before the last trading day and
  has no delisting return (-30% is harsh for takeovers, which most exits are). The OSAP portfolios are monthly and
  bought at the close their sort is dated; the sort skips the latest month, so they count at lag 0 (A5); they are
  gross of costs (flattering).

**Comparisons, each a registered row, both periods.**
1. QQQ, total return (criterion 3).
2. QQQ and T-bills at the headline's beta on QQQ, estimated in development and frozen (above 1: financed at T-bill
   plus 2.5%), reset on session 1, 2 bp; in the locked period also at that period's own beta, shown.
3. Plain momentum: P(d-21) / P(d-252) - 1, best 10, equal weight, no band; same eligible names, both forms.
4. The frozen parent: `config/paper.yaml`, book `mom_rot_ndx100` version 1 (126-21 return, five names, last session
   of the month on data through the session before), built as `mom_div` built its five-name book, on this panel.
5. Equal weight of all eligible names, reset on session 1, 5 bp.
6. The S&P 500 Momentum index is left out as a rule: its weights need float market value, which the store lacks,
   and the methodology file refused our request (HTTP 403). Its fund, SPMO, is shown from 12 Oct 2015.

**Readings.** (a) Turnover and cost a year against row 3; paired monthly difference with interval. (b) Beta: at each
`single_date` decision B = mean over the ten names of 2/3 b + 1/3, b the slope of the stock on QQQ over the 252
values to d; R = slope of the form's daily return on QQQ over the 126 sessions after F (complete windows only).
Mean and mean absolute R - B against the same for row 3 (blocks of 126 sessions). (c) Share of the summed
contributions from the five largest names, against rows 3 and 4. (d) Range of the four sub-accounts' returns and
Sharpe ratios, and of row 3's. (e) Return difference to rows 3 and 2 with interval, at base and double cost:
probably undecidable.

**Replication, exact** (one read each, both forms).
- `ndx_survivors_2007_2012`: the rule unchanged. Includes 2008; levels are too high.
- `sp500_members_2002_2026`: the rule unchanged (ten names, 10/25), SPY for QQQ, same join (with a score: 259 of
  484 in 2002, 346 of 490 in 2010, 488 of 505 in 2018). Reported for 2002 to 2012, 2013 to 2018, 2019 to 2026.
- `large_stocks_five_countries`: universe (no price floor, plus the 505 closes), holes, costs (10 bp) and cash as in
  `tech_momentum`'s replication; x = equal-weight mean daily return of the index's members; held and watch counts
  10/25 (FTSE 100, Nikkei 225), 6/15 (TSX 60), 4/10 (DAX, CAC 40); local currency; pooled as the mean of the five
  books' excess returns. Counts for criterion 6 only if the net excess return and the net return minus the equal
  weight both have t of 1.5.
- `osap_residual_momentum_1930_2025`: value-weighted top decile of `ResidualMomentum` (three factors, months t-12
  to t-2: the published cousin, not this score) minus the market, less 1%/12; beside it, minus the top decile of
  `Mom12m`, with both volatilities. 1930 to 2009 reproduces the paper; 2010 to 2025 is what counts.

**Data warnings.** Delisted set: origin doubtful, a symbol is not a company, splits missing before 2014, survivors
only before 16 Jan 2018. Membership is Wikipedia's change log, patched in four places. Missing members were mostly
taken over: that flatters every stock row alike, and not QQQ. The foreign set holds survivors only.

**Power.** Tracking error against plain momentum about 8% a year (panel's assumption): 14 years detect 6 points a
year, 2 points need about 125 years. The turnover difference (167 monthly pairs) and the beta error are decidable.

**Trials.** At most 40 rows in the main test and 80 in the four sets: cap 120. Deflated Sharpe on the line's trials
(the parent's 36 plus these).

**If the first run disappoints** (A13, one change per version, this file as parent): the published three-factor
score; 15 names; a QQQ sleeve to a stated exposure; exits checked weekly.
