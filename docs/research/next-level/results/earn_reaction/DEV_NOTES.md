# earn_reaction: development notes (23 Dec 2026)

**Built.** `scripts/nl/tests_earn_reaction/`: `data.py` (panel, series rules, data check), `rule.py` (the
rule), `report.py`, the three run scripts, 22 tests on made-up prices; constants in
`config/research/earn_reaction.yaml`. Books run through `bench.events`, comparison paths through `bench.series`.

**Development, 2012 to 2018 (survivors only: flattered, decides nothing).** Grid average 0.746 (0.112 to 1.403),
0.507 at 30 bp. Baseline at the same exposure 0.850. Book minus baseline: +0.6% a year at 5 bp, -0.8% at 15 bp
(t -0.68), -2.9% at 30 bp (t -2.41). Per event over the universe: +0.04% (5 sessions, t 0.37), +0.29% (20,
t 1.61), +0.88% (60, t 2.70). Cells: -0.03, 0.65, 0.93. Entering at the close of day 0 changes nothing; without
the volume condition slightly worse. 33 registry rows.

**Ambiguities and my reading.**
1. Medians need half their window (30 of 60, 25 of 50); "eligible" also needs a day-0 return.
2. The company rule is not in the engine: a dry pass through the engine's own day loop (`rule.take`, private
   `_Book` and `_walk`) decides which orders get a slot; only those are run and registered.
3. The no-leverage rule binds more often than the 30 slots (852 against 690 refusals at 60 sessions): held
   positions grow, 27.8 slots are filled on average.
4. Upper bound: the engine refuses an entry on the signal day, so `signal_date` is the session before; the
   rows are labelled lag 0 in the registry.
5. Baseline: a renamed company is out until its first release under the new ticker.
6. Continuation uses every ticker the security master ever saw for the CIK (no dates).
7. 5 bp is the same trades at a third of the cost (no own row). "Best ten" is their share of the sum of trade
   returns per cell.

**Data check.** 4,123 series (2,213 store, 1,910 set). A series for 51% (2012) to 87% (2018) of events; 61 to
139 events a year dropped by the identity check. 11 continuations, 143 stopped series (65 after a deal). **No
held position stopped in development**: the delisting and continuation paths have run on made-up prices only.
The look-ahead probe ran on every fifth ticker (804 columns, 14 cuts, five signal forms: passed).

**For the reader** (commit the code first; the reads refuse uncommitted code).

```bash
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
H=cb4df6582762418c1531f02ca471dc250e04bd432a0e94159abd85d693f04f92
$PY -m pytest -q scripts/nl/tests_earn_reaction/test_earn_reaction.py
$PY scripts/nl/tests_earn_reaction/run_locked.py --reader "<name>" --hash $H --check        # then without --check
$PY scripts/nl/tests_earn_reaction/run_replication.py --reader "<name>" --hash $H --check   # then without --check
```

The locked read needs about 15 minutes and 4 GB; its panel starts 2016-06-01.
