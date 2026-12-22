# Brief for the research groups (lines started 22 Dec 2026)

Read first: `docs/research/department-review-2026-12/DECISION.md` (direction and reasons),
`docs/research/next-level/PROTOCOL.md` (the bar and the rules), `docs/research/next-level/data/INDEX.md`
(what data exists and what is on hold), `CLAUDE.md`.

The desk is a one-person, retail-scale, low-frequency research project (owner in Germany, Alpaca paper account,
Bloomberg data planned later, no live data, no strategy that needs speed or an information advantage). The
owner wants a two-part book: a return-seeking part and a modest, uncorrelated part. Each line below is a
candidate for one of the two parts.

## Stage 1 is evidence only

- **No backtest and no performance number of any kind** for a new idea in this stage. Describing data
  (coverage, counts, dates, missing values) is allowed; returns, Sharpe ratios or equity curves of a rule are not.
  The owner approves a pre-registration before anything is run.
- Every claim has a source: author, year, venue, URL. Say for each source whether you read the full text, the
  abstract or only a search excerpt. A forum post is an anecdote: quote it as experience, never as evidence
  of an edge. Prefer evidence after 2015, net of costs, out of sample or after publication.
- Look for the case against the idea as hard as for the case for it: decay after publication, costs, capacity,
  crowding, crashes, data traps, failed replications, retail implementations that went wrong.
- Do not send project details, names or e-mail addresses to any outside service. Create no accounts, accept no
  terms, enter no keys, buy nothing. If a source needs any of these, write down what it needs and stop there.
- Write only the files named in your task. Do not commit, push, switch branches or touch other worktrees.
  Do not run the pipeline, the paper module or anything that talks to Alpaca.
- Plain English, short sentences, numbers with units and periods. No invented figures. If you could not find
  or check something, say so.

## Data agents, in addition

- Free, public downloads only, into `data/store/ext/<name>/` of the MAIN checkout
  (`/Users/wombacni/Documents/tradestrat_quantdesk/data/store/ext/`), raw files under `raw/`. The store is
  git-ignored and shared with other sessions: **add new folders only, never change or delete an existing file.**
- At most 5 GB per line; check free disk space first; be polite to servers (pauses, no parallel hammering).
  Use a generic client name without personal details. If a server refuses that, stop and report.
- Data files only: never download or run executables or scripts from the web.
- Each dataset gets a data sheet (source, URL, licence or terms as stated on the site, date fetched, coverage,
  survivorship, adjustments, known errors, how it was checked) in your line's `data/` folder in this worktree,
  and the checks of protocol section 7 as far as they apply.
- For everything free sources cannot supply, write the Bloomberg route: which function, fields and universe
  (for example BDH fields, EQS screens with inactive securities, fund NAV tickers), so that a later manual
  export or API pull is specified in advance. Mark what you could not verify without a terminal.
- Python: `/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python`.
