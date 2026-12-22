# Shortlist proposals: common conventions

Each file starts with the YAML front matter of `scripts/nl/bench/prereg.py` (checked with its parser). The main session copies a file to
`prereg/<id>.md`, changes what it wants and freezes it. **Nothing here has been run on data by the lead.** The one breach by a worker is recorded in `../IDEAS.md`.

**Calendar and timing**
- *Session* = date with a SPY price (foreign futures: date in that market's file). `tau(m)` = last NYSE session of calendar month m, known in advance (December 2026: 31 December, not the end of the file).
  `tau-k` = k sessions earlier.
- *Fill day F*: orders fill at the official close of F, the position earns from the next session. Signals use closes through **F-1**. In the bench the weights row is dated F-1 (`lag=1`). Calendar dates are known in advance.
- Weights rows are written only on days with an order, and then carry the full target book. Other days drift. A *band* compares the new target with the drifted weight that the signal computes itself:
  w(1+r)/(1 + sum(w r)), costs ignored, from the last ordered row.

**Prices and rates**
- ETFs: `ext/etf_daily`, total return (`adj_close`). Stocks and closed-end funds: `data/store/daily`, `close` (adjusted). That store ends on 2026-12-11.
- T-bill: `quantdesk.strategies.momentum_rotation.tbill_daily` on DTB3 by observation date. "Excess" = minus this.
- Futures: `load_futures_returns` (same contract). These are already excess returns. Use `run_futures` with `Spec(multiplier=Pointsize, tick_size=SpreadCost, ticks_per_side=1, fee=PerBlock)` from the Carver config, fractional contracts,
  `missing="hold"`. Signals use the index chained from these returns. Reference calendar: dates of the SP500 file; a market without a price that day has return 0 and takes no order.
- Published monthly portfolios: annualise with 12 (the bench parser accepts only 252 and 365 at the time of writing), returns already in excess of bills where the data sheet says so, no further T-bill subtracted. Their sorts are lag 0: label as an upper bound.

**Statistics.** `sd_n` = sample standard deviation of the last n daily returns through F-1. "Grid average" = cells as equal sub-accounts; it is the headline, no cell is ever chosen. Replication applies the grid average of the frozen rule unless the file says otherwise. Stocks:
`missing="hold"`, delisting return -30% for longs and 0% for shorts, the other assumption reported.

**Evidence marks.** [F] read by the lead in the text of the source (PDF text or images; web pages through a fetch tool that returns a summary with the numbers), [f] read by a worker, [A] abstract, [S] secondary summary, [D] blog or personal repository. "Prior" is always a judgement.
**Not blind** marks proposals whose locked period already has a public result that was read during this search. It is then a check, not a test, and the weight lies on the replication set.

**Placebos and robustness runs outside the development period** need their own replication entry in the front matter or are dropped; the bench does not report them otherwise.

---
Frozen on 22 Dec 2026 by the main session: 13 pre-registrations. The git commit that adds them is the time stamp; `frozen.csv` (written by the bench) pins
the hashes. A later change needs a dated amendment in the file, the reason, and a new hash, and may never follow from a result.

Order of work: muni_cef_january, tsy_eom, rb_core, xa_trend, mom_div, crypto_trend, then multi_premium; in parallel ind_trend, xs_premia,
loser_eom, stockbond_flow, eq_composite, index_reversal_live.
