"""DNN in the paper's style plus the incremental architecture search.

Paper: feature scaling -> principal components -> tanh hidden layers -> linear output
-> unscaling, trained with a quasi-Newton method (BFGS). Here: StandardScaler -> PCA
(all components) -> MLPRegressor(tanh, solver='lbfgs') with a standardised target.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from joblib import Parallel, delayed
from sklearn.compose import TransformedTargetRegressor
from sklearn.decomposition import PCA
from sklearn.exceptions import ConvergenceWarning
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
import warnings


def make_model(hidden: tuple[int, ...], alpha: float, seed: int, max_iter: int = 3000):
    mlp = MLPRegressor(
        hidden_layer_sizes=hidden,
        activation="tanh",
        solver="lbfgs",
        alpha=alpha,
        max_iter=max_iter,
        random_state=seed,
    )
    pipe = Pipeline([("scale", StandardScaler()), ("pca", PCA()), ("mlp", mlp)])
    return TransformedTargetRegressor(regressor=pipe, transformer=StandardScaler())


def metrics(y, p) -> dict:
    err = np.asarray(p) - np.asarray(y)
    mse = float(np.mean(err**2))
    return {
        "MAE": float(np.mean(np.abs(err))),
        "MSE": mse,
        "RMSE": mse**0.5,
        "R2": 1.0 - mse / float(np.var(y)),
    }


def default_grid(quick: bool = False) -> list[tuple[tuple[int, ...], float]]:
    """Candidate architectures in increasing order of complexity (neurons, then depth)."""
    if quick:
        widths, depths, alphas = [4, 8], [1, 2], [10.0]
    else:
        # sklearn divides alpha by n_samples, so strong values are needed on ~250 training rows
        widths, depths, alphas = [4, 8, 16], [1, 2, 3, 5, 7], [1.0, 3.0, 10.0, 30.0, 100.0]
    grid = [((w,) * d, a) for d in depths for w in widths for a in alphas]
    return sorted(grid, key=lambda g: (sum(g[0]), len(g[0]), g[1]))


@dataclass
class SearchResult:
    model: object
    hidden: tuple[int, ...]
    alpha: float
    history: list[dict]


def _fit_eval(hidden, alpha, seed, x_tr, y_tr, x_sel, y_sel, sel_reduce):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        m = make_model(hidden, alpha, seed).fit(x_tr, y_tr)
    tr = metrics(y_tr, m.predict(x_tr))["RMSE"]
    p_sel, y_sel_t = sel_reduce(m.predict(x_sel))
    sel = metrics(y_sel_t, p_sel)["RMSE"]
    return {"hidden": hidden, "alpha": alpha, "seed": seed, "train_rmse": tr, "sel_rmse": sel}, m


def incremental_search(x_tr, y_tr, x_sel, y_sel, sel_reduce=None, grid=None, n_init=3,
                       seed=0, n_jobs=-1) -> SearchResult:
    """Fit every (architecture, alpha, init) on train, keep the lowest selection RMSE.

    sel_reduce(pred) -> (pred_per_target, y_per_target) lets the adaptive model average
    over reference pairs before scoring. Ties in selection RMSE go to the simpler model.
    """
    grid = grid or default_grid()
    if sel_reduce is None:
        sel_reduce = lambda p: (p, y_sel)
    jobs = [(h, a, seed * 1000 + s) for h, a in grid for s in range(n_init)]
    out = Parallel(n_jobs=n_jobs)(
        delayed(_fit_eval)(h, a, s, x_tr, y_tr, x_sel, y_sel, sel_reduce) for h, a, s in jobs
    )
    history = [r for r, _ in out]
    best = min(range(len(out)), key=lambda i: history[i]["sel_rmse"])
    return SearchResult(out[best][1], history[best]["hidden"], history[best]["alpha"], history)
