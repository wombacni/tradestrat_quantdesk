# earn_react_intraday: buy during the following day instead of at its close

**Verdict: Tier C. Buying the earnings-reaction stocks during the day after the reaction could not be told apart from waiting for that day's close.**
Lead's advice: retire (the parent book, `earn_reaction`, is retired).

## The rule

Same events, signal and exit as the parent `earn_reaction`. Only the time of the purchase on day 1 changes: 09:35, 10:00,
12:00 or 15:40 instead of the closing auction. The deciding figure is the difference per event in return after cost against
the parent's fill, averaged over the four times, after taking out SPY over the same minutes. One basis point (bp) is 0.01%.
Entry cost per side, assumed (no quotes): 30, 20, 15 and 15 bp; the parent's 15 bp. Double cost doubles all.

**Expected:** a few bp at most. Stated odds of a positive difference 0.15, of one whose interval excludes zero 0.05.

## What came out

| Difference per event, bp (95% interval) | Development May 2018 to 2022 | Locked 2023 to Sep 2026 |
|---|---|---|
| Events | 1,903 | 1,632 |
| **Grid average, after cost (decides)** | **-4.5 (-15.5 to +6.3)** | **+6.2 (-3.4 to +15.6)** |
| Grid average, double cost | -9.5 (-20.5 to +1.3) | +1.2 (-8.4 to +10.6) |
| Grid average, before cost | +0.5 (-10.5 to +11.3) | +11.2 (+1.6 to +20.6) |
| 09:35, after cost | -2.3 (-22.2 to +18.6) | -14.0 (-31.3 to +3.4) |
| 10:00, after cost | -10.7 (-27.2 to +5.1) | +16.4 (+1.5 to +31.0) |
| 12:00, after cost | -4.7 (-13.7 to +4.1) | +18.8 (+8.7 to +29.0) |
| 15:40, after cost | -0.2 (-3.3 to +2.8) | +3.5 (+0.1 to +7.0) |

In the locked years the difference before cost was negative in 2023 (-10.7) and positive in 2024, 2025 and 2026 (+19.7,
+18.3, +24.7). Releases after the close: +7.9 after cost, before the open: +3.6. The entry cost per side at which the
difference is zero was 16, 36, 34 and 18 bp for the four times. The parent's book with the moved entry (shown only):
excess Sharpe -0.06 against -0.05 in development, 0.17 against 0.11 locked; neither difference is beyond chance.

**Replication:** none; minute bars cover only these events.

**Check by the reader:** the development figures and, after the read, the locked grid average and two cells were
recomputed with separate code from the raw files and agree. After development, four files cut off by a market holiday were
downloaded again; with them development holds 1,907 events and -4.7 bp. All 1,632 locked events were kept.

## Falsifiers (all judged on the locked period)

1. Return before cost from the fill to the close not above zero: **not fired** (+11.2 bp).
2. Deciding difference after cost not above zero: **not fired** (+6.2 bp, interval includes zero).
3. Positive before cost in fewer than two of the four years: **not fired** (three of four).

No falsifier fired because each asks only for the sign. The bar asks for more: the Sharpe interval includes zero and is
negative at double cost, there is no edge over SPY, the deflated Sharpe is 0.05 and the two periods have opposite signs.
Criteria passed: 1. Failed: 2, 3, 4, 5, 7. Not shown: 6, 8, 9. The pre-registration capped the tier at B.

## What the test does not show

- The true spread. A morning entry costs 15 bp more by assumption; the real extra may be smaller or larger.
- Anything unseen about the parent: it had read these years. Only the path inside day 1 is new.
- A small drift. The test was built to detect about 20 bp; the locked figure is 6.
- That noon is the right time. The 12:00 figure is one of four cells, was not chosen in advance to decide, and was -4.7
  in development.
- Entry inside the reaction day itself: that would use the day's own close through the signal.
- The fill at the real closing auction: both fills use the last Nasdaq minute bar.

No second version is proposed.
