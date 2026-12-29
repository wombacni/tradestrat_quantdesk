# models-r03: the confirmed coin ranking on days to come

Stage: `scouting` in the head's list; no new idea in this round. Opened on 29 December 2026 on the owner's yes to a simulated depot. The rule is `ml_coin_week_rank_v2`, unchanged. **No return of the rule on any day after 30 November 2026 is computed here.**

## What I change after the last feedback

1. **Every condition has its price beside it.** One clause of the parent cost nothing and decided nothing; it is gone.
2. **Real size before the freeze.** The 2026 models are made at full size with the program that will make those of 2027.
3. **A first explanation is called a guess.**
4. **No open sentence in the plan.** The skeptic was asked for sentences that can be read in two ways. He found five places.

## What was built

| | Where | State |
|---|---|---|
| File of the kept models and its loader | `week_rank_states/states.py` | done, tested |
| Fit that keeps the states, proof on January 2024 | `week_rank_states/fit_states.py` | proved |
| Second making of the models of January 2026 | store, `models/2026/` | see below |
| January program that starts by itself | `week_rank_states/january.py`, `new_year.py` | walked through on a made-up exchange |
| Plan of the looks | `prereg/ml_coin_week_rank_forward.md` | for the head to freeze |
| What a live run cannot know | `notes/models-r03_what_live_cannot_know.md` | done |

## Proof on January 2024

| 318,828 forecasts | File against the fit | File against the stored forecasts of `crypto_models` |
|---|---|---|
| Ridge, fitted again | equal | equal |
| Trees, fitted again | equal | equal |
| Five stored networks, put through the file | equal | at most 0.00000003 apart |

## The models of January 2026, made a second time

**Said before the fit:** ridge and trees equal. The mean of five networks agrees with that of the read at a rank correlation near 0.81, if they behave like five foreign seeds (pairs of the stored seeds: 0.35 to 0.54, mean 0.47). Below 0.75 the file is not handed over without the head's word.

**What came out: the read's own models.** Ridge, trees and all five networks give its 95,262 forecasts of 2026 bit for bit; both fifths hold the same coins at every decision. 48 minutes, process at most 4.1 GB, chip allowance 8 GB. No outcome was opened. Sum in `trials.csv` and in `sum.txt` beside the file.
So the frozen way repeats on this machine. The 0.835 of the first version's leak test compared with fits of another program; why those differ was not looked into. Another machine may still differ, and "the first complete set counts" stays.

## When January 2027 can be fitted

By the dates that the archive's own files carry (four coins, August to November 2026): monthly funding was published on the 1st of the next month between 08:09 and 08:48 UTC, a day's prices on the next day between 08:05 and 11:17 UTC. **So about noon UTC on 1 January, with the true funding.** Nothing has to be estimated. If a file is late the program waits.

**Rehearsed on the real servers on 29 December, listing only, nothing loaded** (834,586 files listed in 16 minutes):

- At 09:21 UTC 45 live contracts had no prices of the day before yet, though Bitcoin's had come at 08:04. The rule for complete lists held the program back, as it should.
- The exchange had replaced 858 positioning files of four contracts from 2025 since our download. The program would have overwritten the read's raw files, and the comparison with the read's tables would probably have stopped it on 1 January. **It now never loads a file again that the store holds.**

Memory at the size of 2028 on random numbers: chip 3.3 GB of 8 allowed, process 3.8 GB. The dry run answered from a shell; the start through macOS itself is not tested.

## The plan of the looks

Two looks, after 2027 and after 2028, on the parent's four words. The judge is the frozen programs over the archive; the depot stands beside.

| True Sharpe ratio | 0 | 0.5 | 1.0 | 1.6 |
|---|---|---|---|---|
| CONFIRMED in the end, of 100 | 4 | 16 | 41 | 76 |
| AGAINST in the end, of 100 | 66 | 39 | 18 | 5 |

At the fair expectation (7 to 8% a year) the likeliest end is AGAINST. **Two years can refute the read's figure; they can hardly prove a modest one.**

**Skeptic** (`notes/models-r03_skeptic_plan.md`): freeze after eight lines. All eight are in the plan; he has not seen the text since. His largest finding: my first table of chances counted as if AGAINST after the first year ended nothing.

## Lessons

- *Ask a table what plan it belongs to.* The chances were drawn right and described a plan that did not exist.
- *Rehearse against the real server, not only the made-up one.* The replaced files could not have been invented by a test.
- *Equal is worth checking for.* We had written that a network cannot be fitted twice alike; nobody had tried it with the same program.
- *A comparison needs its edge named.* The tables of the read lack one funding stamp in their last hour; the test on made-up files found it, not the reading of the code.

## Feedback of the head

29 December 2026. **Outcome: `promising`** (the find of `models-r02` goes on; nothing new is claimed). Models of 2026 equal to those of the test bit for bit, a January fit that needs nobody, a plan of the looks frozen before the first judged day.

- **Good.** The rehearsal on the real file lists found the 858 replaced files that would have stopped the fit on 1 January. The table of chances says plainly that the likeliest end at a fair expectation is AGAINST. A sentence of ours was corrected: on one machine the same program does repeat a network.
- **Weak.** A shared file was changed after the depot had taken its sum; the depot's lock caught it before the merge.
- **Where next.** Nothing until the fit of January. The program of the look has to be written and committed before 31 December 2027.
- **Where not.** Any change of the rule because of what the depot shows.
