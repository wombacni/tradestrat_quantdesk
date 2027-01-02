# Handover to the next research center session (30 December 2026)

For a new head of research (`/research-center`) without memory of the old session. **The old session has ended its work; everything is yours, the coin depot included.** Older rounds and the state of the desk: [`HANDOVER.md`](HANDOVER.md).

## 0. FIRST: the permission check, while the owner still sits at the laptop

His word, 30 December: the head checks first whether it has every permission it needs in VS Code, so that **no pop-up and no approval comes while he is away.** Do each line once, really and in small, not by reading settings. Nothing of the research starts before it is through.

| Try | How |
|---|---|
| Write in the repository, worktree, commit, push of a branch | new worktree, a commit on a test branch, push, delete that branch |
| Read and write the store, the private clone, the scratch folder | list `$QUANTDESK_STORE/ext/sharadar`, write and delete a file in `ext/`, `git -C $QUANTDESK_STORE/private_site pull` |
| Python, tests, heavy computation | `research_center.py check`, one test file, `research_center.py run -- <short command>` |
| GitHub | `gh auth status`, `gh run list` and `gh workflow run coin-rank.yml` in the private repository, reading a pull request and its checks |
| Load data | `curl` of one small file from `data.binance.vision` and from Amazon's open bucket; a web search and a page read, by the head and by an agent |
| Agents | one `rc-scout` and one `rc-quant` that each write a file and run a command: **subagents can be asked separately** |
| Go on alone | a background command that ends after a minute and wakes the session (`research_center.py wait 1`) |
| Stay awake | `caffeinate -ims` in the background; `pmset -g assertions` shows it. Settings of the Mac he makes himself: no sleep on mains power, no automatic restart for updates |
| macOS | a prompt for the Documents folder, removable disks or the network can come once per app: let it come now |
| Remote control | he opens this session on his phone and sends one message |
| The usage reading | is there a tool for it here? If not, section 4 says how to go on |

**Then tell him in one list what asked for approval, and the exact entry that he can allow. He gives it, the head does not:** it changes no permission mode, no settings file of permissions and no safety check itself, and it does not get a refused action done another way. What stays refused is left out for the week, and work is planned without it.
If an approval comes up later all the same: put that step aside, go on with other work, and name it to him in one line.

**Done on 30 December 2026, 13:20 (VS Code session):** repository, branches, both remotes, store, scratch folder, tests, starting a private job, downloads, web search and page reading, `rc-scout`, `rc-quant` and `rc-lead` with a member of its own, background commands: each tried once, none refused. No usage tool exists in this session (section 4 says how to go on).

## 1. The owner's order for the week (30 December 2026)

He is on holiday **until 6 January 2027**, reachable by phone in urgent cases. The laptop stays on; he works by remote control from the phone, and with VS Code and Claude Code.

| He wants | In practice |
|---|---|
| **New profitable strategies that nobody here has tested.** First those with a high return that beat holding the market; also risk-neutral or nearly neutral ones that hedge themselves and still have an edge | the focus of every round |
| **"Versuche hier wirklich komplexe, logische Zusammenhänge zu nutzen um eine Edge im Markt zu finden."** The simple rules are mostly covered; wholly new ones may have to be set up | links between markets, conditions that act together, chains of cause and effect; each with a payer and a reason, not a search over many settings |
| An old strategy is tested again or changed only for a sound reason, written down, **and only if a better result is really expected** | the reason goes on the card before any work |
| No time on ideas whose prospects are poor | count first; the line of chances in `CYCLES.md` |
| **Fully autonomous, no questions if it can be avoided** | decide, document, go on. What still needs his yes: section 2 |
| Free data: **"Wenn du an die Daten rankommst, darfst du sie runterladen und benutzen."** Private project; he can delete data later himself; the head sees to use and supply | section 3 |
| 30 GB stay free on the laptop | `research_center.py disk <gb>` before each download (92 GB free on 30 December) |
| The existing tools check, validate and transform the data; the existing checks and rules for strategies hold | handbook, `PROTOCOL.md`, data sheet before the first use |
| Weekly limit in view; near its end the teams save, and go on by themselves when it is back | section 4 |
| Results documented with care: GitHub, knowledge base, website | every round, also the noes |
| **The site not after every round:** wait for two or three finished teams, then one pull request for all | commit and push the branch after each round, merge in bundles |
| New ways of showing data where needed: build the UI elements, keep to the design of the site, easy to use and to read | `docs/DASHBOARD.md`, `site/assets/charts*.js`; check on a phone's width and in both themes |

## 2. What stays with him, also this week

Paid data, new accounts, accepted contracts, anything with real money, **and every start, stop or change of a depot or paper book.** Write the proposal down and go on with other work; he decides when he is back or by phone. Ask at once only if something is broken that costs data or shows him wrong figures.

The reads of locked years are the head's: frozen plan, one read, report after.

**The teams.** He wanted to talk about setting them up a little differently (29 December). With "no questions" of 30 December the old head reads it so: the new head may recut charters and departments himself, small steps, reason in `CYCLES.md`, and tells him afterwards. Facts and a proposal: section 6.

## 3. Data

- Freely reachable data are loaded and used without asking, a data request and a data sheet as before. Terms are read and noted as they stand; a clause against programs or commercial use is written on the sheet and is no longer a question to him (reading of his words by the old head).
- **Not covered by it:** getting round a refusal, a captcha, a login, a paywall or a robots.txt ban. One refusal ends the site. No account is opened, no key asked for.
- Nothing licensed or bought goes into this public repository or on the site; statistics may. Yahoo, Bitget, Kraken, Deribit stay in use. The public price series stay (open point 19 in [`WORKPLAN.md`](WORKPLAN.md)).
- **Sharadar** ("Prices", full history; he goes on paying): [`sharadar.md`](research/next-level/data/sharadar.md). Programs print statistics only: no table, no history of a security, no picks by name in the chat. Update: `sharadar.yml` in the private repository, key there as `SHARADAR_KEY`.

**Ground that is new and not yet walked** (old head's list, nothing computed, each needs its count):
1. `ext/sharadar/panel`: 1998 to 2021, all US common shares with the vanished ones. 23 years and thousands of names are the best ground here for **market-neutral** books and for effects that act only together. The cost of borrowing shares is unknown: say what is assumed. Years from 2022 are closed without a frozen plan.
2. `actions`: takeovers with what was paid, 579 spin-offs, changes of exchange, delistings with the reason. Trap: terms stand there only for deals that closed.
3. `funds`: 16 million days of funds, ended ones included (leveraged pairs, sector and country funds, closed-end funds without their asset value).
4. Links between these and what the store already has: futures positions since 1986, insider filings, coin funding and holdings, volatility indices.
Closed, do not walk again: few names picked by past strength alone, calendar rules, chart patterns, following past winners, filters on the index, copying literature lists (92 ideas walked), more coins for the confirmed ranking.

## 4. Limits, saving, going on alone

- State on 30 December, 13:00: weekly 48%, **resets on 4 January 2027, 04:00 German time**; 5-hour window 2%.
- Reading: tool `get_usage` of the desktop app. **In VS Code or the terminal it may be missing.** Then let every team save at each stage as if the limit came next, commit and push after each stage, and take any limit message as SAVE.
- Save at 90% of the week at the latest: `signal save`, leads write "Resume here", commit, push. Then `python scripts/research_center.py wait --until 2027-01-04T03:05:00+00:00` in the background: it wakes the session after the reset; then `signal go` and resume every open round. It works only while the session and the laptop run.
- Without the desktop app nothing keeps the laptop awake during pauses: start `caffeinate -ims` in the background at the beginning and leave it running.
- After a restart of the laptop somebody has to log in (disk encryption). Commit and push often: what is on GitHub is safe.

## 5. The coin depot, yours now

"Coins ranked a week ahead" ([`COIN_RANK_DEPOT.md`](COIN_RANK_DEPOT.md)) **runs since 30 December 2026, 19:27 UTC**: Binance delivered the 45 missing contracts of 28 December late, nothing was left out, and the depot took the days 28 and 29 December in one run (35 positions, 9,927.84 dollars at the end of 29 December). When files are missing it waits by its own rule. **That lock is right and is not worked around.**

- **GitHub skips and delays the starts of the private jobs.** On 30 December none of the four morning starts of "Coin demand" had come by noon. So once a day, about 15:00 UTC, look and start what is missing; more often does no harm: `gh workflow run coin-rank.yml -R wombacni/quantdesk-private` and `gh workflow run coin-demand.yml -R wombacni/quantdesk-private`.
- The owner was told by Telegram on 31 December, 9:20.
- The rule needs 25 coins; 31 to 32 in late December. Expected about 6.5% a year.

### The training of 1 January 2027

**First day with the new models, seen on 2 January 2027, 15:42 UTC:** `book.json` of the ranking shows `through: 2027-01-01`, `models: 2026-12-31`, `awaits_models: false`; 32 positions, no stake lost. Started by hand at 15:37 UTC; "Coin demand" had come by itself at 15:29. What is left is the daily look.

**Done on 1 January 2027, 11:29 UTC** (loaded from 9:20 UTC on, fitted from 10:51): models of 2027 handed over, checksum equal, no cell differs from the tables of the read, no series without its last day, no stop. Row entered in `models/trials.csv`. "Coin ranking" started by hand at 11:31 UTC and went through 31 December without waiting for models. **Still to see on 2 January:** the first day of 2027 in `book.json`, with `models` no longer 2025-12-31. What follows below is the order as it stood.

The coin ranking gets new models once a year. **It runs by itself on the laptop; the head watches it and frees the way.** Details: [`HOSTING.md`](HOSTING.md), "What starts it".

| | |
|---|---|
| When | from 1 January, about noon UTC, once December is complete in Binance's archive; tried every three hours at 20 past |
| Needs | laptop on, logged in, **mains power**, network; about two hours, chip and memory: **start no heavy computation beside it** |
| Program | `january.py --code 9be970b6` in its own checkout `~/Library/Application Support/quantdesk/coin-rank-yearly`; nobody changes anything there |
| Done when | log `~/Library/Logs/quantdesk.coin-rank-january.log` says "handed over: coin_rank/models/2027" and `states.npz` and `sum.txt` lie in that folder of the private repository |
| Then | start "Coin ranking" by hand; `book.json` shows `awaits_models: false` and days of 2027; enter the row that was handed over with the models in `scripts/research/center/models/trials.csv`; one line to the owner |
| Until then | the depot stands at 31 December and says so on its page. **It never goes on with the old models; that is right.** Missed days are made up |

- **Look on 1 January in the evening, then daily.** From 6 January the job turns red if the models are missing.
- **STOP:** read `stop.json` and `log.txt` in `nl_results/center/ml_coin_week_rank_v2/models/2027/` of the store, find the cause, then `january.py --code <commit> --again "<reason>"`. No check is loosened and no setting changed to get past it.
- **A risk to watch:** Binance has delivered some contracts late (28 December: up to two days; on 31 December, 9:30 German time, UNI and TRUMP of 30 December were not there either, Bitcoin was). The fit needs a complete December, so it may start a day or two after 1 January. How the program takes a hole that stays was not looked at. If it waits or stops, that is the first place to look.
- The first look at the new days is judged from 8 January 2027 on, the first report is due after 2027 (`ml_coin_week_rank_forward`).

## 6. State of the center, and the teams

**Reaching the owner (since 1 January 2027):** the private Telegram chat holds the two daily updates, questions and decisions; each department reports its rounds in a Telegram group through a bot of its own. Program, rules and limits: [handbook](research/center/README.md), "How the owner is reached". A new session has to set up again: the background listener and the two timers (about 9:17 and 19:17), since both end with the session.

**Owner's wish, 2 January 2027, 19:04 (Telegram group): examine what possibilities there are for market-neutral strategies, interesting to them for the risk. This is the first subject after the reset on 4 January.** Answered with three ways: (1) several small neutral building blocks in one book (`coin_premia` America, `ml_coin_week_rank_v2`, `ma_insider_picture`, `ca_pref_sisters` and others: first count how they are linked and what a fully paid account pays, before any joint return); (2) new ways of coins against coins, where no loan fee is due; (3) takeovers (`ef_deal_pins`: 7.8% a year, largest loss 13%, not shown), which need dated deal documents. **The owner decided on 2 January, 19:36: no contact address for sec.gov. A made-up one is not entered either; the site stays closed.** Look for free sources of deals that ask for no address; if there are none, way 3 falls. Known obstacle in shares: a neutral form needs 6.4 to 7.4 points a year before cost at T-bills of 0.5%, and 10 to 12 at 4% (`masters-r13`, section 7).

**Weekly limit:** 89% on 2 January, 9:40 (owner); 76% on 1 January, 16:33. Thirteen points went into seven long rounds and one reading round. Head's decision: `events_flow-r13` is finished, then no new team until the reset on 4 January, 04:00; depots, updates and the owner's questions go on.

**State on 2 January 2027, 10:30:** fifty-five closed rounds in cycle 4, no new strategy, no round open; no new one before the reset of the weekly limit on 4 January. The last was `events_flow-r13` (after a large day: nothing). New since 1:30: a reading round with twenty candidates in one table (`momentum-r13`) and insiders read together (`masters-r13`, `ma_insider_picture`): real-looking, too small for a private account, kept as a list of companies to avoid for a long book that trades anyway, 78 months unread.

**State on 2 January 2027, 1:30:** fifty-two closed rounds in cycle 4, no new strategy, no round open. Since 1 January 17:00 rounds are long ("Depth before speed", handbook section 4, point 8). Five of them: goods positions, a timetable of fixed hours, coins with shared owners, locked coins against their perpetual, new 25-dollar papers before the index funds; each left part of its years or papers unread, named on its page. Looked at and dropped by the head without a round: shares out of bankruptcy (`ef_out_of_bankruptcy`), shorts of new theme funds (`models-r08`: not payable). `momentum` and `crypto` may start. Owner's decisions that wait: [`WORKPLAN.md`](WORKPLAN.md), open points 20, 21, 23, 24.

**State on 1 January 2027, night:** thirty-nine closed rounds, no new strategy. The low bids in coins (`crypto-r10`) made 32 and 35% a year on 2021 to 2024 and lost 5% a year in the one read of 2025 and 2026: closed. Twelve rejected ideas drawn by lot gave one pass, no sign that the door is too narrow (`models-r10`). A machine taught by real accounts could not read the state of coin holders well enough (`events_flow-r09`). Nor does a map of nine markets say where a good past goes on (`cross_asset-r09`); the pool that takes the other side of coin traders earned well in 2024 from a pay-out that has ended (`masters-r10`); foreign exchanges bar our programs (`momentum-r11`). No round is open; heavy work rests from 1 January 11:30 UTC until the January training of the coin ranking is done.

**State on 31 December 2026, 21:30:** thirty-three closed rounds, no new strategy, no round open; reviews in [`CYCLES.md`](research/center/CYCLES.md). The owner wants new ground and no retests (31 December, 19:25). Before writing a direction read the two lists of that evening: `cross_asset-r08_list.md` (events with a known hour) and `masters-r09_list.md` (public registers). The weekly limit stood at 65% at 19:25. No heavy computation from 1 January 11:30 UTC until the January fit is done.

**State the night before (new head):** cycle 4 has twenty-two closed rounds and no new strategy; the data we hold are walked one by one, by published rule, by date and in pairs; review in [`CYCLES.md`](research/center/CYCLES.md). No round was open then. What the head searched for the next ground, and why it was dropped, stands in the same review: read it before writing a direction. The nearest miss is the day-ahead coin ranking on the 35 most traded coins (`cr_usdc_day_rank`): real to 2024, fading; **dropped by the owner on 30 December 2026**, 2025 and 2026 are not read for it. Branch `research/holiday-week`, worktree of the same name; everything is pushed after each stage. The owner gets a short status by Telegram about 9:00 and 19:00 and writes back there (program on his laptop, `~/Library/Application Support/quantdesk/telegram/`; the key is never printed). The table below is the state before that.

All rounds are closed, nothing is half done, no lock is open. One confirmed result (the coin ranking), five strategies Passed (`config/passed.yaml`). Reviews: [`CYCLES.md`](research/center/CYCLES.md).

| Department | Rounds closed | Outcome |
|---|---|---|
| `models` | 4 | two promising (the confirmed rule and its depot), two clean noes |
| `crypto` | 5 | three clean noes, two not decidable |
| `cross_asset` | 3 | one clean no, two not decidable; found new data |
| `masters` | 3 | two clean noes, one not decidable |
| `momentum` | 3 | two not decidable, one clean no: the best three lost the word Passed on full data |
| `events_flow` | 2 | one clean no, one not decidable |

- Rounds ended for the same three reasons everywhere: too few years, costs, no source with a size. The early count, the measured cost and the second person's recomputation were the most useful work.
- **Proposal of the old head:** fewer teams, by the kind of work. (1) *Neutral books on US shares since 1998.* (2) *Linked markets:* conditions that act together over shares, funds, futures, volatility and coins. (3) *Data and costs:* a standing team that does sources, terms, the line of chances and the cost of trading BEFORE a round starts. Skeptic and checker stay independent of all. Against it: the present cut brought the one confirmed rule, and new teams create no new years.
- Two teams at a time, as before.

**Small side job, by reading only:** the old store before 2016 is close to a list of survivors ([`best_stock_d1`](research/next-level/results/best_stock_d1/RESULT.md)). `multi_premium` is Passed and holds up to a fifth `mom_div`, which stands on it: find out whether the word can stand. Other old records are rerun only by his rule in section 1.

## 7. Set up

1. Read `CLAUDE.md`, this page, the handbook [`research/center/README.md`](research/center/README.md).
2. Worktree and branch of your own from `origin/main`. `MAIN=/Users/wombacni/Documents/tradestrat_quantdesk`, `PY=$MAIN/.venv/bin/python`, `QUANTDESK_STORE=$MAIN/data/store`, exported in every call.
3. `caffeinate -ims` in the background, `$PY scripts/research_center.py check`, `signal go`, `status`.
4. Report to him in German, plain words, money and largest loss: when a bundle goes live, when a result is good, when something needs his yes. Not after every step.

## 8. Small things left

- About 120 days in at most 83 companies on which `us_panel` is probably wrong by more than 10%, and Honeywell on 29 June 2026 (`sharadar.md`, `sharadar_sample.md`): settle them when a test needs `us_panel`.
- The program of the first look at the coin ranking before 31 December 2027 (`ml_coin_week_rank_forward`).
- After the first real "Reversal" order in the paper account: check its execution and tell him.
- The worktrees of earlier sessions are left alone.
