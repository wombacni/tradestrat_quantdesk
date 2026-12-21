# STATUS T2: sector-relative research (docs/research/sector-relative-plan.md)

Branch: worktree-agent-aa3616d6505a8a374. Realism rule: lag 1 headline, lag 0 upper bound.

## Done
- Plan amended (lag 1 headline) before any run.

## Done (cont.)
- quantdesk/strategies/sector_relative.py + tests/test_sector_relative.py (look-ahead, peer shuffle, size rule, lag)
- config/research/sector_relative.yaml frozen; scripts/research_sector_relative.py (dev / holdout phases)
- Dev phase run (lag 1 headline, lag 0 bound) for b2, b1, a1; records in history/snapshots/local-2026-12-21/
  (sector_rel_resid_mom, sector_rel_high_leaders, sector_rel_reversal_monthly). frozen.json per record.
- Run: export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store SR_CACHE=<scratch>; 
  python -W ignore scripts/research_sector_relative.py dev b2 (the panel cache is rebuilt if SR_CACHE is empty, ~2 min)

## Done (final)
- All five candidates run (dev, lag 1 headline + lag 0 bound) and holdout read once. Results doc:
  docs/research/sector-relative-results.md. CHANGELOG line added. ruff, pytest, pipeline pass.
- Verdicts: b2 lags_benchmark, b1 lags_benchmark, a1 loses, a3 loses, a2 loses. None added to config/strategies.yaml.

STATUS: DONE
