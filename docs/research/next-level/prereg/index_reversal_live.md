---
id: index_reversal_live
title: Index reversal with a price seen before 15:40, fixed ensemble instead of one tuned cell
team: 1C proposal
published_evidence:
  - "Baltussen, van Bekkum, Da 2019, Indexing and stock market serial dependence around the world, JFE, https://academicweb.nd.edu/~zda/Indexing.pdf"
  - "Pagonidis 2014, The IBS effect, NAAIM, https://www.naaim.org/wp-content/uploads/2014/04/00V_Alexander_Pagonidis_The-IBS-Effect-Mean-Reversion-in-Equity-ETFs-1.pdf"
  - "Nagel 2012, Evaporating liquidity, RFS 25"
role: alpha
universe: [SPY, QQQ]
dataset: data/store 1-minute bars of SPY and QQQ, daily closes
dev_start: 2016-01-04
dev_end: 2021-12-31
locked_start: 2022-01-03
locked_end: 2026-12-18
replication:
  - name: mid_and_small_caps_lag1
    dataset: "ext/etf_daily MDY, IJR, RSP, VTI, lag-1 version of the same cells"
    start: 2003-05-01
    end: 2026-12-18
    reason: the rule was never run on these four funds
benchmark: SPY and QQQ held at the same average exposure
factors: [SPY]
headline: grid_average
grid: {entry: [0.10, 0.20], exit: [one_day, ibs_above_half], vix: [none, above_median]}
costs: {bps: 2, borrow_bps: 50, financing_spread: 0.015}
cash: tbill
sizing: half of NAV per ETF when in a position
falsified_if:
  - grid average alpha against SPY not positive in both periods
  - the 15:40 version not better than its own lag-1 version
  - net alpha zero or negative at double cost
---
> Reserve since 22 Dec: a repair of an existing book, many times read. The team's audit finds no alpha at lag 1 on daily bars. What remains is the 15:40 version on SPY and QQQ, which nobody can replicate elsewhere without minute data.
> Corrections: Pagonidis uses the sign of the 200-day return, not an average, and volatility-adjusted the long leg is stronger in rising markets; 1999 is the authors' split date. A same-day signal needs `lag=0` in the bench, which criterion 2 does not accept: the main session must rule.

# index_reversal_live: what is left of the index reversal

**Prior: 0.45 that a net edge exists with a 15:40 price (Sharpe 0.35, 0.1 to 0.6), 0.30 at full lag 1 (0.15). Gain from the VIX condition: 0.00.** Rank 8. This is a confirmation test of something that already runs, not a new idea.

**Mechanism.** Index products and hedgers trade all members together in the direction of the day's move near the close; the pressure reverts and is paid to whoever takes the other side. The sign of daily autocorrelation turned negative around 1999 [f].

**Evidence.**
- 15 ETFs (QQQ, IWM and country funds), IBS below 0.10, held one day, **fill at the signal's own close, no costs**: Sharpe 2.24 to May 2013, 1.11 after, return 18.2% to 5.1% a year [F page read by the lead,
  https://quantpedia.com/buy-the-panic-skip-the-euphoria-the-internal-bar-strength-effect-thirteen-years-later-2013-2026/].
- No peer-reviewed test with a realistic fill after 2015 was found. Repository, SPY 2008-2026 at 5 bp: 0.76, one day late 0.44 [D].
- Return is higher after high volatility (Nagel for stocks; others for the index), but risk is higher too; no source shows a better net Sharpe.
- No support for a trend filter: the effect is reported stronger below the 200-day average [f].

**Not blind at all.** This family has been read many times here, and the lead saw audit B (`audit/rederive_reversal.md`, sections 1 to 3) before finishing this file. The grid values are the published ones (entry 0.10, 0.20; exit next close or IBS above 0.5;
volatility above its median) and deliberately not our tuned 0.15. The locked period is a repeated read. Tier A is not reachable for this proposal; its use is to decide whether the live book keeps a slot and in which fixed form.

**Exact rule.**
- At the last complete minute before 15:40 ET (12:40 on early closes): IBS = (last - low so far) / (high so far - low so far); 0.5 if high = low. Enter long at the official close of the same day if IBS < entry and flat.
- `one_day`: exit at the next close unless the entry condition holds again. `ibs_above_half`: exit at the close of the first day whose 15:40 IBS is above 0.5.
- `above_median`: entries only if VIX(t-1) is above the median of its last 252 closes through t-1; exits unaffected.
- Lag-1 version: IBS from the full bar of t-1, fill at the close of t.
**Mechanism placebo** (robustness): ^GSPC 1972-1998 daily bars, lag 1. The literature predicts zero or the opposite sign there. A profit would mean the rule measures something else.
**Correlation prior.** SPY 0.3 to 0.5, momentum 0.2 to 0.4.
**Costs.** 50 to 75 turns a year, 1 to 1.5% a year at 2 bp. The IEX feed's highs and lows differ from the tape: a live risk no test covers.

---

## Rulings of the main session (22 Dec 2026, frozen with this file, before any run)

- Text above taken over from team 1C without changes, unless a ruling here says otherwise.
- Developer, reader of the locked period and re-implementer are three different agents. The developer never sees locked or replication results before the freeze.
- Headline is the average over the grid. No cell is picked, now or later. All cells are shown.
- "Not blind" locked periods are a check, not evidence; then the replication set carries the weight.
- This candidate is one of 13 in the programme's Benjamini-Hochberg correction, whatever happens to it.
- Ruling on timing: a price seen before 15:40 ET with the fill at the official close of the same day satisfies PROTOCOL section 3. The bench
  runs it as `lag=0` with the label `execution: intraday_1540`; the lag-1 form is shown next to it. Criterion 2 accepts the labelled form.
- Added replication, before anyone looked: **`dax_minute_bars`**, `^GDAXI` 1-minute bars 2013-10-01 to 2026-12-11 (used in this project for
  opening-range rules only, never for a reversal rule). IBS from the bars complete before 17:10 Berlin time, fill at the last bar of the session
  (17:30), same 8 cells with VIX(t-1) replaced by the trailing 20-day volatility of the DAX, costs 2 bp a side, excess over holding the index at the
  same average exposure. This is the decisive replication; the lag-1 funds are secondary.
- The bar is not lowered for this repeated family. The result also decides which fixed form the existing paper book should use; a change there is proposed
  to the owner, not made.
