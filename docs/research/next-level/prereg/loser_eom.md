---
id: loser_eom
title: Short momentum losers against SPY in the six sessions before month-end selling stops
team: 1C proposal
published_evidence:
  - "Nathan, Suominen, Tasa 2026, The Intramonth Momentum Cycle, draft of 6 November 2026, https://danielrnathan.com/assets/pdf/The_Intramonth_Momentum_Cycle.pdf"
  - "Etula, Rinne, Suominen, Vaittinen 2020, Dash for Cash, RFS 33"
role: alpha
universe: S&P 500 members as of each date, raw close above 5 USD, 60-day median dollar volume above 20M USD
dataset: data/store daily stocks and meta/sp500_membership.csv
dev_start: 2005-01-03
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-11
replication:
  - name: emerging_and_canada
    dataset: "ext/jkp all_countries_all_factors_daily_vw_cap, ret_12_1: can, bra, chn, egy, grc, idn, ind, kor, mys, pol, sau, tha, tur, twn, zaf"
    start: 2000-01-03
    end: 2025-12-31
    reason: country factor files were never used in this project; the paper covers developed markets
  - name: us_before_1980
    dataset: "ext/french 10 portfolios formed on momentum, daily, D1 minus market"
    start: 1963-07-01
    end: 1979-12-31
    reason: never used in this project (the authors looked at it, weaker result)
benchmark: none (hedged), alpha against SPY
factors: [mkt_rf, smb, hml, mom]
headline: grid_average
grid: {losers: [decile, quintile], weight: [dollar_volume, equal], window: [w9_4, w8_3]}
costs: {bps: {SPY: 2, "*": 5}, borrow_bps: 50, financing_spread: 0.015}
cash: tbill
sizing: short 1.0 of NAV in losers, long 1.0 of NAV in SPY during the window
falsified_if:
  - JKP winners-minus-losers factor not higher in the window than on other sessions, with t of 1.5
  - development grid average not positive net at double cost
  - window mean not lower than the mean of the other sessions of the month
---
# loser_eom: month-end selling of losers

**Prior: 0.55 that the pattern is real, 0.25 that it is tradable after costs and after the change to T+1 settlement; net Sharpe 0.15 (-0.2 to 0.5).** Rank 12. Listed last because it rests on one draft paper and on the short side.

**Mechanism.** Funds that need cash at month-end must sell a few days earlier so that trades settle. They sell what they like least: past losers. The date moves with the settlement cycle, which is the best evidence for the story.

**Evidence** [F, Tables 1, 5, 8].
- Losers minus market 1980-2025: -7.98 bp a day in the window [tau-9, tau-4], -0.87 on other days (difference -7.12, t -2.79). 1980-2001: -9.65 (standard error 2.33). **2002-2025: -6.46 (standard error 3.53, so t -1.8).**
- After T+1 (28 May 2024, 19 months): the loser return on tau-4 rose from -6.9 to +51.4 bp and on tau-3 fell from -3.7 to -31.4 bp (shift t 2.55). A small, noisy sample.
- Nothing about costs or borrowing. My arithmetic: 6 x 6.5 = 39 bp a month gross, less 14 bp trading and 1 bp borrow, about 24 bp a month or 3% a year before market noise. In S&P 500 names the losers are less extreme.
- Against: one unreviewed paper, no independent replication found, short leg only, window chosen on the same data; a sector-ETF version by Quantpedia earned under 1.5% a year gross [f].

**Exact rule.**
- Window `w9_4`: earns sessions tau-9 to tau-4 until April 2024 and tau-8 to tau-3 from May 2024 on (the settlement shift, known in advance). Fill day of entry = the session before the first earning session, fill day of exit = the last earning session.
  `w8_3`: one session later throughout.
- Losers: ranked on P(S-21)/P(S-252) - 1 with S = the last session of the previous month; the floor(N/10) or floor(N/5) lowest of the eligible stocks (universe filters of `mom_div`, evaluated at S); fixed for the month; weights set at entry only.
- `dollar_volume`: weights proportional to the 60-session median dollar volume through S (a stand-in for the paper's value weights: no point-in-time share count is on disk). Costs: `"*"` means every stock; pass the engine the full mapping.
- Outside the window: T-bills. Short shares must be whole; hard-to-borrow names are skipped live, which the test cannot know.

**Replication, exact.** JKP factor `ret_12_1` is a tercile long-short factor, a diluted proxy: test that its mean return in [tau-9, tau-4] of the local calendar exceeds its mean on other sessions. Series: +1 x factor on window days, minus the mean of the other days; a country counts in a month if it had at least 100 stocks on the last day of the month before; equal weight over countries; `w9_4` only, no settlement shift; Newey-West t. US set: D1 of the value-weighted daily momentum deciles minus the French market (model `ff3`).
**Survivorship.** Failed losers are missing from our prices, which works **against** a short, so the bias here is conservative in most years; delisted-by-acquisition names work the other way.
**Correlation prior.** SPY about -0.1, long momentum book slightly positive, index reversal slightly negative.
**Side use.** None for the five-name book: the effect is not in the winners [F, Table 1: +0.65, t 0.39].

---

## Rulings of the main session (22 Dec 2026, frozen with this file, before any run)

- Text above taken over from team 1C without changes, unless a ruling here says otherwise.
- Developer, reader of the locked period and re-implementer are three different agents. The developer never sees locked or replication results before the freeze.
- Headline is the average over the grid. No cell is picked, now or later. All cells are shown.
- "Not blind" locked periods are a check, not evidence; then the replication set carries the weight.
- This candidate is one of 13 in the programme's Benjamini-Hochberg correction, whatever happens to it.
- Extra condition for Tier A because the evidence is one draft paper: alpha t of 3.0, as for ideas without published evidence.
