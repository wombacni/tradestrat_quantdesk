# QuantDesk: notes for contributors and AI assistants

- Read `docs/PLAN.md` first; strategy logic is explained in `docs/STRATEGIES.md`.
- State of the work and open points for a new session: `docs/HANDOVER.md` (28 Dec 2026).
- Direction of the research (owner's decision of 22 Dec 2026, verdicts on every strategy, what is and is not
  pursued): `docs/research/department-review-2026-12/DECISION.md`. Read it before proposing strategy work.
- What is parked and may be picked up later is in `docs/WORKPLAN.md`, section "Open points". Do not start an open
  point, a pre-registration or a new research area on your own initiative: the owner asks for it first.
  Exception: the research center (`/research-center`, handbook `docs/research/center/README.md`). When the owner has
  started it, its head and its agents (`rc-*`) choose ideas and plans themselves within section 10 of the handbook.
  The goal (section 9 there): find strategies that beat the market, tested so that the result can be trusted.
- Standing rule (owner, 24 Dec 2026): when data gains quality (dead companies get prices, a longer or cleaner
  set), rerun the frozen rules that beat or narrowly trailed their benchmark on it; see `docs/WORKPLAN.md`,
  "Standing rule: retest on better data".
- Before proposing a test, search the knowledge base: `docs/research/knowledge_base.yaml` (one entry per
  hypothesis tested or considered; guide and lessons in `docs/research/KNOWLEDGE_BASE.md`;
  `python scripts/knowledge_base.py find <words>`). A result is not finished until its entry exists:
  add it with the result, then `python scripts/knowledge_base.py render`. `tests/test_knowledge_base.py`
  fails when a record, a result folder or a research line has no entry, or a pre-registered test has neither a strategy
  record nor the reason why not: `docs/RESULTS.md`, "How a result gets onto the site", is the one checklist.
- Backtest contract: strategies return target weights at the close of day t; the engine applies them
  to t+1 returns. Never use data after t inside `run()`. Add a look-ahead test for new strategies.
  Orders for the close must be in by 15:50 ET, so a rule whose signal needs the day-t close is only
  implementable with `lag=1` (signal on data through t-1, filled at the close of t): lag 1 is the
  headline, lag 0 only a labelled upper bound; an intraday price seen before 15:40 ET may replace
  the close if the data has it (state it). See `docs/RESULTS.md`, "Execution lag".
- Parameters belong in `config/strategies.yaml`, not in code. Research-only parameters and grids live in
  `config/research/<family>.yaml`.
- Research results follow the file contract and protocol in `docs/RESULTS.md`.
- The site is static (no build step). Charts are in `site/assets/charts.js` and `charts-*.js`; keep them dependency-free.
- Before pushing: `ruff check . && pytest -q && python -m quantdesk.pipeline --source synthetic`.
- Generated `site/data/*.json` is not committed; the Pages workflow builds it.
- Add a line to `CHANGELOG.md` for user-visible changes.
- Hosting, secrets by name and what runs where: `docs/HOSTING.md`. The site is private (Cloudflare Pages behind a
  login); GitHub Pages is off (`PUBLIC_SITE=off`). The site and the paper job run on GitHub without the owner's
  laptop; the laptop is only for research runs on the local store.
- This repository is public. Never commit licensed or purchased prices, nor the daily series of records that are
  published as statistics only. Those go to the private repository `quantdesk-private` (local clone:
  `data/store/private_site`; set `QUANTDESK_PRIVATE_REPO` to it when writing a record), which the site build reads.
- Never print values from the private overlay or any key in a workflow log: the logs of this repository are public.
