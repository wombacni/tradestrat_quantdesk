# Handover to the next research center session (29 December 2026, evening)

For a new head of research (`/research-center`) without memory of the old session. Older rounds, the owner's words that bind the center and the state of the desk: [`HANDOVER.md`](HANDOVER.md).

## Who does what (owner, 29 December, evening)

**The old session finishes what runs; the new session only starts new teams.** So two sessions work for a while, and that is wanted: the rule "another session runs the center, stop" does not apply here.

| Old session | New session |
|---|---|
| section 2, the coin depot until its first purchase | the talk about the teams (section 4), all new rounds, `momentum` included |

- Section 2 is described so that the new session could take over if the owner says that the old one is gone.
- Work in a worktree and on a branch of your own. Files both append to (`state.yaml`, `trials.csv`, `registry.csv`, `frozen.csv`, `knowledge_base.yaml`, `CHANGELOG.md`, `HANDOVER.md`): whoever merges second takes `main` in first, keeps both sides' lines and runs `knowledge_base.py render`.
- The laptop is shared: four heavy computations over both sessions, always through `research_center.py run --`; end only processes you started.

## Set up, five minutes

1. Read `CLAUDE.md`, this page, the handbook [`research/center/README.md`](research/center/README.md), then section 4 below.
2. Work in a worktree of your own, on a new branch from `origin/main`. The old one (`.claude/worktrees/vigilant-lichterman-aab310`, branch of the same name) is pushed and holds nothing that is not on `main` once the pull request with this page is merged; if it is not merged yet, start from `origin/claude/vigilant-lichterman-aab310`.
3. `MAIN=/Users/wombacni/Documents/tradestrat_quantdesk`, `PY=$MAIN/.venv/bin/python`, `QUANTDESK_STORE=$MAIN/data/store` (exported in every call). Then `$PY scripts/research_center.py check`, `signal go`, `status`.
4. The agents of the old session cannot be reached from yours.

## 1. Done: the rerun of the best three, and what it leaves

`momentum-r03` is closed (29 December, evening). With every S&P 500 member priced the best three of the past half year made 3.1 instead of 13.0% a year from June 2001 to 2014 and only the index's money to 2021, with a largest loss of 75% ([result](research/next-level/results/best_stock_d1/RESULT.md)). It is no longer Passed. Its depot runs on, to be watched (owner's word, 30 December).

**The best next job for the new session:** the old store is close to a list of survivors, and other records stand on it.
1. An inventory by reading only: every record on S&P 500 or Nasdaq-100 members with years before 2016, its first year, its share of missing members, whether it buys or sells the extremes of a ranking. `multi_premium` first: it is Passed and holds up to a fifth `mom_div`. List to start from: entry `best_stock_d1` in the knowledge base.
2. Then frozen reruns on `ext/sharadar/panel` (loader `scripts/research/sharadar/panel.py`, model `best_stock_d1`) for those that led or narrowly trailed their benchmark: the owner's standing rule.
3. No other form of the best three. Programs print no picks by name.

`momentum` is free for the new session from now on.

## 2. With the old session: the coin depot waits for Binance

"Coins ranked a week ahead" ([`COIN_RANK_DEPOT.md`](COIN_RANK_DEPOT.md)) was set back to start on **29 December 2026** on the owner's wish; code, settings and the private state are changed and merged. It has not bought yet: at 18:07 UTC Binance's archive still lacked 45 contracts of 28 December, UNI and TRUMP among them, which the rule ranks. **The lock is right and is not worked around.**

- To try again, as often as one likes: `gh workflow run coin-rank.yml -R wombacni/quantdesk-private`. A log line "coins are still missing" means wait; `depot: running` means it has bought. Its own starts (12:11, 14:41, 19:11 UTC) are skipped or late at GitHub: on 29 December the first two did not come.
- After about 31 December, 12:00 UTC, it goes on without the missing files by its own rule. The purchase counts for 29 December, 01:00 UTC, either way.
- *State of 30 December, 00:15 UTC:* the same 45 files are missing still, 15 hours after the rest of the day; Binance has probably left them out. The purchase then comes with the first run after 31 December, 12:00 UTC, by itself on GitHub; the coins without a file are not chosen from.
- When it has bought: `book.json` must pass, the page `#/paper/extra/coin_rank` shows the positions with the next site build; tell the owner. A rehearsal a day earlier gave 33 positions.
- **1 January:** the fit for 2027 starts by itself on the laptop (LaunchAgent `quantdesk.coin-rank-january`, log `~/Library/Logs/quantdesk.coin-rank-january.log`) and hands over `coin_rank/models/2027/`. Then enter its row in `scripts/research/center/models/trials.csv`.
- The rule needs 25 coins; 31 to 32 qualified in late December. Expected: about 6.5% a year, not the 21.9% of the test.

## 3. State of the center

- All rounds are closed, all departments rest. Review of cycle 3: [`CYCLES.md`](research/center/CYCLES.md): the desk is short of years, not of ideas.
- **Before a round starts, fill the line of the table in `CYCLES.md` for its ground:** swing, years, the smallest lead that shows in 80 of 100 cases. Below 50 chances in 100 at the source's size the ground waits.
- **What the bought data still allow** (head's judgement, no order): momentum forms on large and middle-sized companies over 1999 to 2021. Accounts and market values are not in the plan he pays for. Years from 2022 stay closed without a frozen plan and the head's written order.
- One confirmed result (the coin ranking), five strategies Passed (`config/passed.yaml`).

## 4. The owner wants to look at the teams (his word, 29 December, evening)

**"Ich werde aber mit dem anderen Research center auch prüfen wollen, ob wir leicht andere Teams aufstellen sollten."** This is a talk with him, not an order to rebuild: bring facts and one proposal, change charters, roles or `state.yaml` only after his yes. The inventory of section 1 can begin beside it.

**What the six departments brought in 20 closed rounds:**

| Department | Rounds closed | Outcome |
|---|---|---|
| `models` | 4 | two promising (the one confirmed rule and its depot), two clean noes |
| `crypto` | 5 | three clean noes, two not decidable |
| `cross_asset` | 3 | one clean no, two not decidable; found new data (Hyperliquid accounts, share contracts) |
| `masters` | 3 | two clean noes, one not decidable (the literature list, now walked) |
| `momentum` | 3 | two not decidable for lack of years, one clean no on the bought data (the best three) |
| `events_flow` | 2 | one clean no, one not decidable |

**What the old head saw (judgement, to be questioned):**
- The departments are cut by subject, but rounds ended for the same three reasons everywhere: too few years, costs, no source that states a size. A team per subject does not help against that.
- The counts, the cost measurements and the recomputations were the most useful work, and they came late in some rounds. Skeptic and checker found faults that would have cost a wrong result (the wrong claim "never ranked", the floor of 25 coins, the false days of the old best three).
- `crypto` and `cross_asset` asked the same Hyperliquid data; `masters` has no source left; `events_flow` lacks data. Four of six departments rest.
- Reading robots.txt and terms went wrong in several rounds when it was a side task.

**A proposal to start the talk, not decided:** fewer and by the kind of work. (1) *US shares since 1998*: momentum and what is left of `masters` and `events_flow`, on the bought data. (2) *Coins*: `crypto` and the coin side of `models` and `cross_asset`, mainly watching the running rules until there are new years. (3) *Data and costs*: a small standing team that does sources, terms, the line "what can this ground show" and the cost of trading BEFORE a research round starts. Skeptic and checker stay independent of all of them.
Against it: the present cut has produced one confirmed rule, a change costs time, and more teams do not create more years of data.

## 5. The owner's words of 29 December that bind

- Free data for non-commercial use may serve this private research; Yahoo, Bitget, Kraken and Deribit stay in use. Any other source whose terms bar programs is a new question.
- The public price series (`market-cache`, `history/intraday/`) stay as they are; open point 19 in [`WORKPLAN.md`](WORKPLAN.md).
- **Sharadar** ("Prices", full history, 39 dollars a month): he goes on paying, the files stay. Training on chats is off in his account. Programs print statistics only: no table, no history of a security, no bulk file in a chat, in git or on the site. The key is the secret `SHARADAR_KEY` of the private repository; an update runs with `sharadar.yml` there. Keys are never asked for or taken in the chat.
- He is told results in German, in plain words, with money and largest loss. He switches the laptop off now and then: `signal save`, let the lead write the journal, commit, push, then tell him.

## 6. Small things left

- Check of the data layer, when he asks: about 120 days in at most 83 companies on which `us_panel` is probably wrong by more than 10%, and Honeywell on 29 June 2026 (`sharadar.md`, `sharadar_sample.md`).
- The program of the first look at the coin ranking has to be written and committed before 31 December 2027 (`ml_coin_week_rank_forward`).
- After the first real "Reversal" order in the paper account: check its execution and tell him.
- The worktree `.claude/worktrees/depot-start` is merged and clean; it may be removed. The other worktrees belong to earlier sessions: leave them.
