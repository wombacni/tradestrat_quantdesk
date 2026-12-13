# QuantDesk

A research dashboard for systematic trading strategies: **pairs trading**, **momentum** and
**ETF-vs-basket tracking-error** strategies, backtested daily on free market data and published
as a static site on GitHub Pages.

```
config/strategies.yaml ──► quantdesk (Python) ──► site/data/*.json ──► site/ (static dashboard)
                                ▲                                         │
                    Yahoo Finance / Stooq                       GitHub Pages, rebuilt every
                    (via GitHub Actions)                        weekday after the US close
```

## What's in here

| Path | What it is |
|---|---|
| `config/strategies.yaml` | Every strategy and its parameters. Change a number here, push, and the dashboard rebuilds. |
| `quantdesk/` | Python engine: data loading, backtester, metrics, strategies, JSON export. |
| `quantdesk/strategies/` | One module per strategy family (`pairs`, `momentum`, `etf_tracking`). |
| `site/` | The dashboard: plain HTML/CSS/JS, no build step, dependency-free SVG charts. |
| `scripts/build_changelog.py` | Turns git history into the dashboard's Changelog page. |
| `history/metrics.csv` | Headline metrics recorded by every scheduled run, so you can see how results evolve. |
| `.github/workflows/` | `ci.yml` (lint, tests, smoke run) and `pages.yml` (data build + Pages deploy). |
| `docs/` | The plan and the reasoning behind every choice. Start with [`docs/PLAN.md`](docs/PLAN.md). |

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# real data (needs internet access to Yahoo Finance)
python -m quantdesk.pipeline
# or offline, with clearly-flagged synthetic prices
python -m quantdesk.pipeline --source synthetic

python scripts/build_changelog.py
python -m http.server -d site 8000      # open http://localhost:8000
```

Tests and lint: `pytest -q && ruff check .`

## Documentation

- [`docs/PLAN.md`](docs/PLAN.md): vision, architecture, roadmap
- [`docs/DATA.md`](docs/DATA.md): data sources, their limits, and how data flows
- [`docs/STRATEGIES.md`](docs/STRATEGIES.md): how each strategy works, its biases, and which other
  strategies (arbitrage, market making, ...) fit this setup
- [`docs/DASHBOARD.md`](docs/DASHBOARD.md): design system and page layout
- [`CHANGELOG.md`](CHANGELOG.md): human-written release notes (the dashboard also shows every commit)

> Research tool, not investment advice. Backtests on daily closes overstate what is achievable;
> see the bias notes in `docs/STRATEGIES.md`.
