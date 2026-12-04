"""Load, clean and split the UCI Concrete Compressive Strength dataset."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "concrete+compressive+strength" / "Concrete_Data.xls"

MIX_COLS = ["cement", "slag", "fly_ash", "water", "superplasticizer", "coarse_agg", "fine_agg"]
TARGET = "strength"
# The .xls headers are long descriptive strings; columns are renamed by position.
RAW_COLS = MIX_COLS + ["age", TARGET]


def load_raw(path: Path = DATA_PATH) -> pd.DataFrame:
    df = pd.read_excel(path)
    df.columns = RAW_COLS
    return df


def recipe_features(age_mode: str) -> list[str]:
    """Per-recipe input features. The paper used cement, water, fine/coarse aggregate
    and the w/c ratio; UCI adds slag, fly ash, superplasticizer, so the
    water-to-binder ratio is added as well."""
    cols = MIX_COLS + ["w_c", "w_b"]
    if age_mode == "all":
        cols = cols + ["log_age"]
    return cols


def prepare(df: pd.DataFrame, age_mode: str = "28") -> pd.DataFrame:
    """Filter by age, merge duplicate (mix, age) rows, add derived features.

    age_mode="28": paper setup (28-day strength only).
    age_mode="all": every age, with log(age) as an extra input.
    """
    if age_mode == "28":
        df = df[df["age"] == 28]
    elif age_mode != "all":
        raise ValueError(f"age_mode must be '28' or 'all', got {age_mode!r}")
    # Same mix tested at the same age several times -> one row with mean strength.
    df = df.groupby(MIX_COLS + ["age"], as_index=False)[TARGET].mean()
    df["w_c"] = df["water"] / df["cement"]
    df["w_b"] = df["water"] / (df["cement"] + df["slag"] + df["fly_ash"])
    df["log_age"] = np.log(df["age"])
    # One id per mix composition: used for leakage-free splitting and reference selection.
    df["mix_id"] = df.groupby(MIX_COLS).ngroup()
    return df.reset_index(drop=True)


def remove_univariate_outliers(df: pd.DataFrame, cols: list[str], k: float = 3.0) -> pd.DataFrame:
    """Drop rows where any variable lies more than k*IQR from its median.

    The paper drops ~1% of records as univariate outliers ("three times the median
    distance from the centre"); the exact rule is ambiguous, so a robust
    median/IQR rule is used. Variables with IQR == 0 are skipped.
    """
    keep = np.ones(len(df), dtype=bool)
    for c in cols:
        med = df[c].median()
        iqr = df[c].quantile(0.75) - df[c].quantile(0.25)
        if iqr > 0:
            keep &= (df[c] - med).abs().to_numpy() <= k * iqr
    return df[keep].reset_index(drop=True)


def split_by_mix(df: pd.DataFrame, seed: int, fracs=(0.6, 0.2, 0.2)):
    """Train / selection / test split on mix_id, so one mix never spans two subsets
    (matters for age_mode='all', where a mix appears at several ages)."""
    mixes = df["mix_id"].unique()
    rng = np.random.default_rng(seed)
    rng.shuffle(mixes)
    n_tr = int(round(fracs[0] * len(mixes)))
    n_sel = int(round(fracs[1] * len(mixes)))
    groups = np.split(mixes, [n_tr, n_tr + n_sel])
    return tuple(df[df["mix_id"].isin(g)].reset_index(drop=True) for g in groups)
