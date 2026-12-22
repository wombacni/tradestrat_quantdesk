# QuantDesk: notes for contributors and AI assistants

- Read `docs/PLAN.md` first; strategy logic is explained in `docs/STRATEGIES.md`.
- Direction of the research (owner's decision of 22 Dec 2026, verdicts on every strategy, what is and is not
  pursued): `docs/research/department-review-2026-12/DECISION.md`. Read it before proposing strategy work.
- Backtest contract: strategies return target weights at the close of day t; the engine applies them
  to t+1 returns. Never use data after t inside `run()`. Add a look-ahead test for new strategies.
  Orders for the close must be in by 15:50 ET, so a rule whose signal needs the day-t close is only
  implementable with `lag=1` (signal on data through t-1, filled at the close of t): lag 1 is the
  headline, lag 0 only a labelled upper bound; an intraday price seen before 15:40 ET may replace
  the close if the data has it (state it). See `docs/RESULTS.md`, "Execution lag".
- Parameters belong in `config/strategies.yaml`, not in code. Research-only parameters and grids live in
  `config/research/<family>.yaml`.
- Research results follow the file contract and protocol in `docs/RESULTS.md`.
- The site is static (no build step). Charts are in `site/assets/charts.js`; keep it dependency-free.
- Before pushing: `ruff check . && pytest -q && python -m quantdesk.pipeline --source synthetic`.
- Generated `site/data/*.json` is not committed; the Pages workflow builds it.
- Add a line to `CHANGELOG.md` for user-visible changes.
