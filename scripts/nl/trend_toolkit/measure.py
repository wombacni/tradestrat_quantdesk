# ruff: noqa: E501
"""What a held share did: money, falls, exits and what they cost. Definitions: PROTOCOL.md, section 3.

Days run 0..n-1. The share e[i] earns the return of day i; it was traded at the close of day i-1.
A share between 0 and 1 is cut into 20 equal layers, each either in or out, so that "an exit" and "a false
alarm" mean the same for a tool that sells all at once and for one that sells in parts.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

LAYERS = 20
AFTER = 126  # sessions after the low that count as the rebound
FAST = 84  # sessions to four fifths of the fall


def falls(level, down, up=0.30):
    """(high, low) positions of every fall of at least `down`.

    Over once the level is `up` above the low or back at the old high; then the next one is looked for.
    """
    out, hi, lo, bear = [], 0, 0, False
    for i, x in enumerate(level):
        if not bear:
            if x >= level[hi]:
                hi = i
            elif x <= level[hi] * (1 - down):
                bear, lo = True, i
        elif x <= level[lo]:
            lo = i
        elif x >= level[lo] * (1 + up) or x >= level[hi]:
            out.append((hi, lo))
            bear, hi = False, lo + int(np.argmax(level[lo : i + 1]))
    if bear:
        out.append((hi, lo))
    return out


def fall_map(level, steps=(0.05, 0.10, 0.15, 0.20, 0.30)):
    """Large falls (from the third step on), ordinary setbacks, and the class of every close.

    Class of a close inside a fall (from the high up to the day before the low): 3 = fall of steps[3] and
    more, 2 = steps[2] to steps[3], 1 = steps[1] to steps[2], 0 = smaller or none.
    """
    five, ten, fifteen, twenty, _ = steps
    big = falls(level, fifteen)
    taken = np.zeros(len(level), bool)
    cls = np.zeros(len(level), int)

    def depth(h, lo):
        return 1 - level[lo] / level[h]

    for h, lo in big:
        cls[h:lo] = 3 if depth(h, lo) >= twenty else 2
        taken[h : lo + 1] = True
    small = {"ten": [], "five": []}
    for down in (ten, five):
        new = [f for f in falls(level, down, down / (1 - down)) if not taken[f[0] : f[1] + 1].any()]
        for h, lo in new:
            x = depth(h, lo)
            c = 3 if x >= twenty else 2 if x >= fifteen else 1 if x >= ten else 0
            cls[h:lo] = np.maximum(cls[h:lo], c)
            taken[h : lo + 1] = True
            small["ten" if c >= 1 else "five"].append((h, lo))
    return big, small, cls


def layers(e):
    """Boolean layers (one column each) and their weights, equal neighbours merged."""
    k = np.rint(np.asarray(e) * LAYERS).astype(int)
    cols, weights = [], []
    for j in range(LAYERS):
        c = k > j
        if cols and np.array_equal(c, cols[-1]):
            weights[-1] += 1 / LAYERS
        else:
            cols.append(c)
            weights.append(1 / LAYERS)
    return cols, weights


def spells(e, lr, lc, cls, cost):
    """Every time out of the market: when, how long, and what it cost against staying (log points).

    Cost = rise of the index from the exit close to the re-entry close, less the interest, plus both trades.
    Positive: he would have been better off staying in ("false alarm").
    """
    level, cash = np.concatenate([[0.0], np.cumsum(lr)]), np.concatenate([[0.0], np.cumsum(lc)])
    rows = []
    n = len(lr)
    for inside, w in zip(*layers(e), strict=True):
        x = np.concatenate([[True], inside, [True]]).astype(int)
        a = np.flatnonzero(np.diff(x) == -1)
        b = np.flatnonzero(np.diff(x) == 1)
        for i, j in zip(a, b, strict=True):
            if i == j:
                continue
            c = level[j] - level[i] - (cash[j] - cash[i]) + cost * (2 if j < n else 1)
            rows.append((i, j, w, c, cls[i], i == 0, j == n))  # cls[i]: the close before day i
    cols = ["a", "b", "w", "cost", "cls", "first", "open"]
    return pd.DataFrame(rows, columns=cols).astype({"first": bool, "open": bool, "w": float, "cost": float})


def drawdown(lr) -> float:
    s = np.concatenate([[0.0], np.cumsum(lr)])
    return float(np.exp((s - np.maximum.accumulate(s)).min()) - 1)


def growth(lr, ppy=252) -> float:
    return float(np.exp(lr.mean() * ppy) - 1)


def under(rel) -> int:
    """Longest stretch in sessions without a new high of the rule against holding."""
    s = np.concatenate([[0.0], np.cumsum(rel)])
    top = np.maximum.accumulate(s)
    at_top = np.flatnonzero(s >= top - 1e-12)
    return int(max(np.diff(np.concatenate([at_top, [len(s)]])).max(), 1))


def account(d, e, bps):
    """Daily net return of the rule, of the same average share, and of holding."""
    r, f, e = d["ret"].to_numpy(), d["rf"].to_numpy(), np.asarray(e, float)
    trade = np.abs(np.diff(e, prepend=e[0]))
    net = e * r + (1 - e) * f - trade * bps / 1e4
    k = e.mean()
    return net, k * r + (1 - k) * f, r


def one(d, e, bps=10, steps=(0.05, 0.10, 0.15, 0.20, 0.30), ppy=252, fmap=None):
    """All measures of one rule on one market. `d` and `e` are cut to the judged days already."""
    net, const, r = account(d, e, bps)
    net2 = account(d, e, 2 * bps)[0]
    ln, lk, lr, lc = (np.log1p(x) for x in (net, const, r, d["rf"].to_numpy()))
    e = np.asarray(e, float)
    level = np.concatenate([[1.0], np.exp(np.cumsum(lr))])
    big, small, cls = fmap or fall_map(level, steps)
    # positions in `level` are closes: 0 = the close before the first judged day
    years = len(r) / ppy
    sp = spells(e, lr, lc, cls, bps / 1e4)
    real = sp[~sp["first"]]
    weight, bad = real["w"], real["cost"] > 0
    inside = real["cls"] == 3
    x = real["w"] * real["cost"]
    row = {
        "years": years, "cagr": growth(ln, ppy), "held_cagr": growth(lr, ppy), "const_cagr": growth(lk, ppy),
        "vol": net.std(ddof=1) * ppy**0.5, "held_vol": r.std(ddof=1) * ppy**0.5,
        "mdd": drawdown(ln), "held_mdd": drawdown(lr), "const_mdd": drawdown(lk),
        "gain": (net - const).mean() * ppy * 100, "gain2": (net2 - const).mean() * ppy * 100,
        "lead": (ln - lr).mean() * ppy * 100, "avg": e.mean(),
        "exits": weight.sum() / years, "days_traded": (np.abs(np.diff(e)) > 1e-9).sum() / years,
        "right": weight[inside & ~bad].sum(), "late": weight[inside & bad].sum(),
        "false": weight[~inside & bad].sum(), "small_gain": weight[~inside & ~bad].sum(),
        "n_exits": weight.sum(), "n_false": weight[bad].sum(), "sum_false": x[bad].sum() * 100,
        "false_cost": x[bad].sum() * 100 / years, "under": under(ln - lr) / ppy,
        "owner": bool(ln.mean() >= lr.mean() and drawdown(ln) >= drawdown(lr) * 2 / 3),
    }  # fmt: skip
    all_x = sp["w"] * sp["cost"]
    for k, name in enumerate(("small", "ten", "fifteen", "large")):
        row[f"cost_{name}"] = all_x[sp["cls"] == k].sum() * 100 / years
        row[f"exits_{name}"] = sp["w"][(sp["cls"] == k) & ~sp["first"]].sum() / years
    row["n_five"], row["n_ten"] = len(small["five"]), len(small["ten"])
    for key in ("five", "ten"):  # share of the ordinary setbacks in which something was sold, and how much
        sold = [np.clip(-np.diff(e, prepend=e[0])[h : lo + 1], 0, None).sum() for h, lo in small[key]]
        row[f"sold_{key}"] = float(np.sum(np.minimum(sold, 1))) if sold else 0.0
    return row, fall_rows(d, e, big, level, ln, lk, lr), (net, const, r), sp


def fall_rows(d, e, big, level, ln, lk, lr):
    """One row per fall of at least 15%: loss saved, time out, the way out and the way back."""
    out = []
    cols, weights = layers(e)
    for h, lo in big:
        depth = 1 - level[lo] / level[h]
        path = np.log(level[h : lo + 1] / level[h])
        to80 = int(np.argmax(path <= 0.8 * path[-1]))
        loss = [1 - np.exp(x[h:lo].sum()) for x in (ln, lk)]
        by_exit, by_entry = 0.0, 0.0
        for c, w in zip(cols, weights, strict=True):
            days = c[h:lo]
            if not days.all():
                k = int(np.argmin(days))  # first day out; sold at the close before
                by_exit += w * (1 - level[h + k] / level[h])
            else:
                by_exit += w * depth
            if lo < len(c) and not c[lo]:
                k = int(np.argmax(c[lo:])) if c[lo:].any() else len(c) - lo
                by_entry += w * (level[lo + k] / level[lo] - 1)
        end = lo + AFTER
        full = end <= len(lr)
        up, up_rule, up_const = (x[lo:end].sum() if full else np.nan for x in (lr, ln, lk))
        out.append({
            "high": d.index[h - 1] if h else d.index[0], "low": d.index[lo - 1], "depth": depth,
            "sessions": lo - h, "to80": to80, "fast": to80 <= FAST, "rule_loss": loss[0], "const_loss": loss[1],
            "avoided": min(1 - loss[0] / depth, 1.0), "const_avoided": min(1 - loss[1] / depth, 1.0),
            "out": 1 - e[h:lo].mean(), "exit_loss": by_exit, "entry_gain": by_entry,
            "saved_log": (ln[h:lo].sum() - lr[h:lo].sum()) * 100, "saved_const": (ln[h:lo].sum() - lk[h:lo].sum()) * 100,
            "up": up * 100, "missed_log": (up - up_rule) * 100, "const_missed": (up - up_const) * 100,
        })  # fmt: skip
    return out
