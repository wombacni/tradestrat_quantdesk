"""The fitted forms: ridge (M0), boosted trees (M1), the network on raw bars (M2) and, beside the
plan's models, a large fully connected network (MF). Ridge and trees have one fit per holding time,
networks have three outputs. Loss: squared error.

``Tape`` holds the raw bars on the graphics chip; windows are cut from it batch by batch and end at
the decision. Seeds are fixed; the graphics chip repeats only up to rounding.
"""

from __future__ import annotations

import os

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

import numpy as np  # noqa: E402
import torch  # noqa: E402
from crypto_base.settings import CONFIG as BASE  # noqa: E402
from crypto_base.world import rolling_median  # noqa: E402
from tests_chart_patterns.models import SeriesNet  # noqa: E402
from torch import nn  # noqa: E402

from .features import Grid, Perp, Table, hourly_returns  # noqa: E402
from .settings import CONFIG, HOURS  # noqa: E402

M = CONFIG["models"]
NETS = ("M2", "MF")
CHANNELS = ("return", "high", "low", "close", "volume", "bought", "trades", "funding", "oi_change")


def pick_device(name: str | None = None) -> torch.device:
    if name == "cpu" or (name is None and not torch.backends.mps.is_available()):
        torch.set_num_threads(1)                             # dilated 1D convolutions: ten times
        return torch.device("cpu")                           # slower with several threads
    if name:
        return torch.device(name)
    return torch.device("mps")


# -------------------------------------------------------------------------------- M0, M1
class Moments:
    """Sums for ridge regressions on growing sets of rows: x'x, x'y, sums and count."""

    def __init__(self, x: np.ndarray, y: np.ndarray):
        x, y = x.astype(float), y.astype(float)
        self.n, self.sx, self.sy = len(x), x.sum(axis=0), y.sum()
        self.xx, self.xy = x.T @ x, x.T @ y

    def fit(self, penalty: float) -> tuple[np.ndarray, float]:
        """(weights, constant); columns are centred, not scaled, and all lie between -1 and 1."""
        n = max(self.n, 1)
        mx, my = self.sx / n, self.sy / n
        a = self.xx / n - np.outer(mx, mx) + penalty * np.eye(len(mx))
        w = np.linalg.solve(a, self.xy / n - mx * my)
        return w, float(my - mx @ w)


def fit_ridge(x, y, penalty: float):
    w, c = Moments(x, y).fit(penalty)
    return lambda z: z.astype(float) @ w + c


def choose_ridge(x, y, early, late) -> dict:
    s, z, goal = Moments(x[early], y[early]), x[late].astype(float), y[late]
    loss = []
    for p in M["M0"]["penalty"]:
        w, c = s.fit(p)
        loss.append(float(np.mean((z @ w + c - goal) ** 2)))
    k = int(np.argmin(loss))
    return {"penalty": M["M0"]["penalty"][k], "loss": loss[k]}


def _trees(setting: dict, rounds: int, **more):
    from sklearn.ensemble import HistGradientBoostingRegressor

    return HistGradientBoostingRegressor(
        learning_rate=M["M1"]["rate"], max_iter=rounds, max_leaf_nodes=setting["leaves"],
        min_samples_leaf=setting["rows_a_leaf"], random_state=BASE["seed"], **more)


def fit_trees(x, y, setting: dict):
    return _trees(setting, setting["rounds"], early_stopping=False).fit(x, y).predict


def choose_trees(x, y, early, late) -> dict:
    """Form and rounds with the lowest loss on the choosing rows, at least one round."""
    c, best = M["M1"], (np.inf, {})
    for leaves in c["leaves"]:
        for least in c["rows_a_leaf"]:
            setting = {"leaves": leaves, "rows_a_leaf": least}
            t = _trees(setting, c["rounds"], early_stopping=True, tol=0.0,
                       n_iter_no_change=c["patience"]).fit(x[early], y[early], X_val=x[late],
                                                           y_val=y[late])
            # the score is half the squared error, and the first one that of no tree
            loss = -2 * np.asarray(t.validation_score_)[1:]
            k = int(np.argmin(loss))
            if loss[k] < best[0]:
                best = (loss[k], setting | {"rounds": k + 1, "loss": float(loss[k])})
    return best[1]


# ------------------------------------------------------------------------------ the raw bars
def _bar_channels(g: Grid, b, um_rows: np.ndarray, daily: bool) -> np.ndarray:
    """bars x coins x channels. Prices stay logs of levels here; the window makes them relative."""
    per = 1 if daily else 24
    d = g.w.days_of(g.b)
    days = BASE["eligible"]["days"]
    row = np.arange(len(b.times)) // per - 1                  # the last ended day before each bar
    usual_q, usual_t = (rolling_median(x, days, 5) / per for x in (d.quote, d.trades))
    out = np.zeros((*b.close.shape, len(CHANNELS)), dtype=np.float32)
    with np.errstate(invalid="ignore", divide="ignore"):
        level = np.log(b.level)
        if daily:
            out[1:, :, 0] = np.nan_to_num(level[1:] - level[:-1])
        else:
            out[:, :, 0] = np.nan_to_num(hourly_returns(b))
        for k, x in ((1, b.high), (2, b.low), (3, b.close)):
            out[:, :, k] = np.where(b.traded, np.log(x), level)
        for k, x, usual in ((4, b.quote, usual_q), (6, b.trades, usual_t)):
            u = np.where((row >= 0)[:, None], usual[np.maximum(row, 0)], np.nan)
            v = np.log(np.maximum(x, 0) / u + 0.01)
            out[:, :, k] = np.nan_to_num(np.clip(v, -5, 5) / 2)
        out[:, :, 5] = np.nan_to_num(4 * (np.where(b.quote > 0, b.buy / b.quote, 0.5) - 0.5))
    p = Perp(g.w, um_rows)
    if p.b is not None:
        rate = p.b.funding if not daily else _by_day(p.b.funding)
        oi = np.log(p.b.more["oi"])
        n = 24 if daily else 1
        change = np.full(oi.shape, np.nan, dtype=np.float32)
        change[n:] = oi[n:] - oi[:-n]
        out[:, :, 7] = np.nan_to_num(np.clip(p.at(lambda r: (rate[r // 24] if daily else rate[r])
                                                  * 3000), -5, 5))
        out[:, :, 8] = np.nan_to_num(np.clip(p.at(lambda r: change[r] / (0.1 if daily else 0.02)),
                                             -5, 5))
    return out


def _by_day(x: np.ndarray) -> np.ndarray:
    n = len(x) // 24
    return x[: 24 * n].reshape(n, 24, -1).sum(axis=1)


class Tape:
    """Raw bars, the 61 inputs and the targets on the device, for rows of the table."""

    def __init__(self, g: Grid, t: Table, device: torch.device, bars: bool = True):
        self.where, self.columns = device, t.x.shape[1]
        self.x = torch.from_numpy(t.x).to(device)
        self.y = torch.from_numpy(np.column_stack([t.y[h] for h in HOURS])).to(device)
        if not bars:
            return
        cols = np.flatnonzero(g.use.any(axis=0))              # coins that are ever eligible
        at = np.full(g.use.shape[1], -1)
        at[cols] = np.arange(len(cols))
        s, d = M["M2"], g.w.days_of(g.b)
        first = max(int(g.rows[0]) + 1 - s["hours"], 0)
        hourly = _bar_channels(g, g.b, np.arange(len(g.b.times)), False)
        self.hours = self._put(hourly[first:, cols], s["hours"])
        del hourly
        daily = _bar_channels(g, d, np.arange(len(d.times)) * 24 + 23, True)
        self.days = self._put(daily[:, cols], s["days"])
        # rows inside the padded tables: the bar of the decision, the last ended day
        self.hour = torch.from_numpy(g.rows[t.m] - first + s["hours"]).to(device)
        self.day = torch.from_numpy(g.day[t.m] + s["days"]).to(device)
        self.coin = torch.from_numpy(at[t.i]).to(device)
        self.vol = torch.from_numpy(g.vol[t.m, t.i].astype(np.float32)).to(device)
        self.back = {n: torch.arange(n - 1, -1, -1, device=device) for n in (s["hours"], s["days"])}

    def _put(self, x: np.ndarray, pad: int) -> torch.Tensor:
        """With empty bars in front, so that every window exists; NaN where there is no price."""
        empty = np.zeros((pad, *x.shape[1:]), dtype=np.float32)
        empty[:, :, 1:4] = np.nan
        return torch.from_numpy(np.concatenate([empty, x])).to(self.where)

    def _window(self, table, row, coin, n: int, unit, a_bar: float) -> torch.Tensor:
        """batch x channels x bars; prices against the last close in units of own volatility,
        returns in units of the usual return of one bar (``a_bar``: of ``unit``)."""
        w = table[row[:, None] - self.back[n], coin[:, None]]
        unit = unit[:, None, None]
        price = (w[:, :, 1:4] - w[:, -1:, 3:4]) / unit
        price = torch.nan_to_num(price, nan=0.0).clamp(-20, 20)
        move = (w[:, :, :1] / unit / a_bar).clamp(-20, 20)
        return torch.cat([move, price, w[:, :, 4:]], 2).transpose(1, 2)

    def windows(self, k: torch.Tensor, other: torch.Tensor | None = None) -> tuple:
        """(hourly, daily) windows of table rows ``k``. ``other``: rows whose bars are shown
        instead (to measure what the bars add)."""
        s, j = M["M2"], k if other is None else other
        vol, coin = self.vol[j], self.coin[j]
        return (self._window(self.hours, self.hour[j], coin, s["hours"], vol, 24**-0.5),
                self._window(self.days, self.day[j], coin, s["days"], vol * 5, 0.2))


# ------------------------------------------------------------------------------- the networks
class BarNet(nn.Module):
    """Two trunks of residual 1D convolutions, joined with the columns into 128 numbers."""

    def __init__(self, columns: int):
        super().__init__()
        s = M["M2"]
        self.hours, self.days = (SeriesNet(len(CHANNELS), s["width"], s["blocks"], s["kernel"],
                                           s["dropout"]) for _ in range(2))
        self.hours.head, self.days.head = nn.Identity(), nn.Identity()
        self.join = nn.Sequential(nn.Linear(4 * s["width"] + columns, s["embedding"]), nn.GELU())
        self.head = nn.Sequential(nn.Dropout(s["dropout"]), nn.Linear(s["embedding"], len(HOURS)))

    def embed(self, hours, days, x):
        return self.join(torch.cat([self.hours.trunk(hours), self.days.trunk(days), x], 1))

    def forward(self, hours, days, x):
        return self.head(self.embed(hours, days, x))


class Dense(nn.Module):
    def __init__(self, columns: int):
        super().__init__()
        s, layers, last = M["MF"], [], columns
        for _ in range(s["layers"]):
            layers += [nn.Linear(last, s["units"]), nn.LayerNorm(s["units"]), nn.GELU(),
                       nn.Dropout(s["dropout"])]
            last = s["units"]
        self.body = nn.Sequential(*layers, nn.Linear(last, len(HOURS)))

    def forward(self, x):
        return self.body(x)


def make_net(kind: str, columns: int) -> nn.Module:
    return BarNet(columns) if kind == "M2" else Dense(columns)


def weights(kind: str, columns: int = 61) -> int:
    return sum(p.numel() for p in make_net(kind, columns).parameters())


def _inputs(kind: str, tape: Tape, k: torch.Tensor, mix: dict | None = None) -> tuple:
    """``mix``: {"columns": numbers of columns, "bars": bool, "rows": where they come from}."""
    x = tape.x[k]
    if mix is not None and len(mix["columns"]):
        x = x.clone()
        x[:, mix["columns"]] = tape.x[mix["rows"]][:, mix["columns"]]
    if kind == "MF":
        return (x,)
    return *tape.windows(k, mix["rows"] if mix is not None and mix["bars"] else None), x


def masked_loss(out: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
    """Mean over the holding times of the mean squared error where the outcome is known."""
    ok = torch.isfinite(y)
    e = (out - torch.where(ok, y, torch.zeros_like(y))) ** 2 * ok
    return (e.sum(0) / ok.sum(0).clamp(min=1)).mean()


def predict(kind: str, net: nn.Module, tape: Tape, rows: np.ndarray, embed: bool = False,
            mix: dict | None = None, batch: int = 2048) -> np.ndarray:
    net.eval()
    k, out = torch.from_numpy(rows).to(tape.where), []
    with torch.no_grad():
        for a in range(0, len(rows), batch):
            part = None
            if mix is not None:
                part = mix | {"rows": torch.from_numpy(mix["rows"][a:a + batch]).to(tape.where)}
            x = _inputs(kind, tape, k[a:a + batch], part)
            out.append((net.embed(*x) if embed else net(*x)).float().cpu().numpy())
    size = M["M2"]["embedding"] if embed else len(HOURS)
    return np.concatenate(out) if out else np.zeros((0, size), dtype=np.float32)


class Learner:
    """One network of one seed with its optimiser. ``known``: table row -> which outcomes the fit
    may see (rows x holding times)."""

    def __init__(self, kind: str, tape: Tape, seed: int, rate: float, state: dict | None = None):
        torch.manual_seed(BASE["seed"] + seed)
        self.kind, self.tape, self.seed = kind, tape, seed
        self.net = make_net(kind, tape.columns).to(tape.where)
        if state is not None:
            self.net.load_state_dict(state)
        self.step = torch.optim.AdamW(self.net.parameters(), lr=rate, weight_decay=M[kind]["decay"])
        self.rng = np.random.default_rng([BASE["seed"], seed])

    def one_pass(self, rows: np.ndarray, known: torch.Tensor) -> None:
        self.net.train()
        size = M[self.kind]["batch"]
        k = torch.from_numpy(self.rng.permutation(rows)).to(self.tape.where)
        for a in range(0, len(k), size):
            j = k[a:a + size]
            if len(j) < 2:
                continue
            self.step.zero_grad(set_to_none=True)
            y = torch.where(known[j], self.tape.y[j], torch.full_like(self.tape.y[j], torch.nan))
            masked_loss(self.net(*_inputs(self.kind, self.tape, j)), y).backward()
            nn.utils.clip_grad_norm_(self.net.parameters(), 1.0)
            self.step.step()

    def loss(self, rows: np.ndarray, known: np.ndarray) -> float:
        z = predict(self.kind, self.net, self.tape, rows)
        y = self.tape.y[torch.from_numpy(rows).to(self.tape.where)].cpu().numpy()
        y = np.where(known[rows], y, np.nan)
        return float(np.nanmean(np.nanmean((z - y) ** 2, axis=0)))

    def state(self) -> dict:
        return {k: v.detach().cpu().clone() for k, v in self.net.state_dict().items()}


def epoch_rows(rows: np.ndarray, moment: np.ndarray, epoch: int, seed: int) -> np.ndarray:
    """Every fifth decision, the next epoch the following ones."""
    n = CONFIG["epoch_step"]
    return rows[moment[rows] % n == (epoch + seed) % n]


def choose_net(kind: str, tape: Tape, moment: np.ndarray, early: np.ndarray, known_early,
               late: np.ndarray, known_late) -> dict:
    """Rate and number of passes with the lowest loss on the choosing rows, one seed. ``known_*``:
    rows of the table x holding times."""
    c, best = M[kind], (np.inf, {})
    known = torch.from_numpy(known_early).to(tape.where)
    check = late[moment[late] % CONFIG["validation_step"] == 0]
    for rate in c["rates"]:
        own, low, since = Learner(kind, tape, 0, rate), np.inf, 0
        for k in range(1, c["passes"] + 1):
            own.one_pass(epoch_rows(early, moment, k, 0), known)
            loss = own.loss(check, known_late)
            if loss < low:
                low, since = loss, 0
                if loss < best[0]:
                    best = (loss, {"rate": rate, "passes": k, "loss": loss})
            else:
                since += 1
                if since >= c["patience"]:
                    break
    return best[1]


def fit_net(kind: str, tape: Tape, moment: np.ndarray, rows: np.ndarray, known: np.ndarray,
            setting: dict, seed: int) -> Learner:
    own = Learner(kind, tape, seed, setting["rate"])
    k = torch.from_numpy(known).to(tape.where)
    for e in range(1, setting["passes"] + 1):
        own.one_pass(epoch_rows(rows, moment, e, seed), k)
    return own


def update_net(kind: str, tape: Tape, state: dict, setting: dict, seed: int, stamp: int,
               fresh: np.ndarray, old: np.ndarray, known: np.ndarray) -> Learner:
    """From the weights it has: one pass over the new rows and three times as many old ones, at a
    lower rate. ``stamp``: row of the first decision, so that every update draws its own numbers."""
    c = CONFIG["update"]
    own = Learner(kind, tape, 1_000_003 * (seed + 1) + stamp, setting["rate"] * c["rate"], state)
    few = min(len(old), c["old_rows"] * len(fresh))
    rows = np.concatenate([fresh, own.rng.choice(old, few, replace=False)]) if few else fresh
    k = torch.from_numpy(known).to(tape.where)
    for _ in range(c["passes"]):
        own.one_pass(rows, k)
    return own

