# ef_coin_themes: public tags of coins

Loaded 1 January 2027 for `ef_linked_coins`. Store: `data/store/ext/ef_coin_themes/` (`tags.json`, 240 tags with their coins; `coins.json`, 63,185 coins). Reader: `scripts/research/center/events_flow/r12_theme.py`.

**Verdict: limits. A list of today: says what a coin is called now, not what it was called in 2021. Good for grouping, never for "known at the time".**

| | |
|---|---|
| Source | `api.coinpaprika.com/v1/tags?additional_fields=coins` and `/v1/coins`, one request each |
| Terms (read 1 January 2027) | free plan without a key, private and non-commercial use; caching and storing allowed (8.1); no redistribution, no competing data set. Nothing of it is committed |
| **Limit met** | `/v1/coins/{id}` answered **402, payment required**, for one coin. Nothing more was asked there; the site counts as closed from that point |
| Cover | of 391 perpetual tickers 323 have a theme from the list, 65 were written by hand (marked in the program), 3 have none |
| Known faults | the coin lists behind a tag are shorter than its own counter; tags are loose ("defi" on 100 coins); ticker matching is by best rank, wrong cases mended by hand |
