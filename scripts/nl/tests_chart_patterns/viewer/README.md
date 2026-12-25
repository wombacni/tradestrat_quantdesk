# Chart engine viewer (local, development only)

Shows the explanation records of `chart_patterns`. The records hold licensed bars, so the page stays in the store: never commit it or put it on the site.

## Build and open

    export QUANTDESK_STORE=<main checkout>/data/store
    python scripts/nl/tests_chart_patterns/viewer/build.py
    open "$QUANTDESK_STORE/nl_results/chart_patterns/explain/viewer.html"

Another folder can be given as the first argument, another file with `-o`. One HTML file, no server, no network.

The second tab needs `clusters.json`, which the run writes with its statistics (`docs/research/next-level/results/chart_patterns/`), not with the records. It is found there by itself; `--clusters <file>` names another one.

To try it without a run: `run_patterns.py --check` prints a temporary folder; build from `<folder>/private/explain`. Its stocks (`SYN...`) are made up and the page says so.

## What is on the page

**List (left).** One entry per record: a stock at the close of a day t. Filters: why it was picked (random sample, a model's highest or lowest forecasts, a rule signal), pattern (fired in the 21 sessions to t), stock, dates. The model choice sets the sort, the highest/lowest filter and the heat strip. Keys `j` and `k` move down and up.

**Daily chart.** 120 sessions to t, prices in percent from the close of t, volume in multiples of its 60-session mean. The white line marks day t: the engine sees up to here. Each overlay can be switched off:

- *range band*: highest and lowest close of the range, or of the last 10 closes (dashed) if the stock is in none;
- *support / resistance*: price zones turned back from at least three times;
- *volume by price* (right): share of 20 sessions' volume traded at each price;
- *patterns*: every rule that fired in the last 21 sessions, its anchor points joined and named, coloured by group (continuation, bullish reversal, range, bearish); each signal has its own switch, and those without a direction (doji, inside and outside bar, narrowest range, filled gap) start switched off;
- *importance* (strip below): gradient times input of the selected model. Green pushed its output up (engine: towards an upward exit), red down; stronger means more weight. It shows what moved the model, not why the price moved.

**Show what happened next.** Only then the next 21 sessions are drawn (grey, on a tinted ground; candles with volume), with the exit from the band, the return after buying at the close of t+1, and which patterns signalled next.

**Half-hour bars.** The last 10 sessions, with their own heat strip for models that read half-hours.

**What the engine says.** Probability of an exit up, down or none; the expected size of the move and the return forecast, both as a predicted place among the day's stocks (0.5 = middle); probability that each pattern signals within 10 and 21 sessions.

**Each model's forecast.** The stock's rank of the day under every model.

**How the probability built up.** The formation probabilities as forecast on each day from t-20 to t; a white dot marks a day on which the rule did signal.

**Similar charts.** The nearest windows in the engine's inner numbers. They may come from later dates: description only. Their daily bars come from `thumbs.json`; a neighbour that is itself a record opens on a click.

**What the engine tells apart** (second tab). Clusters of windows with their average shape and what followed, with intervals. A description without verdicts.

## Test

    pytest scripts/nl/tests_chart_patterns/viewer/test_viewer.py
