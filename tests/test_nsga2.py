import numpy as np
import pandas as pd
import pytest

from mafm.data import MIX_COLS, load_raw, prepare
from mafm.nsga2 import crowding_distance, non_dominated_sort, nsga2, total_violation
from mafm.optimize import FEATURES, MixProblem, cost_and_co2, load_materials, main, recommend, solve


def test_non_dominated_sort_ranks_fronts():
    f = np.array([[1, 4], [2, 2], [4, 1], [3, 3], [5, 5]], float)
    assert non_dominated_sort(f, np.zeros(5)).tolist() == [0, 0, 0, 1, 2]


def test_feasible_beats_infeasible_and_smaller_violation_wins():
    f = np.array([[9, 9], [0, 0], [0, 0]], float)
    assert non_dominated_sort(f, np.array([0.0, 0.5, 0.2])).tolist() == [0, 2, 1]


def test_crowding_distance_prefers_boundaries_and_gaps():
    d = crowding_distance(np.array([[0, 10], [1, 9], [2, 8], [8, 2], [10, 0]], float))
    assert np.isinf(d[[0, 4]]).all() and d[3] > d[1]


def test_finds_the_known_front_of_zdt1():
    def zdt1(x):
        g = 1 + 9 * x[:, 1:].mean(axis=1)
        f = np.column_stack([x[:, 0], g * (1 - np.sqrt(x[:, 0] / g))])
        return f, np.zeros((len(x), 1))

    res = nsga2(zdt1, np.zeros(10), np.ones(10), pop_size=60, generations=200, seed=1)
    f = res.f[res.pareto]
    assert np.abs(f[:, 1] - (1 - np.sqrt(f[:, 0]))).max() < 0.05
    assert f[:, 0].min() < 0.02 and f[:, 0].max() > 0.95


def test_respects_a_constraint():
    def problem(x):  # minimise (x, y) subject to x + y >= 1
        return x.copy(), (1 - x.sum(axis=1))[:, None]

    res = nsga2(problem, [0, 0], [1, 1], pop_size=40, generations=80, seed=0)
    s = res.f[res.pareto].sum(axis=1)
    # every solution is feasible and the set sits on the constraint boundary x + y = 1
    assert len(s) > 10 and (s >= 1).all() and np.median(s) < 1.01 and s.max() < 1.1


@pytest.fixture(scope="module")
def setup():
    from sklearn.ensemble import ExtraTreesRegressor

    df = prepare(load_raw(), "28")
    model = ExtraTreesRegressor(n_estimators=30, random_state=0).fit(df[FEATURES], df["strength"])
    return df, model, load_materials()


def test_cost_and_co2_of_a_known_mix(setup):
    _, _, materials = setup
    mix = pd.DataFrame([[300, 0, 0, 180, 2, 1000, 800]], columns=MIX_COLS)
    cost, co2 = cost_and_co2(mix, materials)
    assert cost[0] == pytest.approx(300000 + 3600 + 50000 + 275000 + 332000)
    assert co2[0] == pytest.approx(279.3 + 0.3528 + 0.5 + 7.5 + 2.08)


def test_pareto_mixes_satisfy_every_constraint(setup):
    df, model, materials = setup
    problem = MixProblem(df, model, materials, target=35, margin=2)
    front, res = solve(problem, pop=40, generations=30, seed=0)
    assert len(front) > 5 and (front["f28"] >= 37 - 1e-9).all()
    assert (total_violation(problem.constraints(front, front["f28"].to_numpy())) <= 1e-9).all()
    volume = (front[MIX_COLS] / materials["density_kg_m3"]).sum(axis=1) + problem.air
    np.testing.assert_allclose(volume, 1.0)
    for c in MIX_COLS:
        assert front[c].between(df[c].min() - 1e-9, df[c].max() + 1e-9).all(), c
    water = problem.water_equivalent(front)
    assert water.between(problem.water_lo - 1e-6, problem.water_hi + 1e-6).all()
    # without superplasticiser a dry mix must be rejected
    assert problem.water_lo > 160 and problem.sp_water > 0
    picks = recommend(front)
    assert picks.loc[0, "cost_vnd"] == front["cost_vnd"].min()
    again, _ = solve(problem, pop=40, generations=30, seed=0)
    pd.testing.assert_frame_equal(front, again)


def test_mineral_admixtures_can_be_switched_off(setup):
    df, model, materials = setup
    front, _ = solve(MixProblem(df, model, materials, target=30, no_slag=True, no_fly_ash=True),
                     pop=40, generations=40, seed=0)
    assert len(front) and (front[["slag", "fly_ash"]] == 0).all().all()


def test_two_models_must_both_reach_the_target_and_agree(setup):
    from sklearn.ensemble import RandomForestRegressor

    df, model, materials = setup
    second = RandomForestRegressor(n_estimators=30, random_state=0).fit(df[FEATURES], df["strength"])
    front, history = solve(MixProblem(df, model, materials, target=35, second=second, max_gap=6),
                           pop=40, generations=30, seed=0, runs=2)
    p, q = model.predict(front[FEATURES]), second.predict(front[FEATURES])
    assert len(front) and (np.minimum(p, q) >= 35 - 1e-9).all() and (np.abs(p - q) <= 6 + 1e-9).all()
    assert sorted(history["run"].unique()) == [0, 1]
    # the merged set holds no solution that another one beats in every objective
    f = np.column_stack([front["cost_vnd"], front["co2_kg"], -front["f28"]])
    assert (non_dominated_sort(f, np.zeros(len(f))) == 0).all()


def test_known_points_enter_the_first_population():
    seen = []

    def problem(x):
        seen.append(x.copy())
        return x.copy(), np.zeros((len(x), 1))

    nsga2(problem, [0, 0], [1, 1], pop_size=8, generations=1, initial=[[0.25, 0.75], [2.0, -1.0]])
    np.testing.assert_allclose(seen[0][:2], [[0.25, 0.75], [1.0, 0.0]])


def test_quick_run_writes_outputs(tmp_path):
    main(["--target", "30", "--quick", "--pop", "40", "--generations", "20", "--runs", "2", "--out", str(tmp_path)])
    for name in ["summary.md", "pareto.csv", "recommended.csv", "history.csv", "pareto.png"]:
        assert (tmp_path / name).exists(), name
