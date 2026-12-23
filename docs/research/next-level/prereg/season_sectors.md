---
id: season_sectors
title: Cyclical sectors in winter, defensive sectors in summer
team: test agent for the lead, on the owner's request of 23 Dec 2026
published_evidence:
  - "Jacobsen, Visaltanachoti 2009, The Halloween effect in U.S. sectors, Financial Review 44, 437-459, http://www.andre-stagge.de/wp-content/uploads/2016/04/The-Halloween-Effect-in-U.S.-Sectors.pdf (full text read)"
  - "Bouman, Jacobsen 2002, The Halloween indicator, sell in May and go away: another puzzle, American Economic Review 92 (as described in the paper above, not opened)"
role: alpha
universe: "Select Sector SPDR funds listed since December 1998: winter list XLI, XLB and XLY, summer list XLP, XLV, XLU; SPY and the three other funds of 1998 (XLE, XLF, XLK) in comparison rows only"
dataset: "ext/etf_daily, total return (dividends included)"
dev_start: 1998-12-22
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-18
replication:
  - name: french_49_paper_lists
    dataset: "ext/french 49_industry_portfolios, value weighted, monthly: Autos, Coal, Cnstr, Mach, Txtls against Beer, Drugs, Food, Smoke, Util"
    start: 1926-07-31
    end: 2026-10-31
    reason: no test of the desk has used the 49-industry file; to December 2006 it is the paper's own sample (a reproduction), from January 2007 it lies after that sample
    ppy: 12
    grid: {winter_start: [november, october]}
    costs: text
    lag: 0
  - name: french_17_named_sectors
    dataset: "ext/french 17_industry_portfolios_daily, value weighted: Cnstr, Steel, Machn against Food, Cnsum, Utils"
    start: 1926-07-01
    end: 2026-10-30
    reason: no test of the desk has used the 17-industry file; it is the paper's main file, so only the years from 2007 are outside its sample
    grid: {winter_start: [november, october]}
  - name: global_sector_funds
    dataset: "ext/etf_daily: iShares global sector funds EXI, MXI, RXI against KXI, IXJ, JXI"
    start: 2006-10-02
    end: 2026-12-18
    reason: none of these funds is in any list the desk has tested; the whole period lies after the paper's sample and part of the holdings are outside the US
    grid: {winter_start: [november, october], winter_list: [EXI_MXI_RXI, EXI_MXI]}
benchmark: SPY, and the all-year mix of the same funds (the weaker alpha counts)
factors: [mkt_rf, smb, hml, rmw, cma, mom]
headline: grid_average
grid: {winter_start: [november, october], winter_list: [XLI_XLB_XLY, XLI_XLB]}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: equal weights within the list in force, set on the two switch days of the year, 100% invested, no leverage; weights drift in between
max_tier: B
conditions: [beats_all_year_mix_in_development_and_locked, season_spread_positive_after_2006]
falsified_if:
  - "funds: the grid-average excess Sharpe of the rule is not above that of the all-year mix of the same funds; the paired difference must be positive in the development period and in the locked period, one miss falsifies"
  - "after the paper's sample: in the French 49 industries with the paper's own lists, January 2007 to October 2026, the mean season spread (rule minus reverse rule) is not positive (years before the paper's sample do not exist: the files and the paper both start in July 1926)"
  - "placebo: the reverse rule (summer list in winter, winter list in summer) has an excess Sharpe at least as high as the rule's in the development period or in the locked period"
---
# season_sectors: production sectors in winter, consumer sectors in summer

**Why this test.** Source: `hunt_seasonality.md`, S4, after Jacobsen and Visaltanachoti (2009), read in full: in US industries, July 1926 to December 2006, the winter premium (November to April over May to October) is strong in production sectors and "almost absent in sectors related to consumer consumption". Closest desk entries: team F's index-level day effects (`x_turn_of_month`, `x_weekday_effects`), `idea_t17` (stocks or bills by half-year; never run), `mom_rot_sectors` (ranked sector funds; failed). Here: two fixed lists, two trades a year, always invested, nothing ranked.

**Prior and mechanism.** 0.35 that the rule beats the all-year mix of its funds in both periods; 0.60 that the season spread is positive after 2006; 0.25 that it beats SPY in return (technology is in neither list). No mechanism is established; the paper rejects liquidity and the usual factors. Criterion 1 rests on the published evidence alone.

**Exact rule.**
- Lists. The paper calls the sectors without the effect defensive and consumer-oriented (Food, Consumer [drugs, soap, tobacco], Utilities), those with it procyclical raw-material and production sectors (Construction, Steel, Machines). Summer list: XLP, XLV, XLU. Winter list: XLI, XLB, and in the `XLI_XLB_XLY` cells also XLY (durables, clothes and automobiles show the effect, retail little). The mapping to funds is mine. The paper names no single strongest sector: no one-fund cell.
- `november`: the winter list in equal weights fills at the close of the last NYSE session of October, the summer list at the close of the last session of April. `october`: one month earlier (last sessions of September and March).
- The weights row is dated the session before the fill (lag 1). No other trades. First fill: the close of the second session of the data, into the list then in force.
- Costs 5 bp a side (SPY 2 bp), also doubled. Headline: the average of the four cells.

**Comparisons, each a registered row, both periods.**
1. SPY.
2. The all-year mix: half in each list, equal weights inside, reset on the cell's switch days.
3. The reverse rule. It mirrors the rule around the mix: falsifiers 1 and 3 are two views of one number.
4. The six-fund rule started in each of the ten other calendar months (a seasonal effect fades to nothing at a quarter-year shift).
5. Plain Halloween: SPY from the winter fill to the summer fill, T-bills otherwise, both `winter_start` values.
6. Same-month rotation (hunt note S5): for month m of year y each of the nine funds of 1998 gets the mean return of its French 12-industry portfolio (XLP NoDur, XLE Enrgy, XLU Utils, XLV Hlth, XLK BusEq, XLF Money, XLY Shops, XLI Manuf, XLB Chems) in month m of years y-20 to y-1; top three, equal weights, from the last close of month m-1 to the last close of m; ties by ticker. Beside it the nine funds, equal weights, reset monthly.

**Readings.** Excess Sharpe and compound return against SPY and against the mix, paired block-bootstrap intervals. The season spread x = rule minus reverse rule: mean, Newey-West t, and the mean of "winter list minus summer list" in each half-year. Largest loss. Development split at December 2006, the end of the paper's sample.

**Replication, exact** (criterion 6 is read on x: any equity holding beats bills).
- `french_49_paper_lists`: the paper's strategy (Table 6). List return = mean of the five monthly returns; less 10 bp in the first month after a switch; bills = French `rf`. First the reproduction: 1.08% a month, standard deviation 5.71%, July 1926 to December 2006. Then x by sub-period: 1926 to 1989 and 1990 to 2006 (the paper's sample: no evidence), January 2007 to October 2026 (the evidence), and from November 2009 (after print).
- `french_17_named_sectors`: the six sectors named above, daily, the fund rule as written; same sub-periods; largest loss since 1926.
- `global_sector_funds`: the same rule. The store has no sector indices of other countries; these funds are its only sector set with non-US holdings, and half or more of each is US (from memory, not checked).
- **No history before the paper's sample exists**: both start in July 1926. The years before the funds are a reproduction and a risk record, not a test.

**Data granularity.** Decided on: the calendar only (the last NYSE session of four months, known in advance); no price. Filled as: a closing order on that session, entered by 15:50 New York time. Held: daily total-return closes of all funds, no session missing from 22 December 1998; nothing intraday is needed. No unannounced closure fell on a switch day of the fund period. Coarser data: the 49-industry set is monthly, which is the rule's own step, so nothing is assumed about the fill; a monthly path understates the largest loss, hence the daily 17-sector set.

**Data warnings.** Not blind: the desk's sector tests read these funds to 2026, and 1999 to 2006 lies inside the paper's sample. XLY changed in September 2018. Some of the paper's industries are thin (fewest firms: Cnstr 1; Beer, Coal, Drugs, Smoke 3). Published portfolios are gross and cannot be bought. EU retail clients need UCITS sector funds; each switch realises all gains, a tax cost the test does not show.

**Power.** Table 6 implies 2.9% a year over the mix, an information ratio of 0.3 to 0.5 (correlation of the lists assumed 0.6 to 0.85): 35 to 80 years for 80% power. 2007 to 2026 has about even odds of showing it. The data can decide the sign after 2006 and the largest loss, not the size.

**Trials.** 4 cells, 23 comparison rows a period, three replication sets: at most 150 registry rows.

**If the first run disappoints** (A13, one change a version): lists chosen at each switch from past data only; XLK added to the winter list; the winter leg at 1.3 times.
