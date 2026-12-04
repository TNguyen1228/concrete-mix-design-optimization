import importlib.util

import numpy as np
import pytest

from mafm.adaptive import ReferenceFinder, adaptive_columns, average_by_target, build_adaptive
from mafm.data import load_raw, prepare, recipe_features, split_by_mix
from mafm.export import folded_layers, predict_folded, write_formula
from mafm.model import make_model


@pytest.fixture(scope="module")
def df28():
    return prepare(load_raw(), "28")


def test_prepare_merges_duplicates(df28):
    assert len(df28) == df28["mix_id"].nunique() == 417
    assert (prepare(load_raw(), "all").groupby(["mix_id", "age"]).size() == 1).all()


def test_split_is_disjoint_by_mix():
    df = prepare(load_raw(), "all")
    tr, sel, te = split_by_mix(df, seed=0)
    sets = [set(x["mix_id"]) for x in (tr, sel, te)]
    assert not (sets[0] & sets[1] or sets[0] & sets[2] or sets[1] & sets[2])
    assert len(tr) + len(sel) + len(te) == len(df)


def test_references_come_from_pool_and_never_self(df28):
    tr, _, te = split_by_mix(df28, seed=1)
    finder = ReferenceFinder(tr, recipe_features("28"))
    idx = finder.nearest(tr, 3)
    assert (finder.pool_mix[idx] != tr["mix_id"].to_numpy()[:, None]).all()
    x, y, own = build_adaptive(te, finder, 3)
    assert len(x) == 3 * len(te) and list(x.columns) == adaptive_columns(finder.cols)
    # reference strengths are training strengths, never the test target
    assert set(x["strength_ref1"]).issubset(set(tr["strength"]))
    np.testing.assert_allclose(average_by_target(y, own, len(te)), te["strength"])


def test_exported_formula_matches_model(df28, tmp_path):
    feats = recipe_features("28")
    x, y = df28[feats], df28["strength"].to_numpy()
    m = make_model((5, 3), 0.1, seed=0, max_iter=200).fit(x, y)
    np.testing.assert_allclose(predict_folded(folded_layers(m), x.to_numpy()), m.predict(x), rtol=1e-8, atol=1e-8)
    path = tmp_path / "f.py"
    assert write_formula(m, feats, path) == 8
    spec = importlib.util.spec_from_file_location("f", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    row = x.iloc[0]
    assert mod.predict(*row.tolist()) == pytest.approx(m.predict(x.iloc[[0]])[0], rel=1e-9)
