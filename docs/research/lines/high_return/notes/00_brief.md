# High-return line: brief for the research agents and the panel (23 Dec 2026)

Second round of the work the owner asked for on 23 Dec 2026. The first round is in `docs/research/lines/high_beta/`
(`PROPOSAL.md`, `EVIDENCE.md`, notes). Nothing has been run in either round.

## The owner's brief, as restated on 23 Dec 2026 (in chat, paraphrased closely)

- He wants **high-return strategies that can be traded**. "Beta above 1" was an example, not the test.
- He does **not** want only leveraged ETFs. He wants "a proper sophisticated way of generating returns": more
  sophisticated ways to get more than the Nasdaq-100 or similar, and strategies independent of the Nasdaq or of
  equities altogether are welcome.
- He liked the Nasdaq-100 leaders board of round one; it stays as a candidate.
- He finds learned price and volume models promising.
- A risk framework comes later as separate work. Leverage is acceptable. Return from market exposure is
  acceptable if it is named as such.
- Unchanged: no strategy that relies on speed or an information advantage; no paid data; free data may be added to
  the local store; nothing is backtested before he approves a pre-registration.

## The desk in five lines

One person in Germany, retail account, daily data, Alpaca paper account (US stocks and ETFs, crypto spot), Bloomberg
later. About 5,000 counted trials, 66 finished tests, none passed the desk's bar. The best records are mostly
market exposure. The current Nasdaq-100 momentum book has a Sharpe ratio of 0.82, a beta of 1.31 and a largest loss
of -45%, with no proven edge over QQQ at the same beta. The best risk-adjusted book is the diversified premia book
`multi_premium` (Sharpe 1.09 in development, 0.78 in the locked years, alpha t 1.75 against 60/40).

Read before you start: `docs/research/lines/BRIEF.md` (rules for evidence work),
`docs/research/department-review-2026-12/DECISION.md` sections 2, 4, 8 and 9, and sections 3 and 6 of
`docs/research/KNOWLEDGE_BASE.md`. Search the knowledge base for your topic:
`/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python scripts/knowledge_base.py find <words>`
and name the closest entries in your note.

## What round one already established (do not redo it)

- No refinement of momentum has published evidence that is at once in large stocks, after 2010 and net of costs.
- Constant leverage on the index raises return and risk and lowers the Sharpe ratio; volatility management does
  not raise it in real time; a monthly two-signal rule for index leverage is a proposal (P1).
- EU retail clients cannot buy US-listed ETFs (no key information document). UCITS funds with twice the daily index
  move exist. A margin loan against single stocks was ruled out by the panel.
- Agreed limits of round one: account exposure at most 1.5 times, no 3x funds, no loan against single stocks. These
  were set for index leverage; say so if your direction needs a different limit and why.

## Rules for every research agent

- **No backtest and no performance number of your own.** Coverage counts and dates of data are allowed. Arithmetic
  on published figures is allowed and must be marked as yours.
- Every claim has a source: author, year, venue, URL, and whether you read the full text, parts of it, the
  abstract or only a search excerpt. Read the deciding passages yourself; do not rest a conclusion on an excerpt.
- Look for the case against as hard as for the case for: decay after publication, costs, capacity, crashes,
  failed replications, retail accounts that went wrong, access from Germany.
- No accounts, no accepted terms, no keys, no personal details sent anywhere. Public pages only.
- Write only the one note file named in your task. No commit, no push, no branch switch. Download nothing.
- Plain English, short sentences, numbers with units and periods.

## What each note must contain (at most about 2,000 words)

1. **The evidence**, with figures quoted from sources (period, universe, gross or net, long-only or long-short).
2. **The case against.**
3. **One to three concrete candidate strategies** for this direction. For each: the return engine in one sentence
   (who pays and why); what the owner would hold and through which instrument from Germany; the published or
   arithmetic expected return and volatility, with the source, and how much of it is market exposure, a known
   premium or claimed skill; the worst loss on record or by arithmetic; the simple thing it must beat; the data a
   test would need and whether the store or a free source has it; what a sample of that size could and could not
   decide.
4. **Your own ranking** of those candidates and the one you would drop first.
5. **Sources** with URL and read depth, and a list of what you could not verify.
