# STATUS T4b (data layer build per docs/DATA_LAYER.md)

Resume: read docs/DATA_LAYER.md section 6, continue with the first WP not marked done. Commit per WP.
Do not push; the coordinator reviews and merges. No live network calls in tests, never write a key.

- [x] WP0 smoke test workflow + scripts/data_smoke.py
- [x] WP1 core (schema, http, budget, calendar)
- [x] WP2 adapters
- [x] WP3 config (data_sources.yaml, market.yaml FX group)
- [x] WP4 (also: run.py market_frames/resolve_all) cache, planner, run
- [x] WP5 validate, consensus
- [x] WP6 pipeline and site
- [ ] WP7 workflow
- [ ] WP8 docs, changelog
