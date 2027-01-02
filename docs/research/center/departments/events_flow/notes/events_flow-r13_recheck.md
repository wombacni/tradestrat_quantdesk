# events_flow-r13: recount by a second person (rc checker)

## Part 1, blind (saved before any file of the round was opened)

Program `scripts/research/center/events_flow/recheck_r13.py`, SHA-256
`bb791a9c307ee5448a35b2261c5e8a7f51c77b58dbe6c1b3af77940a7eab1b1e`, one run on real data 2 Jan 2027 09:43 CET,
learning years only, through `bars` of r12_bars. Read before it: the page of words and r12_bars.py only.
Tested first on invented prices (planted +0.5 / 0 / -0.5 usual days found exactly; planted words found).

Counts: 1,429 large days on 808 dates (EURUSD 249, AUD 244, CHF 229, CAD 221, BCOUSD 143, AUXAUD 120,
JPXJPY 116, ETXEUR 107). Cases with exit: morning 1,339 (782 dates), evening 1,414 (798), third 1,400 (789).
Words (+1 / 0 / -1): burst 591/0/838; news 0/1207/222; late 541/0/888; alone 508/217/704; with 146/1109/174;
fear 637/0/792.

| # | figure | blind |
|---|--------|-------|
| 1 | evening | 0.05775 |
| 2 | morning | 0.00920 |
| 3 | third | -0.00696 |
| 4 | the set | 0.39725 |
| 5 | its place (of 100) | 84.1 |

Readings chosen where the page left it open:
1. news: a release's hour is cut at the day's evening; "strictly between" applies also to the ECB time + 45 min;
   cancelled releases are left out; direction-adjusted sum of steps on the filled level.
2. burst: rise = last less first mark of the stretch, stretch inside [evening before, evening]; none: -1.
3. next / third weekday = Monday to Friday by the calendar, holidays not skipped; "another year" by New York date.
4. figure 4: group means of back and words over the cases with an evening exit.
5. place: words and back not re-centred inside a world; week = ISO week across all markets; 1,000 signs from
   numpy default_rng(13); place = share strictly below.
6. relatives count with move and usual day of the same date (usual day needs its 40 moves).

## Part 2, after opening the round's files

**Agrees.** All five figures, and the word of every look.

| # | figure | blind | round | verdict |
|---|--------|-------|-------|---------|
| 1 | evening | 0.05775 | +0.058 (err 0.047) | same; NOTHING SHOWN stands (1.2 errors) |
| 2 | morning | 0.00920 | +0.009 (err 0.028) | same; NOTHING SHOWN stands |
| 3 | third | -0.00696 | -0.007 (err 0.073) | same; NOTHING SHOWN stands |
| 4 | the set | 0.39725 | +0.40 | same |
| 5 | place | 84.1 | 86.9 | below 90 both ways; ENDS THE ROUND stands |

Counts equal the round's wherever compared: large days, dates, days judged by market, cases and dates by group and
year, word shares by group, dates on which each word says comes back or goes on.

**The gap in figure 5, named.** Both use seed 13. The round deals the lots to weeks in time order, my blind program
in the order the weeks first appear in a table sorted by market: another draw of the same 1,000 worlds (one draw
has about 1.1 points of noise at this place). Same program, other reading, run after opening the round:

| reading | 1 | 2 | 3 | 4 | 5 |
|---------|---|---|---|---|---|
| weeks by market order, group means taken again in each world | 0.05775 | 0.00920 | -0.00696 | 0.39725 | 83.9 |
| weeks in time order, no re-centring | 0.05775 | 0.00920 | -0.00696 | 0.39725 | 86.9 |
| weeks in time order, re-centred (the round's program) | 0.05775 | 0.00920 | -0.00696 | 0.39725 | 86.9 |

So the round's figure is reproduced exactly; neither draw is the more right one.

Prices against the source (both recounts share `bars`, so checked): EURUSD 2013 and 2021, 10 of 10 raw rows each
equal at the converted time; the widest minute of first Fridays ends 08:31 New York in 9 of 12 and 8 of 11 months
(not every first Friday is a payrolls day), so the clock conversion holds under both rules.

**Faults of the round's programs** (none changes a figure here):
1. `r13_days.releases()` does not drop cancelled releases. The calendar holds one (FOMC 18 Mar 2020), outside the
   learning years; any later run on 2020 would count a meeting that did not take place.
2. `r13_days.fear()` reads the whole VIX column, 2022 and later included, and filters afterwards. Nothing later is
   used or shown, but the rule says not to read it; `filters=` on the read would keep to it.
3. The docstring of `r13_days.py` gives the link of `extreme` with `with` as 0.66; the counts file says 0.45.

**Unclear in the page of words:** whether group means are taken out again inside each worthless world (the program
does; little effect); seed and order of the lots (so the place can be redone only to about 2 points); cancelled
releases; whether a release hour is cut at the evening; burst where no whole stretch exists; whether "next
weekday" skips holidays; over which cases the group means of the words are taken.

Saw by chance in step 2: nothing of the figures kept back (no group, side or single-word result was opened or
computed on real data).
