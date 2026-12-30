# events_flow-r06, looks C and D: how it was built (quant)

**Built.** `scripts/research/center/events_flow/r06_friday.py`, settings `config/research/ef_expiry_friday.yaml`, figures in [events_flow-r06_friday.txt](events_flow-r06_friday.txt). One run on real bars, only the files 2021-01 to 2023-12 of BTCUSDT and ETHUSDT, 5 minutes. No file of 2024 was opened; the switch was not run on the real page.

**Tests.** `r06_friday_test.py`, 16 pass, all before the run, on made-up bars: stamps, files with and without header, next bar up to 30 minutes, double bars, prices after 08:05 do not reach the sign, Fridays by UTC date, a planted turn of 30 bp found exactly, 20 made-up histories without an effect (mean within 3 bp of zero, none of 40 looks passes), limits unrounded, the 2024 switch refuses and opens nothing.

**The switch** opens only on a page line that begins with `VERDICT 2021 to 2023` and has, between commas, colons or stops, exactly `look D passed` (or `look C passed`). Any other wording stays closed.

**Readings of my own.** Two, neither changed a figure:
- Look C is left out only for a missing price at 08:05 or 09:30, since it does not use the earlier two. No day was left out in either look.
- The height for the largest loss starts at zero, before the first trade.

**Data.** 315,360 bars a coin, none missing, none double; 45 (Bitcoin) and 26 (Ether) without a trade, none at the four times. 157 Fridays, not the 156 of the plan's arithmetic (1 January 2021 was one). One Friday of Ether has no move and drops out of look D.

**Checked after the run, because look D meets both conditions.** No new cut:
- The three best days of look D, read again from the raw rows by separate commands: 29 January 2021 +1,596 bp, 24 September 2021 +476 bp, 28 May 2021 +473 bp. All with heavy volume, no jump between bars, so real trades and no fault of the file.
- 29 January 2021 alone is 37% of the sum of all 157 Fridays. The move before it was -73 bp; the price then rose by 16% within the window.
- The swing of the Fridays is 156 bp, not the 67 bp the plan reckoned with, so the error of the difference is 12.9 bp. The plan measured its swing in windows that end by 08:00.
- Not checked: whether the size could be had at 08:05 (a bar's open is a trade, not a quote).
