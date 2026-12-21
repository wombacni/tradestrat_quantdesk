# STATUS T3 (VIX research, docs/research/vix-plan.md)

State: STARTED. Resume: read this file, `git log --oneline`, then continue with the first rule not marked done.

Design (fixed before any result): lag 1 headline (m for return day d = signal through d-2), lag 0 = labelled upper bound,
lag 2 = criterion 6; variants (2x cost, lag 0, lag 2) reuse the headline fold choices and frozen parameters.
Walk-forward: expanding, calendar-year test folds, plateau selection, embargo 5; overlays pooled over the five
momentum/book targets (equal-weight), first test year 2010. Per rule: `python scripts/research_vix.py <rule> dev`
(freezes `config/research/vix_frozen.json`, holdout untouched), then `<rule> final` (reads the holdout once, writes records).

## Done
- (nothing yet)

## Left
- plumbing + look-ahead harness, S1, O1, O3, O2, S2, S3, report docs/research/vix-results.md, CHANGELOG, final checks

## Results so far
- none
