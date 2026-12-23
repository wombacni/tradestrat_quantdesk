# slope_rank: development notes

**Built.** `scripts/nl/tests_slope_rank/` (rule, data, report, foreign, run_dev, run_locked, run_replication, tests),
`config/research/slope_rank.yaml`. Joined panel and R1/R2 imported. Development 2002 to 2018 only; before 2011
survivors only, so it counts neither for nor against.

**The book (Clenow 2015) was not read.** My readings: annualisation exp(252 b); windows are the stock's own last
closes; top fifth = floor(0.2 x ranked); no sale for a 15% gap; resize before buys; buying stops at the first name
that does not fit into cash; no price floor; weeks counted from the week of 1 Jan 2001; a held name without a close
for more than 5 sessions is written off at -30%; row 3 and 5 follow each phase; row 5's count is fixed at the
month's first decision.

**One departure from "weights drift".** The engine needs a weight for every name, so in a week with a trade an
untraded name is set to its weight at the decision close; the engine trades back its one-day move. Measured in
`result.json` under `turnover` (asked against engine).

**Row 5** can concentrate: with few names held at a month's start, later buying raises the sum on the same short
list (largest weight in development 34%; headline 12%).

**Row 6** runs `ndx_leaders` unchanged (first fill 1 Feb 2002) on this panel, with R2 applied.

**Data check** (`data_check.json`): 254 to 492 names ranked (median 342); no member day without high and low; one
close outside them; R2 repaired 4 of 7 listed moves; 351 membership intervals without any series.

**Commands for the reader** (not the developer; commit the code first; `--check` first, then without it):

    export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
    PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
    H=83324aead1cf4e9e0453a6268440ba5877f4b161a9e362f55f38b9f9c4771c2a
    $PY scripts/nl/tests_slope_rank/run_locked.py --reader "<name>" --hash $H --check
    $PY scripts/nl/tests_slope_rank/run_replication.py --set five_foreign_indices --reader "<name>" --hash $H --check
    $PY scripts/nl/tests_slope_rank/run_replication.py --set french_49_industries_1927_1999 --reader "<name>" --hash $H --check

Each preflight runs the probe on development data (about 5 minutes, 3 GB). All three `--check` runs passed on
23 Dec 2026; nothing was read.
