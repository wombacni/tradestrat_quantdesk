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

## Left
1. DONE: A3 and A2 dev (all five candidates run in dev; A2 engine in module)
2. Holdout read ONCE at the end: scripts/research_sector_relative.py holdout b2 b1 a1 [a3 a2]
   (refuses a second read: summary.json gets holdout.read_count = 1)
3. docs/research/sector-relative-results.md, CHANGELOG line, ruff + pytest + pipeline, site check

## Results so far (dev 2013-2021, lag 1, net 5 bp)
- b2 residual momentum: Sharpe 0.91 [0.40, 1.45]; SPY 1.00; lags benchmark; fails baseline CI, alpha t 1.85 vs mom_rot
- b1 high leaders: 0.81 [0.24, 1.49]; DSR30 0.28; fails
- a1 monthly reversal: -0.22 [-0.79, 0.32]; break-even 2 bp; fails all
