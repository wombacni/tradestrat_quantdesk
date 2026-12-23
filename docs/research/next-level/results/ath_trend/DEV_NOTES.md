# ath_trend: development notes (23 Dec 2026)

**Built.** `config/research/ath_trend.yaml` and `scripts/nl/tests_ath_trend/` (`data`, `rule`, `report`,
three run scripts, 11 tests on made-up prices). R2 is imported and applied to the bars too. Ruff and pytest
pass.

**How the slot book runs.** The bench's event engine does not refuse a second order for a held symbol, and
here the next entry depends on what is held. So the entries are decided inside the engine's own day loop
(`rule.walk`); the orders taken are then run again by `events.run_events`, which writes the registry row.
The two agree to 1e-9 a day in all 43 slot books.

**Readings of unclear points.**
- A signal needs an ATR (30 of the last 42 ranges), or no stop could be set.
- A name sold today was held when its signal came: it is not bought back at the same close.
- Cash, not the slot count, is the limit. Winners grow, so the account is full at about 33 positions; no
  day has 40. Nearly all signals are refused for lack of cash, never for lack of a slot.
- Placebo pool: eligible members with an ATR, in column order; quota = the cell's signals of names not held.
- Equal weight and momentum start at the first month end (31 Jan 2005): one month in cash.
- "No slots" and the foreign books use an own day loop (checked against the engine to 1e-10), registered
  as series. Abroad one row per pooled book; country parts are saved, not registered.
- Abroad a series that ends while held returns 0% (as `tech_momentum`).
- The result over initial risk uses the net trade return.

**Data check (development).** 4,779 sessions, no gap; no member day without high or low, none inverted.
Can signal: 270 members at the end of 2005, 376 in 2015, 435 in 2016 (35 from the delisted set), 463 in
2018. R2 rescaled four moves. No held series ended, so the delisting rows equal the rule. Probe: no
look-ahead in signal, priority, eligibility and stops at 10 dates.

**Registry.** A first run stopped after 8 rows on my own self-check (the walk had not charged financing on
a rounding-size overdraft). Those rows are marked invalid; the rerun wrote 50 (3 dev, 47 robustness: two
above the 45 I had stated).

**For the reader** (hash `2939e3dfa9f11e1ff3f81adbb69f1a6c4fdf8e040dacd071e5ff9f5097b82915`; commit the
code first, the scripts refuse uncommitted code):

```bash
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
$PY scripts/nl/tests_ath_trend/run_locked.py --reader "<name>" --hash <hash> --check       # then without --check
$PY scripts/nl/tests_ath_trend/run_replication.py --reader "<name>" --hash <hash> --check  # then without --check
```

Development again: `run_dev.py --overwrite` (`--reuse-probe` skips the 12-minute probe). Neither the
locked period nor the foreign set has been read.
