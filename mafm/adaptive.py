"""Adaptive input construction (MAFM21 idea).

The paper's network sees two reference recipes with their measured strength plus the
composition of the recipe to predict. UCI has no batch ids, so the two references for
a target are its nearest recipes (standardised feature space) taken from the
reference pool, which is always the training set, so selection/test strengths
never leak into the inputs. A reference never shares the target's mix_id.
"""
from __future__ import annotations

from itertools import combinations

import numpy as np
import pandas as pd

from .data import TARGET


class ReferenceFinder:
    def __init__(self, pool: pd.DataFrame, feature_cols: list[str]):
        self.pool = pool.reset_index(drop=True)
        self.cols = feature_cols
        x = self.pool[feature_cols].to_numpy(float)
        self.mean = x.mean(axis=0)
        self.std = x.std(axis=0)
        self.std[self.std == 0] = 1.0
        self.pool_z = (x - self.mean) / self.std
        self.pool_mix = self.pool["mix_id"].to_numpy()

    def nearest(self, targets: pd.DataFrame, k: int) -> np.ndarray:
        """Indices into the pool of the k nearest references for each target row."""
        z = (targets[self.cols].to_numpy(float) - self.mean) / self.std
        d = ((z[:, None, :] - self.pool_z[None, :, :]) ** 2).sum(-1)
        d[targets["mix_id"].to_numpy()[:, None] == self.pool_mix[None, :]] = np.inf
        idx = np.argsort(d, axis=1, kind="stable")[:, :k]
        if np.isinf(np.take_along_axis(d, idx, axis=1)).any():
            raise ValueError("reference pool too small for requested k")
        return idx


def adaptive_columns(feature_cols: list[str]) -> list[str]:
    ref = lambda r: [f"{c}_ref{r}" for c in feature_cols] + [f"{TARGET}_ref{r}"]
    return ref(1) + ref(2) + [f"{c}_target" for c in feature_cols]


def build_adaptive(targets: pd.DataFrame, finder: ReferenceFinder, k: int):
    """One row per (target, reference pair), pairs drawn from the k nearest references.

    k=2 gives exactly one pair (the paper's setup); k>2 augments the training set
    and lets predictions be averaged over several pairs. The nearer reference is
    always ref1. Returns (X, y, target_row) where target_row maps rows to targets.
    """
    idx = finder.nearest(targets, k)
    pool_x = finder.pool[finder.cols].to_numpy(float)
    pool_y = finder.pool[TARGET].to_numpy(float)
    tgt_x = targets[finder.cols].to_numpy(float)
    rows, owner = [], []
    for i in range(len(targets)):
        for a, b in combinations(range(k), 2):
            r1, r2 = idx[i, a], idx[i, b]
            rows.append(np.concatenate([pool_x[r1], [pool_y[r1]], pool_x[r2], [pool_y[r2]], tgt_x[i]]))
            owner.append(i)
    x = pd.DataFrame(np.array(rows), columns=adaptive_columns(finder.cols))
    owner = np.array(owner)
    return x, targets[TARGET].to_numpy(float)[owner], owner


def average_by_target(pred: np.ndarray, owner: np.ndarray, n_targets: int) -> np.ndarray:
    return np.bincount(owner, weights=pred, minlength=n_targets) / np.bincount(owner, minlength=n_targets)
