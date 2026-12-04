"""Train and compare, on the same splits:

- baseline : non-adaptive DNN on the target recipe only (the paper's MLM19 role)
- knn_ref  : mean strength of the two reference recipes (sanity check: is the network
             doing more than copying its neighbours?)
- adaptive : MAFM21-style DNN on 2 reference recipes (+ their strength) + target recipe

Usage: python -m mafm.train [--age 28|all] [--seeds 5] [--k-train 2] [--k-eval 2] [--quick]
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from .adaptive import ReferenceFinder, adaptive_columns, average_by_target, build_adaptive
from .data import MIX_COLS, ROOT, TARGET, load_raw, prepare, recipe_features, remove_univariate_outliers, split_by_mix
from .export import write_formula
from .model import default_grid, incremental_search, metrics


def run_seed(df, feats, seed, args, out_dir: Path | None):
    train, sel, test = split_by_mix(df, seed)
    finder = ReferenceFinder(train, feats)
    grid = default_grid(args.quick)
    res = {"seed": seed, "n_train": len(train), "n_sel": len(sel), "n_test": len(test)}

    # Non-adaptive baseline
    base = incremental_search(train[feats], train[TARGET].to_numpy(), sel[feats], sel[TARGET].to_numpy(),
                              grid=grid, n_init=args.n_init, seed=seed)
    p_base = base.model.predict(test[feats])

    # Reference-only baseline: mean strength of the two nearest training recipes
    idx = finder.nearest(test, 2)
    p_knn = finder.pool[TARGET].to_numpy()[idx].mean(axis=1)

    # Adaptive model
    x_tr, y_tr, _ = build_adaptive(train, finder, args.k_train)
    x_sel, _, own_sel = build_adaptive(sel, finder, args.k_eval)
    y_sel = sel[TARGET].to_numpy()
    reduce = lambda p: (average_by_target(p, own_sel, len(sel)), y_sel)
    ada = incremental_search(x_tr, y_tr, x_sel, y_sel, sel_reduce=reduce, grid=grid,
                             n_init=args.n_init, seed=seed)
    x_te, _, own_te = build_adaptive(test, finder, args.k_eval)
    p_ada = average_by_target(ada.model.predict(x_te), own_te, len(test))

    y_te = test[TARGET].to_numpy()
    for name, p in [("baseline", p_base), ("knn_ref", p_knn), ("adaptive", p_ada)]:
        for k, v in metrics(y_te, p).items():
            res[f"{name}_{k}"] = v
    res["baseline_arch"] = f"{base.hidden} a={base.alpha}"
    res["adaptive_arch"] = f"{ada.hidden} a={ada.alpha}"

    if out_dir is not None:
        pd.DataFrame(base.history).to_csv(out_dir / f"search_baseline_seed{seed}.csv", index=False)
        pd.DataFrame(ada.history).to_csv(out_dir / f"search_adaptive_seed{seed}.csv", index=False)
        pd.DataFrame({"actual": y_te, "baseline": p_base, "knn_ref": p_knn, "adaptive": p_ada}) \
            .to_csv(out_dir / f"test_predictions_seed{seed}.csv", index=False)
        n_aux = write_formula(ada.model, adaptive_columns(feats), out_dir / "mafm_formula.py",
                              header=f"Adaptive model (seed {seed}), hidden={ada.hidden}, alpha={ada.alpha}.")
        write_formula(base.model, feats, out_dir / "baseline_formula.py",
                      header=f"Baseline model (seed {seed}), hidden={base.hidden}, alpha={base.alpha}.")
        res["adaptive_aux_equations"] = n_aux
        _plot(y_te, {"baseline": p_base, "adaptive": p_ada}, ada.history, out_dir, seed)
    return res


def _plot(y, preds, history, out_dir: Path, seed: int):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))
    lim = [0, max(y.max(), *(p.max() for p in preds.values())) * 1.05]
    for ax, (name, p) in zip(axes[:2], preds.items()):
        m = metrics(y, p)
        ax.scatter(y, p, s=14, alpha=0.7)
        ax.plot(lim, lim, "k--", lw=1)
        ax.set(xlim=lim, ylim=lim, xlabel="Actual strength [MPa]", ylabel="Predicted [MPa]",
               title=f"{name}: RMSE {m['RMSE']:.2f}, R² {m['R2']:.3f}")
    h = pd.DataFrame(history)
    h["neurons"] = h["hidden"].map(sum)
    g = h.groupby("neurons")[["train_rmse", "sel_rmse"]].min()
    axes[2].plot(g.index, g["train_rmse"], "o-", label="training")
    axes[2].plot(g.index, g["sel_rmse"], "o-", label="selection")
    axes[2].set(xlabel="Total hidden neurons", ylabel="Best RMSE [MPa]", title="Adaptive: incremental search")
    axes[2].legend()
    fig.tight_layout()
    fig.savefig(out_dir / f"results_seed{seed}.png", dpi=130)
    plt.close(fig)


def summarize(rows: pd.DataFrame) -> str:
    out = ["| model | MAE | MSE | RMSE | R² |", "|---|---|---|---|---|"]
    for name in ["baseline", "knn_ref", "adaptive"]:
        cells = [f"{rows[f'{name}_{m}'].mean():.3f} ± {rows[f'{name}_{m}'].std(ddof=0):.3f}"
                 for m in ["MAE", "MSE", "RMSE", "R2"]]
        out.append(f"| {name} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--age", choices=["28", "all"], default="28")
    ap.add_argument("--seeds", type=int, default=5, help="number of random splits")
    ap.add_argument("--k-train", type=int, default=2,
                    help="nearest refs per training target; pairs = C(k,2), so k>2 augments the training set")
    ap.add_argument("--k-eval", type=int, default=2, help="nearest refs per eval target (2 = one pair, as in paper)")
    ap.add_argument("--n-init", type=int, default=3, help="random restarts per architecture")
    ap.add_argument("--quick", action="store_true", help="tiny grid, for smoke tests")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)

    out_dir = args.out or ROOT / "results" / f"age{args.age}"
    out_dir.mkdir(parents=True, exist_ok=True)

    feats = recipe_features(args.age)
    df = prepare(load_raw(), args.age)
    n0 = len(df)
    df = remove_univariate_outliers(df, MIX_COLS + ["w_c", "w_b", TARGET])
    print(f"age={args.age}: {n0} records after merging duplicates, {n0 - len(df)} outliers removed, "
          f"{len(df)} used ({df['mix_id'].nunique()} mixes); recipe features: {feats}")

    rows = []
    for seed in range(args.seeds):
        t = time.time()
        r = run_seed(df, feats, seed, args, out_dir if seed == 0 else None)
        rows.append(r)
        print(f"seed {seed} ({time.time() - t:.0f}s) RMSE baseline {r['baseline_RMSE']:.2f} | "
              f"knn_ref {r['knn_ref_RMSE']:.2f} | adaptive {r['adaptive_RMSE']:.2f}  "
              f"[{r['baseline_arch']} / {r['adaptive_arch']}]")
    rows = pd.DataFrame(rows)
    rows.to_csv(out_dir / "metrics_per_seed.csv", index=False)
    table = summarize(rows)
    (out_dir / "summary.md").write_text(
        f"# age={args.age}, {args.seeds} splits (mean ± std on test set)\n\n{table}\n\n"
        f"settings: {json.dumps({k: str(v) for k, v in vars(args).items()})}\n", encoding="utf-8")
    print(table.replace("±", "+/-").replace("R²", "R2"))


if __name__ == "__main__":
    main()
