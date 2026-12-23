# pre_announce: development notes (23 Dec 2026)

**Built.** `scripts/nl/tests_pre_announce/` (data, rule, report, three run scripts, 10 tests on made-up data), constants in `config/research/pre_announce.yaml`. Panel, series rules, members, holding values and clustering are imported from `earn_reaction`; books run through `engine.run_weights`.

**Development, July 2012 to December 2018 (survivors only: counts neither way).** Grid average excess Sharpe 0.316 (-0.335 to 0.943); baseline 0.687. Book minus baseline a year: -2.1% at 5 bp, -3.8% at 15 bp (t -1.88), -6.3% at 30 bp. Expected minus non-announcers: 0.11% a month (t 0.74); top fifth -0.05%. Hit rate 88%. Falsifier 1 would be passed; 2 and 3 would fail. 22 registry rows.

**Readings of the text.**
1. `members` unchanged, so any calendar form makes a member; only form 8-K counts for regular, expected and C.
2. "In the 30 (365) days to D": after D-30 (D-365), up to D.
3. Ties by ticker without the `S:` prefix. Fifths: linear percentile; the readings take it over members with a close on L.
4. The control holds fewer names than the book where the top fifth lacks non-announcers.
5. "All expected" includes those without a C.
6. Sale at the end: a zero row dated the second last session. The first fill (29 June 2012) is before the window.
7. Whole shares: number fixed at D.
8. "Releases in March, June, September, December": all releases of the past 365 days (6 to 7% of the top fifth, 2% of all with a C; not the pre-registration's definition of 18% and 5%).
9. Every fetch starts June 2010: the four-year C needs volume from April 2011.

**Data check.** 2,162 sessions, 4,123 series; a month averages 1,036 members, 700 regular, 235 expected, 41 (cell 1) and 30 (cell 4) in the top fifth. No held series stopped, so the delisting bounds change nothing. Probe passed (every fifth ticker, 14 cuts); its one warning is that the month's last session is read from the calendar.

**For the reader** (commit first; the reads refuse uncommitted code; about 20 minutes each).

```bash
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
H=1712122beb2ce4a44679508aeddbefdd238d082f82537511769484991c202ce8
$PY -m pytest -q scripts/nl/tests_pre_announce
$PY scripts/nl/tests_pre_announce/run_locked.py --reader "<name>" --hash $H --check       # then without --check
$PY scripts/nl/tests_pre_announce/run_replication.py --reader "<name>" --hash $H --check  # then without --check
```
