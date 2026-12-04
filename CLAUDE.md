# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

This project reimplements the paper's adaptive model (MAFM21, Ziolkowski et al., *Materials* 2021, `Model-Based Adaptive Machine Learning Approach in.pdf`) on the UCI concrete dataset (`concrete+compressive+strength/Concrete_Data.xls`). The folder is not a git repository.

## Commands

All commands run from the repo root; `mafm` is imported as a package, not installed.

- `pip install -r requirements.txt` installs the dependencies (`xlrd` is needed for the `.xls` file).
- `python -m pytest -q` runs all tests. Run a single test with `python -m pytest tests/test_mafm.py::test_exported_formula_matches_model`.
- `python -m mafm.train --age 28 --seeds 5` runs the full experiment. With `--age all`, every age is used and log(age) is added as an input. The full grid takes a few minutes per seed.
- `python -m mafm.train --quick --seeds 1 --out <dir>` is a smoke run with a tiny grid, taking a few seconds.
- Outputs go to `results/age<mode>/`:
  - `summary.md` and `metrics_per_seed.csv` hold the test metrics as mean ± std over seeds.
  - Seed 0 also writes the search histories, test predictions, a plot, and the network exported as a formula (`mafm_formula.py`, `baseline_formula.py`).
- `python -m mafm.slump` runs the slump experiment (`--repeats 5`, `--out <dir>`; `--quick --repeats 1` is a smoke run). Outputs go to `results/slump/`.

## Architecture (`mafm/`)

The pipeline is `data` → `adaptive` → `model` → `export`, orchestrated by `train.py`. Each seed is one random split, and three models are compared on it:
- **baseline**: a DNN that sees only the target recipe (the role of MLM19 in the paper).
- **knn_ref**: the mean strength of the 2 reference recipes. This is a sanity floor: the adaptive model has to beat simply copying its neighbours.
- **adaptive**: the MAFM21-style DNN, whose input is [ref1 features + ref1 strength, ref2 features + ref2 strength, target features].

Invariants that the tests in `tests/test_mafm.py` check, and that changes must preserve:
- **`data.prepare`**:
  - It merges duplicate (mix, age) rows by averaging their strength.
  - It assigns a `mix_id` to each mix composition.
  - `split_by_mix` splits train/selection/test 60/20/20 on `mix_id`, so a mix never appears in two subsets.
- **`adaptive.ReferenceFinder`**:
  - The UCI data has no batch IDs, so the "two observations" are the nearest recipes in standardised feature space.
  - They are drawn **only from the training split**, so selection and test strengths never enter the inputs.
  - A recipe never uses its own `mix_id` as a reference.
  - `k>2` builds all C(k,2) pairs: as augmentation in training, and as prediction averaging in evaluation (`average_by_target`).
- **`model`**:
  - The model is StandardScaler → PCA (all components) → `MLPRegressor(tanh, solver='lbfgs')`, with a standardised target. This mirrors the paper's scaling/PCA/tanh/quasi-Newton (BFGS) setup.
  - `incremental_search` fits every (architecture, alpha, initialisation) combination on train and keeps the one with the lowest RMSE on the selection set.
  - sklearn divides `alpha` by n_samples, so on this small dataset useful values are in the 1–100 range. With alpha ≤ 1, the adaptive model overfits.
- **`export`**:
  - It folds the input scaling and PCA into the first layer, and the target unscaling into the output layer.
  - It writes a dependency-free Python file with one `tanh` auxiliary equation per hidden neuron, taking raw inputs.
  - The formula must reproduce `model.predict` exactly; a test checks this.

## Slump model (`mafm/slump.py`)

Separate from the strength pipeline: it predicts slump (cm) from the 7 ingredients plus `w_c` and `w_b`.

- **Data:** `concrete+slump+test/slump_test.data`, 103 mixes. The file's other outputs (flow, 28-day strength) are dropped and must never become inputs. Licence CC BY 4.0; credit: Yeh, I. (2007). Concrete Slump Test. UCI Machine Learning Repository, https://doi.org/10.24432/C5FG7D. The dataset's own citation request is Yeh, *Cement and Concrete Composites* 29(6):474–480, 2007.
- **Models:** mean floor, ridge, the DNN from `model.make_model`, random forest, extra trees and histogram gradient boosting.
- **Evaluation:** nested cross-validation grouped by `mix_id` (outer 5-fold repeated, inner 4-fold for hyperparameters), because 103 rows are too few for one train/test split.
- **Final files:** `slump_model.joblib` holds the best family refitted on all mixes; `slump_formula.py` holds the DNN as a formula. Predictions are not clipped to the physical slump range.

## Mix optimisation (`mafm/nsga2.py`, `mafm/optimize.py`)

- `python -m mafm.optimize --target 40` writes `results/nsga2/f28_40/` (`summary.md`, `pareto.csv`, `recommended.csv`, `history.csv`, `pareto.png`). Options: `--margin`, `--model both|extratrees|dnn`, `--max-gap`, `--no-slag`, `--no-fly-ash`, `--pop`, `--generations`, `--runs`, `--seed`.
- `nsga2.py` is a generic NSGA-II (no external optimiser library) with constrained domination; tests check it on ZDT1.
- Objectives: cost, CO2, 28-day strength (>= target + margin). Slump is deliberately not part of it.
- Prices, CO2 factors and densities are in `materials.csv`. Price and CO2 (A1) values come from Table 3-1 of the graduation thesis PDF in the repo root; the densities are assumed typical values.
- Guards against model exploitation, all derived from the 28-day data: ingredient and ratio ranges, distance to known mixes, a water-versus-superplasticiser band, and by default two models that must both reach the target and agree within `--max-gap`.
- Fine aggregate is not free: it fills 1 m3 with the median air content of the data.

## Environment notes (Windows)

- Python 3.12 is on PATH as `python`. `pandas` 2.3, `scikit-learn` 1.9 and `pymupdf` are installed.
- The full search logs many lbfgs `ConvergenceWarning`s from joblib workers. They are expected (the `max_iter` cap).
- The `Read` tool cannot render this PDF because `pdftoppm` is missing. Extract its text with pymupdf instead, and set `PYTHONIOENCODING=utf-8`, because the default cp1252 console fails on the paper's Polish characters:
  `PYTHONIOENCODING=utf-8 python -c "import pymupdf; print(''.join(p.get_text() for p in pymupdf.open('Model-Based Adaptive Machine Learning Approach in.pdf')))"`

## Dataset (UCI, Yeh 1998)

- 1030 rows with no missing values. The data is raw and unscaled.
- There are 8 numeric inputs, in this column order: cement, blast furnace slag, fly ash, water, superplasticizer, coarse aggregate, fine aggregate (all in kg/m³), and age (1–365 days).
- The target is compressive strength in MPa.
- The column headers in the `.xls` are long, descriptive strings with units. Rename them to short snake_case names when you load the data.
- Many mixes appear several times, tested at different ages, and some rows are exact duplicates. A random row-level train/test split therefore leaks information. Split by mix composition (group on the 7 ingredient columns) when generalising to new mixes matters.
- License condition: the data may be reused freely only if the copyright notice for Prof. I-Cheng Yeh is kept and this paper is cited: I-Cheng Yeh, "Modeling of strength of high performance concrete using artificial neural networks," *Cement and Concrete Research* 28(12):1797–1808, 1998.

## Reference paper (MAFM21) and how it differs from this dataset

The paper's model was trained on a **different, private dataset**, not the UCI data. Reproducing it here means adapting it:

- **Paper data:** 741 records, keeping only 28-day strength (`cs_28`). Its features are cement, water, fine aggregate (0–2 mm), coarse aggregate (>2 mm) and the water–cement ratio. It has no slag, fly ash, superplasticizer or age column.
- **"Adaptive" idea:** The model has 17 inputs. Two reference recipes from the same batch each contribute their 5 features plus their measured strength (12 inputs). The target recipe contributes its 5 features (5 inputs). The model then predicts the target recipe's 28-day strength.
- **Paper setup:**
  - Split: 59% train, 20% selection (validation), 20% test.
  - Outliers: rows more than 3× the median distance per variable are dropped (~1%).
  - Preprocessing: feature scaling and PCA.
  - Network: tanh hidden layers and a linear output. The final model has 7 hidden layers with 46 neurons in total.
  - Training: quasi-Newton (BFGS, with Brent line search).
  - Metrics: MAE, MSE and RMSE. It is compared against the authors' earlier model, MLM19.
- **How it is mapped onto the UCI data here:**
  - `--age 28` keeps only 28-day rows: 417 mixes after merging duplicates.
  - Each recipe is described by 9 features: the 7 ingredients, `w_c` and `w_b` (water/binder, needed because of the slag and fly ash). This gives 2×(9+1)+9 = 29 adaptive inputs, versus 17 in the paper.
  - References are nearest neighbours from the training split (see above).
  - The paper's outlier rule is ambiguous. `remove_univariate_outliers` uses median ± 3·IQR, which removes nothing at 28 days.
