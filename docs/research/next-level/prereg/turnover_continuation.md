---
id: turnover_continuation
title: One-month continuation in heavily traded large stocks
team: "lead (design by a test agent), on the owner's instruction of 23 Dec 2026 to continue with the stock rules of the literature hunt"
published_evidence:
  - "Medhat, Schmeling, Short-term momentum, Review of Financial Studies 35(3), 2022, 1480-1526, https://academic.oup.com/rfs/article/35/3/1480/6286969 . Read: the abstract only (the article is for subscribers; the free repository copy answered with a bot check). Abstract: a double sort on last month's return and share turnover shows reversal among low-turnover stocks and continuation among high-turnover stocks; it survives transaction costs and is strongest among the largest, most liquid stocks"
  - "Second hand, not checked against the paper: winners minus losers in the top turnover decile 1.37% a month (t 4.74); in large caps 0.62% (t 3.01); NYSE breakpoints, value weights, turnover = last month's volume over shares outstanding; US from July 1962 and 22 developed markets from 1993, both to December 2016 (search excerpts, the open part of https://www.cxoadvisory.com/momentum-investing/interaction-of-short-term-stock-momentumreversal-and-turnover/ , notes of the desk). No after-cost or post-sample figure was seen"
  - "Against or mixed, Dai, Medhat, Novy-Marx, Rizova (working paper 2023), as read by the desk's other agents: Figure 5, top turnover quintile, value weighted: reversal ends after about a week and turns into continuation; Figure 2C, signal adjusted for industry and announcements: winners minus losers about -0.2% after 21 sessions in the top quintile"
  - "Against, idea_b17: the desk recorded a crude large-cap rebuild as flat since 2018; how it was built is not recorded"
role: alpha
universe: "U(t) of reversal_lowturn, unchanged: S&P 500 members as of each date with a raw close above 5 USD, a 60-session median traded dollar volume above 20M USD, a dated industry, a share count filed in the last 400 days, a results filing in the last 400 days and a 63-session daily turnover between 0.02% and 10%"
dataset: "data/store daily stocks and meta/sp500_membership.csv; ext/us_stocks_delisted; ext/sec_fundamentals (share counts, 8-K events, industry classification, security master)"
dev_start: 2011-01-03
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-11
replication:
  - name: french_big_winners
    dataset: "ext/french 25_portfolios_me_prior_1_0, value weighted, monthly: BIG HiPRIOR against the mean of the five BIG portfolios"
    start: 1926-02-28
    end: 2026-10-31
    reason: "no test has been run on last month's winners in this table; complete US history with failed companies. It has no turnover cut, so it replicates only the plain comparison, not the rule"
    ppy: 12
    grid: {}
    costs: text
    cash: text
    lag: 0
benchmark: the equal weight of the same high-turnover stocks (each cell's own group), reset monthly; SPY beside it
factors: [mkt_rf, smb, hml, rmw, cma, mom, st_rev]
headline: grid_average
grid: {turnover_cut: [0.2, 0.4]}
costs: {bps: {SPY: 2, "*": 5}, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: equal weights over the best fifth by last month's return of the high-turnover group (about 19 names at cut 0.2, 37 at 0.4), reset at every monthly fill, long only, fully invested, no leverage
max_tier: B
falsified_if:
  - "locked period: the mean monthly Spearman correlation of last month's return with the next month's return, inside the two fifths of U with the highest turnover minus inside the two fifths with the lowest, is not positive"
  - "locked period: the book's mean monthly net return at double cost (10 bp a side), grid average, is not above that of the equal weight of the same high-turnover stocks"
---
# turnover_continuation: buy last month's winners among the most traded stocks

**Why this test.** The mirror of `reversal_lowturn`. `idea_b17` was never tested:
its only trace is "crude large-cap rebuild flat since 2018", with no construction on file. This test fixes turnover
from filed shares, members as of date, a one-day wait, costs and a like-for-like baseline.

**Prior.** 0.55 that the locked correlation difference is positive; 0.35 that the book beats its baseline at double
cost; 0.05 that its alpha has t of 2. Lead over baseline: -1 to 3 points a year net.

**Mechanism.** Heavy trading marks months in which holders disagree about real information; those who doubt it
underreact, so the move continues. In quiet stocks a move is more often the price of demanding liquidity and comes
back. Against: these are high-beta, attention-driven names, and the first week reverses.

**Exact rule.** Decision day t: the last NYSE session of each month, first 31 December 2010. Panel, company, share
count N, industry, events and U(t) are those of `reversal_lowturn`, imported from
`scripts/nl/tests_reversal_lowturn/` (`data.fetch`, `rule.market_of`, `rule.cross_section`).
- *Signal.* R = P(t)/P(t-21) - 1, total return, raw.
- *Turnover* TO1 = mean over the sessions t-20..t with volume (at least 14) of shares traded over N, on the share
  basis of the filing day. No further bound; a name without TO1 is left out that month.
- *Book,* cell c = 0.2 or 0.4: H = the ceil(c x |U|) stocks with the highest TO1; hold the ceil(0.2 x |H|) stocks of
  H with the highest R (ties by column name), equal weights, bought at the close of the first session after t
  (lag 1), reset at every such fill. Headline: the average of the two cells.
- *Costs and endings.* 5 bp a side, 10 bp beside; both are headline figures. Expected turnover about 0.9 of the book
  a month: 1.1% and 2.2% a year. Missing price `hold`. A series that ends while held: `delisting` at -30%; 0% and
  -100% beside it.

**Choices against the paper.** *Turnover over one month,* not the mirror's 63 sessions: it is the paper's measure,
and the claim concerns trading in the same month as the move. The 63-session figure only screens U, unchanged.
*No industry step,* no announcement step: the paper's headline is taken to be the raw return. *Breakpoints:* deciles
would leave 4 or 5 names; the mirror's fifths, sorted sequentially. *Equal weights;* value weights as a row.

**Comparisons, each a registered row, both periods, 5 and 10 bp.** (1) SPY. (2) Equal weight of H, per cell (the
baseline). (3) The same sort without the turnover cut: the same number of names with the highest R in U. (4) Plain
12-1 momentum, P(t-21)/P(t-252) - 1 (a full history needed), same number of names from U. (5) The book weighted by
N times raw close. (6) Industry-relative: ranked on R minus its peers' mean, as the mirror defines it. (7) Control:
the lowest R in H.

**Readings, in this order.**
1. Data check; look-ahead probe.
2. Before any book return: monthly Spearman correlation of R at t with the return from the fill after t to the next
   fill, inside H and inside L (two fifths highest and lowest TO1); the difference (the falsifier) and each level.
   Predicted: H above zero, L below. Fifths beside them; Newey-West t and bootstrap interval. The same for
   the second month.
3. Monthly turnover and cost of each book.
4. Books against the comparisons: net return, excess Sharpe, paired block-bootstrap differences; alpha and beta
   against the baseline, SPY and the seven factors; largest loss; delisting variants; whole shares at USD 100,000.
5. The lead over the baseline by calendar year and with the Information Technology names left out.

**Outcomes.** *Falsified:* either falsifier. *Pass:* neither, the correlation in H is positive, the difference has t
of 2 or more, and the bar's criteria hold. *Unproven:* the rest. No paper book changes.

**Periods and replication.** Development 2011 to 2018 counts neither for nor against: members without a price (21%
missing in 2011) are mostly failures. The judge is 2019 to 2026. Not blind. French BIG HiPRIOR (one read, another
agent; to 1972, 1973 to 2000, 2001 to 2016, from 2017) is a reported reading of the plain form. The store has no
turnover-sorted portfolio (none in the OSAP signal list) and no foreign share counts, so criterion 6 cannot be met.

**Power** (assumed). Correlation difference with monthly spread 0.13: 96 months detect about 0.033 (2.5
standard errors). Book against H with tracking error 9% a year: about 8 points a year detectable, several times the
expected lead. Returns cannot establish an edge.

**Data granularity.**
- *Decided on:* daily closes and volumes to t; share counts, industries and filings by filing date. No open, high,
  low or intraday price.
- *Filled as:* closing-auction orders placed by 15:50 New York time on the session after t; the store holds these
  closes for the whole period.
- *Coarser than the rule needs:* none for the rule. A share count can be months old, which overstates turnover for
  heavy issuers (direction unknown). French is monthly at lag 0.

**Data warnings.** As in `reversal_lowturn`; multi-class companies are never eligible.

**Trials.** 2 cells; at most 60 registry rows. Deflated Sharpe on 2 trials.

**If this version disappoints** (A13, own id, one change): fill five sessions after the month end, past the
first-week reversal that Dai et al. show.
