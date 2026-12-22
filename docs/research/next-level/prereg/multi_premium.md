---
id: multi_premium
title: Diversified portfolio of premia with sleeves and risk budgets fixed in advance
team: 1C proposal
published_evidence:
  - "DeMiguel, Garlappi, Uppal 2009, Optimal versus naive diversification, RFS 22"
  - "Kirby, Ostdiek 2012, It is all in the timing, JFQA 47"
  - "Hurst, Ooi, Pedersen 2017, A century of evidence on trend-following investing, JPM 44(1)"
role: diversifier
universe: the instruments of rb_core, xa_trend, mom_div, crypto_trend, tsy_eom, muni_cef_january
dataset: net daily returns and positions of the six frozen rules
dev_start: 2009-01-02
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-11
replication:
  - name: core_and_trend_before_etfs
    dataset: "ext/futures_proxies and ext/french: rb_core three-asset form plus xa_trend set 1"
    start: 1985-07-01
    end: 2006-12-29
    reason: futures were never loaded in this project before this programme; the period ends before the ETF sample
benchmark: 60% SPY and 40% IEF, same fill days
factors: [SPY, IEF]
headline: grid_average
grid: {roster: [all_in], vol: [sd_252, sd_756], overlays: [with, without]}
costs: {bps: {SPY: 2, IWM: 2, QQQ: 2, TLT: 2, GLD: 2, MUB: 15, "*": 5}, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: risk budgets over floored volatility, caps on the unproven sleeves, two small overlays, gross at most 1.3
falsified_if:
  - excess Sharpe not above rb_core alone in either development or locked period (then hold rb_core)
  - excess Sharpe not above 60/40 in the futures replication
mix: {rule: inverse_vol}
---
# multi_premium: the portfolio, decided before any sleeve is tested

**Prior: 0.55 that its Sharpe beats 60/40 over the next ten years; net Sharpe 0.50 (0.25 to 0.75) against about 0.45 for 60/40; volatility 6 to 9%. It will probably earn less money than SPY.** Rank 3. This is the main proposal for the owner's wish for a broad base:
up to about 180 positions, five sources of return, no choice made on results.

**Why a rule and not an optimiser.** With few sleeves and 10 to 20 years no optimised weighting beats simple rules reliably [A, DeMiguel et al.]; weights by volatility are the exception that holds up [A, Kirby, Ostdiek]. Expected returns are never estimated. Arithmetic: five sleeves with a true Sharpe of 0.35 and
correlations of 0.15 give 0.62; if two of them are worth nothing, 0.37 (worker's table). Diversification is the only lever that does not need a prediction.

**Roster, budgets, caps (frozen now).**

| Sleeve | Rule | Kind | Budget | Cap |
|---|---|---|---|---|
| K1 core | `rb_core` grid average | capital | 1.0 | none |
| K2 trend | `xa_trend` grid average | capital | 1.0 | none |
| K3 equity | `mom_div` grid average | capital | 0.5 | 20% |
| K4 crypto | `crypto_trend` | capital | 0.25 | 5% |
| O1 month-end | `tsy_eom` grid average | overlay, 0.5 x its weights | | |
| O2 January | `muni_cef_january` grid average | overlay, 0.3 x its weights | | |

Full budget for premia with a century of evidence, half for one with doubtful net alpha, a quarter for the shortest history. Left out: `ind_trend` (same bet as K2), `stockbond_flow` (same days as O1, weak prior), `xs_premia`, `eq_composite`, `loser_eom` (weak priors), all short-volatility and index-reversal rules.

**No selection by result.** The headline is the `all_in` roster, whatever the single tests say. A live book would hold only sleeves that reached Tier A or B; that version (`passed only`, the budget of a missing sleeve goes to K1) is reported as a second line with the words "chosen after the sleeve tests".

**Exact rule.**
1. d = first session of a month, data through d-1, fill at d. sigma_k = max(6%, sqrt(252) x standard deviation of the sleeve's own net daily returns including idle days, last 252 or 756 sessions, at least 252). A sleeve without 252 returns is absent.
2. raw_k = budget_k / sigma_k, c_k = raw_k / sum. If c_k exceeds its cap, set it to the cap and give the rest to K1. The c_k sum to 1. No volatility target, no correlation estimate.
3. Sleeve series = the frozen grid-average run of the sleeve from its own `dev_start`. Shares drift: share_k (1 + r_k) / (1 + sum of share x r). If any |c_k - share_k| > 2% on day d, set all shares to c_k. Book = sum of share_k x the sleeve's held weights. A row is written when a sleeve has an order or
   the shares are reset; that sleeve takes its new weights, the others keep their drifted ones. K4 is one synthetic instrument: its net return compounded onto NYSE sessions, no further cost here.
4. Overlays add multiple x their held weights, not scaled by shares. If the sum of |w| after netting would exceed 1.3, multiply both by one factor between 0 and 1. A debit costs T-bill + 2.5% (Alpaca charges 6.75% [F] with bills near 4.3%).
5. Net all instrument weights over the sleeves before costs (IEF, TLT, GLD and SPY occur in several). Costs: municipal funds and MUB 15 bp; `"*"` = every other instrument 5 bp; pass the engine the full mapping.

**Benchmarks.** 60/40; K1 alone; SPY with T-bills (Sharpe only). A bought alternative such as the fund AOR is worth showing once its prices are on disk. Paired bootstrap for each, year table, leave-one-sleeve-out (report only).
**Replication.** K1 in its three-asset futures form and K2 on set 1: combine the daily excess returns of the two series (K2 compounded onto French dates) with shares c_k and the 2% band, no netting, no overlays, against 60/40 of French market and US10. Not independent: the replications of K1 and K2 read the same data first.
**Not blind.** The locked period holds development years of K3 and K4 and public results for several sleeves that shaped the priors. It is a check, not a test. Report also without K4 and without gold.
**Falsification in live trading** (implementation only): monthly return off the simulated rule by more than 1.5%, or drawdown beyond 17% in the first year (99th percentile at 8% volatility and Sharpe 0.5, simulated without market data).
**Order of work.** Can be computed only after K1 to K4, O1 and O2 are frozen and run in development. Its text should be frozen **before** the first of them is run.
**Power.** A Sharpe of 0.5 needs about 31 years for 80% power. The honest claim after a good result is "a sensible, cheap, diversified portfolio", not "a proven edge".
**Implementation.** With fractional day orders everything fits 100,000 USD; with whole shares K3 needs the 30-name cell. Several hundred small orders a month, because `mom_div` resets its names on four days; with the 30-name cell about 150.

---

## Rulings of the main session (22 Dec 2026, frozen with this file, before any run)

- Text above taken over from team 1C without changes, unless a ruling here says otherwise.
- Developer, reader of the locked period and re-implementer are three different agents. The developer never sees locked or replication results before the freeze.
- Headline is the average over the grid. No cell is picked, now or later. All cells are shown.
- "Not blind" locked periods are a check, not evidence; then the replication set carries the weight.
- This candidate is one of 13 in the programme's Benjamini-Hochberg correction, whatever happens to it.
- Frozen now, before any sleeve has been run. Roster, budgets, caps and overlays are not changed by sleeve results.
- Criterion 3 is judged against SPY/T-bill and against 60/40; improvement over `rb_core` alone is reported and is a falsification test.
- If a sleeve cannot be computed for technical reasons, its budget goes to K1 and the text says so; that is an amendment, dated.
