"""NSGA-II (Deb et al., IEEE Trans. Evolutionary Computation 6(2), 2002) for real variables.

All objectives are minimised. Constraints are given as values that are <= 0 when satisfied,
and are handled with Deb's constrained domination: a feasible solution beats an infeasible
one, two infeasible ones are ranked by total violation, two feasible ones by Pareto domination.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def total_violation(g: np.ndarray) -> np.ndarray:
    return np.maximum(g, 0.0).sum(axis=1)


def non_dominated_sort(f: np.ndarray, violation: np.ndarray) -> np.ndarray:
    """Front number (0 = best) of every row under constrained domination."""
    no_worse = (f[:, None, :] <= f[None, :, :]).all(axis=2)
    better = (f[:, None, :] < f[None, :, :]).any(axis=2)
    feasible = violation <= 0
    both = feasible[:, None] & feasible[None, :]
    neither = ~feasible[:, None] & ~feasible[None, :]
    dom = ((both & no_worse & better)
           | (feasible[:, None] & ~feasible[None, :])
           | (neither & (violation[:, None] < violation[None, :])))  # dom[i, j]: i dominates j
    count = dom.sum(axis=0)
    rank = np.full(len(f), -1)
    front, r = np.flatnonzero(count == 0), 0
    while front.size:
        rank[front] = r
        count -= dom[front].sum(axis=0)
        front, r = np.flatnonzero((count == 0) & (rank < 0)), r + 1
    return rank


def crowding_distance(f: np.ndarray) -> np.ndarray:
    """Crowding distance within one front; boundary points get infinity."""
    n, m = f.shape
    dist = np.zeros(n)
    for k in range(m):
        order = np.argsort(f[:, k], kind="stable")
        span = f[order[-1], k] - f[order[0], k]
        dist[order[[0, -1]]] = np.inf
        if span > 0 and n > 2:
            dist[order[1:-1]] += (f[order[2:], k] - f[order[:-2], k]) / span
    return dist


def _rank_and_crowd(f, violation):
    rank = non_dominated_sort(f, violation)
    crowd = np.zeros(len(f))
    for r in range(rank.max() + 1):
        idx = np.flatnonzero(rank == r)
        crowd[idx] = crowding_distance(f[idx])
    return rank, crowd


def _tournament(rank, crowd, n, rng):
    a, b = rng.integers(0, len(rank), (2, n))
    a_wins = (rank[a] < rank[b]) | ((rank[a] == rank[b]) & (crowd[a] >= crowd[b]))
    return np.where(a_wins, a, b)


def _sbx(p1, p2, lower, upper, eta, p_cross, rng):
    """Simulated binary crossover."""
    u = rng.random(p1.shape)
    beta = np.where(u <= 0.5, (2 * u) ** (1 / (eta + 1)), (2 * (1 - u)) ** (-1 / (eta + 1)))
    # whole pair crosses with probability p_cross, then each variable with probability 0.5
    active = (rng.random((len(p1), 1)) < p_cross) & (rng.random(p1.shape) < 0.5)
    beta = np.where(active, beta, 1.0)
    c1 = 0.5 * ((1 + beta) * p1 + (1 - beta) * p2)
    c2 = 0.5 * ((1 - beta) * p1 + (1 + beta) * p2)
    return np.clip(np.vstack([c1, c2]), lower, upper)


def _mutate(x, lower, upper, eta, p_mut, rng):
    """Polynomial mutation."""
    u = rng.random(x.shape)
    delta = np.where(u < 0.5, (2 * u) ** (1 / (eta + 1)) - 1, 1 - (2 * (1 - u)) ** (1 / (eta + 1)))
    delta = np.where(rng.random(x.shape) < p_mut, delta, 0.0)
    return np.clip(x + delta * (upper - lower), lower, upper)


@dataclass
class Result:
    x: np.ndarray          # final population
    f: np.ndarray          # objectives
    g: np.ndarray          # constraint values
    rank: np.ndarray
    history: list[dict]    # per generation: feasible count and best value of every objective

    @property
    def pareto(self) -> np.ndarray:
        """Indices of the feasible first front."""
        return np.flatnonzero((self.rank == 0) & (total_violation(self.g) <= 0))


def nsga2(evaluate, lower, upper, pop_size=100, generations=200, seed=0,
          eta_c=15.0, eta_m=20.0, p_cross=0.9, p_mut=None, initial=None) -> Result:
    """evaluate(x[n, d]) -> (f[n, m], g[n, k]). pop_size must be even.

    initial: optional known good points that replace part of the random first population.
    """
    if pop_size % 2:
        raise ValueError("pop_size must be even")
    lower, upper = np.asarray(lower, float), np.asarray(upper, float)
    rng = np.random.default_rng(seed)
    p_mut = 1 / len(lower) if p_mut is None else p_mut
    x = lower + rng.random((pop_size, len(lower))) * (upper - lower)
    if initial is not None:
        start = np.clip(np.asarray(initial, float)[:pop_size], lower, upper)
        x[:len(start)] = start
    f, g = evaluate(x)
    rank, crowd = _rank_and_crowd(f, total_violation(g))
    history = []
    for gen in range(generations):
        parents = x[_tournament(rank, crowd, pop_size, rng)]
        half = pop_size // 2
        children = _sbx(parents[:half], parents[half:], lower, upper, eta_c, p_cross, rng)
        children = _mutate(children, lower, upper, eta_m, p_mut, rng)
        cf, cg = evaluate(children)
        x, f, g = np.vstack([x, children]), np.vstack([f, cf]), np.vstack([g, cg])
        # elitist survival: best fronts first, the last one trimmed by crowding distance
        rank, crowd = _rank_and_crowd(f, total_violation(g))
        keep = np.lexsort((-crowd, rank))[:pop_size]
        x, f, g = x[keep], f[keep], g[keep]
        rank, crowd = _rank_and_crowd(f, total_violation(g))
        ok = total_violation(g) <= 0
        best = f[ok].min(axis=0) if ok.any() else np.full(f.shape[1], np.nan)
        history.append({"generation": gen + 1, "feasible": int(ok.sum()),
                        **{f"best_f{k}": float(v) for k, v in enumerate(best)}})
    return Result(x, f, g, rank, history)
