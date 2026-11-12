"""Kernel ridge regression for individual battery metal recovery targets."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from numpy.typing import NDArray
from scipy.stats import loguniform
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.impute import SimpleImputer
from sklearn.kernel_ridge import KernelRidge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


# Allow only documented inputs available before leaching. Use one unit per input.
NUMERIC_FEATURES = frozenset({
    "temperature_C", "reaction_time_min", "acid_concentration_mol_L",
    "h2o2_concentration_vol_pct", "solid_to_liquid_ratio_g_L",
    "inputNi", "inputMn", "inputCo",
    "Lithium content(%)", "Cobalt content(%)", "Manganese content(%)",
    "Nickel content(%)",
})
CATEGORICAL_FEATURES = frozenset({
    "battery_chemistry", "leachant_category", "acid_name", "canonical_smiles",
})
METALS = ("Li", "Co", "Ni", "Mn")
PAPER_01_TARGETS = frozenset(f"recovery_{metal}_pct" for metal in METALS)
PAPER_18_TARGET = "metal_recovery_pct"

KRR_PARAM_SPACE = [
    {
        "model__regressor__kernel": ["rbf", "laplacian"],
        "model__regressor__alpha": loguniform(1e-4, 1e1),
        "model__regressor__gamma": loguniform(1e-4, 1e0),
    },
    {
        "model__regressor__kernel": ["linear"],
        "model__regressor__alpha": loguniform(1e-4, 1e1),
        "model__regressor__gamma": [None],
    },
]


def build_krr_pipeline(
    numeric_cols: Sequence[str], categorical_cols: Sequence[str]
) -> Pipeline:
    """Build an unfitted pipeline for documented pre-leach predictors."""
    numeric_cols = list(numeric_cols)
    categorical_cols = list(categorical_cols)
    columns = numeric_cols + categorical_cols
    if not columns or len(set(columns)) != len(columns):
        raise ValueError("Provide at least one feature and list each feature once.")
    unsupported = (set(numeric_cols) - NUMERIC_FEATURES) | (
        set(categorical_cols) - CATEGORICAL_FEATURES
    )
    if unsupported:
        raise ValueError(f"Unsupported or incorrectly typed features: {sorted(unsupported)}")

    numeric = Pipeline([
        ("impute", SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True)),
        ("scale", StandardScaler()),
    ])
    categorical = Pipeline([
        ("impute", SimpleImputer(strategy="most_frequent")),
        ("encode", OneHotEncoder(handle_unknown="ignore")),
    ])
    preprocess = ColumnTransformer([
        ("numeric", numeric, numeric_cols),
        ("categorical", categorical, categorical_cols),
    ])
    model = TransformedTargetRegressor(
        regressor=KernelRidge(kernel="rbf", alpha=1.0, gamma=None),
        transformer=StandardScaler(),
    )
    return Pipeline([("preprocess", preprocess), ("model", model)])


def train_krr(df: pd.DataFrame, target_col: str, feature_cols: Sequence[str]) -> Pipeline:
    """Fit on one metal from one non-imputed cleaned dataset.

    Use a single Paper 01 recovery column or filter Paper 18 to one metal.
    KRR memory grows O(n^2) with rows, which matters for the larger Paper 18 data.
    """
    if target_col not in PAPER_01_TARGETS and target_col != PAPER_18_TARGET:
        raise ValueError("Select a documented recovery percentage target.")
    if target_col == PAPER_18_TARGET and PAPER_01_TARGETS.intersection(df.columns):
        raise ValueError("Keep the Paper 01 and Paper 18 datasets separate.")
    if target_col in PAPER_01_TARGETS and PAPER_18_TARGET in df:
        raise ValueError("Keep the Paper 01 and Paper 18 datasets separate.")
    if "source_paper_id" in df and df["source_paper_id"].nunique() > 1:
        raise ValueError("Provide training rows from a single source dataset.")
    if target_col == PAPER_18_TARGET:
        metals = df["target_metal"]
        if metals.isna().any() or len(metals.unique()) != 1 or not metals.isin(METALS).all():
            raise ValueError("Filter Paper 18 to one of Li, Co, Ni, or Mn before fitting.")

    features = list(feature_cols)
    numeric_cols = [column for column in features if column not in CATEGORICAL_FEATURES]
    categorical_cols = [column for column in features if column in CATEGORICAL_FEATURES]
    pipeline = build_krr_pipeline(numeric_cols, categorical_cols)
    y = pd.to_numeric(df[target_col], errors="raise").to_numpy(dtype=float, na_value=np.nan)
    if not y.size or not np.isfinite(y).all() or np.any((y < 0) | (y > 100)):
        raise ValueError("Training targets must be finite recovery percentages in [0, 100].")
    if y.max() <= 1:
        raise ValueError("Targets look like 0–1 fractions. Verify the source percentage scale.")
    return pipeline.fit(df.loc[:, features], y)


def predict_krr(pipeline: Pipeline, df: pd.DataFrame) -> NDArray[np.float64]:
    """Predict recovery percentages and clip them to the physical range."""
    return np.clip(np.asarray(pipeline.predict(df), dtype=np.float64), 0.0, 100.0)


def save_krr(pipeline: Pipeline, path: str | Path) -> None:
    """Save a pipeline to a joblib file."""
    joblib.dump(pipeline, path)


def load_krr(path: str | Path) -> Pipeline:
    """Load a pipeline from a trusted joblib file."""
    return joblib.load(path)
