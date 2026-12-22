"""Reader's own futures signal and account, written from the pre-registration text (no developer
code). Used first on synthetic files (signal check), after the read on the real files."""
import numpy as np
import pandas as pd

LOOK = {"fast": (21, 63), "slow": (126, 252)}
FILLS = (1, 6, 11, 16)


def own_returns(f):
    """Same-contract return per own row; None where the roll cannot be linked."""
    p, pc = f["price"].to_numpy(float), f["price_contract"].to_numpy()
    fw, fwc = f["forward"].to_numpy(float), f["forward_contract"].to_numpy()
    out = np.zeros(len(f))
    bad = 0
    for i in range(1, len(f)):
        base = np.nan
        if pc[i] == pc[i - 1]:
            base = p[i - 1]
        elif pc[i] == fwc[i - 1]:
            base = fw[i - 1]
        if base > 0 and p[i] > 0:
            out[i] = p[i] / base - 1.0
        else:
            bad += 1
    return pd.Series(out, index=f.index), bad


def level_on(f, cal):
    """Index level on the calendar. A move outside it waits for the next calendar day with a row."""
    r, _ = own_returns(f)
    lvl = 1.0
    pend = 1.0
    out = {}
    last = np.nan
    calset = set(cal)
    rows = dict(zip(f.index, r.to_numpy(), strict=False))
    days = sorted(set(f.index) | calset)
    for d in days:
        if d in rows:
            pend *= 1.0 + rows[d]
        if d in calset:
            if d in rows:
                lvl *= pend
                pend = 1.0
                last = lvl
            out[d] = last
    return pd.Series(out).reindex(cal)


def signal(frames, classes, cal, after_cal, rule, speed, version="long", ls=False):
    """Order rows (dated F-1) of one book. frames: market -> source frame."""
    markets = list(classes)
    lv = pd.DataFrame({m: level_on(frames[m], cal) for m in markets}, index=cal)
    P = lv.to_numpy()
    T, N = P.shape
    R = np.full((T, N), np.nan)
    R[1:] = P[1:] / P[:-1] - 1
    nret = np.cumsum(~np.isnan(R), axis=0)
    # EWMA of squared returns, centre of mass 60, adjust=True
    a = 1.0 / 61.0
    V = np.full((T, N), np.nan)
    num = np.zeros(N)
    den = np.zeros(N)
    for t in range(T):
        ok = ~np.isnan(R[t])
        num[ok] = num[ok] * (1 - a) + R[t, ok] ** 2
        den[ok] = den[ok] * (1 - a) + 1.0
        V[t, ok] = np.sqrt(num[ok] / den[ok])
    # states
    S = np.zeros((T, N))
    if version == "long":
        for L in LOOK[speed]:
            s = np.zeros((T, N))
            for j in range(N):
                x = P[:, j]
                first = np.argmax(~np.isnan(x))
                cur = 0.0
                for t in range(first, T):
                    have = t - first + 1
                    if rule == "return_sign":
                        s[t, j] = 1.0 if have > L and x[t] / x[t - L] - 1 > 1e-12 else 0.0
                    elif rule == "moving_average":
                        if have >= L:
                            m = x[t - L + 1:t + 1].mean()
                            s[t, j] = 1.0 if x[t] - m > 1e-12 * m else 0.0
                    else:
                        half = L // 2
                        up = have >= L and x[t] >= x[t - L + 1:t + 1].max() * (1 - 1e-12)
                        down = have >= half and x[t] <= x[t - half + 1:t + 1].min() * (1 + 1e-12)
                        if down:
                            cur = 0.0
                        elif up:
                            cur = 1.0
                        s[t, j] = cur
            S += (2 * s - 1 if ls else s) / 2.0
    else:
        S[:] = 1.0
    # sessions of the month
    full = cal.append(after_cal)
    num_in_month = {}
    count = {}
    for d in full:
        k = (d.year, d.month)
        count[k] = count.get(k, 0) + 1
        num_in_month[d] = count[k]
    cls = [classes[m] for m in markets]
    rows, targets = [], []
    started = False
    for t in range(T):
        if num_in_month[full[t + 1]] not in FILLS:
            continue
        ready = [j for j in range(N) if nret[t, j] >= 253]
        if not started and len(ready) < 8:
            continue
        started = True
        w = np.zeros(N)
        sds, inner = {}, {}
        for c in dict.fromkeys(cls):
            mem = [j for j in ready if cls[j] == c]
            if not mem:
                continue
            b = np.array([1.0 / V[t, j] for j in mem])
            b /= b.sum()
            basket = R[t - 251:t + 1][:, mem] @ b
            sds[c] = basket.std(ddof=1)
            inner[c] = (mem, b)
        tot = sum(1 / v for v in sds.values())
        for c, (mem, b) in inner.items():
            for j, bj in zip(mem, b, strict=False):
                w[j] = (1 / sds[c]) / tot * bj * S[t, j]
        rows.append(cal[t])
        targets.append(w)
    targets = np.array(targets)
    slots = [targets[0]] * 4
    book = [targets[0]]
    for k in range(1, len(targets)):
        slots[(k - 1) % 4] = targets[k]
        book.append(sum(slots) / 4)
    return pd.DataFrame(np.array(book), index=pd.DatetimeIndex(rows), columns=markets), lv


def account(frames, orders, cal, side_cost_frac=None):
    """Gross daily return of the order rows (dated F-1, filled at the close of F), from the chained
    same-contract returns on the calendar; weights drift between fills. ``side_cost_frac``:
    market -> Series of cost per unit of notional traded (optional, for a cost estimate)."""
    markets = list(orders.columns)
    R = pd.DataFrame({m: level_on(frames[m], cal) for m in markets}, index=cal)
    R = (R / R.shift(1) - 1).fillna(0.0).to_numpy()
    at = cal.get_indexer(orders.index)
    target = {i + 1: orders.iloc[k].to_numpy() for k, i in enumerate(at) if i + 1 < len(cal)}
    w = np.zeros(len(markets))
    out = np.zeros(len(cal))
    for t in range(len(cal)):
        r = float(w @ R[t])
        out[t] = r
        w = w * (1 + R[t]) / (1 + r)
        if t in target:
            w = target[t].copy()
    return pd.Series(out, index=cal)
