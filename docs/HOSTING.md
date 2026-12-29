# Hosting and operations: what runs where

The one document on how the project runs. Owner's decision of 24 Dec 2026: the site is private, behind a login,
and shows everything in full; the code repository stays public; the site runs without the owner's laptop.

## What runs where

| Where | What | How it starts |
|---|---|---|
| **GitHub Actions**, public repository `wombacni/tradestrat_quantdesk` | `market-clock.yml`: starts the other runs on time | itself, all week |
| | `pages.yml` ("Build data & deploy dashboard"): fetches market data, builds the site, uploads it; after the close it also records the paper books and commits `history/` | market clock, push to `main`, by hand |
| | `paper.yml`: sends the paper books' orders at 15:38 New York time and commits its signals, intents and execution log (`docs/PAPER_WORKFLOW.md`, "Execution log") | market clock |
| | `desk-trade.yml`: takes an own trade of the desk account from an issue the owner opened ([DESK_ACCOUNT.md](DESK_ACCOUNT.md), "Own trades"). Paper money | an issue |
| | `ci.yml`: lint, tests, synthetic build, side by side in parts (`scripts/ci_shard.py`), "test" sums them up; `data-smoke.yml`: test of the data sources, by hand | pull request, push |
| **Cloudflare Pages** | The only copy of the site. **Cloudflare Access** lets only the owner in (login with GitHub). The address is in the log of the step "Deploy to Cloudflare Pages"; the project name is the variable `CLOUDFLARE_PAGES_PROJECT` | upload by `pages.yml` |
| **Private repository** `wombacni/quantdesk-private` | Daily files of the research records that cannot be public ("Private data" below), and the tables of the extra depots. No code. Its releases `coin-rank-<year>` hold the day files of the coin ranking and are never made public | read by `pages.yml` |
| | `coin-demand.yml` (source: `deploy/private/coin-demand.yml` here): pulls the coins' day and works the extra depot out ("The extra depot" below) | its own crons, 08:23 to 15:23 UTC, by hand |
| | `coin-rank.yml` (source: `deploy/private/coin-rank.yml` here): the depot "Coins ranked a week ahead", its files, minutes, losses and installation: [COIN_RANK_DEPOT.md](COIN_RANK_DEPOT.md) | its own crons, 12:11, 14:41 and 19:11 UTC, by hand |
| **The laptop** | Research only: new tests on the local store (`data/store/`, [DATA.md](DATA.md)), the purchased minute bars, and the daily files of new records for the private repository | by hand |

GitHub Pages is switched off (`PUBLIC_SITE` = `off`, site unpublished). Everything committed to the public repository
stays public, also `history/` and the branch `market-cache`. Both hold price series; the owner knows and
leaves it so for now ([DATA_LAYER.md](DATA_LAYER.md), "Price series that are public").

## The market clock: what starts when

GitHub starts scheduled runs hours late, so `market-clock.yml` (`scripts/market_clock.py`) starts them by dispatch.
It stays up all week and hands over to a new job every five hours. The crons in the workflows are only a
backup. Early closes and holidays follow the NYSE calendar.

| Event | When | Starts |
|---|---|---|
| Data refresh | :07 and :37, 06:07 to 21:37 UTC | `market-data.yml`, which starts `pages.yml` when it is done |
| Desk account | :07 and :37 at all other hours and on weekends; coins never close | `pages.yml` with `coins=true` (no market data fetched, no credits) |
| Paper trade job | 22 minutes before the NYSE close (15:38 New York time; 12:38 on an early close) | `paper.yml` |
| Close run | 45 minutes after the NYSE close; on a holiday at 21:45 UTC | `pages.yml` with `close=true` |

`python scripts/market_clock.py --list` prints today's events.

**Builds run one at a time and are kept short,** so that an own trade is booked within a few minutes. (1) Market data, which
take about four minutes, are fetched by `market-data.yml` beside the builds, not in them. (2) The bootstrap intervals of the
research records, two thirds of the former build time, are remembered from the last build under a fingerprint of the numbers
that go in (`quantdesk/stats_cache.py`; statistics only, kept in the Actions cache with the prices). A changed record is
computed anew by itself. (3) A build that had to wait reads the newest state when its turn comes; whoever wants a build while
one waits starts none (`scripts/start_build.sh`), or it would push that one out of the queue.

## When the paper tab is stale

1. In Actions, look for a "Market clock" run that is waiting or running. If there is none, start it by hand.
2. Look for the close run of the last session ("Build data & deploy dashboard"). The step "Record paper book" may fail
   while the run stays green (`continue-on-error`): open the step.
3. Look for the last `paper.yml` run. "skipped: outside window" means it started too late; that day is not made up.
4. Check that the last close run committed to `history/paper/` and that "Deploy to Cloudflare Pages" succeeded.
5. Reload the page. A login that has run out makes its data requests fail.

What the paper job records and how it books: [PAPER_WORKFLOW.md](PAPER_WORKFLOW.md).

## Secrets and variables

Names only. Values are in the public repository's Settings, Secrets and variables, Actions. Never read, print or copy them.

| Name | Kind | For | Read by |
|---|---|---|---|
| `CLOUDFLARE_API_TOKEN` or `CLOUDFLARE_API_KEY` | secret | Upload to Cloudflare Pages. Either name; the value must be an API token (Account / Cloudflare Pages / Edit), never the Global API Key | `pages.yml`: "Is the Cloudflare copy set up?", "Deploy to Cloudflare Pages" |
| `CLOUDFLARE_ACCOUNT_ID` | secret | The Cloudflare account | `pages.yml`: "Deploy to Cloudflare Pages" |
| `PRIVATE_DATA_KEY` | secret | Read-only deploy key of the private repository | `pages.yml`: "May the private overlay be used?", "Check out the private overlay" |
| `TWELVEDATA_API_KEY`, `FINNHUB_API_KEY`, `FRED_API_KEY` | secrets | Market data. Without them the build falls back to Yahoo and official feeds | "Fetch market data" in `market-data.yml` and, for the close run, in `pages.yml`; `data-smoke.yml` |
| `STOOQ_API_KEY` | secret | Market data, test only | `data-smoke.yml` |
| `ALPACA_API_KEY`, `ALPACA_SECRET_KEY` | secrets | The Alpaca paper account | `paper.yml`: "Trade at the close"; `pages.yml`: "Record paper book", "Run the desk account", "Read the paper account" |
| `PUBLIC_SITE` | variable | `off` = no copy on GitHub Pages, and the private overlay may be used. Any other value = a public copy is published and the overlay is refused | `pages.yml`: the overlay steps, the build, the GitHub Pages steps |
| `CLOUDFLARE_PAGES_PROJECT` | variable | Name of the Cloudflare project, default `quantdesk` | `pages.yml`: "Deploy to Cloudflare Pages" |

## Private data

Some records publish no daily returns, because they would give away licensed prices ([RESULTS.md](RESULTS.md), "Withheld
daily files"). Their public folder holds finished statistics (`tearsheet.json`). Others publish their daily file without the
cost columns, or a trade log without prices, for the same reason. What is missing is in the private repository, under the
same names:

```
records/<run>/<strategy_id>/      beside history/snapshots/<run>/<strategy_id>/ in the public repository
  returns.csv    daily returns in the form of RESULTS.md, cost columns included
  bench.csv      daily returns of the record's own benchmark (date, ret), where it has one
  trades.csv     trade log, with entry_price, exit_price, weight and cost where they are known
  meta.json      keys that replace those of the public meta.json
```

**How the build uses it.** `pages.yml` checks the repository out into `private_data/` and sets `QUANTDESK_PRIVATE` for the
step "Build market overview and strategies". For a record without a public `returns.csv`, `quantdesk/private_overlay.py`
takes the overlay's, and the full page is computed from it: curves, monthly table, histogram, stress windows, correlation row,
line in Compare. These pages carry `"private": true` in the data. A record with a public `returns.csv` keeps it; the
overlay adds the cost columns it lacks (only if the net returns are the same) and the trade log with prices. Without the
overlay the build is, byte for byte, the public one, and a withheld record shows its statistics only.

**What a private build shows beyond a public one.** The condition is one function, `private_overlay.is_private()`: the variable
is set and the folder is there. Everything else in this table hangs on it.

| Part of the site | Public build | Private build |
|---|---|---|
| Records without a public daily file | Statistics, no curve | Everything |
| Trading costs of a record | Net and double-cost curve; some records have no cost columns | Curves before costs, after costs and at double cost, and the figures of all three per period (Robustness, "Before and after costs") |
| Trades of a record | The 20 latest, without prices | All trades in pages, with entry and exit price, weight and cost where the log has them |
| Points of the curves | Last trading day of each week | Every day (weekly again if a file would exceed 1.5 MB; `curves.sampling` says so) |
| Overview of the live strategies (`manifest.json`) | Every 5th day | Every day |
| A live strategy's page | Positions now, latest 15 to 20 trades | Also "Full history": all trades, all holdings and orders by date with prices and costs, prices of every instrument held |
| Stocks and sector funds of the radar | Figures, last close, rebased lines for listed stocks | Also daily open, high, low, close and volume (about 27 months), and daily lines for every stock |
| Paper board, Fills | Fills by book | Also the broker's fills with time and official close, every order and how it ended, daily costs of the model books |
| Sources marked `display: false` (`config/data_sources.yaml`) | Used as a check only | May be the value shown. No source is marked so today, so nothing changes |
| What does not exist | Withheld, with the reason | "Has not been stored yet", "was never computed" or "stored none" |

The code is `quantdesk/full_data.py`. Its files are below `site/data/lab/trades/`, `strategies/full/` and `radar/prices/`; every
build empties these folders first, so a public build never carries files of an earlier private one. `private_build.json` in the
output folder tells the later step "Build paper book data", which does not see the overlay, that the build is private.
The radar's daily bars are those its own build has downloaded after the close. They are kept in `data/cache` (the Actions
cache, as the prices of the live strategies are), never in the `market-cache` branch, which is public. Until the first close
run after this change the stock pages say that the prices are still to come.

### The extra depot

Its files hold prices of Binance and Coinbase, which may not be passed on. They lie only in `coin_demand/` of the private repository, which only the owner can open, and are pulled there by a workflow of that repository. What it does and why: [DESK_ACCOUNT.md](DESK_ACCOUNT.md), "The extra depot".

| File in `coin_demand/` | Holds | Goes to the site |
|---|---|---|
| `days/<date>.csv`, `funding/<month>.csv` | Prices, volumes, half-spreads, funding. Written once | never; `pages.yml` does not even check them out |
| `state.json` | What the next day has to know of each coin, the first position, a check of the last one | never |
| `book.json` | The depot: value, positions with price, entry and profit, trades | the private site only, by `quantdesk/coin_demand/publish.py`, which refuses unless `PUBLIC_SITE` is `off`. Never a log, a cache or a public build |

- **Install it:** copy `deploy/private/coin-demand.yml` to `.github/workflows/coin-demand.yml` of the private repository. It needs no secret: it writes with that repository's own token and reads the code of `main` here. Change it here first. Whoever can push to `main` here decides what runs there.
- **Size:** about 32 KB a day, 12 MB a year of text; some 6 MB a year in git, state included.
- **Minutes:** six short starts a day around the archive's hours. One without a new day ends in seconds and counts as one minute; the one that takes the day needs about four. Together about 14 a day or 430 a month, at most about 900. Free accounts have 2,000 a month for private repositories (GitHub's figure, from memory).
- **When it fails** GitHub sends a mail; days that are missing are made up by the next run. If the tables end four days ago the run is red. If the archive says stop (403, 418, 429, 451) the run stops: do not work around it. Binance's live interface refuses GitHub's servers and is never used.

**How a record gets there.** Set `QUANTDESK_PRIVATE_REPO` to the local clone before the record is written; `report.write_record`,
which every writer uses (`quantdesk/evidence.py`, `scripts/nl/bench/record.py`), then writes both folders. For records already
written: `python scripts/private_overlay_build.py`. It finds every withheld record by rule, takes the daily path from the saved
paths on the laptop, and writes it only if it gives the published figures again. Then
`python scripts/private_overlay_logs.py` adds the cost columns and the priced trade logs, checked against the published
returns, cost levels and trades. Neither commits.

**Safety rules, held by code and tests** (`tests/test_private_overlay.py`, `tests/test_feeds_workflow.py`):

- The overlay is refused unless `PUBLIC_SITE` is `off`: at the check, at the checkout and at the build step.
- Overlay data is written only into `site/data/` (git-ignored). `private_data/` is git-ignored, and no commit step adds it.
- The build log (public) names record ids and counts, never a value from an overlay file.
- The key is given to two steps, never to a whole job, and is not kept after the checkout.

## The site runs without the laptop: what would break it

| What happens | Effect | What to do |
|---|---|---|
| The Cloudflare token expires or is deleted | The deploy step fails, the run stays green; the site keeps its last state | New token, same secret name |
| The deploy key is removed or replaced | Warning in the run; withheld records show statistics only, the rest is normal | New read-only deploy key in the private repository, its private half in `PRIVATE_DATA_KEY` |
| `PUBLIC_SITE` is changed or deleted | The overlay is refused with a warning, and the site is offered to GitHub Pages again | Set it back to `off` |
| Cloudflare's monthly limit | The free plan names 500 deployments a month; whether uploads from a workflow count is not stated. The site is rebuilt about 30 times a market day | Deploy less often (close run and code changes only) |
| Cloudflare Access is removed or its policy changed | The site, private data included, is open to everyone who has the address | Restore the policy (set-up, step 5), then check in a private window |
| Yahoo changes its interface and the pinned `yfinance` stops working (versions are fixed in `uv.lock` since 24 Dec 2026) | Prices stay old; the fetch step of `pages.yml` and the paper job report missing prices | `uv lock --upgrade-package yfinance`, run the tests, merge |
| The market clock stops | GitHub's own schedule still starts the runs, often hours late | Start "Market clock" by hand |

A login that has run out makes the page's data requests fail until the page is reloaded. The home-screen app on an iPhone
keeps its own login, apart from Safari.

## When the laptop is needed, and what to do afterwards

Only for new tests and for data that is downloaded or bought. Nothing on the site waits for it.

1. `export QUANTDESK_STORE=<main checkout>/data/store` and `export QUANTDESK_PRIVATE_REPO=$QUANTDESK_STORE/private_site`
   (the local clone of the private repository; pull it first).
2. Run the test and write its record. If the record is withheld, its daily files are now in the clone. Give a trade log with
   prices as `private_trades`, never as `trades`.
3. Look at the page as the private site will show it:
   `QUANTDESK_PRIVATE=$QUANTDESK_PRIVATE_REPO python -m quantdesk.pipeline --source local`.
4. Commit and push the **private clone** first, then open the pull request in the public repository. The other way round,
   the page shows statistics only until the next build after the private push.
5. The push to `main` builds the site. A push to the private repository alone starts nothing: start
   "Build data & deploy dashboard" by hand, or wait for the next run.

## Rules for agents

- Never commit overlay files or purchased data to the public repository, in any form (also not as a test fixture, a log or a
  figure in a document that lets a price be rebuilt).
- Never print values from overlay files in a workflow: the logs of the public repository are public.
- Never set `PUBLIC_SITE` to anything but `off` while `PRIVATE_DATA_KEY` exists. If the owner wants a public site again:
  first remove the secret, then run a build, check that withheld records show statistics only, then change the variable.
- Never read, print or copy keys, tokens or secrets. If one is missing, say its name and ask the owner.
- Never make the private repository public, and never add a workflow to it that publishes anything (no page, artifact or cache).
- Nothing of `coin_demand/` goes to this repository, a log, an artifact, a cache or a public build. `book.json` goes to the private site through `publish.py`, the tables nowhere.
- Do not weaken the withholding rule because the private site shows the data: it decides what is public.

## Set up once (done on 24 Dec 2026; kept for a rebuild)

1. Cloudflare account; in it, Zero Trust on the free plan (a payment method is asked for, the plan costs nothing).
2. API token: My Profile, API Tokens, Create Token, custom token, permission Account / Cloudflare Pages / Edit.
3. GitHub, repository Settings, Secrets and variables, Actions: the two Cloudflare secrets of the table above (the account id
   is on the account's overview page).
4. Start "Build data & deploy dashboard" by hand once; the project and the first deployment appear in Cloudflare. The address is
   `https://<project>.pages.dev` (Cloudflare adds a suffix if the name is taken; the run log shows the address).
5. Lock it, in this order (Cloudflare's documented way for the production address):
   - Pages project, Settings, General: "Enable access policy". This protects the preview addresses only.
   - Zero Trust, Access, Applications: open the application that was created, remove the `*.` in front of the
     domain so it reads `<project>.pages.dev`, save. Then enable the preview policy in the Pages project again.
     There are now two applications: production and previews.
   - In both: one policy "Allow", include "Emails": the owner's address. Session duration: 1 month.
   - Zero Trust, Settings, Authentication: global session 1 month; login method GitHub (an OAuth app on GitHub with the
     callback `https://<team>.cloudflareaccess.com/cdn-cgi/access/callback`), or one-time PIN; switch on instant
     authentication when it is the only method.
6. Check in a private browser window that the address asks for a login before it shows anything.
7. Set the variable `PUBLIC_SITE` to `off` and unpublish the old site under Settings, Pages.
8. Private repository `quantdesk-private`: a read-only deploy key; its private half is the secret `PRIVATE_DATA_KEY`. Only after
   steps 6 and 7.

## On the owner's laptop: the yearly fit of the coin ranking

The one thing that needs the laptop. Installed on 29 December 2026 on the owner's word, tried through macOS the same day.

| | |
|---|---|
| What starts it | LaunchAgent `~/Library/LaunchAgents/quantdesk.coin-rank-january.plist`: every three hours at 20 past, at login, and after a sleep. Outside its work it ends after a second |
| What it runs | `january.py --code 9be970b6` from its own checkout `~/Library/Application Support/quantdesk/coin-rank-yearly`, which no other work touches; Python of the main checkout |
| When it works | from 1 January of each year, once December is complete in Binance's archive (about noon UTC) and the laptop has mains power; about two hours. It says so in a notification at the start, at the end and when it stops |
| What it changes | the store (new days of the archive, the models of the year) and one folder of the private repository, `coin_rank/models/<year>/`. The depot goes on by itself from there |
| Its log | `~/Library/Logs/quantdesk.coin-rank-january.log`, and `log.txt` beside the models of the year in the store |
| After a STOP | look at `stop.json` there, then `january.py --code <commit> --again "<reason>"` |
| Permission | macOS lets `python3.12` into the Documents folder (given by the owner) |
| To take it off | `launchctl bootout gui/$(id -u)/quantdesk.coin-rank-january`, then delete the plist. The depot then stands on 31 December of the year whose models it has |
