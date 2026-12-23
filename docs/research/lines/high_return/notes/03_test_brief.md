# Brief for the agents that design and develop a strategy test (lead, 23 Dec 2026)

You design one pre-registered strategy test and, after the lead has frozen it, develop it on the desk's test bench.
The owner asked for proper backtests of trading strategies, on the longest history available, with the first
results on the site. Context: `02_hunt_brief.md` in this folder (the owner's feedback and the data the desk has).

Worktree: `/Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/determined-lovelace-e779e9`.
Python: `/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python`. Data: set
`QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store`; external sets are under
`data/store/ext` of the main checkout and are found by the loaders (`scripts/nl/data/loaders.py`). The store is
read only except your own results folder `data/store/nl_results/<id>/`. At most 2 processes and 4 GB. No commit, no
push, no branch switch; do not touch `config/paper.yaml`, `history/paper/`, `.github/`, existing records or other
agents' test folders. Other agents work in this worktree at the same time on other tests: write only your own files.

## Read first

- `docs/research/next-level/PROTOCOL.md`: sections 3 to 8 and amendments A1, A5, A9, A10, A12, A13.
- `scripts/nl/bench/README.md` and `docs/research/next-level/bench/DESIGN.md`; the docstring of
  `scripts/nl/bench/prereg.py` (the front matter of a pre-registration).
- The pattern to follow: `docs/research/next-level/prereg/tech_energy_barbell.md` (written today) and one older
  one close to your kind of rule (`ind_trend.md` for index and industry data, `rb_core.md` for ETFs, `mom_div.md`
  and `tech_momentum.md` for stocks), with its test folder under `scripts/nl/tests_<id>/` and its result under
  `docs/research/next-level/results/<id>/`.
- The data sheets of the sets you use (`docs/research/next-level/data/*.md`, the "do not use for" parts) and
  `docs/research/KNOWLEDGE_BASE.md` section 4 (what has been read) and section 5 (rules before a test).

## Phase A: the pre-registration (then stop and hand back)

Write `docs/research/next-level/prereg/<id>.md` with valid front matter and a text of at most about 700 words:
why this test, the prior, the mechanism, the exact rule (complete enough to re-implement from the text alone), the
comparisons (each a registered row), the readings, the replication sets with exact definitions, data warnings, a
power line, a trial cap, and what a second version would change if the first run disappoints. Rules:

- **Longest history.** The development and locked periods use the tradable instruments. Every test also names at
  least one replication set on longer or other history (index or industry histories from 1926 or 1928, other
  countries, published portfolios built on the complete US stock history), and says why it has not been used for
  this rule. A long-history set that is not tradable (a price index, a published portfolio) is evaluated as the
  protocol says for such sets. New long series (gold from 1968, long US monthly data, long German index series)
  are being added today under `ext/long_history`; if your design needs one, name it and check with `ls` whether it
  has arrived; do not download anything yourself.
- **Granularity** (owner's instruction of 23 Dec 2026). The text has a section "Data granularity" that states:
  what the rule needs to be *decided* (monthly values, daily closes, daily high and low, the open, a price at a
  time of day, the time of an announcement) and what it needs to be *filled* as a person would trade it (a close
  order placed by 15:50 New York time, an open order, a stop order working during the session); whether the store
  holds that granularity for the whole test period (1-minute bars exist only for SPY and QQQ from 2016 and a DAX
  CFD from 2013; single-stock opens are reliable from about 2008; index highs and lows are real only from the year
  the data sheet gives); and for every place where the data is coarser than the rule needs, the exact assumption
  made (for example: a stop is checked on the close and filled at the next close; a long-history set is monthly,
  so the rule is evaluated at month ends only) and the direction in which that assumption can bias the result. A
  rule whose result would depend on an intraday path the store does not have is changed to a form daily data can
  execute, and the text says so.
- **Periods.** Development to 31 Dec 2018 and locked from 2 Jan 2019 unless your brief says otherwise. Nothing in
  the US data is unseen: say "not blind" and set `max_tier: B`.
- **Fixed in advance.** Every parameter comes from the source or is stated with its reason. A small grid whose
  average is the headline is preferred to one chosen cell. Lag 1; costs as in the protocol (5 bp a side for stocks
  and sector funds, 2 bp for SPY, QQQ, GLD, TLT); financing above 1 times at T-bill plus 2.5%.
- **Comparisons.** Always the index, and the plain or simpler form of the same rule held at the same exposure.
- **Falsifiers** that the data can decide, and the statement of what it cannot decide.
- In Phase A you may look at coverage, dates and fields of data. You compute **no return and no performance** of
  the rule or of anything else.

Check the file: `PYTHONPATH=scripts/nl:. <python> -m bench.prereg check`. Then hand back: the full front matter, a
summary of the rule in at most 150 words, and every point where you had to decide something the brief left open.
The lead reviews, commits and freezes the file, and then sends you the go for Phase B. Do not start Phase B before.

## Phase B: development (only after the lead's go)

As in the bench README: `scripts/nl/tests_<id>/` with `data.py` (fetch functions and data checks), `rule.py`,
`run_dev.py` (look-ahead probe first; stop if it is not ok), `run_locked.py` and `run_replication.py` (written and
tested, NOT run on real locked or replication data: a different agent reads them once), and a pytest file on
made-up prices. Development data only through `guard.dev_panel`. Results: a small
`docs/research/next-level/results/<id>/result.json`, daily paths only in `data/store/nl_results/<id>/`, and
`DEV_NOTES.md` (at most 400 words: what was built, ambiguities and how you read them, data check, exact commands
for the reader). `ruff check` on your folder and your pytest must pass. Hand back the development headline with
interval, the comparisons, the ambiguities, the number of registry rows and the commands for the reader.
