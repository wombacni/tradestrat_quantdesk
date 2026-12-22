# Common brief for all research teams (read fully before starting)

You are one research team in a department review of the QuantDesk project at
<repo> (a one-person, retail-scale, long-run systematic trading
research desk: free/cheap data, Alpaca paper account, static dashboard). The department lead will merge the
teams' reports into one PDF for the owner. The owner's question: which strategies are (by our own research) the
most promising, and should we continue building the desk the way we did, or revise the research focus and
explore other trading possibilities?

## State of the project (22 Dec 2026)
- After an audit, all 49 research records were recomputed under one convention (tradable fills / lag 1, T-bill
  on idle cash, Sharpe in excess of T-bill, settings chosen on earlier years only). NO strategy passes.
  Corrected table: top of docs/STRATEGIES.md. Details: docs/research/next-level/corrections.md,
  docs/research/next-level/audit/AUDIT.md.
- Best-looking records: portfolio_core (SR 0.99 [0.49,1.53], 2022+ 0.53), meanrev_etf_opt_1540 (SR 0.80, the
  15:40 ET intraday-snapshot variant of the index-ETF IBS reversal), mom_rot_ndx100 (IR 0.42 vs QQQ, alpha
  4.3%/y t=0.9), mom_rot_sp500 (IR 0.25), vix_term_regime (SR 0.93 but 2022+ 0.01), portfolio_multi (SR 1.15,
  components chosen after the fact), DAX opening range (SR ~0.5, dies at double cost).
- December 2026 programme: 13 pre-registered new ideas (docs/research/next-level/: PROTOCOL.md, ideas/, prereg/,
  results/, registry.csv, locked_reads.csv; code scripts/nl/): none passed.
- Six books run in an Alpaca PAPER account since 22 Dec 2026 (config/paper.yaml, docs/PAPER_WORKFLOW.md).
- Another session is working right now in git worktrees under .claude/worktrees/ (tech_momentum, "restart"
  momentum-after-correction, pairs). Do not duplicate or disturb that work.
- Key docs: docs/PLAN.md, docs/STRATEGIES.md, docs/RESULTS.md (file contract + protocol), CLAUDE.md.
- Records: history/snapshots/local-2026-12-22/<id>/ (returns.csv, summary.json, meta.json, folds.json,
  costs.json ...; older runs in sibling folders). Data: data/store/ (daily/*.parquet, intraday/, meta/, and
  ext/: french, aqr, jkp, osap, crypto, cboe_vix_futures, cboe_indices, vol_etps, futures_proxies, etf_daily,
  index_daily, intl_stocks, fx_rates, muni_cef, us_stocks_delisted, calendars). Index: docs/research/next-level/data/INDEX.md.
- Python: <repo>/.venv/bin/python (pandas, numpy available).

## Hard rules
1. The project directory is READ-ONLY for you, including .claude/worktrees/. Do not edit, create, delete, git
   add/commit/checkout/stash anything there; do not append to registry.csv or locked_reads.csv; do not run the
   pipeline, the paper module, fetch scripts, or anything that talks to Alpaca or uses API keys.
   Write ONLY inside your team folder (given in your prompt) under
   <teams>/.
2. Realism rule: daily signals use data through close t-1, are filled at the close of t and earn from t+1
   ("lag 1"). Same-close results only as a labelled, impossible upper bound. Costs always included and stated.
3. Holdout discipline: read docs/research/next-level/PROTOCOL.md. For any NEW idea you test yourself, use data
   only up to 2021-12-31 (development period); never compute performance of a new idea on 2022-onward data, so
   a later pre-registered run still has an unseen holdout. Already published holdout numbers of existing
   records may be cited and re-analysed.
4. Everything you compute yourself is EXPLORATORY, not pre-registered: say so, count and report how many
   variants you tried (all of them, including the bad ones), and never present the best of several as the result.
5. Label every number as (a) taken from a project record (give the file) or (b) computed by you (give the
   script path in your team folder). No invented figures. If something could not be checked, say so.
6. No personalised investment advice; this is a research assessment of a paper-trading project.
7. Web research is allowed where your prompt says so; cite sources (author, year, venue or URL). Do not send
   any project details, names or emails to external services.

## Deliverables (in your team folder)
- REPORT.md: max ~900 words, structure: Question / What we did / Findings (with numbers and uncertainty) /
  Verdict / Recommended next steps (ranked, with the expected cost in effort and data).
- figures.json: every number you want in the final PDF, as a flat list of
  {"label":..., "value":..., "unit":..., "source": "record:<path>" | "computed:<script>", "note":...}.
- Optional chart data as CSV files (chart_<name>.csv, tidy columns, with a one-line description in REPORT.md).
- Scripts you ran.
Your final message back: a summary of at most 350 words with the verdict first, the 5 most important numbers,
and anything you are unsure about. Plain text, no preamble.
