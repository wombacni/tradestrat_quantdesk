# Department `crypto` (short code `cr`)

**Question.** Where do coins, spot and perpetual, long or short, still pay after fees? The owner can trade perpetuals.

## Ground covered: do not walk it again

- `crypto_map` (166 tests), learned models, two chart engines, `coin_neutral`, `coin_premia`, `coin_options`, 35 further ideas (`search_crypto_other`).
- What stands, unproven: trend of 60 perpetuals long and short (`coin_neutral`, 0.92 in development, 0.81 in 2025 and 2026), which the owner keeps under observation; it runs in the own paper account.
  American demand between coins: 1.07 in the read, but its ranking power faded to nothing.
- Closed: carry between spot and perpetual, selling volatility, chart patterns as a trade, signals up to four hours.

## Current direction

**First task of round 1 (head, 28 December 2026; a wish of the owner passed on by another session):** can the book on American demand between coins (`America` of `coin_premia`) be refined, and does the refined form hold?

- Start from what is known: 1.57 in development, 1.07 in 2025 and 2026 (p 0.055, not shown), 0.81 at 10 bp a side, 0.20 without the ten best days, and a score whose ranking power fell from 0.070 (2021) to 0.003 (2026).
  Find out first **what faded** (the price gap or the volume share, which coins, long or short side), before anything is tuned.
- 2025 and 2026 are spent for demand by region, and the desk has looked at them again since (a split by rising and falling months, `scripts/research/coin_premia/up_down_months.py`: one look of 28 December 2026, no variant; yearly sums and the strongest months were printed
  with it. Count it in the first `trials.csv` of the round).
  A form that looks better there proves nothing. Look first for something unread: another American exchange, or months to come.
- What "good" means is fixed in the plan before any figure. Every variant counts.
- The owner looks for a high return and accepts swing. State the result in money and largest loss, at the fee he can really get.
- A new book in the own paper account is **not** part of the round. It needs the owner's yes to the head after the verdict.

**Second task of round 1 (owner's wish, 28 December 2026):** a market filter on that book: less long in a falling market, less short in a rising one, state from Bitcoin's daily EMA 20 against EMA 200 and variants (`cr_america_market_filter`). Judged against the unchanged book and against the same net bet on the market by itself.

Then:

1. **What makes the coin trend pay and when does it stop:** breadth, market state, funding, size of coins. The aim is an understanding that could end the rule in time, not a better past.
2. **Turnover and fills.** Models rank coins a day ahead and lose to costs. Slower books, bands and patient orders, with an honest model of missed fills.
3. **Forces that are only in coins:** listings, forced closings, expiries, token unlocks. Data and terms first.

## Data

**Binance first (owner, 28 December 2026):** Binance is the source for every coin analysis, for history and for running books, because it is the largest exchange. Other exchanges only where a comparison or the idea itself needs them; the plan
then says why. Its live interface refuses some servers and is not worked around: use the public archive (`data.binance.vision`, files of the day before).

`ext/crypto_archive` (development to 31 December 2024), `ext/coin_exchanges`. **2025 and 2026 are spent** for trend, eight cross-coin signals, demand by region, carry and options.
Traps: token swaps, thin coins, living pairs only on Upbit, fees of the exchange the owner uses (4.5 to 25 bp a side). DefiLlama's terms are not settled.

## Sources to start with

Liu, Tsyvinski and Wu; Makarov and Schoar; Schmeling, Schrimpf and Todorov; exchange documentation. Named from the desk's notes: read before citing.
