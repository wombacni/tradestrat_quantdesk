"""The kept models of one January of the coin ranking (rule ``ml_coin_week_rank_v2``): one file,
written once, and its loader.

THE FORM ``coin_week_rank_states/1``. A plain numpy archive (.npz) without pickled objects.

    header              text (JSON): see ``HEADER``
    M0/w  M0/c          ridge: 61 weights and a constant, float64
    M1/baseline         trees: the number every forecast starts from, float64
    M1/start            first node of each tree in the arrays below, one more than trees, int64
    M1/feature  M1/threshold  M1/left  M1/right  M1/value  M1/leaf  M1/missing_left
                        the nodes of all trees; left and right count inside the tree
    M2/s1/<name> ...    network of seed 1 to 5: weights and running means by their torch names
    sum                 text: sha256 over header and arrays (``content_sum``), checked at loading

WHAT GOES IN, row by row (one row: a coin at a decision; float32; ``m`` rows):

    x      m x 61       the inputs in the order of header["inputs"]: the columns of
                        ``tests_crypto_models.features.build`` (ranks among the eligible coins of
                        the moment from -1 to 1, market columns in units of their own past year,
                        three marks). Nothing is scaled with a number that was fitted: there is no
                        scaling to load
    hours  m x 9 x n    windows of hourly bars, as ``models.Tape.windows`` cuts them; channels in
    days   m x 9 x k    the order of header["channels"], n and k in header["network"]

WHAT COMES OUT: for each row the forecast for 168 hours of M0, M1 and M2 (mean of the five seeds),
float32. Steps 1 to 5 of the rule (ranks, their mean, neutral, fifths) begin from there.

    s = load(path, year, sha256)             # the first word of sum.txt beside the file
    z = s.forecasts(x, hours, days)          # {"M0": ..., "M1": ..., "M2": ...}
    z = s.over_tape(x, tape, rows)           # the same from the raw bars of a ``models.Tape``

Needed: numpy; for M2 also torch and ``scripts/nl/tests_crypto_models``. Not needed: scikit-learn,
the store, anything from the scratch of the research folder.

    <python> states.py --made-up <file>      # a file of the same form with random weights
    <python> states.py --look <file>         # says what is in a file; no forecast
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

FORM = "coin_week_rank_states/1"
HEADER = {
    "form": "this form",
    "rule": "id of the plan whose rule the models serve",
    "year": "the models make the forecasts of every decision of this year",
    "first_decision": "first decision they may be used for, UTC",
    "known_until": "outcomes known up to here were seen by the fits, UTC",
    "made": "when the file was made, UTC",
    "made_up": "true: random numbers, never to be used",
    "made_again": "true: a second making of models whose forecasts were used before",
    "inputs": "names of the 61 columns of x, in order",
    "channels": "names of the 9 channels of a bar, in order",
    "network": "hours, days: bars in a window; outputs: holding times; column: the one used",
    "settings": "chosen setting of M0, M1 and M2",
    "seeds": "seeds of the networks",
    "rows_seen": "rows each model was fitted on",
    "code": "commit of the frozen functions",
    "versions": "python, numpy, scikit-learn, torch, device of the fit",
    "note": "one sentence in plain words",
}
NODES = {"feature": np.int32, "threshold": np.float64, "left": np.int32, "right": np.int32,
         "value": np.float64, "leaf": np.bool_, "missing_left": np.bool_}
ROOT = Path(__file__).resolve().parents[5]


def models():
    """The module with the network's form. Its settings come first: they set a path it needs."""
    nl = str(ROOT / "scripts" / "nl")
    if nl not in sys.path:
        sys.path.append(nl)
    from tests_crypto_models import settings  # noqa: F401, I001
    from tests_crypto_models import models as md
    return md


class BadStates(RuntimeError):
    """The file is not of this form, was changed, or does not belong to the decisions asked for."""


def content_sum(header: str, arrays: dict[str, np.ndarray]) -> str:
    h = hashlib.sha256(header.encode())
    for name in sorted(arrays):
        x = np.ascontiguousarray(arrays[name])
        h.update(f"|{name}|{x.dtype.str}|{x.shape}|".encode())
        h.update(x.tobytes())
    return h.hexdigest()


def file_sum(path: Path) -> str:
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


# ------------------------------------------------------------------------------------ writing
def tree_arrays(model) -> dict[str, np.ndarray]:
    """The nodes of a fitted ``HistGradientBoostingRegressor`` with squared error."""
    nodes = [p.nodes for one in model._predictors for p in one]
    if any(n["is_categorical"].any() for n in nodes) or any(len(p) != 1 for p in model._predictors):
        raise ValueError("trees of another kind than those of the rule")
    names = {"feature": "feature_idx", "threshold": "num_threshold", "left": "left",
             "right": "right", "value": "value", "leaf": "is_leaf",
             "missing_left": "missing_go_to_left"}
    out = {f"M1/{k}": np.concatenate([n[v] for n in nodes]).astype(NODES[k])
           for k, v in names.items()}
    base = np.asarray(model._baseline_prediction, dtype=float).ravel()
    return out | {"M1/baseline": base, "M1/start": np.r_[0, np.cumsum([len(n) for n in nodes])]}


def write(path: Path, header: dict, arrays: dict[str, np.ndarray]) -> str:
    """Writes the file whole or not at all, never over another one; its sha256."""
    if set(header) != set(HEADER):
        raise ValueError(f"header: {sorted(set(header) ^ set(HEADER))}")
    path = Path(path)
    if path.exists():
        raise BadStates(f"{path} exists: the first complete set counts")
    text = json.dumps(header, sort_keys=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part.npz")
    np.savez(part, header=text, sum=content_sum(text, arrays), **arrays)
    part.replace(path)
    return file_sum(path)


def write_sum(path: Path) -> str:
    """``sum.txt`` beside the file, written last: whoever finds it finds a complete file. Its first
    word is the sha256; the depot does not decide without it."""
    total, out = file_sum(path), Path(path).with_name("sum.txt")
    part = out.with_suffix(".part")
    part.write_text(f"{total}  {Path(path).name}\n")
    part.replace(out)
    return total


# ------------------------------------------------------------------------------------ loading
@dataclass
class States:
    header: dict
    arrays: dict
    sum: str
    _nets: dict = field(default_factory=dict)

    def check(self, x: np.ndarray) -> None:
        n = len(self.header["inputs"])
        if x.ndim != 2 or x.shape[1] != n or x.dtype != np.float32:
            raise BadStates(f"x must be rows x {n}, float32, not {x.shape}, {x.dtype}")

    def ridge(self, x: np.ndarray) -> np.ndarray:
        self.check(x)
        return (x.astype(float) @ self.arrays["M0/w"] + float(self.arrays["M0/c"])).astype(
            np.float32)

    def trees(self, x: np.ndarray) -> np.ndarray:
        """Down every tree, row by row; sums in the order in which the trees were grown."""
        self.check(x)
        a = {k: self.arrays[f"M1/{k}"] for k in NODES}
        start, x = self.arrays["M1/start"], x.astype(float)
        out, rows = np.zeros(len(x)) + self.arrays["M1/baseline"][0], np.arange(len(x))
        for s in start[:-1]:
            at = np.full(len(x), s)
            on = rows[~a["leaf"][at]]
            while len(on):
                k = at[on]
                v = x[on, a["feature"][k]]
                left = np.where(np.isnan(v), a["missing_left"][k], v <= a["threshold"][k])
                at[on] = s + np.where(left, a["left"][k], a["right"][k])
                on = on[~a["leaf"][at[on]]]
            out += a["value"][at]
        return out.astype(np.float32)

    def net(self, seed: int, device="cpu"):
        """The network of one seed, ready to forecast."""
        import torch
        key = seed, str(device)
        if key not in self._nets:
            md = models()
            if list(md.CHANNELS) != self.header["channels"]:
                raise BadStates("the code has other channels than the file")
            front = f"M2/s{seed}/"
            net = md.make_net("M2", len(self.header["inputs"]))
            net.load_state_dict({k[len(front):]: torch.from_numpy(np.array(v))
                                 for k, v in self.arrays.items() if k.startswith(front)})
            self._nets[key] = net.to(device).eval()
        return self._nets[key]

    def _mean(self, one) -> np.ndarray:
        """Mean over the seeds, as the frozen program takes it."""
        c = self.header["network"]["column"]
        return np.mean([one(s)[:, c] for s in self.header["seeds"]], axis=0).astype(np.float32)

    def network(self, x: np.ndarray, hours: np.ndarray, days: np.ndarray, device="cpu",
                batch: int = 2048) -> np.ndarray:
        import torch
        self.check(x)
        n, bars = len(self.header["channels"]), self.header["network"]
        if hours.shape != (len(x), n, bars["hours"]) or days.shape != (len(x), n, bars["days"]):
            raise BadStates(f"windows of another size: {hours.shape}, {days.shape}")

        def one(seed):
            net, out = self.net(seed, device), []
            with torch.no_grad():
                for a in range(0, len(x), batch):
                    out.append(net(*(torch.from_numpy(np.ascontiguousarray(v[a:a + batch])).to(
                        device) for v in (hours, days, x))).float().cpu().numpy())
            return np.concatenate(out)
        return self._mean(one)

    def forecasts(self, x, hours, days, device="cpu") -> dict[str, np.ndarray]:
        return self._whole({"M0": self.ridge(x), "M1": self.trees(x),
                            "M2": self.network(x, hours, days, device)})

    def over_tape(self, x: np.ndarray, tape, rows: np.ndarray) -> dict[str, np.ndarray]:
        """``x``: the inputs of the ``rows`` alone; ``tape``: a ``models.Tape`` that holds them."""
        md, nets = models(), {s: self.net(s, tape.where) for s in self.header["seeds"]}

        return self._whole({"M0": self.ridge(x), "M1": self.trees(x), "M2": self._mean(
            lambda s: md.predict("M2", nets[s], tape, rows))})

    @staticmethod
    def _whole(z: dict) -> dict:
        for k, v in z.items():
            if not np.isfinite(v).all():
                raise BadStates(f"{k}: a forecast is missing")
        return z


def load(path: Path, year: int | None = None, sha256: str | None = None,
         made_up: bool = False) -> States:
    """Refuses a file that was changed, that is made up (unless asked for), whose sum is not
    ``sha256`` or that was made for another year."""
    if sha256 is not None and file_sum(path) != sha256:
        raise BadStates(f"{path} is not the file whose sum was entered")
    with np.load(path, allow_pickle=False) as f:
        text, total = str(f["header"]), str(f["sum"])
        arrays = {k: f[k] for k in f.files if k not in ("header", "sum")}
    header = json.loads(text)
    if header.get("form") != FORM:
        raise BadStates(f"{path} is of the form {header.get('form')}, not {FORM}")
    if content_sum(text, arrays) != total:
        raise BadStates(f"{path} was changed after it was written")
    if header["made_up"] and not made_up:
        raise BadStates(f"{path} holds random numbers")
    if year is not None and header["year"] != year:
        raise BadStates(f"{path} holds the models of {header['year']}, not of {year}")
    return States(header, arrays, total)


# ------------------------------------------------------------------------------------ made up
def made_up(path: Path, inputs: list[str], trees: int = 12) -> str:
    """Random weights in the real form and size of the network; for the tests of another program."""
    import torch
    md = models()
    rng, n = np.random.default_rng(7), len(inputs)
    x = rng.uniform(-1, 1, (4000, n)).astype(np.float32)
    y = 0.01 * x[:, 0] - 0.02 * x[:, 1] * x[:, 2] + rng.normal(0, 0.05, len(x))
    w, c = md.Moments(x, y).fit(1.0)
    setting = {"leaves": 7, "rows_a_leaf": 100, "rounds": trees}
    arrays = {"M0/w": w, "M0/c": np.float64(c)} | tree_arrays(
        md._trees(setting, trees, early_stopping=False).fit(x, y))
    for s in range(1, 6):
        torch.manual_seed(s)
        arrays |= {f"M2/s{s}/{k}": v.numpy() for k, v in md.make_net("M2", n).state_dict().items()}
    return write(path, header(2026, inputs, {"M0": {"penalty": 1.0}, "M1": setting, "M2": {
        "rate": 0.001, "passes": 1}}, {k: len(x) for k in ("M0", "M1", "M2")}, "none", "cpu",
        "Random numbers in the form of the kept models.", made_up=True), arrays)


def header(year: int, inputs: list[str], settings: dict, rows_seen: dict, code: str, device: str,
           note: str, made_up: bool = False, made_again: bool = False) -> dict:
    import platform
    from datetime import UTC, datetime

    import sklearn
    import torch
    s = (md := models()).M["M2"]
    return {"form": FORM, "rule": "ml_coin_week_rank_v2", "year": year,
            "first_decision": f"{year}-01-01 00:00", "known_until": f"{year - 1}-12-31 00:00",
            "made": datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S"), "made_up": made_up,
            "made_again": made_again, "inputs": list(inputs), "channels": list(md.CHANNELS),
            "network": {"hours": s["hours"], "days": s["days"], "outputs": list(md.HOURS),
                        "column": list(md.HOURS).index(168)}, "settings": settings,
            "seeds": [1, 2, 3, 4, 5], "rows_seen": rows_seen, "code": code,
            "versions": {"python": platform.python_version(), "numpy": np.__version__,
                         "scikit-learn": sklearn.__version__, "torch": torch.__version__,
                         "device": device}, "note": note}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--made-up", type=Path)
    what.add_argument("--look", type=Path)
    a = ap.parse_args()
    if a.made_up:
        names = json.loads((Path(__file__).parent / "inputs.json").read_text())
        print(made_up(a.made_up, names))
        return
    s = load(a.look, made_up=True)
    print(json.dumps(s.header | {"content_sum": s.sum, "sha256": file_sum(a.look), "trees": len(
        s.arrays["M1/start"]) - 1, "numbers": int(sum(v.size for v in s.arrays.values()))},
        indent=1))


if __name__ == "__main__":
    main()
