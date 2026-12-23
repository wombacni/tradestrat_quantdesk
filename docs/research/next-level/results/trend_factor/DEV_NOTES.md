# trend_factor: development notes (Phase B, 23 Dec 2026)

**Built.** `scripts/nl/tests_trend_factor/`, `config/research/trend_factor.yaml`. Panel, R1, R2 and fetch functions imported from `learned_weights_v2` and its parent. Data check ok, look-ahead probe ok (9 dates), 8 tests on made-up data.

**Source.** The journal (JFE) text was not read. The lags 3 to 1,000 days are second hand (a 2026 public replication and our hunt note). The 2013 working paper, which was read, uses 1 to 200.

**Readings (development counts neither for nor against).** `result.json`, `readings_1_to_2.json`. Forecast rank correlation +0.013 (t 1.4), momentum +0.005 (t 0.3). The regression cell's single coefficients are unstable and offset each other (nearly collinear signals); the ridge cell is stable and mostly short-term reversal.

**One defect, fixed after the first run.** The planned calendar holds 29 and 30 Oct 2012 (market shut), so October 2012 had no decision day: 167 months. Unforeseen closures are now left out (decision on 26 Oct, fill 31 Oct). The 7 rows of the first run are marked invalid; 7 valid rows. Headline moved by under 0.001 in Sharpe.

**Ambiguities, as read.**
- "After momentum": the forecast's ranks regressed on momentum's ranks each month.
- A month is dated by the day its return ends (168).
- Abroad, falsifier 4 uses one pooled cross-section (local-currency returns, so country moves enter); per country and the country mean are beside it.
- OSAP "quintile 5 of the size-screened set" is read minus the mean of its five.
- Ridge z-scores are taken over the regression month's stocks.

**Data.** Eligible names: 219 at the first regression (30 Dec 2003), 476 at the end of 2018; the pre-registration's 261 was a coverage estimate. No held series ended in development, so the delisting rows equal the headline. AIG's 1,000-day signal reaches 69 (median 0.8) in 2009 to 2011: such values can steer the regression; nothing is winsorised.

**Reader** (after the code is committed; another team; `H=779cf99eb3ae066d48c801937220a0d40f3aae912ea3fd27183285e53e09c4a2`):

```
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
P=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python; D=scripts/nl/tests_trend_factor
$P $D/run_locked.py --reader "<name>" --hash $H --check      # then without --check
$P $D/run_replication.py --set foreign --reader "<name>" --hash $H   # after locked
$P $D/run_replication.py --set osap --reader "<name>" --hash $H
```

`--check` forms: locked and osap passed; foreign refuses until `locked.json` exists (its path ran on made-up data).

**Open.** The knowledge base entry is not written (shared file).
