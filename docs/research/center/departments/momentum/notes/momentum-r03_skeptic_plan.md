# momentum-r03: the skeptic on the plan `best_stock_d1`

29 December 2026, on the draft before the freeze. No return of the rule and no mean of a ranking was computed on real data. "Computed" means made-up tables through the frozen `run.py`, or arithmetic on printed figures. Scripts: session scratch, `momentum-r03/skeptic/` (`walk.py`, `words46.py`, `joint.py`).

## Points, by weight

**1. The plan's own header throws the rule out of "Passed" whenever any span trails SPY. Section 6 says the opposite.**
Header, second line of `falsified_if`: the lead "is falsified for a span if its Sharpe ratio is below that of SPY". A17 P6: "no condition written beforehand that refutes it has been met". So a miss in the 29 months of 1999 to 2001, which section 6 calls a weak point only, or in 2015 to 2021, meets a refuting condition and P6 is missed. *Read;* chances *computed* (monthly normals, swings and correlations of the count note):

| True Sharpe ratio, book against SPY | P4 met | (a) met | (b) met | Kept: P4 and (a) | P4 and (b) | All five spans, as the header reads |
|---|---|---|---|---|---|---|
| 0.50 / 0.40 (truly better) | 72 | 69 | 49 | **61** | 36 | **19** |
| 0.45 / 0.45 | 50 | 49 | 43 | 38 | 22 | 9 |
| 0.35 / 0.45 (truly worse) | 28 | 29 | 36 | 19 | 10 | 4 |

(The old figures for 2001 to 2014 are known, so the odds given what is known are somewhat kinder; not computed.)

*Settle:* the second line names exactly the spans that decide P4 and P5, and says the others refute nothing. Print this table: even under (a) a truly better rule loses the word in 39 of 100 cases, and the plan does not say so.

**2. The word hangs on the wrong difference: a known fault of the old prices lifts d by about 1.0 point, the size of the whole threshold.**
B "untouched" holds the false halving of Cabot Oil (January 2012, held in four choices). Mending it took the six-part form from 159,084 to 181,775 over June 2001 to 2021 (`momentum-r01_quant.md`, fault 2), and that note says "its 12.2% for 2001 to 2014 is too low". All of it falls before 2015: ln(181,775/159,084) over 13.6 years is 1.0 to 1.1 points a year. *Computed from printed figures; the record's form can differ a little.*
So if missing names flattered by nothing, d is expected near +1.0; if by 2 points, near -1.0. Two errors cancel and the word reads "unchanged". A16 (5) and `reruns_wave1` (path B: "today's corrections") put corrections on B's side.
*Settle:* the word on **C less B mended**. C less B untouched stands beside it as "how far the printed 12.2% was off, all causes". C less C cut stays the description of the cause (same error, 4.2 points). Say the 1.0 point in the plan.

**3. P5: proposal (a) is a way to spare the rule a miss, even if not meant so.**
A17 says "on **every** further set of data (other years, another exchange or source)". January 1999 to May 2001 is "other years". Of the 204 months of (a), 163 (80%) are June 2001 to 2014, inside P4 already, and 12 more are 2015, also inside P4. Pooling makes the only new years unable to fail by themselves: in 28 of 100 cases (truly better rule) (b) is missed and (a) met. *Computed.*
"Too short" is no ground: `coin_neutral` got its P5 from April 2018 to 2020 alone, 33 months, and `ndx_gold_mix` from the years before its record alone (`config/passed.yaml`). The rule is "the same for every strategy". P5 was also rewritten once already, on the same day, after its result was seen, and that let this very rule in (A17). *Read.*
For (a): the head's order names 1999 to 2015, and no return is known. That makes it honest as a table, not as the reading of P5.
**I hold the letter to be right: (b) decides P5; "another source" is the panel over the record's years, which is P4 on C.** The price is high (kept: 36 of 100 instead of 61) and must be printed. If the head finds 29 months too short, the clean way is a least length in A17 for all strategies, before C is opened, told to the owner; 36 months would also take `coin_neutral`'s set away.

**4. The first refuting line answers another question, and wrongly often.**
It refutes "missing **companies** flattered the record" by C less **B**, which mixes source, false days and names. And with an error of 4.2 points a true flattery of 2 points is "falsified" in 41 of 100 cases, while section 5 says the measurement tells next to nothing. *Read; 41 is 100 less the plan's own 59.*
*Settle:* "d above -1.0: not shown to be flattered". Refuted only if the interval lies above -1.0 as a whole.

**5. The loss table can vanish without a sound, and no check sees it.**
`Market` looks up `d["paid"].get(n.split(".")[0], 0.0)`. With the panel's numbers as text column names and a table keyed by whole numbers (as `ends.parquet` gives them) every ending pays 0, no error. Column names as numbers stop with an error. *Computed: -55% planted, 0% booked.* Check 1 feeds B's tables and cannot find it, because B's table is all but empty (RESULT.md, "Faults").
*Settle:* keys as text; a check that the 54 known payments among the picks are booked to the figure of `ends.parquet`, and a planted -55% through path C's own loader.

**6. The start.** `first=1999-01-01` gives a mean of six starts from **2 June 1999**, not January. Needed is a date from 6 July to 5 August 1998, for instance `1998-08-01`: first return counted on the second session of January 1999; `1998-07-01` gives December 1998. *Computed on a weekday calendar.* Write the argument into the settings; assert the first day of every span.

**7. Checks that can fail, or pass, for a reason outside the question.**
- *Check 3:* one made-up market with -30 points a year on the missing names reads "flattered" in only **70 of 100** cases (d -6.1 on average, because names that fall are chosen less often). *Computed, 400 markets, swing near that of the count.* Take many markets and a share, or a larger loss.
- *Check 2:* no number of markets, no tolerance. d scatters by 4.2 points, so 700 markets still leave 0.3 either way; mine gave +0.4. Rates came out as in the table (38 of 100 at -1.0 or lower, "flattered" 1.7). Fix 1,000 markets, 0.5 point and 4 cases in 100.
- *Check 1:* if B's prices pass through one-day returns, holes in a series break it (daily gap up to 0.024); with returns taken over the hole it holds to 3e-16. If B's levels go in directly, it tests nothing new: the step from returns to levels, the keys of point 5 and the member table stay untested.
- *P6:* "0.1 point, correlation 0.999" can be missed because the text is read in two ways (list below). Then the cause is sought first; only an unresolved error is a miss.

**8. A miss cannot be entered as written.** `tests/test_passed.py` demands that `missed` in `not_passed` equals what the record's own figures say. With the old record in place P4 reads "met", so `missed: [P4]` fails the test. The plan sees the need of a new record only for the case that all holds. *Read.* Fix the form of the record for both outcomes before C is opened.

## Mixed outcomes

P4 met to 2021 but SPY ahead in 1999 to 2015 (12 of 100 for a truly better rule): under (a) P5 is missed and the entry moves. That is clear, and right as written. Under (b) it is a weak point. (b) missed, (a) met (28 of 100): this is the case the choice in point 3 decides. "Flattered" with P2 to P5 met: stays, new figures, weak point. "Unchanged" with P4 missed: moves; the first sentence must say that the figure held and the rule fell.

## Read in two ways; the reading I would fix

| Open | Fix |
|---|---|
| "between -1.0 and +1.0", "below SPY's": rounded or not | unrounded |
| Which cost decides P2, P4, P5 | 5 bp (A16: costs unchanged). To March 2001 the dearer line costs about 1.4 points a year more (four sides at 35 bp); if it turns the sign, a weak point |
| Which interval decides | whole months, percentiles; the six-month blocks decide nothing |
| Which alpha, which Sharpe ratio | the record's (daily, `summary.json`), not `figures()` (alpha by month, scatter of the raw return) |
| "B repeats A within 0.1 point" for -71% and 0.47 | 0.1 point; 0.5 point; 0.005 |
| B's end of data | the old figure was loaded to 2026, B may load to 2021 only; doubles are searched over the loaded years. If B misses A, look here first (suspected) |
| "2015 or 2016 to 2021" | one span: 2015 to 2021 |
| C cut | a line stays if B ranks its match at that month end; the member table is masked at month ends only |
| Dead in `Market`: series with holes | returns over the hole, last price carried forward |
| P2's later figure | stays on the old source (99% of members priced); say so |

## What an unkind reader calls a hidden choice

The end of (a) in 2015 (it is where the names stop differing). The proposal for P5 with its odds shown only against (b). A word judged against the uncorrected old path. 5 bp in 1999. Nineteen first years twice over, from which any sentence can be fed; "one row each table" hides them in the register: count them as they are.

## Padding that can go

The alpha half of P4: with SPY above T-bills, a Sharpe ratio not below SPY's makes it positive (0 of 50,000 made-up cases missed it alone). `strict` and `last_price` tables (no pick ends other than by takeover; keep only if C cut holds one). Place 4 for place 3. First years "without the best year". 10 bp beside the dearer line. The sentence on the 0.05 of `reruns_wave1`.

## Attacks that failed

- **The rule is unchanged on the new tables.** Rank, lag, members of the signal day, costs and dead money do what the plan says; a run of 2001 to 2014 alone equals the cut from the long run to 2e-16; returns stored in short form move a day by under 1e-9. *Computed.*
- **Whole months are not the wrong unit.** d scatters by 4.24 points between made-up markets; the interval's error is 4.19 from months, 4.08 from half years. A difference of compound returns is well defined and covered. Real swings cluster, so the blocks may stand beside it. *Computed.*
- **The odds of section 5** hold with the frozen code (38 and 1.7 of 100 against 41 and 2).
- No look-ahead found in the picks; the panel's hash, the identity of the names and the front matter are in order.
- The plan says openly that the sample cannot show "flattered". That is right and should stay.

**Verdict: stands with these limits:** points 1 to 6 are repaired in the text before the freeze, and the head decides P5 knowing that (a) spares the rule a miss.
