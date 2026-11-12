"""Compare the five project regressors on reported literature leaching efficiencies."""

import argparse
import hashlib
import json
import re
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.dummy import DummyRegressor
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import LeaveOneGroupOut

from .models.krr import predict_krr
from .models.recovery import candidates

METALS = ("Li", "Co", "Ni", "Mn")
NUMERIC = [
    "acid_concentration_mol_L", "temperature_C", "reaction_time_min",
    "solid_to_liquid_ratio_g_L", "h2o2_concentration_vol_pct",
]
CATEGORICAL = ["reagent_system", "reductant_or_pretreatment", "feed_description"]
PERCENT = r"(\d+(?:\.\d+)?)\s*%?"
INDIVIDUAL = re.compile(
    rf"\b(Li|Co|Ni|Mn)\s*=?\s*{PERCENT}(?=\s*(?:[,;]|$))"
)
SHARED = re.compile(
    rf"^\s*(?:For\s*\()?([A-Z][a-z]?(?:,\s*[A-Z][a-z]?)+)\)?"
    rf"\s*=\s*{PERCENT}(?=\s*(?:[,;]|$))"
)


def exact_targets(text: str) -> dict[str, float]:
    """Read explicitly reported point values, including a shared equality."""
    targets = {}
    shared = SHARED.match(text)
    if shared:
        labels, value = shared.groups()
        targets.update({metal.strip(): float(value) for metal in labels.split(",")})
        text = text[shared.end():]
    targets.update({metal: float(value) for metal, value in INDIVIDUAL.findall(text)})
    return {metal: targets[metal] for metal in METALS
            if metal in targets and 0 <= targets[metal] <= 100}


def prepare(source: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Create modeling rows and retain the inclusion decision for every source row."""
    table = pd.read_csv(source, keep_default_na=False)
    observations, decisions = [], []
    for row in table.itertuples(index=False):
        targets = exact_targets(row.recovery_values_as_given)
        reason = ""
        if row.record_id == "REAG-06":
            reason = "Seven-stage process endpoint"
        elif row.record_id == "REAG-37":
            reason = "Mixed battery feed with lithium-ion provenance unclear"
        elif not targets:
            reason = "No exact individual or explicitly shared target percentage"
        decisions.append({
            "record_id": row.record_id,
            "reference": row.reference_as_given,
            "included_metals": "" if reason else ",".join(targets),
            "exclusion_reason": reason,
        })
        if reason:
            continue
        conditions = row.bundled_conditions_recovered_from_table
        reductant = row.reducing_agent_or_pretreatment_as_given
        reagent = re.sub(r"\s*\(\s*\d+(?:\.\d+)?\s*M\s*\)", "", row.reagent_as_given)
        reductant_type = re.sub(r"\s*\([^)]*\)", "", reductant)
        peroxide = re.search(r"H₂O₂\s*(?:=|\()\s*(\d+(?:\.\d+)?)\s*vol\s*%",
                             f"{conditions} {reductant}")
        temperature = row.temperature_C
        if re.search(r"\d\s*[-–]\s*\d+\s*°\s*C", conditions):
            temperature = ""
        # Keep ambiguous ratio notation and peroxide stock dilutions out of numeric inputs.
        solid_loading = row.solids_loading_g_L
        if row.record_id == "REAG-01":
            solid_loading = 20  # Published liquid-to-solid ratio is 50 mL/g.
        reference = row.reference_as_given.strip()
        if not reference:
            raise ValueError(f"Missing study reference for {row.record_id}")
        group = re.sub(r"(\d{4})[ab]\)$", r"\1)", reference)
        for metal, value in targets.items():
            observations.append({
                "record_id": row.record_id, "reference": reference, "study_group": group,
                "metal": metal, "reported_efficiency_pct": value,
                "acid_concentration_mol_L": row.acid_concentration_mol_L,
                "temperature_C": temperature, "reaction_time_min": row.time_min,
                "solid_to_liquid_ratio_g_L": solid_loading,
                "h2o2_concentration_vol_pct": peroxide.group(1) if peroxide else "",
                "reagent_system": reagent,
                "reductant_or_pretreatment": (
                    reductant_type if reductant_type not in {"", "–", "-"} else "Unspecified"
                ),
                "feed_description": row.sample_or_feed_note_recovered_from_table or "Unspecified",
            })
    data = pd.DataFrame(observations)
    data[NUMERIC] = data[NUMERIC].apply(pd.to_numeric, errors="raise")
    return data, pd.DataFrame(decisions)


def model_pipelines(regularized: bool = False):
    """Reuse the project estimators and preprocessing with literature input names."""
    pipelines = candidates(NUMERIC, ["acid_name"], seed=42)
    baseline = clone(pipelines["krr"])
    baseline.set_params(model__regressor=DummyRegressor(strategy="median"))
    pipelines["median_baseline"] = baseline
    if regularized:
        pipelines["ann"].set_params(
            model__regressor__hidden_layer_sizes=(4,),
            model__regressor__alpha=2.0,
            model__regressor__solver="lbfgs",
        )
        pipelines["gradient_boosting"].set_params(
            model__regressor__max_depth=1,
            model__regressor__min_samples_leaf=4,
            model__regressor__n_estimators=50,
            model__regressor__learning_rate=0.05,
        )
        pipelines["svr"].set_params(model__regressor__C=1.0, model__regressor__epsilon=0.2)
    for pipeline in pipelines.values():
        preprocessor = pipeline.named_steps["preprocess"]
        preprocessor.transformers = [
            (name, transformer, CATEGORICAL if name == "categorical" else columns)
            for name, transformer, columns in preprocessor.transformers
        ]
    return pipelines


def evaluate(
    data: pd.DataFrame, output: Path, regularized: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Score out-of-study predictions and save a separate full-data fit."""
    metrics, predictions = [], []
    pipelines = model_pipelines(regularized)
    for metal in METALS:
        subset = data.loc[data["metal"].eq(metal)].reset_index(drop=True)
        features = subset[NUMERIC + CATEGORICAL]
        actual = subset["reported_efficiency_pct"].to_numpy()
        groups = subset["study_group"]
        if groups.nunique() < 3:
            raise ValueError(f"{metal} needs at least three cited study groups")
        folds = list(LeaveOneGroupOut().split(features, actual, groups))
        for name, template in pipelines.items():
            predicted = np.empty(len(actual))
            training_mae = None
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always", ConvergenceWarning)
                for train, held_out in folds:
                    pipeline = clone(template).fit(features.iloc[train], actual[train])
                    predicted[held_out] = predict_krr(pipeline, features.iloc[held_out])
                if name != "median_baseline":
                    model_dir = output / "models" / name
                    model_dir.mkdir(parents=True, exist_ok=True)
                    fitted = clone(template).fit(features, actual)
                    joblib.dump(fitted, model_dir / f"{metal}.joblib")
                    training_mae = mean_absolute_error(actual, predict_krr(fitted, features))
            error = np.abs(actual - predicted)
            within = error <= 10
            metrics.append({
                "model": name, "metal": metal, "observations": len(actual),
                "study_groups": groups.nunique(),
                "full_fit_training_mae_pp": training_mae,
                "mae_pp": mean_absolute_error(actual, predicted),
                "rmse_pp": np.sqrt(mean_squared_error(actual, predicted)),
                "r2": r2_score(actual, predicted),
                "within_10_pp_count": int(within.sum()),
                "within_10_pp_pct": 100 * within.mean(),
                "convergence_warnings": sum(
                    issubclass(item.category, ConvergenceWarning) for item in caught
                ),
            })
            predictions.append(subset[["record_id", "reference", "study_group", "metal",
                                       "reported_efficiency_pct"]].assign(
                model=name, predicted_efficiency_pct=predicted, absolute_error_pp=error,
                within_10_pp=within,
            ))
        print(f"{metal}: {len(actual)} observations in {groups.nunique()} study groups", flush=True)
    return pd.DataFrame(metrics), pd.concat(predictions, ignore_index=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--regularized", action="store_true",
                        help="Use stronger regularization for ANN, Gradient Boosting, and SVR")
    args = parser.parse_args()
    data, decisions = prepare(args.csv)
    args.out.mkdir(parents=True, exist_ok=False)
    data.to_csv(args.out / "prepared_observations.csv", index=False)
    decisions.to_csv(args.out / "source_row_audit.csv", index=False)
    metrics, predictions = evaluate(data, args.out, args.regularized)
    metrics.to_csv(args.out / "metrics.csv", index=False)
    predictions.to_csv(args.out / "held_out_predictions.csv", index=False)
    summary = predictions.groupby("model", sort=False).agg(
        observations=("absolute_error_pp", "size"),
        mae_pp=("absolute_error_pp", "mean"),
        within_10_pp_count=("within_10_pp", "sum"),
    )
    summary["within_10_pp_pct"] = 100 * summary["within_10_pp_count"] / summary["observations"]
    summary.to_csv(args.out / "overall_metrics.csv")
    manifest = {
        "dataset": args.csv.name, "sha256": hashlib.sha256(args.csv.read_bytes()).hexdigest(),
        "source_rows": len(decisions), "included_source_rows": data["record_id"].nunique(),
        "target": "Literature-reported leaching efficiency (%)",
        "evaluation": "Leave one cited study group out per metal with fixed model settings",
        "model_artifacts": "Fit on all eligible observations for each metal",
        "regularized": args.regularized,
        "model_parameters": {
            name: pipeline.named_steps["model"].regressor.get_params()
            for name, pipeline in model_pipelines(args.regularized).items()
        },
        "limitations": "Exploratory mixed processes, incomplete source verification and feed data",
        "scikit_learn_version": sklearn.__version__, "seed": 42,
    }
    (args.out / "run.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(summary.sort_values("mae_pp").round(2).to_string())


if __name__ == "__main__":
    main()
