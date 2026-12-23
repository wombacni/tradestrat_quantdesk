# tech_energy_barbell: development notes (23 Dec 2026)

**Built.** `scripts/nl/tests_tech_energy_barbell/`: `rule.py`, `data.py`, `report.py` (probes, runs, statistics),
`run_dev.py`, `run_locked.py`, `run_replication.py`, 22 tests; constants in `config/research/tech_energy_barbell.yaml`.
Development ran twice with identical numbers: 110 registry rows, 55 distinct books. Locked period, side read and French set: not read.

**Data check, 1998-12-22 to 2018-12-31, 5,038 sessions: passed.** No duplicates, non-positive prices or stale runs.
No gaps against the NYSE holiday rules except nine special closures. Month ends agree. Moves above 15%: XLF 6, XLE 2,
XLK 1, QQQ 1 (2001, 2008-09), none on a split or dividend day. Adjusted closes carry the dividends. First prices:
nine funds 1998-12-22, SPY 1993-01-29, QQQ 1999-03-10.

**Unclear points and my reading.**
1. "Second session after both funds have a price": decided at the first close (22 Dec 1998), filled at the second.
   The window starts with two flat days.
2. Month ends come from the holiday rules; a special closure on such a day would skip that reset.
3. The probe's `ok` needs weights that react to prices. Calendar books cannot: they must `pass`; `past_pair` is `ok`.
4. Comparison 5: 1,260 returns through the decision day; first choice 2003-12-31; T-bills before. Its statistics
   start at the first holding day, its registry Sharpe covers the whole window.
5. Comparison 4 in the locked period: the book bought in 1998 and, added, one bought at the period's first fill.
6. Added: XLK and XLE alone (`C4_parts`), to measure Booth and Fama's quantity beside the approximation.
7. "At most 130 registry rows": read as distinct books (126). Rows: 55 a development run, 56 locked, 13 side, 71 French.
8. The bench takes only purpose `replication` on a replication panel: the French "robustness" rows carry it, with a
   note. On the locked panel, hold books carry the whole grid as parameter.
9. French set: lag 0, first purchase end of June 1926. "Return minus the market's": mean and compound difference.
10. "Paired difference not positive": the sign of the point estimate.
11. Readers' runs use `missing="hold"`, so a missing price cannot waste the read (counted under `diagnostics`).

**For the reader** (commit the code first: the scripts refuse uncommitted code).

```bash
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
H=baa1015f0e5ca6c398f8f4eff8a669ecb5aad8913f4e5890ee728bcce959df28
$PY scripts/nl/tests_tech_energy_barbell/run_locked.py --reader "<name>" --hash $H --check
$PY scripts/nl/tests_tech_energy_barbell/run_locked.py --reader "<name>" --hash $H
$PY scripts/nl/tests_tech_energy_barbell/run_replication.py --reader "<name>" --hash $H --check
$PY scripts/nl/tests_tech_energy_barbell/run_replication.py --reader "<name>" --hash $H
```

Outputs: `locked.json` (rank carry, falsifiers), `side_after_the_claim.json`, `replication.json`.
