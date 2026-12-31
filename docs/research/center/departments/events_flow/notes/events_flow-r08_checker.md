# events_flow-r08: the checker's own count of pauses (31 December 2026)

Code: `scripts/research/center/events_flow/check_r08_count.py` (`count`, `report`, `feed`, `trace`). Counts only.

## Own figures, written before opening the lead's code (cases / days)

| 2016-2021 | falls | rises | both |
|---|---|---|---|
| all | 193 / 67 | 335 / 117 | 528 / 152 |
| outside 1 Feb-30 Apr 2020 | 66 / 43 | 119 / 94 | 185 / 123 |
| spring 2020 only | 127 / 24 | 216 / 23 | 343 / 29 |

| list, falls ; rises | all | outside spring |
|---|---|---|
| S&P 500 + Nasdaq-100 | 81/40 ; 150/50 | 27/22 ; 41/31 |
| S&P 400 | 64/24 ; 132/60 | 10/8 ; 50/44 |
| S&P 600 | 48/28 ; 53/34 | 29/17 ; 28/25 |
By year, falls ; rises (all): 2016 12/9;25/22, 2017 3/3;10/10, 2018 6/5;13/13, 2019 4/4;8/8, 2020 138/34;251/45, 2021 30/12;28/19. 2020 outside spring: 11/10;35/22.

Holes of 1,2,3,4,5 empty minutes, outside spring: falls 45,12,3,53,7; rises 41,8,2,85,23.

Nasdaq halt auctions (feed, May 2018-2021): pauses found in feed shares 30, auction in the same minute 29, open equals auction price in all 29 (falls outside spring: 1 of 1). Other way: 28 auctions of members on other than the 4 halt days, 21 found.

Choices where open: band set by the minute of the last bar; a hole is market-wide if it overlaps the 15 halt minutes. Neither causes a gap to the lead. Traced by hand up to the reopening open, all three as the code says (4 empty minutes each): LKSD 2016-11-10, NOV 2020-07-28, GME 2021-02-01.

## Against the lead (101 falls / 49 days outside spring; mine 66 / 43 as written)

- Holes of 1,2,3 minutes are identical. Rises outside spring 153 / 99 (lead) against 119 / 94.
- Cause 1, +36 falls and +34 rises for the lead (274 cases with spring): his code does not count the minutes of an earlier pause as quiet. The page does not say so. With his reading mine finds all 801 of his cases, same gap, list and size.
- Cause 2, 5 cases only mine (3 falls, 2 rises outside spring): his code also asks for bars in 60% of the session, not on the page. 4 of my 5 have 10-27 bars, one has 221; that one has a Nasdaq auction (a real pause he drops).
- Cause 3, 3 cases (2 outside spring) where up and down move are exactly equal: he says rise, my `down >= up` under his reading says fall. 106 - 3 - 2 = 101; 153 = 153 - 2 + 2. By list, falls: 34/22/50 against 33/21/47, same causes.
- Who is right: cause 1, the lead. GameStop 28 Jan 2021: 6 holes under the page as written, 18 with his reading (the operators print 19 times). Cause 2: the page needs a floor on bars; he has one, unwritten.
- (c) Under his reading 38 pauses in feed shares, 37 with an auction, all at the first bar's open (he: 36 of 36; the two more are the dropped one and one of a name without any auction, which he leaves out). His "36 of 66 single shares called a pause" counts 24 halt-day reopenings (16 March among them) as single shares; 42 are single, 34 found (29 as written).

## Doubtful in the definition

- **Liveliness uses the whole day, also after the pause.** No order at the pause can know it, and it picks the days that stayed busy. Known only up to the pause: falls outside spring 439 / 326 days (rises 352 / 263), past the gate of 300 on 100. But that set is not clean: 390 of the 439 are before 9:45, 377 S&P 600, holes of 1,2,3,4,5 = 471,209,135,142,62. So the finder's cleanliness rests on the future. The count of 101 is no bound on what a live rule would see, in either direction; a halt message or a finder tested on past data only is needed.
- The 70% move, the hole and the 9-of-10 rule were not checked against truth for S&P 400/600: the feed confirms Nasdaq-100 names only.
- The page says S&P 400/600 bars start February 2017; 2016 has bars and pauses for them.
- Removing long holes from the lively denominator lets a share with 10 bars in a day pass.
