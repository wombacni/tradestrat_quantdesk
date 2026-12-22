# Work plan: from 22 Dec 2026 (new research lines after the department review)

last_update: 2026-12-22 by the review session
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
| `smallcap_quality` | return-seeking, long-only | 1 started |
| `futures_trend_carry` | uncorrelated, modest | 1 started |
| `cef_discounts` | uncorrelated niche | 1 started (data probe with a stop rule) |

Not part of these lines and running elsewhere: `tech_momentum`, `risk_layer`, `restart`, pairs (branches
`research/technical`, `research/restart`). They continue; the owner keeps momentum and technical work open.

## Follow-ups from the review that need no new idea

| Item | Source | Needs |
|---|---|---|
| One next-open entry form of the index reversal, shadowed beside the live book | `teams/C_execution` | pre-registration, owner approval |
| Eight missing log fields in the paper job; fix the IBS check that mixes timing with feed error | `teams/C_execution`, finding 8 | owner's yes (changes the paper job, not a book) |
| Rebuild of the core book: momentum counted once, stated market exposure, sleeves sized on hedged residual risk | `teams/D_portfolio` | pre-registration, owner approval |
| Momentum books on survivorship-free data | `teams/A_evidence`, `teams/C_execution` | data (Bloomberg or an interim source) |
| Written stop rules for the six paper books | `teams/A_evidence` | owner decision |

## Open decisions for the owner

See `DECISION.md` section 7.

## How to resume (for a fresh session)

`git fetch && gh pr list && git worktree list`. Read `DECISION.md`, then this file, then the newest file under
`docs/research/lines/`. Do not start a backtest of a new idea without an approved pre-registration.
