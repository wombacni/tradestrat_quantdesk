# ruff: noqa  (tests of auctions_check.py on made-up prints)
"""Run: python auctions_check_test.py. No store, no network."""
import pandas as pd

import auctions_check as a

days = list(pd.bdate_range("2019-01-02", periods=4))
rows = []
for i, d in enumerate(days):
    t = f"{d.date()}T14:30:01Z"
    # NYSE name: the real auction from N (Q and O), a tiny early print of Arca with a Q, on day 3 ONLY a tiny early N print
    size = 300.0 if i == 3 else 80_000.0
    rows += [("IBM", d, "o", t, "N", 100.0, size, "O"), ("IBM", d, "o", t, "P", 99.0, 10.0, "Q"), ("IBM", d, "c", t, "N", 101.0, 300_000.0, "6"),
             ("IBM", d, "c", t, "T", 101.2, 100.0, "6")]
    if i != 3:
        rows.append(("IBM", d, "o", t, "N", 100.0, size, "Q"))
    # Nasdaq name: opening reported as T with O only; an Arca official open beside it
    rows += [("AAA", d, "o", t, "T", 50.0, 40_000.0, "O"), ("AAA", d, "o", t, "P", 49.0, 5.0, "Q"), ("AAA", d, "c", t, "T", 51.0, 900_000.0, "6"),
             ("AAA", d, "o", t, "T", 50.5, 100.0, "O")]
p = pd.DataFrame(rows, columns=["label", "date", "side", "t", "x", "p", "s", "c"])
listing = a.listing_exchange(p)
assert set(listing[listing.label == "IBM"].listing) == {"N"} and set(listing[listing.label == "AAA"].listing) == {"Q"}, listing
# the day's own close must not be needed once there is history, and a huge close elsewhere today does not move the listing
q = p.copy()
q.loc[(q.date == days[3]) & (q.label == "IBM") & (q.side == "c") & (q.x == "T"), "s"] = 1e9
assert a.listing_exchange(q).set_index(["label", "date"]).listing[("IBM", days[3])] == "N"
op, two = a.official(p, listing, "o")
op = op.set_index(["label", "date"])
assert op.loc[("IBM", days[0])].c == "Q" and op.loc[("IBM", days[0])].p == 100.0          # never the Arca print
assert op.loc[("IBM", days[3])].c == "O" and op.loc[("IBM", days[3])].s == 300            # falls back to O of the listing exchange
assert (op.loc["AAA"].s == 40_000).all() and two == 4                                     # two of a kind: the larger
cl, _ = a.official(p, listing, "c")
assert set(cl[cl.label == "IBM"].p) == {101.0}

# soundness: the known NYSE fault is a small print ALONE in a thin minute before the real auction
f = pd.DataFrame({"s": [80_000.0, 300.0, 300.0, 80_000.0, 30_000.0, 5_000.0],
                  "own_volume": [90_000.0, 400.0, 90_000.0, 500_000.0, 40_000.0, float("nan")],
                  "big_volume": [90_000.0, 120_000.0, 120_000.0, 90_000.0, 200_000.0, 10_000.0]})
ok = a.soundness(f)
real, early_alone, early_crowded, big_of_busy, late, no_bar = range(6)
assert ok.loc[real].all()
assert ok.loc[early_alone, "own only"] and ok.loc[early_alone, "or"]                      # "or" lets the known fault through
assert not ok.loc[early_alone, "and"] and not ok.loc[early_alone, "largest only"]         # "and" catches it
assert not ok.loc[early_crowded].any()
assert not ok.loc[big_of_busy, "own only"] and ok.loc[big_of_busy, "largest only"]
assert ok.loc[late, "own only"] and not ok.loc[late, "and"]                               # a real but small auction "and" would lose
assert not ok.loc[no_bar, "own only"] and not ok.loc[no_bar, "and"]
print("ALL TESTS PASSED")
