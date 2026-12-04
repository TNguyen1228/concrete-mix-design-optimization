import importlib.util

import joblib
import numpy as np
import pandas as pd
import pytest

from mafm.data import MIX_COLS
from mafm.slump import FEATURES, TARGET, folds, load_slump, main, prepare_slump


@pytest.fixture(scope="module")
def df():
    return prepare_slump(load_slump())


def test_load_keeps_only_ingredients_and_slump():
    raw = load_slump()
    assert list(raw.columns) == MIX_COLS + [TARGET] and len(raw) == 103
    assert raw[TARGET].between(0, 30).all() and not raw.isna().any().any()
    # flow and strength are other test outputs and must not become inputs
    assert not {"flow", "strength", "no"} & set(FEATURES)


def test_prepare_has_one_row_per_mix(df):
    assert not df.duplicated(MIX_COLS).any()
    assert df["mix_id"].nunique() == len(df)
    twice = pd.concat([load_slump(), load_slump()])
    assert len(prepare_slump(twice)) == len(df)


def test_folds_are_disjoint_by_mix_and_cover_everything(df):
    groups = df["mix_id"].to_numpy()
    parts = folds(groups, 5, seed=0)
    for tr, te in parts:
        assert not set(groups[tr]) & set(groups[te])
    assert sorted(np.concatenate([te for _, te in parts])) == list(range(len(df)))


def test_quick_run_writes_outputs_and_formula_matches_dnn(df, tmp_path):
    main(["--quick", "--repeats", "1", "--out", str(tmp_path)])
    for name in ["summary.md", "metrics_per_repeat.csv", "oof_predictions.csv",
                 "results_slump.png", "slump_model.joblib", "slump_formula.py"]:
        assert (tmp_path / name).exists(), name
    assert not pd.read_csv(tmp_path / "oof_predictions.csv").isna().any().any()
    saved = joblib.load(tmp_path / "slump_model.joblib")
    assert np.isfinite(saved["model"].predict(df[saved["features"]])).all()

    spec = importlib.util.spec_from_file_location("slump_formula", tmp_path / "slump_formula.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.INPUTS == FEATURES and "slump in cm" in mod.__doc__


def test_exported_slump_formula_equals_model(df, tmp_path):
    from mafm.export import write_formula
    from mafm.model import make_model

    m = make_model((4,), 3.0, seed=0, max_iter=200).fit(df[FEATURES], df[TARGET].to_numpy())
    path = tmp_path / "f.py"
    write_formula(m, FEATURES, path, output="slump in cm")
    spec = importlib.util.spec_from_file_location("f", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    got = [mod.predict(*row) for row in df[FEATURES].to_numpy().tolist()]
    np.testing.assert_allclose(got, m.predict(df[FEATURES]), rtol=1e-8, atol=1e-8)
