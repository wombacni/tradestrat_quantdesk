# Work plan: 21 Dec 2026 (owner away; work runs autonomously)

last_update: 2026-12-21T23:35+01:00 by main session (all tasks merged and checked live)
status: complete

The owner asked, on 21 Dec 2026 at 18:13 CET, for the following, to be pushed and merged without asking:
1. Run the sector-relative and VIX research plans (`docs/research/sector-relative-plan.md`, `docs/research/vix-plan.md`).
2. Remove timing advantages that cannot be traded in real life (the realism rule below) from tests.
3. Make the changes live: PR #12 merged at 18:30 CET, Pages deploy started.
4. Overhaul the data layer: multi-source aggregation (Twelve Data, Yahoo, optional Finnhub), cross-checks, deviation tracking, API-limit budgeting, hourly market refresh. The Twelve Data key goes into the GitHub secret `TWELVEDATA_API_KEY`, which the OWNER sets: never write a key into the repo, a file, a log or a URL.
5. Work in parallel on cheaper models (Sonnet/Haiku), with Opus for design and review. Merge after review and green CI.

## Data layer decisions (owner, 21 Dec 18:50)
- Twelve Data is primary wherever it is at least as good; Yahoo only fills coverage gaps or cross-checks.
- The browser never calls a data API. Scheduled Actions runs fetch server-side into static JSON, so page views cost no credits.
- A small quote/history cache is committed to the repo (allowed by the owner) with per-asset-class TTLs. Runs refetch only stale items of open markets, within the credit budget with 20% headroom. Every value carries an "as of".
- The key is NOT stored in the repo (it would be public; the owner was told). It lives only in the GitHub secret `TWELVEDATA_API_KEY`, which the owner CREATED on 21 Dec at 18:26 CET (confirmed by name). The build degrades without it, and the footer says which source is live. A workflow_dispatch smoke test confirms real free-plan coverage before the schedule relies on it.

Owner decision pending: Twelve Data Basic is licensed for internal non-display use; the site is public. The `display` switch stays ON (owner wants TD shown); raise it in the final summary.

## Realism rule (applies to every new or rerun test)
An order for the close of day t must be submitted by 15:50 ET (Alpaca market-on-close cutoff), so a decision can
only use information available by about 15:40 ET on day t. In daily-bar tests that means: **signals use data
through the close of t-1; the position is entered at the close of t and earns from t+1** (one more day than the
engine contract in CLAUDE.md, "lag 1"). The VIX closes at 16:15 ET, so VIX(t-1) is the latest usable value.
Report lag 1 as the headline and the same-close version (lag 0) only as a labelled, non-implementable upper bound.
Exception: rules that use an intraday price observed before 15:40 (1-minute bars) may use it, stated explicitly.

## Tasks
| # | Task | Model | Branch / location | Status |
|---|---|---|---|---|
| T1 | Realism: lag option in the engine and research scripts, RESULTS.md protocol, lag-1 rerun of the paper-book records, report | Sonnet | PR #13 | DONE, merged 19:25 |
| T2 | Sector-relative research per plan, lag-1 headline | Sonnet | PR #14 | DONE, merged: null result, all 5 fail |
| T3 | VIX research per plan, lag-1 headline | Sonnet | PR #15 | DONE, merged: no overlay passes; S1 research-only |
| T4a | Data layer design + API-limit research -> `docs/DATA_LAYER.md` | Opus | main | DONE 19:40 |
| T4b | Data layer build per T4a (WP0 smoke test first; 30-min cadence; cache on branch market-cache) | Sonnet | PR #16 | DONE, merged 22:33; fixes from the first live run in PR #19 |
| T6 | Paper model book: replay the ETF reversal from the 15:38 inputs (or label it a lag-0 upper bound); compare the IEX and SIP high/low (see docs/research/realism-lag1.md) | Sonnet | PR #18 | DONE, merged 22:41 (the IEX and official IBS are logged daily in `ibs_check.csv` from 4 Jan) |
| T7 | Strategies page: overlay tests listed apart, method notes for the sector strategies | main session | PR #17 | DONE, merged 22:36 |
| T8 | Market clock: timed runs start on time; close run 45 minutes after the NYSE close; chat consent replaces the GitHub approval | main session | PR #20, #21 and the one after | DONE |
| T5 | Opus review of each, feedback, merge PRs after green CI, update this file | main session | | DONE |

## Open after this batch
Owner decisions and setup:
- Twelve Data Basic is licensed for internal, non-display use and the site is public: keep `display` on, upgrade, or switch it off in `config/data_sources.yaml`.
- Paper book: the Alpaca paper account must be flat (no positions, no open orders) before 4 Jan 2027. All six books were approved by the owner in chat on 21 Dec 2026.
- Optional free keys `FINNHUB_API_KEY` and `FRED_API_KEY` add a third quote source and a yield check.
- If a held reversal ETF has no 15:38 snapshot value, the live book sells it while the model book holds it. Holding in both would be more consistent; it changes trading behaviour, so it waits for the owner.

Small follow-ups: rerun the VIX overlays on the lag-1 base records; complete `frozen_params` in the research records.

## How to resume (for a fresh session)
`git fetch && gh pr list && git branch -a | grep worktree-agent && git worktree list`. Each agent branch has a
`STATUS-<task>.md` at its root with what is done and what is left. Continue unfinished tasks from there, review
(correctness, look-ahead, the realism rule, no secrets), open or update the PR, merge after green CI, mark the
task done here, and set `status: complete` when all are merged. Owner preferences: memory files in
~/.claude/projects/-Users-wombacni-Documents-tradestrat-quantdesk/memory/.
