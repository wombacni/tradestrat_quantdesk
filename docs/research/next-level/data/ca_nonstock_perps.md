# ca_nonstock_perps: two-hour bars of the perpetuals on shares, indices, metals and more of one Hyperliquid operator

Loaded 29 December 2026 for part A of request `ca_nonstock_perps` (department cross_asset). Store: `data/store/ext/ca_nonstock_perps/`: `bars_2h/<name>.parquet` (the colon of a name is written `_`: `xyz_NVDA.parquet`), `provenance.jsonl` (name, time asked, rows, SHA-256). Code: `scripts/research/center/cross_asset/r03_bars.py` (`load`, `check`).

**Verdict: limits. Complete and clean in form and agreeing with the exchange's own fills, but one exchange, no second party, and no order book. UNREAD AND LOCKED: every bar lies in 2025 or 2026; no price is printed, plotted or joined and no return computed before the head of research orders it in writing.**

| | |
|---|---|
| Source | `candleSnapshot` of `https://api.hyperliquid.xyz/info`, interval 2h; no account, no key; one request a name, one every 8 s, agent `research-script/1.0` |
| Terms (read 29 December 2026) | rate limit page of the documentation: 1,200 weight a minute, `candleSnapshot` 20 plus 1 per 60 bars (we used about 800 at most; no 429). The terms of the interface themselves: not reread, desk reading of masters (use is consent, bots barred only beyond reasonable use). No licence for the data: **nothing of the bars is published or passed on** |
| Columns | `start`, `end` (UTC; `end` is the last millisecond of the bar), `open`, `high`, `low`, `close`, `volume` (contracts), `trades` |
| Names | the 171 of operator `xyz` in the round's market list (18 ended): 154 with bars, 17 answered empty |
| Span | 7 November 2025 22:00 to 29 December 2026 12:00 UTC; 349,404 bars, 17.6 MB kept, about 49 MB through. The unfinished bar is dropped |
| Known when | a bar is complete at its `end`. It is answered today by the exchange; whether old bars are ever revised is not stated |
| Dead names | **only `xyz:OURA` of the 18 ended names answers with bars.** The other 17 (ALUMINIUM, CATL, CORN, DEEPSEEK, DXY, H100, IBOV, INNOLIGHT, KRW, SNAP, TTF, URANIUM, VIX, VOL, VXX, WHEAT, YMTC) answer empty, and none of them was held by any account at any midnight (`ca_hl_accounts`): as far as that shows, they never traded. Ended contracts of the other operators are not asked for |

## Checks (29 December 2026, counts only)

| Check | Result |
|---|---|
| Duplicates (name, start) | 0 |
| Time zone and grid | epoch milliseconds, UTC; every start on the two-hour grid, every bar two hours long |
| Holes | 0 bars missing between the first and last bar of a name. **A bar without a trade is present, with 0 trades and 0 volume** (7,244 bars in 110 names; all have high = low) |
| Trades and volume | no bar with volume and no trade, or trade and no volume; none negative |
| Prices | high below low 0; zero, negative or missing 0; open or close outside high and low 0; high over three times low within a bar 0; close to close beyond threefold 2 bars in 2 names (not looked at) |
| Stale runs, stops over 12 hours | 49 runs of bars without a trade, mostly weekends of new or thin names; the list by name and time is printed by `check`. None on SNDK or KIOXIA around their splits longer than 12 hours. A shorter halt is not seen |
| First bar against the first midnight held | later for one name only: `xyz:XYZ100`, cut by the 5,000-bar limit |
| Bars after a contract's end | OURA: last trade 1 December 2026 14:00 bar, last midnight held 1 December, no bar afterwards |
| Second run | three names asked again the same day (NVDA, DKNG, OURA): no older bar changed, none added |
| Second source, 50 values, a published figure | against Amazon's fills in 24 windows (part B below): trades and contracts equal in all 1,621 contract-windows, prices nearly; both come from the exchange's own node, no second party. No published figure was rebuilt |

Sum over all bars: 530 million trades; dollar volume about 854 billion (volume times the mean of open, high, low, close: approximate).

## Gaps and traps

- **The source keeps only the newest 5,000 bars (416 days at two hours).** `XYZ100` has lost 13 October to 7 November 2025 already; NVDA, TSLA and PLTR reach the limit within about two weeks of the load, which costs nothing as long as the stored files stay. Run `load` again within 416 days at the latest, or a hole opens. A second run adds later bars only; an older bar that comes back different is named by time and the stored one stays.
- Histories are short: many names are days or weeks old (four bars or fewer for COGNITION, CRUSOE, PERP, REVOLUT, SSI, THINK).
- A quiet bar is a row, so "a price exists" does not mean somebody traded: use `trades`.
- Share splits settle and reopen a market; prices are not rescaled. A jump may be a split.
- Outside the home market's hours the reference price is the operator's own construction (round note `cross_asset-r03_facts.md`).
- `trades` counts a trade once, `volume` its contracts once (part B).
- Bars hold no bid, ask or cost of an order, no funding and no open interest.

## Not loaded

One-hour and daily bars (not asked for), the other operators, funding, fills beyond the 24 windows of part B, Binance (part C).

## Part B: the fills of 24 two-hour windows (29 December 2026, counts only)

The twelve drawn Sundays (20:00 to 22:00 UTC) and closing days of the round page, all `xyz` contracts, from the table `fills` of Amazon's bucket. Scratch only, deleted after the recomputation: `cross_asset-r03/fills/<date>_<hour>.parquet` with `ledger.jsonl`. Code `scripts/research/center/cross_asset/r03_fills.py` (`load`, `check`). 5,985,868 rows, 125 contracts, 360 MB through, 150 MB kept, no file missing. The account column was not read.

- **Cut by `time`.** A fill stamped just before an hour can sit in the next hour's file (148 rows came from the third hour). Row groups run by coin, not by time.
- **Each trade is there twice:** 2,992,934 `tid`, every one with two rows, one buy and one sell, exactly one `crossed`, same price, size and time.
- **Second source of part A** (same exchange, another path): bar `trades` equals the number of crossed rows and bar `volume` their contracts in **1,621 of 1,621** contract-windows. So the bars count a trade once. Open and close equal a fill of the first and last millisecond in all 1,621; high in 1,598 and low in 1,602; where they differ the bar is **narrower** than the fills (3 and 5 cases over 0.1%), reason not known. Dollars: fills 5.485 billion, bars by their mean price 5.482.
- **Columns:** `side` B or A (buy or sell of that row), `crossed` the row that took, `oid` order, `tid` trade, `dir` what it did to the position (open, close, flip), `liquidation.method` and `.mark_px` stored as `forced_method`, `forced_mark_px`.
- **Fees, all in USDC.** `fee` is the whole amount of that row and **includes `builder_fee` and `deployer_fee`** (inferred: the builder fee never exceeds the fee, and only fee less builder fee falls on the fee levels; deployer fee is 0.5 or 0.45 of that rest, sometimes 0). Resting rows may be negative (1,560,099 rows, rebates); crossing rows never.
- **Rates paid by crossing rows** (fee less builder fee over `px` x `sz`, rows of 100 dollars or more): in the cheap mode never above 0.009%, spread over discount steps from 0.0029% (38 levels; most often 0.0031, 0.0086, 0.009, 0.0029); in the dear mode up to 0.090% (most often 0.0288, 0.0864, 0.090). Dear by the highest rate: 71 of 1,621 contract-windows, GOLD (22), MSTR (20), PURRDAT (14), STRC (9), BMNR (6); none before January 2026.
- **For the plan's middle rate below 0.03%:** with the builder fee taken off it reads 1 cheap contract-window as dear and no dear one as cheap; **on the raw `fee` it reads 39 cheap ones as dear.**
- **Forced closings:** 8,458 trades, all `market`, both rows marked; the crossing row is always a close (taken to be the account closed out), the resting row an open, close or flip. Dropping marked rows drops both sides.
- **Orders** (crossing rows, not forced, one `oid` at one `time`): 1,951,122, none with rows on both sides, 1,367,830 below 1,000 dollars; 1,345 contract-windows have at least five of each side. 204,280 orders lie within five minutes of a window's edge, where the straight line of the plan may lack a neighbour: nothing outside the windows is stored.

## Draft row for the data index (the head enters it)

| [ca_nonstock_perps](ca_nonstock_perps.md) | two-hour bars of the perpetuals on shares, indices, metals and more of Hyperliquid's operator xyz, with number of trades | 154 names, 2025-11-07 to 2026-12-29, one ended name with bars (17 more never traded, as far as holdings show) | limits: all in locked years, unread until the head's written order; one exchange, matches its own fills, no second party; no order book; months of history at most; nothing published | none; `scripts/research/center/cross_asset/r03_bars.py` |
