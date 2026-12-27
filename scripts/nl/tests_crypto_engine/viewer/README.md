# Chart engine viewer: coins (local, development only)

Shows the explanation records of `crypto_engine`. They hold prices of the Binance archive, whose terms forbid passing them on: the page stays in the store, never in git and never on the site.

## Build and open

    export QUANTDESK_STORE=<main checkout>/data/store
    python scripts/nl/tests_crypto_engine/viewer/build.py
    open "$QUANTDESK_STORE/nl_results/crypto_engine/explain/viewer.html"

Another folder can be given as the first argument, another file with `-o`. One HTML file, no server, no network. The third tab needs `clusters.json`, which the run writes with its statistics; it is found by itself, `--clusters <file>` names another one.

To try it without a run: `run_engine.py --check` prints a temporary folder; build from `<folder>/private/explain`. Its coins (`SYN...`) are made up and the page says so.

## What differs from the viewer of the stock test

- **Tabs** for 4-hour bars and daily bars. All times are UTC; a time is the end of its bar.
- **Bought minus sold:** a strip under the volume with what takers bought minus what they sold in each bar, and the running sum over the chart (white line). Volume by price and the fine bars are split into bought (green) and sold (red).
- **Perpetual:** a thin line each for open interest and funding, where the coin has a perpetual.
- **Weights:** two rows, one for everything but the balance, one for the balance alone.
- **Without signed volume:** the engine table shows beside every figure what a second engine says that never saw who bought and who sold.
- **What happened next** is read and drawn only after a click, as before.

## Test

    pytest scripts/nl/tests_crypto_engine/viewer/test_viewer.py
