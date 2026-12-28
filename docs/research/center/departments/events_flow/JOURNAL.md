# Journal of `events_flow`

## Resume here

Round `events_flow-r01`, 28 Dec 2026, stage `testing`. Round page: `rounds/events_flow-r01.md`.
- **Card 2 `ef_results_fall_short`: finished, dropped** by the hurdle fixed before the run. Result and skeptic on the round page, entry `entries/ef_results_fall_short.yaml`, card `tested`.
- **Card 1 `ef_gap_auction`:** the head accepts the plan in substance; freeze after the three checks of the prints. **No return of an event before.**
  - Code on made-up auctions built and tested: `scripts/research/center/events_flow/gap_*.py`, note `notes/events_flow-r01_gap_build.md` (25 open questions). Finding: the soundness rule of section 4 with "or" lets the known NYSE fault through; "and" finds it.
  - The checker's readings: `notes/events_flow-r01_gap_readings.md` (40 questions). Both lists are answered in section 9 of the plan (25 points; soundness now "and"; new: ATR from 1%). **Next step: the quant brings the code to section 9** (listing exchange = exchange of the M print of D-1; least_atr; no-auction-data days; last 60 sessions of a company).
  - Auctions are in `ext/alpaca_auctions` (846 of 851 units; six companies miss December 2021). rc-data: condition codes from the public list, `auctions_check.py` by section 4, data sheet.
  - `power_joint.py` rebuilds everything from the store (54 of 100 at the expected edge; the program of the quant says 49). `unit: day` is out of the header. Day-trading rule stands in section 3.

## Log

Newest first: date and time, who, what was done, where the files are, what comes next.

- 28 Dec 2026, lead: plan of card 1 written, attacked, repaired; expected money corrected from 15% to about 7% a year; one signed figure of the data check named.
- 28 Dec 2026, lead: card 2 run, attacked, dropped, entry drafted; loader of the auctions checked and handed to the head.
- 28 Dec 2026, lead: gate 1 passed for cards 1 and 2; NC01 found to be no support for the short leg of card 1.
- 28 Dec 2026, lead: notes read, source tables of Della Corte and others checked, power and counts computed, four cards and one data request written. Scout 1 had repeated requests after refusals (round page, "Sources read").
- 28 Dec 2026, data: opening price against the auction, counts, faults, coverage.
- 28 Dec 2026, scouts: evidence and fills.
- 28 Dec 2026, lead: round opened. Nearly all starting points were run on 27 Dec (`news_clock`, `pressure`, `smid_weekly`); theme chosen instead: orders that do not pay the spread.
