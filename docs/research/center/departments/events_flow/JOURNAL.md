# Journal of `events_flow`

## Resume here

Round `events_flow-r05`, stage `scouting`, opened 30 Dec 2026, 16:50 UTC (deposits of Ethereum tokens to exchanges). Page: `rounds/events_flow-r05.md`. Scratch: `/private/tmp/claude-501/s/873273256953/scratchpad/events5`.
- Done: `notes/events_flow-r05_wallets.md`, `_contracts.csv`, `_sizes.md` (no size for tokens found), `_count.txt` (question 1: enough coins, 53, 68, 74, 93 a week).
- Head approved steps 1 and 2 of `data_requests/ef_eth_flows.yaml` (17:05 UTC); step 3 (165 GB) is his later decision. What step 2 must show stands on the round page, written before any reading.
- Step 1 done (17:15 UTC): a day costs 9 s and 63 MB (five of eleven columns), 1.6 MB kept; value is undivided. Step 2 runs: `r05_load.py days <drawn_days.txt>`, days in the store `ext/ef_eth_flows/days/`, can be started again, it skips what is there.
- The line slowed from 9 to 0.5 MB/s at 17:10 UTC. Load restarted 17:28 UTC, every second block first: `r05_load.py days $(cat <scratch>/order.txt)`. Rule on the round page: at 19:30 UTC judge all 24 blocks if there, else the first half (12 blocks, first 48 days of `order.txt`), by the clock. `r05_flows.py` reads `drawn_days.txt`: for the half, write those 48 days there in the order of the calendar.
- Data sheet begun: `docs/research/next-level/data/ef_eth_flows.md` (add the checks from the output of `r05_flows.py`).
- Written and tested on made-up transfers: `r05_flows.py` (the four conditions), `r05_collectors.py` (does the wallet list miss exchanges). Run both when all 96 days lie there (97 files with the trial day), print to `notes/events_flow-r05_flows.txt` and `_collectors.txt`; then cards, report.
- No return after a deposit. Wallet list and addresses only in the store.

## Log

Newest first: date and time, who, what was done, where the files are, what comes next.

- 30 Dec 2026, 16:50 UTC, lead: round 5 opened, memory searched, scout and data engineer called.
- 30 Dec 2026, lead: skeptic and checker back, result, entry, cards, trial rows written; round handed in.
- 30 Dec 2026, quant: run done once, counts found again; lead: skeptic and checker called.
- 30 Dec 2026, lead: head's go, quant started.
- 30 Dec 2026, lead: skeptic's six musts worked in, plan ready for the head.
- 30 Dec 2026, lead: head approved cards 1 to 3 as one screen; plan written, skeptic called.
- 30 Dec 2026, lead: four counts, spread and chances done, five cards, round page with draft plan; handed in.
- 30 Dec 2026, lead: round 3 opened, both scouts back (deals; spin-offs and the chain), count begins.
- 29 Dec 2026, lead: counts done, five cards and round page written, round handed in; two sites closed (Aalto, Melbourne).
- 29 Dec 2026, 02:49 UTC, lead: round 2 opened (forced sellers over weeks); memory read before any count.
- 29 Dec 2026, lead: ef_gap_auction run once, attacked, recomputed; result page, entry, record draft written; round handed in.
- 28 Dec 2026, 23:18 UTC, head: ef_gap_auction frozen; lead: run ordered from the quant.
- 28 Dec 2026, lead: readings answered (section 9), auctions checked, rules of the official print and of soundness replaced twice on the evidence of sizes, plan section 4 rewritten.
- 28 Dec 2026, lead: plan of card 1 written, attacked, repaired; expected money corrected from 15% to about 7% a year; one signed figure of the data check named.
- 28 Dec 2026, lead: card 2 run, attacked, dropped, entry drafted; loader of the auctions checked and handed to the head.
- 28 Dec 2026, lead: gate 1 passed for cards 1 and 2; NC01 found to be no support for the short leg of card 1.
- 28 Dec 2026, lead: notes read, source tables of Della Corte and others checked, power and counts computed, four cards and one data request written. Scout 1 had repeated requests after refusals (round page, "Sources read").
- 28 Dec 2026, data: opening price against the auction, counts, faults, coverage.
- 28 Dec 2026, scouts: evidence and fills.
- 28 Dec 2026, lead: round opened. Nearly all starting points were run on 27 Dec (`news_clock`, `pressure`, `smid_weekly`); theme chosen instead: orders that do not pay the spread.
