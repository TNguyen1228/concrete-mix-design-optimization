"""Multi-objective concrete mix design with NSGA-II.

Objectives for 1 m3 of concrete: lowest material cost, lowest CO2, highest predicted
28-day strength. The predicted strength must reach target + margin.

By default two strength models (ExtraTrees and the project's DNN) must agree: the strength
used is the lower of the two predictions, and they may differ by at most --max-gap MPa. An
optimiser searches for exactly the places where a single model is too optimistic.

The strength models are trained on the 28-day rows of the UCI data. Because a model is only
trustworthy near its training data, candidates are constrained to
  - the ingredient ranges of the data,
  - the 1st-99th percentile of water/binder, binder, mineral share, superplasticiser/binder
    and sand share,
  - a distance to the nearest known mix no larger than that of 95% of the known mixes,
  - a water content that fits the superplasticiser dosage: water + k * SP, with k fitted on
    the data, stays between its 5th and 99th percentile. This only keeps out mixes drier or
    wetter than what was actually cast; it is not a slump prediction.
Fine aggregate is not a free variable: it fills the volume left of 1 m3.

Usage: python -m mafm.optimize --target 40 [--margin 0] [--model both|extratrees|dnn]
       [--max-gap 10] [--no-slag] [--no-fly-ash] [--pop 100] [--generations 200] [--runs 3] [--seed 0]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor

from .data import MIX_COLS, ROOT, TARGET, load_raw, prepare, recipe_features, split_by_mix
from .model import default_grid, incremental_search
from .nsga2 import non_dominated_sort, nsga2

MATERIALS_PATH = ROOT / "materials.csv"
FEATURES = recipe_features("28")
FREE = [c for c in MIX_COLS if c != "fine_agg"]
RATIOS = ["w_b", "binder", "mineral_share", "sp_b", "sand_share"]


def load_materials(path: Path = MATERIALS_PATH) -> pd.DataFrame:
    m = pd.read_csv(path).set_index("material")
    missing = set(MIX_COLS) - set(m.index)
    if missing:
        raise ValueError(f"{path} lacks materials: {sorted(missing)}")
    return m.loc[MIX_COLS]


def add_ratios(mix: pd.DataFrame) -> pd.DataFrame:
    out = mix.copy()
    out["binder"] = out["cement"] + out["slag"] + out["fly_ash"]
    out["w_c"] = out["water"] / out["cement"]
    out["w_b"] = out["water"] / out["binder"]
    out["mineral_share"] = (out["slag"] + out["fly_ash"]) / out["binder"]
    out["sp_b"] = out["superplasticizer"] / out["binder"]
    out["sand_share"] = out["fine_agg"] / (out["fine_agg"] + out["coarse_agg"])
    return out


def cost_and_co2(mix: pd.DataFrame, materials: pd.DataFrame):
    """VND and kg CO2 per m3 (material production only)."""
    q = mix[MIX_COLS].to_numpy(float)
    return q @ materials["price_vnd_per_kg"].to_numpy(), q @ materials["co2_kg_per_kg"].to_numpy()


def train_strength_models(df: pd.DataFrame, seed: int = 0, quick: bool = False) -> dict:
    trees = ExtraTreesRegressor(n_estimators=50 if quick else 300, random_state=seed)
    trees.fit(df[FEATURES], df[TARGET])
    # the DNN follows the project's search: pick architecture on 20% of the mixes, fit on 80%
    train, sel, _ = split_by_mix(df, seed, fracs=(0.8, 0.2, 0.0))
    dnn = incremental_search(train[FEATURES], train[TARGET].to_numpy(), sel[FEATURES], sel[TARGET].to_numpy(),
                             grid=default_grid(quick), n_init=1 if quick else 3, seed=seed).model
    return {"extratrees": trees, "dnn": dnn}


class MixProblem:
    def __init__(self, df: pd.DataFrame, model, materials: pd.DataFrame, target: float, margin: float = 0.0,
                 air: float | None = None, no_slag: bool = False, no_fly_ash: bool = False,
                 second=None, max_gap: float = 10.0):
        self.model, self.materials = model, materials
        self.second, self.max_gap = second, max_gap
        self.required = target + margin
        data = add_ratios(df)
        self.density = materials["density_kg_m3"]
        # air content: median of what is missing from 1 m3 in the data with these densities
        self.air = float(np.median(1 - (data[MIX_COLS] / self.density).sum(axis=1))) if air is None else air
        self.lo, self.hi = data[MIX_COLS].min(), data[MIX_COLS].max()
        self.ratio_lo, self.ratio_hi = data[RATIOS].quantile(0.01), data[RATIOS].quantile(0.99)
        # k: litres of water that 1 kg of superplasticiser replaces, from a straight-line fit
        self.sp_water = float(-np.polyfit(data["superplasticizer"], data["water"], 1)[0])
        self.water_lo, self.water_hi = self.water_equivalent(data).quantile([0.05, 0.99])
        self.lower, self.upper = self.lo[FREE].to_numpy(float).copy(), self.hi[FREE].to_numpy(float).copy()
        for name, off in [("slag", no_slag), ("fly_ash", no_fly_ash)]:
            if off:
                self.upper[FREE.index(name)] = self.lower[FREE.index(name)] = 0.0
        x = data[MIX_COLS].to_numpy(float)
        self.mean, self.std = x.mean(axis=0), x.std(axis=0)
        self.known = (x - self.mean) / self.std
        d = np.sqrt(((self.known[:, None] - self.known[None]) ** 2).sum(-1))
        np.fill_diagonal(d, np.inf)
        self.max_distance = float(np.quantile(d.min(axis=1), 0.95))

    def mixes(self, x: np.ndarray) -> pd.DataFrame:
        """Free variables -> full recipes; fine aggregate fills the rest of 1 m3."""
        mix = pd.DataFrame(x, columns=FREE)
        used = (mix / self.density[FREE]).sum(axis=1)
        mix["fine_agg"] = (1 - self.air - used) * self.density["fine_agg"]
        return add_ratios(mix[MIX_COLS])

    def distance(self, mix: pd.DataFrame) -> np.ndarray:
        z = (mix[MIX_COLS].to_numpy(float) - self.mean) / self.std
        return np.sqrt(((z[:, None] - self.known[None]) ** 2).sum(-1)).min(axis=1)

    def water_equivalent(self, mix: pd.DataFrame) -> pd.Series:
        return mix["water"] + self.sp_water * mix["superplasticizer"]

    def predict(self, mix: pd.DataFrame):
        """(strength used, disagreement). With two models: the lower prediction and their gap."""
        p = self.model.predict(mix[FEATURES])
        if self.second is None:
            return p, np.zeros(len(p))
        q = self.second.predict(mix[FEATURES])
        return np.minimum(p, q), np.abs(p - q)

    def constraints(self, mix: pd.DataFrame, strength: np.ndarray, gap: np.ndarray | None = None) -> np.ndarray:
        """Values <= 0 are satisfied; each is scaled to be comparable."""
        fine_span = self.hi["fine_agg"] - self.lo["fine_agg"]
        span = self.ratio_hi - self.ratio_lo
        g = [(self.required - strength) / self.required,
             (self.lo["fine_agg"] - mix["fine_agg"]) / fine_span,
             (mix["fine_agg"] - self.hi["fine_agg"]) / fine_span,
             (self.distance(mix) - self.max_distance) / self.max_distance]
        water, water_span = self.water_equivalent(mix), self.water_hi - self.water_lo
        g += [(self.water_lo - water) / water_span, (water - self.water_hi) / water_span]
        if self.second is not None:
            gap = self.predict(mix)[1] if gap is None else gap
            g.append((gap - self.max_gap) / self.max_gap)
        for r in RATIOS:
            g += [(self.ratio_lo[r] - mix[r]) / span[r], (mix[r] - self.ratio_hi[r]) / span[r]]
        return np.column_stack(g)

    def evaluate(self, x: np.ndarray):
        mix = self.mixes(x)
        strength, gap = self.predict(mix)
        cost, co2 = cost_and_co2(mix, self.materials)
        return np.column_stack([cost, co2, -strength]), self.constraints(mix, strength, gap)


def solve(problem: MixProblem, pop: int = 100, generations: int = 200, seed: int = 0, runs: int = 1):
    """Returns (Pareto table sorted by cost, convergence history).

    Half of every first population is taken from known mixes. With runs > 1 the Pareto
    sets of independent runs are merged and filtered again, which evens out unlucky runs.
    """
    known = problem.known * problem.std + problem.mean
    known = known[:, [MIX_COLS.index(c) for c in FREE]]
    xs, fs, history = [], [], []
    for run in range(runs):
        rng = np.random.default_rng(seed + run)
        initial = known[rng.permutation(len(known))[:pop // 2]]
        res = nsga2(problem.evaluate, problem.lower, problem.upper, pop, generations, seed + run, initial=initial)
        xs.append(res.x[res.pareto])
        fs.append(res.f[res.pareto])
        history += [{"run": run, **h} for h in res.history]
    x, f = np.vstack(xs), np.vstack(fs)
    if len(x):
        x = x[non_dominated_sort(f, np.zeros(len(f))) == 0]
    mix = problem.mixes(x)
    mix["cost_vnd"], mix["co2_kg"] = cost_and_co2(mix, problem.materials)
    mix["f28"] = problem.predict(mix)[0] if len(mix) else np.array([])
    mix["distance"] = problem.distance(mix) if len(mix) else np.array([])
    return mix.drop_duplicates(subset=MIX_COLS).sort_values("cost_vnd").reset_index(drop=True), pd.DataFrame(history)


def recommend(front: pd.DataFrame) -> pd.DataFrame:
    """One solution per priority, plus the one closest to the ideal point."""
    obj = np.column_stack([front["cost_vnd"], front["co2_kg"], -front["f28"]])
    span = np.ptp(obj, axis=0)
    unit = (obj - obj.min(axis=0)) / np.where(span > 0, span, 1.0)
    picks = {"cheapest": front["cost_vnd"].idxmin(), "lowest CO2": front["co2_kg"].idxmin(),
             "strongest": front["f28"].idxmax(), "balanced": front.index[np.argmin((unit**2).sum(axis=1))]}
    out = front.loc[list(picks.values())].copy()
    out.insert(0, "option", list(picks))
    return out.reset_index(drop=True)


def best_measured(df: pd.DataFrame, materials: pd.DataFrame, required: float) -> pd.DataFrame:
    """Reality check: the cheapest and the lowest-CO2 mix of the data that really reached the strength."""
    ok = add_ratios(df[df[TARGET] >= required])
    if ok.empty:
        return ok
    ok["cost_vnd"], ok["co2_kg"] = cost_and_co2(ok, materials)
    out = ok.loc[[ok["cost_vnd"].idxmin(), ok["co2_kg"].idxmin()]].copy()
    out.insert(0, "option", ["cheapest measured", "lowest CO2 measured"])
    return out.reset_index(drop=True)


SHOWN = [("option", "option", "{}"), ("cement", "cement", "{:.0f}"), ("slag", "slag", "{:.0f}"),
         ("fly_ash", "fly ash", "{:.0f}"), ("water", "water", "{:.0f}"), ("superplasticizer", "SP", "{:.1f}"),
         ("coarse_agg", "coarse", "{:.0f}"), ("fine_agg", "fine", "{:.0f}"), ("w_b", "w/b", "{:.2f}"),
         ("cost_vnd", "cost (VND/m3)", "{:,.0f}"), ("co2_kg", "CO2 (kg/m3)", "{:.0f}"),
         ("f28", "f28 used", "{:.1f}"), ("f28_extratrees", "f28 ExtraTrees", "{:.1f}"), ("f28_dnn", "f28 DNN", "{:.1f}"),
         (TARGET, "f28 measured", "{:.1f}")]


def markdown(table: pd.DataFrame) -> str:
    cols = [c for c in SHOWN if c[0] in table.columns]
    lines = ["| " + " | ".join(c[1] for c in cols) + " |", "|" + "---|" * len(cols)]
    for _, row in table.iterrows():
        lines.append("| " + " | ".join(fmt.format(row[key]) for key, _, fmt in cols) + " |")
    return "\n".join(lines)


def _plot(front: pd.DataFrame, picks: pd.DataFrame, out_dir: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    for ax, x, label in [(axes[0], "cost_vnd", "Cost [thousand VND/m3]"), (axes[1], "co2_kg", "CO2 [kg/m3]")]:
        scale = 1000 if x == "cost_vnd" else 1
        sc = ax.scatter(front[x] / scale, front["f28"], c=front["co2_kg" if x == "cost_vnd" else "cost_vnd"], s=18)
        for _, p in picks.iterrows():
            ax.annotate(p["option"], (p[x] / scale, p["f28"]), fontsize=8)
        ax.set(xlabel=label, ylabel="Predicted f28 [MPa]")
        fig.colorbar(sc, ax=ax, label="CO2 [kg/m3]" if x == "cost_vnd" else "Cost [VND/m3]")
    fig.suptitle("Pareto solutions")
    fig.tight_layout()
    fig.savefig(out_dir / "pareto.png", dpi=130)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", type=float, required=True, help="required 28-day strength, MPa")
    ap.add_argument("--margin", type=float, default=0.0, help="safety margin added to the target, MPa")
    ap.add_argument("--model", choices=["both", "extratrees", "dnn"], default="both")
    ap.add_argument("--max-gap", type=float, default=10.0, help="largest ExtraTrees-DNN difference with --model both, MPa")
    ap.add_argument("--runs", type=int, default=3, help="independent NSGA-II runs whose Pareto sets are merged")
    ap.add_argument("--pop", type=int, default=100)
    ap.add_argument("--generations", type=int, default=200)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--air", type=float, default=None, help="air volume fraction; default from the data")
    ap.add_argument("--no-slag", action="store_true")
    ap.add_argument("--no-fly-ash", action="store_true")
    ap.add_argument("--materials", type=Path, default=MATERIALS_PATH)
    ap.add_argument("--quick", action="store_true", help="small models, for smoke tests")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)

    materials = load_materials(args.materials)
    df = prepare(load_raw(), "28")
    models = train_strength_models(df, args.seed, args.quick)
    primary, second = (models["extratrees"], models["dnn"]) if args.model == "both" else (models[args.model], None)
    problem = MixProblem(df, primary, materials, args.target, args.margin, args.air,
                         args.no_slag, args.no_fly_ash, second, args.max_gap)
    front, history = solve(problem, args.pop, args.generations, args.seed, args.runs)
    if front.empty:
        raise SystemExit(f"no feasible mix found for f28 >= {problem.required:g} MPa under these constraints")
    for name, m in models.items():
        front[f"f28_{name}"] = m.predict(front[FEATURES])
    picks = recommend(front)

    # the real data under the same material restrictions
    allowed = df
    for name, off in [("slag", args.no_slag), ("fly_ash", args.no_fly_ash)]:
        if off:
            allowed = allowed[allowed[name] == 0]
    measured = best_measured(allowed, materials, problem.required)

    out_dir = args.out or ROOT / "results" / "nsga2" / f"f28_{args.target:g}"
    out_dir.mkdir(parents=True, exist_ok=True)
    front.to_csv(out_dir / "pareto.csv", index=False)
    picks.to_csv(out_dir / "recommended.csv", index=False)
    history.to_csv(out_dir / "history.csv", index=False)
    _plot(front, picks, out_dir)
    reality = markdown(measured) if not measured.empty else "No mix in the data reached this strength."
    (out_dir / "summary.md").write_text(
        f"# NSGA-II mix design, f28 >= {problem.required:g} MPa (target {args.target:g} + margin {args.margin:g})\n\n"
        f"Strength model: {args.model}"
        f"{f' (lower of the two predictions, gap <= {args.max_gap:g} MPa)' if args.model == 'both' else ''}. "
        f"{len(front)} Pareto solutions from {args.runs} runs. "
        f"Air volume {problem.air:.3f}. Water + {problem.sp_water:.2f} x SP held in "
        f"{problem.water_lo:.0f}-{problem.water_hi:.0f} kg/m3. Quantities in kg/m3.\n\n{markdown(picks)}\n\n"
        f"## Mixes in the data that really reached {problem.required:g} MPa\n\n{reality}\n\n"
        "Predicted strengths are model estimates, not test results; trial mixes are required.\n\n"
        f"settings: {json.dumps({k: str(v) for k, v in vars(args).items()})}\n", encoding="utf-8")
    print(f"{len(front)} Pareto solutions\n{markdown(picks)}\n\nmeasured in data:\n{reality}\noutputs in {out_dir}")


if __name__ == "__main__":
    main()
