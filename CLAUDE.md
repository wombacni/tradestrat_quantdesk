# QuantDesk: notes for contributors and AI assistants

- Read `docs/PLAN.md` first; strategy logic is explained in `docs/STRATEGIES.md`.
- Backtest contract: strategies return target weights at the close of day t; the engine applies them
  to t+1 returns. Never use data after t inside `run()`. Add a look-ahead test for new strategies.
- Parameters belong in `config/strategies.yaml`, not in code. Research-only parameters and grids live in
  `config/research/<family>.yaml`.
- Research results follow the file contract and protocol in `docs/RESULTS.md`.
- The site is static (no build step). Charts are in `site/assets/charts.js`; keep it dependency-free.
- Before pushing: `ruff check . && pytest -q && python -m quantdesk.pipeline --source synthetic`.
- Generated `site/data/*.json` is not committed; the Pages workflow builds it.
- Add a line to `CHANGELOG.md` for user-visible changes.
