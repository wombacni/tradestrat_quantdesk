"""Regression with Newey-West errors."""
import numpy as np
import pandas as pd


def ols(y, X, lags=10):
    d = pd.concat([y, *X], axis=1).dropna().to_numpy()
    x = np.column_stack([np.ones(len(d)), d[:, 1:]])
    b = np.linalg.lstsq(x, d[:, 0], rcond=None)[0]
    u = x * (d[:, 0] - x @ b)[:, None]
    s = u.T @ u
    for k in range(1, lags + 1):
        g = u[k:].T @ u[:-k]
        s += (1 - k / (lags + 1)) * (g + g.T)
    i = np.linalg.inv(x.T @ x)
    return b, b / np.sqrt(np.diag(i @ s @ i))
