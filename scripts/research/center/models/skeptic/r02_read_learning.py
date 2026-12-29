# ruff: noqa: E501
"""models-r02, the skeptic on the read, part E: main form, rest book and known part against each other, the ranking of the three scores
by quarter with errors, and books of chance (a random lasting score, made neutral like ours) in the same form of spread.
python r02_read_learning.py <folder of r02_read_build.py>"""
import sys

from r02_read_common import Built, blocks, correlation, np, pd, rd, sr, st, stats, weeks
from tests_crypto_models import evaluate as ev
from tests_crypto_models import features as ft

DRAWS = 10000


def main(folder):
    R = Built(folder, "read")
    F = pd.DataFrame({k: R.book(k).frame().loc[R.a:R.z, "net"] for k in ("stakes", "rest book", "known part")})
    path = st.store() / "nl_results/coin_neutral/books.parquet"
    sis = pd.read_parquet(path)
    F["neutral of the sister"], F["trend of the sister"] = sis["neutral"].reindex(F.index), sis["trend"].reindex(F.index)
    F["mean coin"] = R.get("mean_coin").reindex(F.index)
    print("1. daily correlations\n", F.corr().round(2).to_string())
    w = weeks(F.dropna())
    at = blocks(len(w), DRAWS, 4)
    for a, b in (("stakes", "known part"), ("stakes", "rest book"), ("rest book", "known part")):
        d = (w[a] - w[b]).to_numpy()[at].mean(1) * 365 / 7
        print(f"2. {a} less {b}: {(w[a] - w[b]).mean() * 365 / 7:.1%}, 95% {np.quantile(d, .025):.1%} to {np.quantile(d, .975):.1%}, at or below zero {np.mean(d <= 0):.0%}")
    r, k, s = (w[c].to_numpy()[at].mean(1) for c in ("rest book", "known part", "stakes"))
    print(f"   rest book: 95% {np.quantile(r, .025) * 365 / 7:.1%} to {np.quantile(r, .975) * 365 / 7:.1%}, at or below zero {np.mean(r <= 0):.0%}; known part {np.quantile(k, .025) * 365 / 7:.1%} to {np.quantile(k, .975) * 365 / 7:.1%}, {np.mean(k <= 0):.0%}; rest at least half of the main form in {np.mean(r >= s / 2):.0%} of draws")
    for x in (["known part"], ["known part", "mean coin"], ["neutral of the sister", "trend of the sister", "mean coin"], ["rest book"]):
        g = stats.newey_west_alpha(w["stakes"], w[x], 4, 365 / 7)
        print(f"3. main form on {x}: left {g['alpha_ann']:.1%} (t {g['t_alpha']:.2f}), slopes", {q: round(v, 2) for q, v in g["betas"].items()})
    print("   by year:", {y: {c: f"{x[c].mean() * 365:.1%} ({sr(x[c]):.2f})" for c in ("stakes", "rest book", "known part")} for y, x in F.groupby(F.index.year)})
    # ---- ranking
    s, st4, eb = R.get("steps"), R.get("steps")["step4"], R.get("steps")["eb"]
    judged = s["times"] >= pd.Timestamp("2025-01-01")
    C = pd.DataFrame({k: correlation(v, eb, st4) for k, v in s["score"].items()} | {m: correlation(np.where(st4, z, np.nan), eb, st4) for m, z in s["models"].items()}, s["times"])[judged].dropna()
    # against own volatility after the step that takes it out: what is left of calm in the score
    q = C.groupby(C.index.to_period("Q")).mean()
    wk = C.groupby(C.index.to_period("W")).mean()
    print("4. rank correlation with the next seven days less beta\n", q.round(3).to_string())
    at2 = blocks(len(wk), DRAWS, 4)
    for c in wk:
        z = wk[c].to_numpy()[at2].mean(1)
        print(f"   {c}: {C[c].mean():.3f}, 95% {np.quantile(z, .025):.3f} to {np.quantile(z, .975):.3f}; 2025 {C[c][C.index.year == 2025].mean():.3f}, 2026 {C[c][C.index.year == 2026].mean():.3f}")
    first = C["final"]
    for y in (2025, 2026):
        print(f"   first 7, 14 days after the fit of January {y}:", [round(first[f"{y}-01-01":f"{y}-01-{d:02d}"].mean(), 3) for d in (7, 14)])
    # ---- books of chance
    score = pd.DataFrame(np.where(st4, s["score"]["final"], np.nan))
    lags = (6, 42, 168, 540)
    own = [score.rank(axis=1).corrwith(score.shift(k).rank(axis=1), axis=1).mean() for k in lags]
    print("5. how lasting the score is (rank correlation with itself 1, 7, 28, 90 days before):", np.round(own, 2))
    g = type("G", (), {"vol": s["vol"], "beta": s["beta"]})
    every = np.arange(len(s["times"]))
    takes, n = ev.usual_takes(g, every, st4), st4.shape[1]
    raw, okd = s["f"], np.isfinite(s["f"]).any(1)

    def spread(x):
        t, lo = rd.outer(np.where(st4, x, np.nan), st4)
        def m(u):
            v = u & np.isfinite(raw)
            return np.where(v, raw, 0).sum(1) / np.maximum(v.sum(1), 1)
        return (m(t) - m(lo))[okd]
    true = spread(s["score"]["final"])
    # lasting part of a coin and one that fades: weights fitted to the four numbers above
    best = min((abs(np.array([a + (b - a) * r**k + 0 * k for k in lags]) - own).sum(), a, b, r) for a in np.arange(0, .6, .05) for b in np.arange(.5, 1.01, .05) for r in (.95, .97, .98, .985, .99, .995, .998))
    _, a, b, rho = best
    rng, got = np.random.default_rng(11), []
    for _ in range(400):
        z = np.empty((len(every), n))
        z[0] = rng.normal(size=n)
        e = rng.normal(size=z.shape)
        for i in range(1, len(every)):
            z[i] = rho * z[i - 1] + (1 - rho**2)**.5 * e[i]
        x = a**.5 * rng.normal(size=n) + (b - a)**.5 * z + max(1 - b, 0)**.5 * rng.normal(size=z.shape)
        got.append(spread(ev.neutral(ft.ranks(np.where(st4, x, np.nan).astype(np.float32), st4), st4, takes)).mean())
    got = np.array(got) * 1e4
    print(f"   best less worst fifth: ours {true.mean() * 1e4:.0f} bp a week; 400 random scores as lasting ({a:.2f}, {b:.2f}, {rho}): mean {got.mean():.0f}, spread {got.std():.0f}, as good as ours {np.mean(got >= true.mean() * 1e4):.1%}, best {got.max():.0f}")


if __name__ == "__main__":
    main(sys.argv[1])
