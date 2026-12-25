# Chart engine: candidates for stage 2

25 December 2026. The owner brought an outside proposal ("discovering profitable chart patterns with neural
networks", seven sections: two representations, supervised and unsupervised pattern discovery, a hybrid of
architectures, statistics per pattern, a trading logic with long, short and no trade, validation, a "market memory").
The lead compared it with `chart_patterns` (stage 1, frozen, running). **Nothing here is started.** Stage 2 begins only
on the owner's word after stage 1's result (plan, section "Project"); each item would be its own pre-registered second
version under amendment A13.

## Already in stage 1

Pictures against numbers (L1 against L2 and L3); known patterns as labels (the formation head); a view of what the
network tells apart (clusters of its embedding, described); costs, walk-forward, leakage tests, comparison with simple
baselines. Stage 1 goes further than the proposal on validation: frozen plan, noise check on made-up data, a
false-discovery control, locked years.

## Taken from the proposal, as candidates

1. **Learning without labels first.** Train the trunk on all bars the desk has (about 1.9 billion minute bars, 926 million of them for the S&P 400 and 600 members; daily bars from
   2005, about 5,600 US stocks from 2016) to rebuild masked parts of a window or to tell two views of the same window
   from others, then fit the small labelled task on top. Reason: stage 1 has only about 250 weeks of outcomes, and the
   picture model found little even in made-up data with a planted effect; published success with chart pictures used
   millions of pictures over decades.
2. **A market memory that only looks back.** For a window today, find the most similar windows of the past (never the
   future) in the trunk's embedding and forecast from what followed them. Simple, readable, and it is what the viewer
   already shows as "similar charts"; as a model it needs the neighbours to be causal and its own test.
3. **Discovered groups as signals.** Fix the groups on the training years, judge each on the following years against
   the same comparisons as stage 1, with a false-discovery control over the number of groups. Stage 1 only describes
   the groups.
4. **More stocks for the picture model:** all Russell 1000 and 2000 members of the daily panel, not only the S&P 400 and
   600.

## Not taken, with the reason

- **Reinforcement learning for the trading decision:** needs far more independent experience than five years of weekly
  outcomes hold, and its result cannot be checked against a noise calibration in the same way.
- **One model of every kind (CNN, autoencoder, LSTM, GRU, transformer) in one system:** more settings to choose on the
  same few outcomes. A kind is added only when it answers a stated question.
- **Stops, take-profits and a short side** before an entry edge is shown: they reshape results, they do not create them.
  Bearish patterns stay a warning, as in stage 1.
- **Hit rate, share of positive returns and a Sharpe ratio per pattern without a comparison:** most windows are followed
  by a gain when the market rises. Every reading stays relative to a random stock of the same day and to stocks with the
  same past return.

## What the proposal does not address, and stage 1 found to matter

- Looking through many patterns finds some that look good by chance: the count has to be controlled.
- A forecast that only prefers calm stocks gets a positive rank correlation without earning anything (found in the
  noise checks of 25 December); tests on ranks need a correction or must be replaced by tests on mean returns.
- That a pattern can be predicted to complete is partly geometry and says nothing about prices.
