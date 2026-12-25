"""The four fitted forms: ridge (M0), boosted trees (M1), a fully connected network (M2, and M3+
with one more input) and a small transformer on the half-hour and daily sequences (M3).

Loss everywhere: mean squared error on the day's rank of the outcome. ``choose_*`` fits on the early
rows and reads the choosing rows; the final fits use all training rows. Networks run on the
GPU (MPS) where there is one, else on the CPU; seeds are fixed.
"""

from __future__ import annotations

import copy
import os

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

import numpy as np  # noqa: E402
import torch  # noqa: E402
from torch import nn  # noqa: E402

from .features import TOKEN, Sample  # noqa: E402
from .settings import CONFIG  # noqa: E402

M, S = CONFIG["models"], CONFIG["sequence"]


def pick_device(name: str | None = None) -> torch.device:
    if name:
        return torch.device(name)
    return torch.device("mps" if torch.backends.mps.is_available() else "cpu")


# -------------------------------------------------------------------------------- M0, M1
def fit_ridge(x: np.ndarray, y: np.ndarray, penalty: float):
    x = x.astype(float)
    mx, my = x.mean(axis=0), y.mean()
    a = (x - mx).T @ (x - mx) / len(x) + penalty * np.eye(x.shape[1])
    w = np.linalg.solve(a, (x - mx).T @ (y - my) / len(x))
    return lambda z: z.astype(float) @ w + my - mx @ w


def tree_inputs(s: Sample, rows: np.ndarray) -> np.ndarray:
    """The columns without the sector flags, then the sector as a category."""
    keep = [k for k, c in enumerate(s.columns) if not c.startswith("sector_")]
    return np.column_stack([s.x[rows][:, keep], s.sector[rows]])


def fit_trees(x: np.ndarray, y: np.ndarray, setting: dict, rounds: int):
    from sklearn.ensemble import HistGradientBoostingRegressor

    c = M["M1"]
    return HistGradientBoostingRegressor(
        learning_rate=c["rate"], max_iter=rounds, max_leaf_nodes=setting["leaves"],
        min_samples_leaf=setting["rows_a_leaf"], max_bins=c["bins"], early_stopping=False,
        categorical_features=[x.shape[1] - 1], random_state=CONFIG["seed"]).fit(x, y)


def choose_ridge(s: Sample, y, early, late) -> dict:
    loss = [np.mean((fit_ridge(s.x[early], y[early], p)(s.x[late]) - y[late]) ** 2)
            for p in M["M0"]["penalty"]]
    return {"penalty": M["M0"]["penalty"][int(np.argmin(loss))]}


def choose_trees(s: Sample, y, early, late) -> dict:
    c, best = M["M1"], (np.inf, {})
    x, z = tree_inputs(s, early), tree_inputs(s, late)
    for leaves in c["leaves"]:
        for least in c["rows_a_leaf"]:
            setting = {"leaves": leaves, "rows_a_leaf": least}
            model = fit_trees(x, y[early], setting, c["rounds"])
            low, since = np.inf, 0
            for k, guess in enumerate(model.staged_predict(z), 1):
                loss = np.mean((guess - y[late]) ** 2)
                if loss < low:
                    low, since, rounds = loss, 0, k
                else:
                    since += 1
                    if since >= c["patience"]:
                        break
            if low < best[0]:
                best = (low, setting | {"rounds": rounds})
    return best[1]


# ------------------------------------------------------------------------------- networks
class Dense(nn.Module):
    def __init__(self, inputs: int, size: dict):
        super().__init__()
        layers, before, u = [], inputs, size["units"]
        for _ in range(size["layers"]):
            layers += [nn.Linear(before, u), nn.LayerNorm(u), nn.GELU(),
                       nn.Dropout(size["dropout"])]
            before = u
        self.body = nn.Sequential(*layers, nn.Linear(before, 1))

    def forward(self, x):
        return self.body(x)[:, 0]


class Sequence(nn.Module):
    """One token per session (its 13 half-hours) and one per ``week`` days of the daily returns."""

    def __init__(self, size: dict):
        super().__init__()
        u = size["units"]
        tokens = 1 + S["sessions"] + S["daily"] // S["week"]
        self.session, self.week = nn.Linear(TOKEN, u), nn.Linear(S["week"], u)
        self.start = nn.Parameter(torch.zeros(1, 1, u))
        self.place = nn.Parameter(torch.randn(1, tokens, u) * 0.02)
        layer = nn.TransformerEncoderLayer(u, size["heads"], size["inner"], size["dropout"],
                                           "gelu", batch_first=True, norm_first=True)
        self.body = nn.TransformerEncoder(layer, size["layers"], enable_nested_tensor=False)
        self.head = nn.Sequential(nn.LayerNorm(u), nn.Linear(u, 1))

    def forward(self, half, daily):
        weeks = daily.reshape(len(daily), -1, S["week"])
        x = torch.cat([self.start.expand(len(half), -1, -1), self.session(half),
                       self.week(weeks)], dim=1) + self.place
        return self.head(self.body(x)[:, 0])[:, 0]


class Inputs:
    """The sample's arrays on the device. ``extra``: M3's ranked output, for M3+ only."""

    def __init__(self, s: Sample, device: torch.device):
        self.device = device
        self.x = torch.from_numpy(s.x).to(device)
        self.half = torch.from_numpy(s.half).to(device)
        self.daily = torch.from_numpy(s.daily).to(device)
        self.extra = torch.zeros(len(s), 1, device=device)

    def set_extra(self, rows: np.ndarray, value: np.ndarray) -> None:
        at = torch.from_numpy(rows).to(self.device)
        self.extra[at, 0] = torch.from_numpy(value.astype(np.float32)).to(self.device)

    def batch(self, kind: str, at: torch.Tensor) -> tuple:
        if kind == "M3":
            return self.half[at].float(), self.daily[at].float()
        x = self.x[at]
        return (torch.cat([x, self.extra[at]], dim=1),) if kind == "M3+" else (x,)


def settings_of(kind: str) -> dict:
    return M["M2" if kind == "M3+" else kind]


class Net:
    """One network of one seed, with its optimiser."""

    def __init__(self, kind: str, size: dict, data: Inputs, seed: int):
        self.kind, self.data, c = kind, data, settings_of(kind)
        torch.manual_seed(CONFIG["seed"] + seed)        # also seeds the GPU (dropout)
        net = Sequence(size) if kind == "M3" else Dense(data.x.shape[1] + (kind == "M3+"), size)
        self.net = net.to(data.device)
        self.rate, self.size = c["rate"], c["batch"]
        self.step = torch.optim.AdamW(self.net.parameters(), lr=c["rate"],
                                      weight_decay=c["decay"])
        self.order = np.random.default_rng([CONFIG["seed"], seed])

    def weights(self) -> int:
        return sum(p.numel() for p in self.net.parameters())

    def one_pass(self, rows: np.ndarray, y: np.ndarray, rate: float = 1.0) -> None:
        for g in self.step.param_groups:
            g["lr"] = self.rate * rate
        self.net.train()
        mixed = self.order.permutation(rows)
        at = torch.from_numpy(mixed).to(self.data.device)
        goal = torch.from_numpy(y[mixed].astype(np.float32)).to(self.data.device)
        for a in range(0, len(at), self.size):
            part = slice(a, a + self.size)
            self.step.zero_grad(set_to_none=True)
            guess = self.net(*self.data.batch(self.kind, at[part]))
            ((guess - goal[part]) ** 2).mean().backward()
            nn.utils.clip_grad_norm_(self.net.parameters(), 1.0)
            self.step.step()

    def predict(self, rows: np.ndarray) -> np.ndarray:
        self.net.eval()
        at = torch.from_numpy(rows).to(self.data.device)
        with torch.no_grad():
            got = [self.net(*self.data.batch(self.kind, at[a:a + 8192])).float().cpu().numpy()
                   for a in range(0, len(at), 8192)]
        return np.concatenate(got).astype(float) if got else np.zeros(0)

    def copy(self) -> Net:
        """An independent copy with the optimiser's memory, sharing the data."""
        other = copy.copy(self)
        other.net = copy.deepcopy(self.net)
        c = settings_of(self.kind)
        other.step = torch.optim.AdamW(other.net.parameters(), lr=self.rate,
                                       weight_decay=c["decay"])
        other.step.load_state_dict(copy.deepcopy(self.step.state_dict()))
        other.order = copy.deepcopy(self.order)
        return other


def choose_net(kind: str, data: Inputs, y, early, late, apply=None) -> tuple[dict, np.ndarray]:
    """(size and number of passes with the lowest loss on the choosing rows, that network's
    forecast for ``apply``)."""
    c, best, kept = settings_of(kind), (np.inf, {}), np.zeros(0)
    for size in c["sizes"]:
        net, low, since = Net(kind, size, data, 0), np.inf, 0
        for k in range(1, c["passes"] + 1):
            net.one_pass(early, y)
            loss = np.mean((net.predict(late) - y[late]) ** 2)
            if loss < low:
                low, since = loss, 0
                if loss < best[0]:
                    best = (loss, {"size": size, "passes": k})
                    kept = net.predict(apply) if apply is not None else kept
            else:
                since += 1
                if since >= c["patience"]:
                    break
    return best[1], kept


def fit_nets(kind: str, data: Inputs, y, rows, setting: dict, seeds: int,
             first_seed: int = 1) -> list[Net]:
    out = []
    for k in range(first_seed, first_seed + seeds):
        net = Net(kind, setting["size"], data, k)
        for _ in range(setting["passes"]):
            net.one_pass(rows, y)
        out.append(net)
    return out


def average(nets: list[Net], rows: np.ndarray) -> np.ndarray:
    return np.mean([n.predict(rows) for n in nets], axis=0)
