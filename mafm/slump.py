"""Slump prediction on the UCI Concrete Slump Test dataset (Yeh 2007, CC BY 4.0).

Compares a mean-value floor, a linear model, the project's DNN and tree ensembles with
nested cross-validation: the inner folds pick each model's hyperparameters, the outer
folds measure the error. With only 103 mixes a single train/test split is too noisy.

Usage: python -m mafm.slump [--repeats 5] [--quick] [--out <dir>]
"""
from __future__ import annotations

import argparse
import json
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import Ridge
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .data import MIX_COLS, ROOT, recipe_features
from .export import write_formula
from .model import make_model, metrics

DATA_PATH = ROOT / "concrete+slump+test" / "slump_test.data"
TARGET = "slump"
# Columns are renamed by position; flow and strength are other outputs, never inputs.
RAW_COLS = ["no"] + MIX_COLS + [TARGET, "flow", "strength"]
FEATURES = recipe_features("28")  # 7 ingredients + w_c + w_b


def load_slump(path: Path = DATA_PATH) -> pd.DataFrame:
    df = pd.read_csv(path)
    if len(df.columns) != len(RAW_COLS):
        raise ValueError(f"expected {len(RAW_COLS)} columns in {path}, got {len(df.columns)}")
    df.columns = RAW_COLS
    return df[MIX_COLS + [TARGET]]


def prepare_slump(df: pd.DataFrame) -> pd.DataFrame:
    """Merge duplicate mixes, add water ratios and a mix_id used as the CV group."""
    df = df.groupby(MIX_COLS, as_index=False)[TARGET].mean()
    df["w_c"] = df["water"] / df["cement"]
    df["w_b"] = df["water"] / (df["cement"] + df["slag"] + df["fly_ash"])
    df["mix_id"] = np.arange(len(df))
    return df


def candidates(quick: bool = False) -> dict:
    """name -> (estimator, hyperparameter grid)."""
    trees = {"n_estimators": 30 if quick else 300, "random_state": 0}
    forest_grid = {"min_samples_leaf": [2]} if quick else {"min_samples_leaf": [1, 2, 4],
                                                           "max_features": [0.33, 0.66, 1.0]}
    dnn_grid = {
        "regressor__mlp__hidden_layer_sizes": [(2,), (4,)] if quick else [(2,), (4,), (8,), (4, 4)],
        "regressor__mlp__alpha": [10.0] if quick else [1.0, 3.0, 10.0, 30.0],
        "regressor__mlp__random_state": [0] if quick else [0, 1, 2],
    }
    gb_grid = {"min_samples_leaf": [5]} if quick else {"min_samples_leaf": [3, 5, 10],
                                                       "learning_rate": [0.03, 0.1], "max_iter": [100, 300]}
    ridge = Pipeline([("scale", StandardScaler()), ("ridge", Ridge())])
    return {
        "mean": (DummyRegressor(), {}),
        "ridge": (ridge, {"ridge__alpha": [0.1, 1.0, 10.0, 100.0]}),
        "dnn": (make_model((4,), 10.0, seed=0, max_iter=300 if quick else 3000), dnn_grid),
        "random_forest": (RandomForestRegressor(**trees), forest_grid),
        "extra_trees": (ExtraTreesRegressor(**trees), forest_grid),
        "hist_gb": (HistGradientBoostingRegressor(random_state=0), gb_grid),
    }


def folds(groups: np.ndarray, n_splits: int, seed: int) -> list:
    cv = GroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    return list(cv.split(groups, groups=groups))


def tune(estimator, grid, df: pd.DataFrame, n_splits: int, seed: int, n_jobs: int = -1) -> GridSearchCV:
    """Pick hyperparameters by grouped CV on df and refit on all of df."""
    search = GridSearchCV(estimator, grid, cv=folds(df["mix_id"].to_numpy(), n_splits, seed),
                          scoring="neg_root_mean_squared_error", n_jobs=n_jobs)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)  # lbfgs hits max_iter, as in mafm.model
        return search.fit(df[FEATURES], df[TARGET].to_numpy())


def nested_cv(df: pd.DataFrame, cands: dict, repeats: int, n_jobs: int = -1):
    """Returns (metrics per repeat and model, out-of-fold predictions)."""
    rows, oof = [], []
    for rep in range(repeats):
        pred = {name: np.full(len(df), np.nan) for name in cands}
        for tr, te in folds(df["mix_id"].to_numpy(), 5, rep):
            for name, (est, grid) in cands.items():
                search = tune(est, grid, df.iloc[tr], 4, rep, n_jobs)
                pred[name][te] = search.predict(df.iloc[te][FEATURES])
        # Scored on all out-of-fold predictions of a repeat, not fold by fold.
        rows += [{"repeat": rep, "model": name, **metrics(df[TARGET], p)} for name, p in pred.items()]
        oof.append(pd.DataFrame({"repeat": rep, "mix_id": df["mix_id"], "actual": df[TARGET], **pred}))
        best = min(rows[-len(cands):], key=lambda r: r["RMSE"])
        print(f"repeat {rep}: best {best['model']} RMSE {best['RMSE']:.2f} cm")
    return pd.DataFrame(rows), pd.concat(oof, ignore_index=True)


def summarize(rows: pd.DataFrame) -> str:
    out = ["| model | MAE (cm) | MSE | RMSE (cm) | R² |", "|---|---|---|---|---|"]
    for name, g in rows.groupby("model", sort=False):
        cells = [f"{g[m].mean():.3f} ± {g[m].std(ddof=0):.3f}" for m in ["MAE", "MSE", "RMSE", "R2"]]
        out.append(f"| {name} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def _plot(rows: pd.DataFrame, oof: pd.DataFrame, best: str, out_dir: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    mean_pred = oof.groupby("mix_id").mean()
    shown = list(dict.fromkeys([best, "dnn"]))
    fig, axes = plt.subplots(1, len(shown) + 1, figsize=(5 * (len(shown) + 1), 4.6))
    lim = [min(0.0, mean_pred[shown].min().min()), max(30.0, mean_pred[shown].max().max() + 1)]
    for ax, name in zip(axes, shown):
        m = rows[rows["model"] == name][["RMSE", "R2"]].mean()
        ax.scatter(mean_pred["actual"], mean_pred[name], s=16, alpha=0.7)
        ax.plot(lim, lim, "k--", lw=1)
        ax.set(xlim=lim, ylim=lim, xlabel="Measured slump [cm]", ylabel="Predicted (out of fold) [cm]",
               title=f"{name}: RMSE {m['RMSE']:.2f}, R² {m['R2']:.3f}")
    rmse = rows.groupby("model", sort=False)["RMSE"].mean()
    axes[-1].barh(rmse.index, rmse.to_numpy())
    axes[-1].invert_yaxis()
    axes[-1].set(xlabel="RMSE [cm]", title="Nested cross-validation")
    fig.tight_layout()
    fig.savefig(out_dir / "results_slump.png", dpi=130)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repeats", type=int, default=5, help="number of shuffled outer 5-fold runs")
    ap.add_argument("--quick", action="store_true", help="tiny grids, for smoke tests")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)

    out_dir = args.out or ROOT / "results" / "slump"
    out_dir.mkdir(parents=True, exist_ok=True)
    df = prepare_slump(load_slump())
    print(f"{len(df)} mixes; features: {FEATURES}")

    cands = candidates(args.quick)
    rows, oof = nested_cv(df, cands, args.repeats)
    rows.to_csv(out_dir / "metrics_per_repeat.csv", index=False)
    oof.to_csv(out_dir / "oof_predictions.csv", index=False)
    table = summarize(rows)
    best = rows.groupby("model")["RMSE"].mean().idxmin()

    # Final models are tuned and fitted on every mix; their error is estimated by the table above.
    final = tune(*cands[best], df, 5, 0)
    joblib.dump({"model": final.best_estimator_, "family": best, "features": FEATURES,
                 "params": final.best_params_}, out_dir / "slump_model.joblib")
    dnn = final if best == "dnn" else tune(*cands["dnn"], df, 5, 0)
    n_aux = write_formula(dnn.best_estimator_, FEATURES, out_dir / "slump_formula.py",
                          header=f"Slump DNN fitted on all {len(df)} mixes, {dnn.best_params_}.",
                          output="slump in cm")
    _plot(rows, oof, best, out_dir)

    (out_dir / "summary.md").write_text(
        f"# Slump, {len(df)} mixes, nested 5-fold CV x {args.repeats} (mean ± std over repeats)\n\n{table}\n\n"
        f"Best by RMSE: **{best}**, final parameters: {final.best_params_}\n\n"
        f"`slump_formula.py` holds the DNN ({n_aux} hidden-neuron equations).\n\n"
        "Data: Yeh, I. (2007). Concrete Slump Test. UCI Machine Learning Repository. "
        "https://doi.org/10.24432/C5FG7D (CC BY 4.0).\n\n"
        f"settings: {json.dumps({k: str(v) for k, v in vars(args).items()})}\n", encoding="utf-8")
    print(table.replace("±", "+/-").replace("R²", "R2"))
    print(f"best: {best} {final.best_params_}\noutputs in {out_dir}")


if __name__ == "__main__":
    main()
