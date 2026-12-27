# Next-level research programme, December 2026: what is in this folder

Thirteen ideas were tested on 22 December 2026 under rules fixed before the first run, and four follow-up tests
the same day under the same rules. None passed. This folder is the public record. Start with `PROTOCOL.md`; the short account is in `docs/research/HISTORY.md`, and every
result has an entry in `docs/research/KNOWLEDGE_BASE.md`.

Later work uses the same folder: the strategy batch of 23 and 24 Dec, the reruns on better data (amendment A16) and the
tests and exploratory maps of 25 Dec. The three crypto tests of 27 Dec are here as well (`crypto_map`, `crypto_models`,
`crypto_engine`). None reached a tier. The list of what is finished is in `docs/WORKPLAN.md`, "How to
resume".

| Path | What it is |
|---|---|
| `PROTOCOL.md` | The rules: timing, costs, statistics, the trial register, the bar (Tier A, B, C) and the dated amendments |
| `audit/AUDIT.md` | Audit of the 30 strategies that existed before the programme (team 1A) |
| `corrections.md` | What the audit led to: 49 records recomputed, before and after (team 2B) |
| `data/` | One sheet per external dataset, the index and the survey of paid sources (team 1B) |
| `ideas/` | 94 ideas from the literature, ranked; the shortlist of 12 and the reserve (team 1C) |
| `bench/` | The shared test bench: design, validation on simulated strategies, statistics sources (team 2A) |
| `prereg/` | The frozen pre-registrations, their hashes (`frozen.csv`) and the rulings on open points (`CLARIFICATIONS.md`) |
| `results/<id>/RESULT.md` | One result per idea; `results/programme_bh.json` is the programme-wide multiple-testing table |
| `registry.csv` | The trial register, append-only: every configuration whose performance was looked at |
| `locked_reads.csv` | Every read of a locked period or replication set: who, when, which data |

Code: `scripts/nl/` (bench, data builds, audit, finishing scripts) and `scripts/corrections/`.
Report for the owner (PDF): linked from the Strategies page of the site.

## Files the documents refer to that are not in the public repository

The programme was developed on a local branch (`research/next-level`). Its pull request was built from a chosen list
of files, because the branch also holds daily weights, contributions and return paths from which prices could be
rebuilt, and the repository is public. These references therefore point to files that exist only on that branch:

| Referred to in | Files | Why they are not here |
|---|---|---|
| `audit/AUDIT.md` | `audit.json`, `analysis.json`, `recompute_headlines.md`, `rederive_*.md`, `second_check.md` | The folder holds daily return paths (for example lag-1 reversal returns). The tables in `AUDIT.md` are complete without them |
| `ideas/IDEAS.md` | `notes/`, `ideas.json` | Raw literature notes of the workers; the ranking and every rejection reason are in `IDEAS.md` |
| `results/<id>/RESULT.md` | `result.json`, `dev.json`, `locked.json`, grids and daily paths | Statistics files over the size limit or with daily series; the figures are in each `RESULT.md` |
| The four follow-up tests (`tech_momentum`, `risk_layer`, `trend_restart`, `pairs_vecm`) | `scripts/tech/`, `scripts/restart/`, `quantdesk/risk_layer.py`, `config/research/tech_momentum.yaml`, `risk_layer.yaml`, `trend_restart.yaml`; the pre-registration and `RESULT.md` of `pairs_vecm` | Each result file ends with: published are the summary and small result files; the code and all daily series stay in the local research store (branches `research/technical`, `research/restart`) |
| Programme status | `PLAN.md`, `STATUS-*.md`, `TEAM_RULES.md` | Working files of the teams; the outcome is in `PROTOCOL.md`, the results and `docs/research/HISTORY.md` |

Anyone with the local branch can read them there. A later decision to publish any of them needs the disclosure check
of amendment A10 in `PROTOCOL.md` first.
