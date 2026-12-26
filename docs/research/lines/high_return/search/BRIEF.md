# Strategy search, 26 to 28 December 2026: brief for every research agent

The owner's order (26 Dec 2026): research agents run until Monday 28 Dec, 04:00 local time, and look for strategies
that are promising or simply interesting; several areas in parallel, several agents per area, Opus and Sonnet; ideas
that do not look promising are dropped as early as possible and replaced by new ones; a catalogue is kept that the
owner can ask for at any time (group, thesis, edge, tested or not, what the profits looked like); at the end the lead
presents a portfolio of strategies that is NOT switched live. No limit on the kind of strategy, except that the owner
must be able to execute it: a private investor in Germany with a paper account at Alpaca (US stocks, ETFs, crypto
spot; options exist there but the desk has no option data), real money later, daily attention at most, no colocation.
A strategy does not have to beat a benchmark to be interesting, but the catalogue must say plainly what it is.

## What "promising" may and may not mean here

This is a SEARCH. A search finds things by chance. So every agent keeps to this:

1. **Stages.** (a) *Idea*: thesis, why the edge should exist and who pays for it, published evidence with source
   (say whether read or from memory), what data it needs, how the owner would execute it. (b) *Screen*: a first look on
   the development period only, at most THREE variants per idea, fixed before looking, with lag 1 (signal on data to
   day t, traded at the close of t+1, or at a price seen before 15:40 New York time if the data has it), costs from
   `docs/research/notes/cost_check.md` (and double costs beside), the companies that disappeared where the data has
   them, and against the right simple comparison (the benchmark, and the plain version of the same idea).
   (c) *Candidate*: only an idea whose screen is clearly positive and holds in sub-periods goes on the candidate list;
   the lead then pre-registers a proper test. No agent claims more than "screened, in-sample".
2. **Locked periods are never read:** US stocks and funds from 2022-01-03 on; crypto from 2025-01-01 on. Use loaders
   that refuse them (`quantdesk/us_panel.py`, `scripts/nl/crypto_base/`), or cut the data yourself BEFORE computing
   anything and state the cut in the code. Development ends 2021-12-31 for stocks and funds, 2024-12-31 for crypto.
3. **Every look is counted.** Each area keeps `scripts/research/search/<area>/trials.csv`: one row per variant
   looked at (idea id, variant, period, the figure seen, date). An idea dropped after one look is still a row.
4. **Drop early.** No gross edge on the first screen, or an edge that lives in one year, in the smallest names, or
   only before costs: drop, write one line why, move on. Do not tune a dropped idea.
5. **Search first.** Before any idea: `python scripts/knowledge_base.py find <words>` and
   `docs/research/KNOWLEDGE_BASE.md` (what the desk tested and what it learned: lessons 1 to 20). An idea already
   tested is not screened again unless something material is new (say what).
6. **Known traps** (from this week): a forecast or sort that only prefers calm or volatile names; market exposure
   mistaken for skill (always show the figure net of the market or benchmark); rank correlations without a
   volatility-neutral form; survivorship; a signal that needs the day's close to trade at that close; results that
   rest on one month or a few events; costs of small or thin instruments; pattern completion being partly geometry.

## Hard rules

- Never read, print or use keys, `.env` files or `~/.config/quantdesk`. Network only to READ public literature and
  documentation (search and page fetches); no data downloads, no accounts, no forms; nothing about the owner or this
  project in any request. If an idea needs data the store does not have, write it into the catalogue as "needs data"
  with the source and stop there.
- Never change `config/paper.yaml` or anything under `history/`; never touch the trading API; trigger no workflows;
  no commits, pushes or pull requests (the lead commits); no prices or price series in the repository.
- Write only inside your area: `scripts/research/search/<area>/` (code, trials.csv, small result tables without
  prices) and `docs/research/lines/high_return/search/areas/<area>.md` (your catalogue). Scratch files only under
  `/private/tmp/claude-501/s/458681496549/scratchpad/search/<area>/`. Do not edit other areas, the knowledge base,
  plans, or any test folder under `scripts/nl/`.
- The laptop is busy with long noise checks until Sunday night: at most 2 threads (`OMP_NUM_THREADS=2`), at most
  about 4 GB of memory, no GPU, no job longer than about 20 minutes. Daily and hourly data are fine; minute bars only
  for a handful of names or after reducing them once to a small table.
- You may start up to two helper agents (Sonnet) for mechanical work: coding a screen you have specified exactly,
  reading papers and summarising them with sources, preparing a small table. You stay responsible for what they
  return: check it.

## The catalogue entry (one per idea, in your area file, newest first; keep dropped ideas, shortened)

```
### <id>: <name>            status: idea | screened | candidate | dropped | needs data
- Group:        (momentum, trend, carry, value, quality, event, seasonality, reversal, volatility, allocation, ...)
- Thesis:       one or two sentences
- Edge:         why it should pay and who is on the other side; what would make it stop
- Evidence:     sources (read / from memory), and what the desk's own knowledge base says
- Instruments:  what the owner would trade, how often, with what orders; minimum capital; anything that blocks him
- Data:         which store data, which period was used, what is missing
- Screen:       variants (max 3), period, return a year, volatility, Sharpe, largest loss, turnover, costs used,
                the same net of the benchmark or market (alpha or information ratio), sub-periods, best-year share
- Reading:      what it is honestly (skill, a known premium, market exposure, risk reduction, a nice idea)
- Verdict:      keep as candidate / interesting but not proven / dropped, with the reason in one line
- Next step:    what a proper test would need (data, period, the one question to pre-register)
```

At the top of your area file keep a table of all your ideas with status and the headline figure, and a short "what
I learned about this area" paragraph that the next agent in your area reads first.

## Report

When your context is about two thirds used, or after roughly three hours, stop cleanly: make sure the area file and
trials.csv are up to date, then report in under 300 words: ideas looked at (count), dropped (count, main reasons),
candidates with their figures, what the next agent in this area should try, and anything the lead must decide.
