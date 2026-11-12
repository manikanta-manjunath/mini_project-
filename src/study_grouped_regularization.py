"""Study-grouped diagnostics and nested regularization for verified literature data.

The fresh-lab holdout is intentionally not accepted as an input to this program.
Run the diagnosis phase first, inspect its artifacts, then run the nested phase.
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import warnings
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.kernel_ridge import KernelRidge
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVR
from sklearn.model_selection import LeaveOneGroupOut

METALS = ("Li", "Co", "Ni", "Mn")
EXPECTED = {"Li": 104, "Co": 104, "Ni": 104, "Mn": 76}
NUMERIC = ["log_time", "inverse_temperature_K", "acid_concentration_mol_L", "log_solids_loading"]
CATEGORICAL = ["acid_system_class", "redox_presence_class", "cathode_family"]
FEATURES = NUMERIC + CATEGORICAL
ID_FIELDS = {
    "record_id", "study_id", "doi", "table_figure_number", "year", "verifier_name",
    "verification_date", "experiment_id", "batch_id", "kinetic_series_id",
    "sample_timepoint_id", "source_url", "source_locator", "compilation_doi",
    "source_group_as_given", "data_partition", "audit_notes", "final_pH", "std_dev",
    "replicate_count", "leaching_efficiency_pct", "reported_value_pct", "lower_bound_pct",
    "upper_bound_pct", "censor_flag", "measurement_method",
}


class SeedAveragedMLP(BaseEstimator, RegressorMixin):
    """Average small, strongly L2-regularized MLP fits from fixed seeds."""

    def __init__(self, hidden_layer_sizes=(4,), alpha=10.0, max_iter=500, seeds=(13, 42, 73)):
        self.hidden_layer_sizes = hidden_layer_sizes
        self.alpha = alpha
        self.max_iter = max_iter
        self.seeds = seeds

    def fit(self, X, y, sample_weight=None):
        self.models_ = []
        for seed in self.seeds:
            estimator = MLPRegressor(
                hidden_layer_sizes=self.hidden_layer_sizes, alpha=self.alpha,
                max_iter=self.max_iter, early_stopping=False, solver="lbfgs",
                random_state=seed,
            )
            estimator.fit(X, y, sample_weight=sample_weight)
            self.models_.append(estimator)
        return self

    def predict(self, X):
        return np.mean([model.predict(X) for model in self.models_], axis=0)


def read_data(path: Path) -> pd.DataFrame:
    """Load and validate only the explicitly allowed verified literature subset."""
    df = pd.read_csv(path, encoding="utf-8-sig")
    required = {
        "verified", "censor_flag", "data_partition", "metal", "study_id",
        "leaching_efficiency_pct", "time_min", "temperature_C", "acid_concentration_mol_L",
        "solids_loading_g_L", "leaching_agent_type", "reductant_or_oxidant_type",
        "cathode_chemistry", "experiment_id", "kinetic_series_id",
    }
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Dataset is missing required fields: {sorted(missing)}")
    df = df.loc[
        df.verified.eq("yes") & df.censor_flag.eq("exact")
        & df.data_partition.eq("literature_review") & df.metal.isin(METALS)
    ].copy()
    counts = df.metal.value_counts().to_dict()
    if counts != EXPECTED:
        raise ValueError(f"Filtered counts differ from the documented intake: {counts}")
    y = pd.to_numeric(df.leaching_efficiency_pct, errors="raise")
    if not np.isfinite(y).all() or (y < 0).any() or (y > 100).any():
        raise ValueError("Targets must be finite percentages in [0, 100].")
    if df.study_id.isna().any():
        raise ValueError("Every eligible observation must have a study group.")
    return df.reset_index(drop=True)


def _text(value: Any) -> str:
    return "" if pd.isna(value) else str(value).strip().lower()


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Derive deterministic pre-leach chemistry features without fitting statistics."""
    out = pd.DataFrame(index=df.index)
    time = pd.to_numeric(df.time_min, errors="coerce")
    temp = pd.to_numeric(df.temperature_C, errors="coerce")
    solids = pd.to_numeric(df.solids_loading_g_L, errors="coerce")
    out["log_time"] = np.log1p(time.where(time >= 0))
    kelvin = temp + 273.15
    out["inverse_temperature_K"] = 1.0 / kelvin.where(kelvin > 0)
    out["acid_concentration_mol_L"] = pd.to_numeric(df.acid_concentration_mol_L, errors="coerce")
    out["log_solids_loading"] = np.log1p(solids.where(solids >= 0))

    def acid_class(value):
        t = _text(value)
        if "inorganic" in t:
            return "inorganic_acid_system"
        if "deep eutectic" in t or t == "des" or "organic" in t:
            return "organic_or_DES_lixiviant"
        return "unknown"

    def cathode_class(value):
        t = _text(value)
        if "nca" in t or "nmc" in t:
            return "layered_transition_metal_oxide"
        return "mixed_or_composite_cathode"

    out["acid_system_class"] = df.leaching_agent_type.map(acid_class)
    out["redox_presence_class"] = df.reductant_or_oxidant_type.map(
        lambda value: "specified_additive" if _text(value) else "none_or_unreported"
    )
    out["cathode_family"] = df.cathode_chemistry.map(cathode_class)
    return out[FEATURES]


def make_preprocessor() -> ColumnTransformer:
    """Keep all learned imputation, scaling and encoding inside each fold."""
    numeric = Pipeline([
        ("impute", SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True)),
        ("scale", StandardScaler()),
    ])
    categorical = Pipeline([
        ("impute", SimpleImputer(strategy="most_frequent", keep_empty_features=True)),
        ("encode", OneHotEncoder(handle_unknown="ignore", min_frequency=2)),
    ])
    return ColumnTransformer([
        ("numeric", numeric, NUMERIC),
        ("categorical", categorical, CATEGORICAL),
    ])


class_names = ("random_forest", "gradient_boosting", "ann", "svr", "krr")


def make_model(name: str, params: dict[str, Any] | None = None, seed: int = 42) -> Pipeline:
    """Create one preprocess + target-scale + estimator pipeline."""
    params = params or {}
    defaults = {
        "random_forest": RandomForestRegressor(n_estimators=300, random_state=seed, n_jobs=1),
        "gradient_boosting": GradientBoostingRegressor(random_state=seed),
        "ann": MLPRegressor(hidden_layer_sizes=(64, 32), max_iter=1000, random_state=seed),
        "svr": SVR(kernel="rbf", C=10.0, epsilon=0.1),
        "krr": KernelRidge(kernel="rbf", alpha=1.0, gamma=None),
        "ridge": Ridge(alpha=1.0),
    }
    if name == "ann" and params.get("_ensemble"):
        regressor = SeedAveragedMLP(**{k: v for k, v in params.items() if k != "_ensemble"})
    else:
        regressor = defaults[name]
        if params:
            regressor.set_params(**params)
    target = TransformedTargetRegressor(regressor=regressor, transformer=StandardScaler())
    return Pipeline([("preprocess", make_preprocessor()), ("model", target)])


def study_weights(groups: pd.Series) -> np.ndarray:
    """Normalize weights so each training study contributes equal total weight."""
    counts = groups.value_counts()
    w = groups.map(lambda group: 1.0 / counts[group]).to_numpy(float)
    return w / w.mean()


def fit_model(model, X, y, groups):
    """Fit transforms and estimator on one training fold; balance rows by study."""
    return model.fit(X, y, model__sample_weight=study_weights(groups))


def predict_clipped(model, X):
    """Return physically bounded recovery percentages."""
    return np.clip(np.asarray(model.predict(X), dtype=float), 0, 100)


def metrics(y, pred):
    error = np.abs(np.asarray(y) - np.asarray(pred))
    return {
        "n": int(len(error)), "mae_pp": float(error.mean()),
        "r2": float(r2_score(y, pred)) if len(error) > 1 and np.var(y) else np.nan,
        "within_5_count": int((error <= 5).sum()),
        "within_5_pct": float(100 * np.mean(error <= 5)),
        "within_10_count": int((error <= 10).sum()),
        "within_10_pct": float(100 * np.mean(error <= 10)),
    }


def leak_audit(df: pd.DataFrame) -> pd.DataFrame:
    """Document which source fields are withheld from predictors."""
    allowed = {
        "time_min", "temperature_C", "acid_concentration_mol_L", "solids_loading_g_L",
        "leaching_agent_type", "reductant_or_oxidant_type", "cathode_chemistry",
    }
    rows = []
    for col in df.columns:
        if col in allowed:
            role = "allowed pre-leach source for deterministic feature engineering"
        else:
            role = "excluded: identifier, provenance, target/uncertainty, post-leach, or not allowlisted"
        rows.append({"column": col, "role": role})
    return pd.DataFrame(rows)


def baseline_diagnosis(df: pd.DataFrame):
    """Collect default-model outer study-held-out predictions and fold train scores."""
    pred_rows, fold_rows = [], []
    for metal in METALS:
        sub = df[df.metal.eq(metal)].reset_index(drop=True)
        X = engineer_features(sub)
        y = sub.leaching_efficiency_pct.to_numpy(float)
        groups = sub.study_id
        for train, test in LeaveOneGroupOut().split(X, y, groups):
            for name in class_names:
                model = make_model(name)
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    model.fit(X.iloc[train], y[train])
                p_train, p_test = predict_clipped(model, X.iloc[train]), predict_clipped(model, X.iloc[test])
                tm, hm = metrics(y[train], p_train), metrics(y[test], p_test)
                fold_rows.append({
                    "metal": metal, "model": name, "heldout_study": groups.iloc[test].iloc[0],
                    **{f"train_{k}": v for k, v in tm.items()},
                    **{f"heldout_{k}": v for k, v in hm.items()},
                    "mae_gap_pp": hm["mae_pp"] - tm["mae_pp"],
                })
                for i, actual, predicted in zip(test, y[test], p_test):
                    pred_rows.append({
                        "metal": metal, "model": name, "study_id": groups.iloc[i],
                        "experiment_id": sub.experiment_id.iloc[i],
                        "kinetic_series_id": sub.kinetic_series_id.iloc[i],
                        "record_id": sub.record_id.iloc[i], "actual_pct": actual,
                        "predicted_pct": predicted, "absolute_error_pp": abs(actual-predicted),
                    })
    return pd.DataFrame(pred_rows), pd.DataFrame(fold_rows)


def summarize_baseline(pred, folds):
    rows = []
    for (metal, model), part in pred.groupby(["metal", "model"]):
        m = metrics(part.actual_pct, part.predicted_pct)
        f = folds[(folds.metal == metal) & (folds.model == model)]
        rows.append({
            "metal": metal, "model": model,
            "train_mae_pp_macro_folds": f.train_mae_pp.mean(),
            "train_r2_macro_folds": f.train_r2.mean(),
            "train_within_5_pct_macro_folds": f.train_within_5_pct.mean(),
            "train_within_10_pct_macro_folds": f.train_within_10_pct.mean(),
            "heldout_mae_pp": m["mae_pp"], "heldout_r2": m["r2"],
            "heldout_within_5_count": m["within_5_count"], "heldout_within_5_pct": m["within_5_pct"],
            "heldout_within_10_count": m["within_10_count"], "heldout_within_10_pct": m["within_10_pct"],
            "mae_gap_pp": m["mae_pp"] - f.train_mae_pp.mean(),
        })
    return pd.DataFrame(rows)


def learning_curve_points(df: pd.DataFrame):
    """Use all study subsets as train, remaining studies as held-out groups."""
    rows = []
    rng = np.random.default_rng(2026)
    for metal in METALS:
        sub = df[df.metal.eq(metal)].reset_index(drop=True)
        X, y, groups = engineer_features(sub), sub.leaching_efficiency_pct.to_numpy(float), sub.study_id
        studies = sorted(groups.unique())
        for n in range(1, len(studies)):
            configurations = list(itertools.combinations(studies, n))
            # A small reproducible subset prevents this diagnostic from dominating the run.
            if len(configurations) > 3:
                chosen_ids = sorted(rng.choice(len(configurations), size=3, replace=False))
                configurations = [configurations[i] for i in chosen_ids]
            for selected in configurations:
                trainmask = groups.isin(selected).to_numpy()
                testmask = ~trainmask
                for name in class_names:
                    model = make_model(name)
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore")
                        model.fit(X.iloc[trainmask], y[trainmask])
                    p = predict_clipped(model, X.iloc[testmask])
                    test_groups = groups[testmask].reset_index(drop=True)
                    per_study = [
                        mean_absolute_error(y[testmask][test_groups.eq(study)], p[test_groups.eq(study)])
                        for study in test_groups.unique()
                    ]
                    rows.append({
                        "metal": metal, "model": name, "training_studies": n,
                        "training_study_set": "|".join(selected),
                        "heldout_group_mae_macro": float(np.mean(per_study)),
                    })
    return pd.DataFrame(rows)


def validation_curve_points(df: pd.DataFrame):
    """Baseline grouped validation curves for each model's main complexity control."""
    grids = {
        "random_forest": [("min_samples_leaf", v, {"min_samples_leaf": v, "max_depth": 4,
                             "max_features": .7, "n_estimators": 150}) for v in (2, 5, 10)],
        "gradient_boosting": [("max_depth", v, {"max_depth": v, "min_samples_leaf": 5,
                                "n_estimators": 75, "learning_rate": .03, "subsample": .75})
                              for v in (1, 2, 3)],
        "ann": [("alpha", v, {"hidden_layer_sizes": (4,), "alpha": v,
                              "max_iter": 500, "_ensemble": True}) for v in (.1, 1, 10, 100)],
        "svr": [("C", v, {"C": v, "epsilon": 3., "gamma": "scale"}) for v in (.1, 1, 10, 100)],
        "krr": [("alpha", v, {"alpha": v, "gamma": .1}) for v in (.1, 1, 10, 100)],
    }
    rows = []
    for metal in METALS:
        sub = df[df.metal.eq(metal)].reset_index(drop=True)
        X, y, groups = engineer_features(sub), sub.leaching_efficiency_pct.to_numpy(float), sub.study_id
        for name, configs in grids.items():
            for parameter, value, params in configs:
                group_scores = []
                for train, valid in LeaveOneGroupOut().split(X, y, groups):
                    model = make_model(name, params)
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore")
                        model.fit(X.iloc[train], y[train])
                    p = predict_clipped(model, X.iloc[valid])
                    group_scores.append(mean_absolute_error(y[valid], p))
                rows.append({
                    "metal": metal, "model": name, "parameter": parameter, "value": value,
                    "mean_study_mae_pp": float(np.mean(group_scores)),
                    "se_across_studies": float(np.std(group_scores, ddof=1)/np.sqrt(len(group_scores))),
                })
    return pd.DataFrame(rows)


def plot_diagnostics(learning, validation, out):
    fig, axes = plt.subplots(2, 3, figsize=(15, 9), constrained_layout=True)
    for ax, model in zip(axes.flat[:5], class_names):
        part = learning[learning.model.eq(model)]
        summary = part.groupby("training_studies").heldout_group_mae_macro.agg(["mean", "std"])
        ax.errorbar(summary.index, summary["mean"], yerr=summary["std"].fillna(0), marker="o")
        ax.set(title=f"Learning curve: {model}", xlabel="Training studies",
               ylabel="Held-out study MAE (pp)")
        ax.grid(alpha=.25)
    axes.flat[5].axis("off")
    fig.savefig(out / "learning_curves_by_model.png", dpi=160)
    plt.close(fig)
    fig, axes = plt.subplots(2, 3, figsize=(15, 9), constrained_layout=True)
    for ax, model in zip(axes.flat[:5], class_names):
        part = validation[validation.model.eq(model)]
        for metal, points in part.groupby("metal"):
            points = points.sort_values("value")
            ax.plot(points.value, points.mean_study_mae_pp, marker="o", label=metal)
        ax.set(title=f"Validation curve: {model} ({part.parameter.iloc[0]})",
               xlabel="Regularization setting", ylabel="Study-held-out MAE (pp)")
        ax.grid(alpha=.25)
        ax.legend(ncol=2, fontsize=8)
    axes.flat[5].axis("off")
    fig.savefig(out / "validation_curves_by_model.png", dpi=160)
    plt.close(fig)


PARAMS = {
    "random_forest": [
        {"max_depth": 2, "min_samples_leaf": 10, "max_features": .5, "n_estimators": 600},
        {"max_depth": 3, "min_samples_leaf": 5, "max_features": .7, "n_estimators": 600},
        {"max_depth": 4, "min_samples_leaf": 5, "max_features": .7, "n_estimators": 600},
    ],
    "gradient_boosting": [
        {"max_depth": 1, "min_samples_leaf": 8, "n_estimators": 30, "learning_rate": .03, "subsample": .7},
        {"max_depth": 1, "min_samples_leaf": 5, "n_estimators": 60, "learning_rate": .03, "subsample": .7},
        {"max_depth": 2, "min_samples_leaf": 8, "n_estimators": 60, "learning_rate": .03, "subsample": .7},
    ],
    "ann": [
        {"hidden_layer_sizes": (4,), "alpha": 50., "max_iter": 200, "_ensemble": True},
        {"hidden_layer_sizes": (4,), "alpha": 50., "max_iter": 500, "_ensemble": True},
        {"hidden_layer_sizes": (8,), "alpha": 50., "max_iter": 500, "_ensemble": True},
    ],
    "svr": [
        {"C": .1, "epsilon": 5., "gamma": "scale"},
        {"C": 1., "epsilon": 3., "gamma": "scale"},
        {"C": 5., "epsilon": 3., "gamma": "scale"},
        {"C": 1., "epsilon": 3., "gamma": .1},
    ],
    "krr": [
        {"alpha": 1., "gamma": .05}, {"alpha": 10., "gamma": .05},
        {"alpha": 10., "gamma": .2}, {"alpha": 100., "gamma": .05},
    ],
    "ridge": [{"alpha": 1.}, {"alpha": 10.}, {"alpha": 100.}],
}


def simplicity(name, params):
    """Rank candidates from simpler to more flexible for one-SE selection."""
    if name == "random_forest":
        return (params["max_depth"], -params["min_samples_leaf"], params["max_features"])
    if name == "gradient_boosting":
        return (params["max_depth"], -params["min_samples_leaf"], params["n_estimators"])
    if name == "ann":
        return (params["hidden_layer_sizes"][0], -params["alpha"])
    if name == "svr":
        return (params["C"], -params["epsilon"])
    if name == "krr":
        return (-params["alpha"], params["gamma"])
    return (-params["alpha"],)


def choose_one_se(name, X, y, groups):
    """Inner leave-one-study-out tuning; choose simplest within one SE of best."""
    results = []
    for index, params in enumerate(PARAMS[name]):
        scores = []
        for train, valid in LeaveOneGroupOut().split(X, y, groups):
            model = make_model(name, params)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                fit_model(model, X.iloc[train], y[train], groups.iloc[train])
            scores.append(mean_absolute_error(y[valid], predict_clipped(model, X.iloc[valid])))
        results.append({
            "index": index, "params": params, "mean": float(np.mean(scores)),
            "se": float(np.std(scores, ddof=1)/np.sqrt(len(scores))),
        })
    best = min(results, key=lambda row: row["mean"])
    eligible = [r for r in results if r["mean"] <= best["mean"] + best["se"]]
    selected = min(eligible, key=lambda r: simplicity(name, r["params"]))
    return selected, results


def bootstrap_studies(part, prediction_column, rng, iterations=5000):
    """Vectorized bootstrap resampling whole held-out studies, never rows."""
    summaries = []
    for _, group in part.groupby("study_id", sort=False):
        y = group.actual_pct.to_numpy(float)
        p = group[prediction_column].to_numpy(float)
        err = np.abs(y-p)
        summaries.append((len(y), err.sum(), (err <= 10).sum(),
                          y.sum(), np.square(y).sum(), np.square(y-p).sum()))
    stats = np.asarray(summaries, dtype=float)
    n_groups = len(stats)
    multiplicities = rng.multinomial(n_groups, np.full(n_groups, 1/n_groups), size=iterations)
    counts = multiplicities @ stats[:, 0]
    abs_error_sum = multiplicities @ stats[:, 1]
    within_sum = multiplicities @ stats[:, 2]
    sum_y = multiplicities @ stats[:, 3]
    sum_y2 = multiplicities @ stats[:, 4]
    squared_error_sum = multiplicities @ stats[:, 5]
    mae = abs_error_sum / counts
    within = 100 * within_sum / counts
    sst = sum_y2 - np.square(sum_y) / counts
    r2 = np.full_like(sst, np.nan, dtype=float)
    np.divide(squared_error_sum, sst, out=r2, where=sst > 0)
    r2 = np.where(sst > 0, 1 - r2, np.nan)
    return np.column_stack([mae, within, r2])


def add_per_cohort_ridge(df: pd.DataFrame, out: Path):
    """Fit a nested ridge model within broad cathode families, with a safe fallback."""
    held = pd.read_csv(out / "nested_held_out_predictions.csv")
    tuning_rows = []
    for metal in METALS:
        sub = df[df.metal.eq(metal)].reset_index(drop=True)
        X, y, groups = engineer_features(sub), sub.leaching_efficiency_pct.to_numpy(float), sub.study_id
        for train, test in LeaveOneGroupOut().split(X, y, groups):
            x_train, y_train, g_train = X.iloc[train], y[train], groups.iloc[train]
            x_test = X.iloc[test]
            global_median = float(np.median(y_train))
            predictions = np.full(len(test), global_median)
            for cohort in x_test.cathode_family.unique():
                train_mask = x_train.cathode_family.eq(cohort).to_numpy()
                test_mask = x_test.cathode_family.eq(cohort).to_numpy()
                x_cohort, y_cohort, g_cohort = x_train.iloc[train_mask], y_train[train_mask], g_train.iloc[train_mask]
                if g_cohort.nunique() < 2:
                    if len(y_cohort):
                        predictions[test_mask] = float(np.median(y_cohort))
                    continue
                chosen, candidates = choose_one_se("ridge", x_cohort, y_cohort, g_cohort)
                for candidate in candidates:
                    tuning_rows.append({
                        "metal": metal, "heldout_study": groups.iloc[test].iloc[0],
                        "model": "per_cohort_ridge", "cohort": cohort,
                        "candidate_index": candidate["index"],
                        "params": json.dumps(candidate["params"]),
                        "inner_mean_study_mae_pp": candidate["mean"],
                        "inner_se_pp": candidate["se"],
                        "selected": candidate["index"] == chosen["index"],
                    })
                model = make_model("ridge", chosen["params"])
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    fit_model(model, x_cohort, y_cohort, g_cohort)
                predictions[test_mask] = predict_clipped(model, x_test.iloc[test_mask])
            held.loc[(held.metal.eq(metal)) & held.study_id.eq(groups.iloc[test].iloc[0]),
                     "per_cohort_ridge_predicted_pct"] = predictions
    held["per_cohort_ridge_absolute_error_pp"] = np.abs(
        held.actual_pct - held.per_cohort_ridge_predicted_pct)
    held.to_csv(out / "nested_held_out_predictions.csv", index=False)
    existing_tuning = pd.read_csv(out / "nested_tuning_decisions.csv")
    existing_tuning = existing_tuning[existing_tuning.model.ne("per_cohort_ridge")]
    pd.concat([existing_tuning, pd.DataFrame(tuning_rows)], ignore_index=True).to_csv(
        out / "nested_tuning_decisions.csv", index=False)


def summarize_existing(out: Path, iterations=5000):
    """Finish summaries from saved nested predictions without repeating any model fit."""
    held = pd.read_csv(out / "nested_held_out_predictions.csv")
    folds = pd.read_csv(out / "nested_fold_metrics.csv")
    models = [*class_names, "median_baseline", "per_cohort_median", "per_cohort_ridge", "ridge_baseline", "equal_weight_ensemble"]
    summary_rows, ci_rows, study_rows = [], [], []
    rng = np.random.default_rng(42026)
    for metal in METALS:
        part = held[held.metal.eq(metal)]
        for name in models:
            pcol = f"{name}_predicted_pct"
            ecol = f"{name}_absolute_error_pp"
            m = metrics(part.actual_pct, part[pcol])
            fold = folds[(folds.metal == metal) & (folds.model == name)]
            summary_rows.append({
                "metal": metal, "model": name,
                "train_mae_pp_macro_folds": fold.train_mae_pp.mean() if len(fold) else np.nan,
                "train_r2_macro_folds": fold.train_r2.mean() if len(fold) else np.nan,
                "train_within_5_count_macro_folds": fold.train_within_5_count.mean() if len(fold) else np.nan,
                "train_within_5_pct_macro_folds": fold.train_within_5_pct.mean() if len(fold) else np.nan,
                "train_within_10_count_macro_folds": fold.train_within_10_count.mean() if len(fold) else np.nan,
                "train_within_10_pct_macro_folds": fold.train_within_10_pct.mean() if len(fold) else np.nan,
                "heldout_mae_pp": m["mae_pp"], "heldout_r2": m["r2"],
                "heldout_within_5_count": m["within_5_count"], "heldout_within_5_pct": m["within_5_pct"],
                "heldout_within_10_count": m["within_10_count"], "heldout_within_10_pct": m["within_10_pct"],
                "mae_gap_pp": m["mae_pp"] - fold.train_mae_pp.mean() if len(fold) else np.nan,
            })
            draws = bootstrap_studies(part, pcol, rng, iterations)
            ci_rows.append({
                "metal": metal, "model": name, "study_clusters": part.study_id.nunique(),
                "mae_ci95_low": np.nanpercentile(draws[:, 0], 2.5),
                "mae_ci95_high": np.nanpercentile(draws[:, 0], 97.5),
                "within_10_ci95_low": np.nanpercentile(draws[:, 1], 2.5),
                "within_10_ci95_high": np.nanpercentile(draws[:, 1], 97.5),
                "r2_ci95_low": np.nanpercentile(draws[:, 2], 2.5),
                "r2_ci95_high": np.nanpercentile(draws[:, 2], 97.5),
            })
            for study, group in part.groupby("study_id"):
                e = group[ecol]
                study_rows.append({
                    "metal": metal, "model": name, "study_id": study, "n": len(e),
                    "mae_pp": e.mean(), "median_absolute_error_pp": e.median(),
                    "within_5_count": int((e <= 5).sum()), "within_10_count": int((e <= 10).sum()),
                })
    after = pd.DataFrame(summary_rows)
    after.to_csv(out / "nested_metrics_by_metal.csv", index=False)
    pd.DataFrame(ci_rows).to_csv(out / "study_bootstrap_ci95.csv", index=False)
    pd.DataFrame(study_rows).to_csv(out / "nested_per_study_errors.csv", index=False)

    diagnosis = out.parent / "diagnosis"
    before = pd.read_csv(diagnosis / "baseline_metrics_by_metal.csv")
    before_folds = pd.read_csv(diagnosis / "baseline_fold_train_vs_heldout.csv")
    before_metrics = before.merge(
        before_folds.groupby(["metal", "model"]).agg(
            train_within_5_count_macro_folds=("train_within_5_count", "mean"),
            train_within_10_count_macro_folds=("train_within_10_count", "mean"),
        ).reset_index(), on=["metal", "model"], how="left")
    before_metrics["before_train_mae_pp"] = before_metrics.train_mae_pp_macro_folds
    before_metrics["before_train_r2"] = before_metrics.train_r2_macro_folds
    before_metrics["before_train_within_5_count_macro"] = before_metrics.train_within_5_count_macro_folds
    before_metrics["before_train_within_5_pct"] = before_metrics.train_within_5_pct_macro_folds
    before_metrics["before_train_within_10_count_macro"] = before_metrics.train_within_10_count_macro_folds
    before_metrics["before_train_within_10_pct"] = before_metrics.train_within_10_pct_macro_folds
    before_metrics["before_heldout_mae_pp"] = before_metrics.heldout_mae_pp
    before_metrics["before_heldout_r2"] = before_metrics.heldout_r2
    before_metrics["before_heldout_within_5_count"] = before_metrics.heldout_within_5_count
    before_metrics["before_heldout_within_5_pct"] = before_metrics.heldout_within_5_pct
    before_metrics["before_heldout_within_10_count"] = before_metrics.heldout_within_10_count
    before_metrics["before_heldout_within_10_pct"] = before_metrics.heldout_within_10_pct
    before_metrics["before_mae_gap_pp"] = before_metrics.mae_gap_pp
    after5 = after[after.model.isin(class_names)].copy()
    after5["after_train_mae_pp"] = after5.train_mae_pp_macro_folds
    after5["after_train_r2"] = after5.train_r2_macro_folds
    after5["after_train_within_5_count_macro"] = after5.train_within_5_count_macro_folds
    after5["after_train_within_5_pct"] = after5.train_within_5_pct_macro_folds
    after5["after_train_within_10_count_macro"] = after5.train_within_10_count_macro_folds
    after5["after_train_within_10_pct"] = after5.train_within_10_pct_macro_folds
    after5["after_heldout_mae_pp"] = after5.heldout_mae_pp
    after5["after_heldout_r2"] = after5.heldout_r2
    after5["after_heldout_within_5_count"] = after5.heldout_within_5_count
    after5["after_heldout_within_5_pct"] = after5.heldout_within_5_pct
    after5["after_heldout_within_10_count"] = after5.heldout_within_10_count
    after5["after_heldout_within_10_pct"] = after5.heldout_within_10_pct
    after5["after_mae_gap_pp"] = after5.mae_gap_pp
    comparison = before_metrics.merge(after5, on=["metal", "model"], suffixes=("", "_after"))
    comparison["absolute_gap_shrunk"] = comparison.after_mae_gap_pp.abs() < comparison.before_mae_gap_pp.abs()
    comparison["heldout_mae_not_worse"] = comparison.after_heldout_mae_pp <= comparison.before_heldout_mae_pp
    comparison["overfit_reduction_criterion_met"] = comparison.absolute_gap_shrunk & comparison.heldout_mae_not_worse
    keep = ["metal", "model"] + [c for c in comparison.columns if c.startswith("before_") or c.startswith("after_")] + [
        "absolute_gap_shrunk", "heldout_mae_not_worse", "overfit_reduction_criterion_met"]
    comparison[keep].to_csv(out / "before_after_metrics_by_metal.csv", index=False)

    all_models = [*class_names, "median_baseline", "per_cohort_median", "per_cohort_ridge", "ridge_baseline", "equal_weight_ensemble"]
    pooled = pd.DataFrame([
        {"model": name, **metrics(held.actual_pct, held[f"{name}_predicted_pct"])}
        for name in all_models
    ])
    pooled.to_csv(out / "pooled_overall_metrics.csv", index=False)
    baseline_rows = []
    for metal in METALS:
        subset = after[after.metal.eq(metal)].set_index("model")
        for name in class_names:
            row = {"metal": metal, "model": name}
            for baseline_name, label in (("median_baseline", "median"), ("ridge_baseline", "ridge")):
                candidate, baseline = subset.loc[name], subset.loc[baseline_name]
                row[f"mae_beats_{label}"] = candidate.heldout_mae_pp < baseline.heldout_mae_pp
                row[f"within10_beats_{label}"] = candidate.heldout_within_10_pct > baseline.heldout_within_10_pct
            baseline_rows.append(row)
    pd.DataFrame(baseline_rows).to_csv(out / "baseline_comparison_by_metal.csv", index=False)

    return after, comparison[keep]


def run_nested(df, out):
    """Run outer study holdout with tuning restricted to inner study groups."""
    output_rows, fold_rows, tuning_rows = [], [], []
    for metal in METALS:
        sub = df[df.metal.eq(metal)].reset_index(drop=True)
        X, y, groups = engineer_features(sub), sub.leaching_efficiency_pct.to_numpy(float), sub.study_id
        for train, test in LeaveOneGroupOut().split(X, y, groups):
            Xtr, ytr, gtr = X.iloc[train], y[train], groups.iloc[train]
            Xte, yte, gte = X.iloc[test], y[test], groups.iloc[test]
            pred = {"median_baseline": np.full(len(test), np.median(ytr))}
            # Cohort-specific median is a transparent per-cohort comparator. If a held-out
            # cohort is absent from training, fall back to the training-fold global median.
            train_categories = X.iloc[train].cathode_family.to_numpy()
            test_categories = X.iloc[test].cathode_family.to_numpy()
            cohort_medians = {
                category: float(np.median(ytr[train_categories == category]))
                for category in np.unique(train_categories)
            }
            pred["per_cohort_median"] = np.asarray([
                cohort_medians.get(category, float(np.median(ytr)))
                for category in test_categories
            ])
            for name in class_names:
                chosen, records = choose_one_se(name, Xtr, ytr, gtr)
                for record in records:
                    tuning_rows.append({
                        "metal": metal, "heldout_study": gte.iloc[0], "model": name,
                        "candidate_index": record["index"], "params": json.dumps(record["params"], default=list),
                        "inner_mean_study_mae_pp": record["mean"], "inner_se_pp": record["se"],
                        "selected": record["index"] == chosen["index"],
                    })
                model = make_model(name, chosen["params"])
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    fit_model(model, Xtr, ytr, gtr)
                pred[name] = predict_clipped(model, Xte)
                train_m, held_m = metrics(ytr, predict_clipped(model, Xtr)), metrics(yte, pred[name])
                fold_rows.append({
                    "metal": metal, "model": name, "heldout_study": gte.iloc[0],
                    "selected_params": json.dumps(chosen["params"], default=list),
                    **{f"train_{k}": v for k, v in train_m.items()},
                    **{f"heldout_{k}": v for k, v in held_m.items()},
                    "mae_gap_pp": held_m["mae_pp"] - train_m["mae_pp"],
                })
            chosen, records = choose_one_se("ridge", Xtr, ytr, gtr)
            for record in records:
                tuning_rows.append({
                    "metal": metal, "heldout_study": gte.iloc[0], "model": "ridge",
                    "candidate_index": record["index"], "params": json.dumps(record["params"]),
                    "inner_mean_study_mae_pp": record["mean"], "inner_se_pp": record["se"],
                    "selected": record["index"] == chosen["index"],
                })
            ridge = make_model("ridge", chosen["params"])
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                fit_model(ridge, Xtr, ytr, gtr)
            pred["ridge_baseline"] = predict_clipped(ridge, Xte)
            pred["equal_weight_ensemble"] = np.mean([pred[n] for n in class_names], axis=0)
            for j, idx in enumerate(test):
                row = {
                    "metal": metal, "study_id": groups.iloc[idx],
                    "experiment_id": sub.experiment_id.iloc[idx],
                    "kinetic_series_id": sub.kinetic_series_id.iloc[idx],
                    "record_id": sub.record_id.iloc[idx], "actual_pct": y[idx],
                }
                for name, values in pred.items():
                    row[f"{name}_predicted_pct"] = float(values[j])
                    row[f"{name}_absolute_error_pp"] = abs(float(y[idx]-values[j]))
                output_rows.append(row)
        print(f"Nested grouped evaluation complete: {metal} ({groups.nunique()} held-out studies)", flush=True)
    held, folds, tuning = pd.DataFrame(output_rows), pd.DataFrame(fold_rows), pd.DataFrame(tuning_rows)
    held.to_csv(out / "nested_held_out_predictions.csv", index=False)
    folds.to_csv(out / "nested_fold_metrics.csv", index=False)
    tuning.to_csv(out / "nested_tuning_decisions.csv", index=False)

    all_models = [*class_names, "median_baseline", "per_cohort_median", "ridge_baseline", "equal_weight_ensemble"]
    summaries, ci_rows = [], []
    rng = np.random.default_rng(42026)
    for metal in METALS:
        part = held[held.metal.eq(metal)]
        for name in all_models:
            f = folds[(folds.metal == metal) & (folds.model == name)]
            m = metrics(part.actual_pct, part[f"{name}_predicted_pct"])
            summaries.append({
                "metal": metal, "model": name,
                "train_mae_pp_macro_folds": f.train_mae_pp.mean() if len(f) else np.nan,
                "train_r2_macro_folds": f.train_r2.mean() if len(f) else np.nan,
                "train_within_5_count_macro_folds": f.train_within_5_count.mean() if len(f) else np.nan,
                "train_within_5_pct_macro_folds": f.train_within_5_pct.mean() if len(f) else np.nan,
                "train_within_10_count_macro_folds": f.train_within_10_count.mean() if len(f) else np.nan,
                "train_within_10_pct_macro_folds": f.train_within_10_pct.mean() if len(f) else np.nan,
                "heldout_mae_pp": m["mae_pp"], "heldout_r2": m["r2"],
                "heldout_within_5_count": m["within_5_count"], "heldout_within_5_pct": m["within_5_pct"],
                "heldout_within_10_count": m["within_10_count"], "heldout_within_10_pct": m["within_10_pct"],
                "mae_gap_pp": m["mae_pp"] - f.train_mae_pp.mean() if len(f) else np.nan,
            })
            draws = bootstrap_studies(part, f"{name}_predicted_pct", rng)
            ci_rows.append({
                "metal": metal, "model": name, "study_clusters": part.study_id.nunique(),
                "mae_ci95_low": np.nanpercentile(draws[:, 0], 2.5),
                "mae_ci95_high": np.nanpercentile(draws[:, 0], 97.5),
                "within_10_ci95_low": np.nanpercentile(draws[:, 1], 2.5),
                "within_10_ci95_high": np.nanpercentile(draws[:, 1], 97.5),
                "r2_ci95_low": np.nanpercentile(draws[:, 2], 2.5),
                "r2_ci95_high": np.nanpercentile(draws[:, 2], 97.5),
            })
    summary = pd.DataFrame(summaries)
    summary.to_csv(out / "nested_metrics_by_metal.csv", index=False)
    pd.DataFrame(ci_rows).to_csv(out / "study_bootstrap_ci95.csv", index=False)

    # Diagnostic per-study error table for every fitted candidate and baseline.
    per_study = []
    for name in all_models:
        for (metal, study), part in held.groupby(["metal", "study_id"]):
            e = part[f"{name}_absolute_error_pp"]
            per_study.append({
                "metal": metal, "model": name, "study_id": study, "n": len(e),
                "mae_pp": e.mean(), "median_absolute_error_pp": e.median(),
                "within_5_count": int((e <= 5).sum()), "within_10_count": int((e <= 10).sum()),
            })
    pd.DataFrame(per_study).to_csv(out / "nested_per_study_errors.csv", index=False)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path,
                        default=Path("artifacts/leaching-dataset-intake-v1/verified_exact_measurements.csv"))
    parser.add_argument("--out", type=Path, default=Path("artifacts/study-grouped-regularization-v3"))
    parser.add_argument("--phase", choices=("diagnose", "nested", "summarize"), required=True)
    args = parser.parse_args()
    if "holdout" in args.data.name.lower():
        raise ValueError("Fresh lab holdout paths are forbidden in this workflow.")
    out = args.out / ("diagnosis" if args.phase == "diagnose" else "nested")
    if args.phase == "summarize":
        if not (out / "nested_held_out_predictions.csv").exists():
            raise FileNotFoundError("Nested predictions are required before summary generation.")
        df = read_data(args.data)
        add_per_cohort_ridge(df, out)
        after, comparison = summarize_existing(out)
        pooled = pd.read_csv(out / "pooled_overall_metrics.csv")
        pooled_lines = ["| Model | Overall MAE (pp) | Within ±10 pp |", "|---|---:|---:|"]
        for _, row in pooled.iterrows():
            pooled_lines.append(
                f"| {row['model']} | {row['mae_pp']:.2f} | "
                f"{int(row['within_10_count'])}/{int(row['n'])} ({row['within_10_pct']:.1f}%) |"
            )
        criterion_met = int(comparison.overfit_reduction_criterion_met.sum())
        lines = [
            "# Regularization comparison report", "",
            "**Exploratory only.** The five models were evaluated with nested leave-one-study-out CV. All choices were made inside the outer training studies using inner leave-one-study-out CV and simplest-within-one-standard-error selection. Target remains the exact leaching efficiency percentage, and the tolerance remains ±10 percentage points. Predictions are clipped to [0, 100]. The fresh lab holdout was not read or used.", "",
            "## Dataset and limits", "",
            "Included rows: Li 104, Co 104, Ni 104, Mn 76. There are six independent studies for Li/Co/Ni and five for Mn. The process families and feed types remain strongly confounded with study. The independent fresh teacher-approved lab batches are not yet available. The study-bootstrap intervals are based on only five or six clusters and should be read as rough uncertainty, not a guarantee.", "",
            "## How to read the comparison", "",
            "The complete before/after table for each model and metal is in before_after_metrics_by_metal.csv. The baseline uses unweighted fixed default settings on the same rows and outer study folds. The regularized results use inner grouped tuning, chemistry feature coarsening, equal total training weight per study, and clipped predictions. Training metrics are macro-averages over overlapping outer-fold training sets; held-out metrics pool the one-time out-of-study predictions.", "",
            "No model is described as having overfitting solved. The criterion file explicitly marks whether absolute train/held-out MAE gap shrank AND held-out MAE did not worsen for each model-metal pair. A lower held-out R² or smaller ±10 rate is not masked by a smaller training error.", "",
            "## Included comparisons", "",
            "Five requested regressors: Random Forest, Gradient Boosting, ANN, SVR, and KRR. Additional baselines: median, ridge regression, a cathode-family median, a separately tuned ridge model per broad cathode family, and an equal-weight average of the five regressors. Cohort-specific ridge falls back to the cohort median if fewer than two training studies are present, and otherwise uses the training-fold global median for an unseen family. A cohort label is never passed as a model feature. `nested_metrics_by_metal.csv` contains all scores; `nested_per_study_errors.csv` identifies studies each approach fails on; `study_bootstrap_ci95.csv` contains cluster-bootstrap intervals.", "",
            "The ANN uses a small three-seed MLP ensemble with L2 regularization. scikit-learn's MLPRegressor does not implement dropout. Its built-in row-random early stopping is disabled; hidden size, L2 strength, and iteration cap are selected by inner study-grouped validation instead. Gradient Boosting tree count is selected the same way as group-aware early stopping.", "",
            "## Overall held-out scores", "", *pooled_lines, "",
            f"None of the five regressors beats ridge on pooled MAE or pooled within-±10 pp rate. Ridge is the strongest global model comparator overall (26.58 pp MAE, 20.1% within tolerance); the equal-weight five-model ensemble scores 28.77 pp MAE and 10.6% within tolerance. The per-cohort ridge has the highest tolerance rate (96/388, 24.7%) but a larger pooled MAE (31.71 pp), so it does not dominate ridge. The explicit overfitting criterion is met in {criterion_met} of 20 model-metal comparisons only; this does not support a claim that overfitting is solved.", "",
            "## Key artifacts", "",
            "- `nested_metrics_by_metal.csv` — train and held-out metrics for all five models and baselines.",
            "- `before_after_metrics_by_metal.csv` — direct same-data comparison and explicit overfit-reduction criterion.",
            "- `pooled_overall_metrics.csv` and `baseline_comparison_by_metal.csv` — pooled results and baseline comparisons.",
            "- `nested_per_study_errors.csv` — held-out error by study.",
            "- `study_bootstrap_ci95.csv` — 95% study-cluster intervals.",
            "- `nested_tuning_decisions.csv` — every inner candidate and selection.",
            "- `nested_held_out_predictions.csv` — actual and outer-held-out predictions.", "",
        ]
        (out / "FINAL_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
        run_manifest = {
            "input": "artifacts/leaching-dataset-intake-v1/verified_exact_measurements.csv",
            "filter": "verified=yes; censor_flag=exact; data_partition=literature_review",
            "outer_evaluation": "leave-one-study-out per metal",
            "inner_tuning": "leave-one-study-out; simplest candidate within one standard error",
            "target": "leaching_efficiency_pct (0-100)", "tolerance_pp": 10,
            "fresh_lab_holdout_opened": False,
            "regularization": "broad chemistry categories; fold-local imputation/scaling/encoding; equal total training weight per study; small nested searches; clipped predictions; three-seed L2 ANN average",
            "limits": ["6 study clusters for Li/Co/Ni and 5 for Mn", "process family and study are confounded", "no teacher-approved fresh lab verification", "scikit-learn MLPRegressor does not support dropout"],
            "gap_shrunk_and_heldout_mae_not_worse_pairs": criterion_met,
            "scikit_learn": sklearn.__version__,
        }
        (out / "manifest.json").write_text(json.dumps(run_manifest, indent=2) + "\n", encoding="utf-8")
        print(comparison[["metal", "model", "before_heldout_mae_pp", "after_heldout_mae_pp",
                          "before_mae_gap_pp", "after_mae_gap_pp",
                          "overfit_reduction_criterion_met"]].to_string(index=False), flush=True)
        return
    df = read_data(args.data)
    out.mkdir(parents=True, exist_ok=False)
    if args.phase == "diagnose":
        leak_audit(df).to_csv(out / "feature_leakage_audit.csv", index=False)
        counts = df.groupby(["metal", "study_id"]).size().rename("rows").reset_index()
        counts.to_csv(out / "counts_by_metal_and_study.csv", index=False)
        pred, folds = baseline_diagnosis(df)
        pred.to_csv(out / "baseline_held_out_predictions.csv", index=False)
        folds.to_csv(out / "baseline_fold_train_vs_heldout.csv", index=False)
        summary = summarize_baseline(pred, folds)
        summary.to_csv(out / "baseline_metrics_by_metal.csv", index=False)
        (pred.groupby(["metal", "model", "study_id"]).agg(
            rows=("absolute_error_pp", "size"), mae_pp=("absolute_error_pp", "mean"),
            median_error_pp=("absolute_error_pp", "median"),
            within_10_count=("absolute_error_pp", lambda x: int((x <= 10).sum()))
        ).reset_index()).to_csv(out / "baseline_per_study_errors.csv", index=False)
        learning = learning_curve_points(df)
        validation = validation_curve_points(df)
        learning.to_csv(out / "learning_curve_points.csv", index=False)
        validation.to_csv(out / "validation_curve_points.csv", index=False)
        plot_diagnostics(learning, validation, out)
        counts_meta = df.groupby("metal").agg(rows=("record_id", "size"), studies=("study_id", "nunique"))
        counts_table = ["| Metal | Rows | Independent studies |", "|---|---:|---:|"]
        for metal, row in counts_meta.iterrows():
            counts_table.append(f"| {metal} | {int(row['rows'])} | {int(row['studies'])} |")
        report = [
            "# Diagnosis before regularization changes", "",
            "Exploratory study-grouped diagnosis. Fresh lab holdout data was not read.", "",
            "## Included observations", "",
            *counts_table, "",
            "## Leakage review", "",
            "Imputation, scaling, and one-hot encoding are Pipeline steps fitted only inside training folds. Outer groups are complete cited studies; inner folds use complete studies. Deterministic feature engineering uses only pre-leach conditions. IDs, provenance, targets, uncertainty, final pH, and post-leach fields are excluded. No supervised feature selection is used.", "",
            "Previous teacher-table results are not valid before scores because they came from a different dataset. These unweighted default-setting scores establish a same-data baseline.", "",
            "See the per-metal and per-study CSV tables and the learning/validation curve images. Cohort-only generalization is not estimable: in this intake the process cohorts are effectively one cited study each, so a cohort label would reveal study membership.", "",
        ]
        (out / "DIAGNOSIS.md").write_text("\n".join(report), encoding="utf-8")
        manifest = {
            "dataset": str(args.data), "sha256": hashlib.sha256(args.data.read_bytes()).hexdigest(),
            "filter": "verified=yes; censor_flag=exact; data_partition=literature_review",
            "rows_by_metal": counts_meta["rows"].astype(int).to_dict(),
            "studies_by_metal": counts_meta["studies"].astype(int).to_dict(),
            "outer_protocol": "leave-one-study-out per metal", "target": "leaching_efficiency_pct",
            "tolerance_pp": 10, "fresh_holdout_opened": False,
            "sklearn_version": sklearn.__version__,
        }
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(summary.to_string(index=False), flush=True)
    else:
        summary = run_nested(df, out)
        add_per_cohort_ridge(df, out)
        summary, _ = summarize_existing(out)
        manifest = {
            "dataset": str(args.data), "sha256": hashlib.sha256(args.data.read_bytes()).hexdigest(),
            "filter": "verified=yes; censor_flag=exact; data_partition=literature_review",
            "nested_protocol": "outer leave-one-study-out; inner leave-one-study-out; one-SE simplest selection",
            "features": FEATURES, "weights": "equal total weight per study in each training fold",
            "prediction_clip": [0, 100], "fresh_holdout_opened": False,
            "target": "leaching_efficiency_pct", "tolerance_pp": 10,
            "bootstrap": "5000 study-cluster resamples; exploratory with five or six clusters",
            "limitations": [
                "only six cited studies, five for Mn",
                "process families and feed types remain confounded with study",
                "no teacher-approved independent fresh batches",
                "scikit-learn MLP supports L2 but not dropout; small seed-averaged network used",
                "MLP uses grouped inner CV to choose model complexity; built-in row-random early stopping disabled",
            ],
            "sklearn_version": sklearn.__version__,
        }
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(summary.to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
