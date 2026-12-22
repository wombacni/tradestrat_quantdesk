# Pre-registration sketch: DAX last-half-hour momentum
- **Reason:** hedgers of options and leveraged products trade in the direction of the day near the close.
- **Signal:** sign of the return from the prior 17:30 price to 17:00 Berlin. No parameters, no filter.
- **Timing:** order after 17:00, filled at the 17:01 price, closed at 17:30. Flat overnight. Skip half days and days with missing bars.
- **Costs:** 1.5 points a round trip; also 3 points.
- **Benchmarks:** T-bill; a DAX/cash blend with the same average exposure (the counterpart of the SPY/cash blend); always long in the same half hour.
- **Test:** one read of 2022 to 2026. This DAX period was already used for the opening-range work, so call it semi-out-of-sample.
- **Falsified if any holds:** gross mean at or below 1.25 bp (half of development); net Sharpe at or below 0.4 at 1.5 points; alpha against the blend t below 2; net negative without the best 10 days.
- **Replication:** Euro Stoxx 50 or FTSE futures minutes, not in the store.
- **Expected outcome:** probably a fail on net alpha, given three losing years in the last five.

Sketch only: exploratory origin, not registered. Development figures are in REPORT.md, finding 3.
