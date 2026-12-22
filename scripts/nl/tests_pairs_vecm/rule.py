"""The yes/no decisions of the selection (steps 3 and 4) on the statistics of ``vecstats``.

Pure functions of arrays, so that the proof against statsmodels and the selection use the same
ones. A NaN statistic makes every condition false.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
RULE = yaml.safe_load((ROOT / "config" / "research" / "pairs_vecm.yaml").read_text())


def rank_exactly_one(trace: np.ndarray, crit=None) -> np.ndarray:
    """Q2: trace(r=0) above the first critical value and trace(r<=1) not above the second."""
    c0, c1 = crit or RULE["trace_crit"]
    return (trace[:, 0] > c0) & (trace[:, 1] <= c1)


def rank_counted(trace: np.ndarray, crit=None) -> np.ndarray:
    """The thesis's printed code: the number of statistics above their critical value."""
    c0, c1 = crit or RULE["trace_crit"]
    return (trace[:, 0] > c0).astype(int) + (trace[:, 1] > c1).astype(int)


def vecm_filters(beta2: np.ndarray, alpha: np.ndarray, p_alpha: np.ndarray,
                 rule: dict | None = None) -> dict[str, np.ndarray]:
    """Step 4 for the spread s = x - beta y, from the VECM vector [1, beta2].

    ``kappa = beta alpha_y - alpha_x`` is the share of the spread that is gone after one day.
    x corrects with a negative alpha, y with a positive one.
    """
    rule = rule or RULE
    beta = -np.asarray(beta2, dtype=float)
    ax, ay = alpha[:, 0], alpha[:, 1]
    with np.errstate(invalid="ignore", divide="ignore"):
        sig_x, sig_y = (p_alpha[:, 0] < rule["alpha_level"]), (p_alpha[:, 1] < rule["alpha_level"])
        kappa = beta * ay - ax
        inside = (kappa > 0) & (kappa < 1)
        half_life = np.where(inside, np.log(2) / -np.log1p(-np.where(inside, kappa, 0.5)), np.nan)
        out = {
            "beta": beta, "kappa": kappa, "half_life": half_life,
            "beta_ok": (beta >= rule["beta_range"][0]) & (beta <= rule["beta_range"][1]),
            "correcting": (sig_x & (ax < 0)) | (sig_y & (ay > 0)),
            "not_wrong": ~((sig_x & (ax > 0)) | (sig_y & (ay < 0))),
            "half_life_ok": inside & (half_life >= rule["half_life_range"][0])
            & (half_life <= rule["half_life_range"][1]),
        }
    out["keep"] = out["beta_ok"] & out["correcting"] & out["not_wrong"] & out["half_life_ok"]
    return out


def printed_filter(alpha: np.ndarray, p_alpha: np.ndarray) -> np.ndarray:
    """The printed code's filter on the speeds (its sign error included): either speed
    significant at 5% and below -0.01."""
    with np.errstate(invalid="ignore"):
        hit = (p_alpha < 0.05) & (alpha < -0.01)
    return hit[:, 0] | hit[:, 1]
