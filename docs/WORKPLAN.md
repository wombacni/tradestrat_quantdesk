# Work plan: from 22 Dec 2026 (new research lines after the department review)

last_update: 2026-12-22 (evening) by the documentation audit
status: in progress

The plan of 21 Dec 2026 (realism rule, sector and VIX research, data layer, paper generation 2) is complete; it is
in the git history of this file. Its realism rule is now in `CLAUDE.md` and `docs/RESULTS.md`.

Direction and reasons: `docs/research/department-review-2026-12/DECISION.md`. Protocol:
`docs/research/next-level/PROTOCOL.md`. Owner preferences: pre-register first and wait for the owner's approval
before any backtest of a new idea; delegate execution to cheaper models, review with the strongest; the owner
approves merges.

## Research lines

Each line goes through the same stages. A stage is done only when its file exists in the repo.

| Stage | Output | Who decides |
|---|---|---|
| 1. Evidence | `docs/research/lines/<line>/EVIDENCE.md`: literature, practitioner experience, data and market access, with sources and what was only read as an abstract | main session reviews |
| 2. Data | Free data in `data/store/ext/<name>/` with a data sheet and the section 7 checks; row in `docs/research/next-level/data/INDEX.md` | main session reviews |
| 3. Proposal | `docs/research/lines/<line>/PROPOSAL.md`: draft pre-registration with a power line (smallest Sharpe the sample can detect) | **owner approves** |
| 4. Pre-registration, development, locked read, re-implementation | as in the protocol | protocol |

| Line | Role | Stage on 22 Dec 2026 |
|---|---|---|
| `smallcap_quality` | return-seeking, long-only | **Closed as a return test (group verdict, 22 Dec).** An allocation choice a fund already delivers; the edge (0% to 1.9% a year, published) is below what any data within reach can detect. One optional question left for the owner: does a "junk" flag predict failures (no returns). `lines/smallcap_quality/EVIDENCE.md`, `PROPOSAL.md` |
| `futures_trend_carry` | uncorrelated, modest | **Closed as a research line (group verdict, 22 Dec).** Trend is an allocation choice, not a question the desk can decide; benchmark fund named. One optional measurement of the fund against the momentum book. `lines/futures_trend_carry/EVIDENCE.md`, `PROPOSAL.md` |
| `cef_discounts` | uncorrelated niche | **Parked (group verdict, 22 Dec).** No pre-registration now. Reopens only if two gates pass in order: an order preview at the owner's live broker (US closed-end funds are probably blocked for EU retail clients, unproven), then a two-hour Bloomberg check of net asset values for dead funds; if the data gate fails, stop. Unlike the other two lines a sound test could decide it (15 years detect a hedged net Sharpe of 0.72). Free data for living funds is in the store. `lines/cef_discounts/EVIDENCE.md`, `PROPOSAL.md` |

All three verdicts are the groups' recommendations; the owner has not yet confirmed them. None of the three
lines serves the return-seeking part of the book.

Also done on 22 Dec: the volatility team's work rerun on the released Cboe indices and VIX futures
(`department-review-2026-12/teams/E2_cboe_rerun`): option selling and the VIX roll stay "not worth it".

## Four follow-up tests (finished, in a pull request)

`tech_momentum` (technical momentum on three time frames), `risk_layer` (common risk rules with stop-losses),
`trend_restart` (buying an uptrend again after a correction) and `pairs_vecm` (stock pairs after a published
thesis) were pre-registered and run on 22 Dec in another session. **All four are Tier C.** Register rows, frozen
files and results are in the pull request from the branch `publish/studies-2026-12`, which waits for the owner's
merge; the pre-registration and result file of `pairs_vecm` are on the branch `research/technical` only. The owner
keeps momentum and technical work open: these four results close four rules, not the area. Guidance for what a more
sophisticated next test has to bring is in `docs/research/KNOWLEDGE_BASE.md`, section "Method ladder".

## Documentation and knowledge base (22 Dec, evening)

Done on the branch `docs/homepage-knowledge-base`: an audit of the documents
(`docs/research/AUDIT-2026-12-22.md`), the history of the research direction (`docs/research/HISTORY.md`), the
knowledge base of every tested or considered hypothesis (`docs/research/knowledge_base.yaml`,
`docs/research/KNOWLEDGE_BASE.md`) and a new README. **Rule from now on: a result is not finished until its
knowledge-base entry exists** (`PROTOCOL.md`, amendment A12). After the merge of `publish/studies-2026-12` the four
follow-up entries lose their "awaiting merge" mark; when the closed-end fund line reports, its entry, the history
and the README status are updated by the main session.

## Follow-ups from the review that need no new idea

| Item | Source | Needs |
|---|---|---|
| One next-open entry form of the index reversal, shadowed beside the live book | `teams/C_execution` | pre-registration, owner approval |
| Eight missing log fields in the paper job; fix the IBS check that mixes timing with feed error | `teams/C_execution`, finding 8 | owner's yes (changes the paper job, not a book) |
| Rebuild of the core book: momentum counted once, stated market exposure, sleeves sized on hedged residual risk | `teams/D_portfolio` | pre-registration, owner approval |
| Momentum books rerun with delisted stocks | `teams/A_evidence`, `teams/C_execution` | free delisted set (about 49% of dead small filers, over 90% for 2019-2024) now usable, `DECISION.md` section 8; `tech_momentum` reports that 72 of the 505 index members of January 2019 still have no price file, so check its result file first; full coverage waits for Bloomberg |
| Written stop rules for the six paper books | `teams/A_evidence` | owner decision |

## Open decisions for the owner

See `DECISION.md` section 7 (item 1 is settled: the Cboe data was released and the rerun is done). Added since:

- Confirm or change the two group verdicts on `smallcap_quality` and `futures_trend_carry`.
- Merge the pull request `publish/studies-2026-12` (four follow-up tests).
- The points the documentation audit left open (`docs/research/AUDIT-2026-12-22.md`, "Left for the owner").

## How to resume (for a fresh session)

`git fetch && gh pr list && git worktree list`. Read `DECISION.md`, then this file, then the newest file under
`docs/research/lines/`. Before proposing a test, search `docs/research/knowledge_base.yaml` for the idea and its
family. Do not start a backtest of a new idea without an approved pre-registration.
