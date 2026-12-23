# earn_react_intraday: stopped before a pre-registration (23 Dec 2026)

**Stopped: the parent's rule bought 11 events on Nasdaq-100 members since May 2018; the wave brief asks for 300.**
No pre-registration, no test code, no minute data and no return was read.

Counted from the event lists and trade dates that `earn_reaction` already wrote
(`data/store/nl_results/earn_reaction/`), members point in time (`meta/ndx100_membership.csv`) on day 0 (purchases:
on the entry day), from 1 May 2018 (calendar ends 30 Sep 2026).

| | 2018 (May on) | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | All |
|---|---|---|---|---|---|---|---|---|---|---|
| Releases on members | 232 | 384 | 388 | 376 | 383 | 398 | 393 | 395 | 294 | 3,243 |
| Qualifying under the parent's rule | 4 | 5 | 0 | 2 | 1 | 0 | 1 | 0 | 0 | 13 |
| Bought (distinct buys, any hold) | 4 | 5 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 11 |
| Qualifying in the band of USD 100M and more (never bought) | 20 | 24 | 27 | 48 | 35 | 54 | 34 | 27 | 27 | 296 |

Why: the parent's universe ends at USD 100M traded a day, and 3,113 of the 3,243 member releases are above it
(112 inside USD 5M to 100M).

Dropping the band would be a second change beside the entry time (protocol A13: one at a time), and would give at
most about 309 events, fewer after the 30-slot book. The parent found no drift from the close of day 0 or day 1.

## 24 Dec 2026: second Phase A, on the parent's own universe

The owner approved minute bars for the event windows. Pre-registration written, **not frozen**, no test code, no bar
opened, no return read: `docs/research/next-level/prereg/earn_react_intraday.md` (hash from `bench.prereg check`).
It supersedes the stop above, which holds for Nasdaq-100 names only. The entry times lie in the session after the
reaction day: an entry inside the reaction day would use the day's close through the parent's signal (look-ahead).
3,540 events: 1,908 in May 2018 to 2022, 1,632 from 2023.
