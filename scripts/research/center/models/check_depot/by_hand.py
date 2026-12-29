"""One coin of the first purchase (rehearsal start 9 November) added up by hand from the 42 decision
files and the raw archive's hourly bar, against the depot's ledger."""

import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(
    0, "/Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/coin-rank-review"
)
from quantdesk.coin_rank import book, decide, engine, pull  # noqa: E402
from quantdesk.coin_rank.frozen import rules  # noqa: E402

np.seterr(invalid="ignore", divide="ignore")
STORE = Path("/Users/wombacni/Documents/tradestrat_quantdesk/data/store")
base = Path("/private/tmp/claude-501/s/348917095205/scratchpad/reh_1109")
start = pd.Timestamp("2026-11-09")
pull.CFG["start"] = "2026-11-09"
book.START = start
times_d = decide.times(decide.first_decision(), start)
print("decisions", len(times_d), times_d[0], "to", times_d[-1])
rows = {t: decide.read(base / "decisions", t).rows for t in times_d}
count = {}
for t, r in rows.items():
    for x in r:
        if x["side"]:
            count.setdefault(x["perpetual"], []).append(
                (t, x["side"], sum(y["side"] == x["side"] for y in r))
            )
# the coin with most parts on both sides, else most parts
coin = max(
    count,
    key=lambda c: (
        min(sum(s == 1 for _, s, _ in count[c]), sum(s == -1 for _, s, _ in count[c])),
        len(count[c]),
    ),
)
parts = count[coin]
print(
    coin,
    "parts",
    len(parts),
    "long",
    sum(s == 1 for _, s, _ in parts),
    "short",
    sum(s == -1 for _, s, _ in parts),
)
sym = coin.split("/")[0]


def raw_bars(day):
    f = STORE / f"ext/crypto_archive/raw/data/futures/um/daily/klines/{sym}/1h/{sym}-1h-{day}.zip"
    if not f.exists():
        f = (
            STORE
            / "ext/crypto_archive/raw/data/futures/um/monthly/klines"
            / f"{sym}/1h/{sym}-1h-{day[:7]}.zip"
        )
    with zipfile.ZipFile(f) as z:
        d = pd.read_csv(z.open(z.namelist()[0]), header=None)
    d = d[pd.to_numeric(d[0], errors="coerce").notna()]
    t = pd.to_datetime(d[0].astype("int64"), unit="ms")
    return d.set_index(t)


b = raw_bars("2026-11-09")
p = float(b.loc[pd.Timestamp("2026-11-09 01:00"), 1])
net = sum(s / 84 / n for _, s, n in parts)
print(
    "raw open of the bar 01:00-02:00:",
    p,
    f"| money net of the parts, share of equity {net:.6f}",
    "| units by hand on 10,000:",
    net * 10000 / p,
)
d = book.work_out(base)
a = d.start
fill = a + 2
u = d.c.ledger  # end state; run again up to the fill
c = d.again(fill + 1)
j = d.p.m.names.index(coin)
got = c.ledger.units[0, j] * 10000
print(
    "depot units after the fill:",
    got,
    "ratio depot/hand",
    got / (net * 10000 / p),
    "entry",
    c.ledger.entry[0, j],
    "scaled",
    c.scaled[:2],
)
keep = dict()
first = engine.survivors(
    d.p.m, book.orders(base / "decisions", d.p.m.names, d.p.m.times, start), rules(), fill
)
dropped = sum(int((~k).sum()) for _, k in first)
total = sum(len(k) for _, k in first)
print(
    "coin places of 42 parts",
    total,
    "not bought",
    dropped,
    "| positions",
    int((c.ledger.units[0] != 0).sum()),
    f"stake sum over equity {c.ledger.stake[0].sum():.4f} free {c.ledger.free:.4f}",
)
# every other coin of the purchase by the same sum, with the stored price files
miss = []
for name, pl in count.items():
    k = d.p.m.names.index(name)
    px = float(d.p.m.open[fill, k])
    want = sum(s / 84 / n for _, s, n in pl) / px * (c.scaled[0][1] if c.scaled else 1)
    if abs(c.ledger.units[0, k] - want) * px > 1e-9:
        miss.append((name, c.ledger.units[0, k] * px, want * px))
print("coins that differ from the plain sum of their parts:", len(miss), miss[:5])
