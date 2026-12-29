# ruff: noqa: E501
"""models-r02, the skeptic on the plan of version 2. Nothing of 2025 or 2026, no return of version 2.

1  chance of the read's verdicts, drawn from the saved daily series of the FIRST version (weeks in blocks of four, 102 weeks),
   as they were and with their means moved to an assumed true ratio
2  all coins of step 4, never a fifth: how often a price passes 1.905 times the fill within seven days, and at the open of a bar

    QUANTDESK_STORE=... python scripts/research_center.py run -- python .../r02_v2_plan.py
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "week_rank"))
import wr_settings as st  # noqa: E402

if __name__ == "__main__":
    st.give_memory_back()
import wr_inputs as wi  # noqa: E402

N, WEEKS = 20_000, 102


def nw_p_ok(x, lags=10):
    """One-sided p at most 0.05, normal limit, Newey-West with the small-sample factor."""
    n = x.shape[1]
    u = x - x.mean(1, keepdims=True)
    s = (u * u).sum(1)
    for k in range(1, lags + 1):
        s += 2 * (1 - k / (lags + 1)) * (u[:, k:] * u[:, :-k]).sum(1)
    return x.mean(1) / np.sqrt(s * n / (n - 1)) * n > 1.645


def chances():
    d = pd.read_parquet(Path(os.environ["QUANTDESK_STORE"]) / "nl_results/center/ml_coin_week_rank/all_forms.parquet").loc["2022-01-10":"2024-12-29", ["main", "rest book", "safe form"]].dropna()
    x = d.to_numpy().reshape(-1, 7, 3)
    r = np.random.default_rng(11)
    i = (r.integers(0, len(x), (N, -(-WEEKS // 4)))[:, :, None] + np.arange(4)).reshape(N, -1)[:, :WEEKS] % len(x)
    vol = d.std() * 365**.5
    now = d.mean() * 365
    print("first version, a year", now.round(3).to_dict(), "volatility", vol.round(3).to_dict(), "correlation main, rest", round(d["main"].corr(d["rest book"]), 2))

    def row(what, main, rest, safe=None):
        a = x[i, :, 0].reshape(N, -1) + (main - now["main"]) / 365
        b = x[i, :, 1].reshape(N, -1) + (rest - now["rest book"]) / 365
        ok, m, q = nw_p_ok(a), a.mean(1), b.mean(1)
        s = "" if safe is None else f"; with p met, safe form at zero or below {np.mean((x[i, :, 2].reshape(N, -1).mean(1) + (safe - now['safe form']) / 365)[ok] <= 0):.2f}"
        both = ok & (q >= m / 2)
        print(f"{what}: p met {ok.mean():.3f}, both {both.mean():.3f}, rest condition given p {both.sum() / max(ok.sum(), 1):.2f}, at zero or below {np.mean(m <= 0):.2f}; smallest return that meets p {np.quantile(m[ok] * 365, .01):.2f} (at twice the size){s}")
    v = vol["main"]
    row("2022 to 2024 again", now["main"], now["rest book"], now["safe form"])
    row("73% of it, both", .73 * now["main"], .73 * now["rest book"], .73 * now["main"] - .256)
    for s in (-.3, 0, .2, .4, .8):
        row(f"true ratio {s}, rest worth 0", s * v, 0, s * v - .256)
        row(f"true ratio {s}, rest a third of it", s * v, s * v / 3)
    # my beliefs: true ratio normal around 0.1 with spread 0.5, rest a third of the return on average, its own spread of 0.4
    t = r.normal(.1, .5, N)
    own = r.normal(0, .4, N) * vol["rest book"]
    a = x[i, :, 0].reshape(N, -1) + ((t * v - now["main"]) / 365)[:, None]
    b = x[i, :, 1].reshape(N, -1) + ((t * v / 3 + own - now["rest book"]) / 365)[:, None]
    ok = nw_p_ok(a)
    both = ok & (b.mean(1) >= a.mean(1) / 2)
    print("beliefs (0.1, spread 0.5): confirmed", both.mean().round(3), "p alone", ok.mean().round(3), "against", np.mean(a.mean(1) <= 0).round(2))


def coins():
    cfg = st.config()
    um = wi.filled(cfg)
    s = wi.steps(cfg, um)
    m = wi.market(um, "2021-12-31 01:00")
    shift = int(wi.tables.grid("um", 60).searchsorted(m.times[0]))
    fine = m.traded
    op, hi = np.where(fine, m.open, np.nan), np.where(fine, m.high, np.nan)
    lim = 1.905
    out = []
    from scipy.ndimage import maximum_filter1d
    h = np.where(np.isfinite(hi), hi, 0)
    ahead = maximum_filter1d(h, 168, axis=0, origin=-84, mode="constant")       # rows k .. k+167
    d, j = np.nonzero(s.step4)
    k = s.rows[d] - shift + 2
    keep = k + 168 < len(m.times)
    d, j, k = d[keep], j[keep], k[keep]
    c = s.pick[d, j]
    p0 = op[k, c]
    good = np.isfinite(p0)
    d, k, c, p0 = d[good], k[good], c[good], p0[good]
    hit = ahead[k, c] >= lim * p0
    end = m.mark[k + 167, c]
    y = np.asarray(s.times.year)[d]
    for yr in (2022, 2023, 2024):
        q = y == yr
        more = 1 - np.clip((end / p0 - 1)[q & hit], None, 9)
        out.append((yr, int(q.sum()), hit[q].mean(), more.sum() / q.sum() * 52 * .5, np.mean(end[q & hit] / p0[q & hit] > 2)))
    print("all coins of step 4 held short for seven days: (year, coin-decisions, share that passes 1.905, points a year a stake rule costs on half the equity against holding on, share of hits that end above twice)")
    for o in out:
        print("  ", o[0], o[1], f"{o[2]:.4f}", f"{o[3] * 100:+.1f}", f"{o[4]:.2f}")
    print("distinct coins hit", len(set(c[hit])), "of", len(set(c)))
    # an open that jumps past the limit from below: the last close stood under it, the next traded open above
    prev = m.mark[:-1]
    jump = fine[1:] & (op[1:] / prev > 1.25)
    gap = np.zeros_like(fine[1:])
    gap[1:] = ~fine[1:-1]
    print("traded opens more than 25% above the last close:", int(jump.sum()), "of them after a pause", int((jump & gap).sum()), "; largest", round(float(np.nanmax(np.where(fine[1:], op[1:] / prev, np.nan))), 2))
    r = m.funding[fine]
    r = r[np.nan_to_num(r) != 0]
    print("largest single funding rate", round(float(np.abs(r).max()), 3), "; half-spread above 2%:", int(np.nansum(np.where(fine, m.hs, np.nan) > .02)), "largest", round(float(np.nanmax(np.where(fine, m.hs, np.nan))), 4))
    st.refuse_late(m.times[-1:], "market")


if __name__ == "__main__":
    st.quiet()
    chances()
    coins()
