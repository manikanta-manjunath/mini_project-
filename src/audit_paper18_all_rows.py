"""Score every labeled MAM Paper 18 row out of group and fit final all-row models."""

import argparse
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.dummy import DummyRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline

from .models.krr import CATEGORICAL_FEATURES, NUMERIC_FEATURES, predict_krr
from .models.recovery import candidates
from .prepare_experiments import METALS


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prepared", type=Path)
    parser.add_argument("mam_source", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    data = pd.read_csv(args.prepared)
    source = pd.read_csv(args.mam_source, low_memory=False)
    if len(source) != 4356:
        raise ValueError(f"Expected 4,356 source rows, found {len(source)}.")
    if not data.source_row_index.is_unique:
        raise ValueError("Prepared source row indices must be unique.")
    aligned = source.iloc[data.source_row_index].set_axis(data.index).copy()
    data["mam_source_row_number"] = data.source_row_index + 1
    for feature in data.columns:
        if feature in source.columns and feature not in {"source_row_index"}:
            continue
    features = [
        "temperature_C", "reaction_time_min", "acid_concentration_mol_L",
        "h2o2_concentration_vol_pct", "solid_to_liquid_ratio_g_L", "acid_name",
        "Lithium content(%)", "Cobalt content(%)", "Nickel content(%)",
        "Manganese content(%)",
    ]
    labels = {metal: f"recovery_{metal}_pct" for metal in METALS}
    numeric = [name for name in features if name in NUMERIC_FEATURES]
    categorical = [name for name in features if name in CATEGORICAL_FEATURES]
    original_group = data["experiment_group"]
    if original_group.isna().any() or original_group.nunique() < 5:
        raise ValueError("Need at least five nonmissing feed-and-acid proxy groups.")

    # Keep identical rows together and include every prepared observation in exactly one test fold.
    groups = original_group
    splitter = GroupKFold(n_splits=5, shuffle=True, random_state=2026)
    predictions = []
    metric_rows = []
    fitted = {}
    candidate_templates = candidates(numeric, categorical, seed=42)
    candidate_templates["median_baseline"] = make_pipeline(
        clone(candidate_templates["krr"].named_steps["preprocess"]),
        DummyRegressor(strategy="median"),
    )

    for metal, target in labels.items():
        observed = pd.to_numeric(data[target], errors="coerce")
        labeled = data.loc[observed.notna()].copy()
        y = observed.loc[observed.notna()]
        if ((y < 0) | (y > 100)).any():
            raise ValueError(f"{target} has values outside [0, 100].")
        x = labeled[features]
        y_array = y.to_numpy(dtype=float)
        row_predictions = {}
        for model_name, template in candidate_templates.items():
            out_of_fold = np.full(len(labeled), np.nan)
            for train_idx, test_idx in splitter.split(x, y_array, groups=labeled.experiment_group):
                model = clone(template).fit(x.iloc[train_idx], y_array[train_idx])
                out_of_fold[test_idx] = predict_krr(model, x.iloc[test_idx])
            if np.isnan(out_of_fold).any():
                raise ValueError(f"Missing out-of-fold predictions for {metal}/{model_name}.")
            error = out_of_fold - y_array
            row_predictions[model_name] = (out_of_fold, error)
            metric_rows.append({
                "metal": metal, "model": model_name, "observations": len(y),
                "groups": labeled.experiment_group.nunique(),
                "mae_pp": mean_absolute_error(y_array, out_of_fold),
                "rmse_pp": float(np.sqrt(mean_squared_error(y_array, out_of_fold))),
                "r2": r2_score(y_array, out_of_fold) if y.nunique() > 1 else None,
                "within_10_pp_count": int((np.abs(error) <= 10).sum()),
                "within_10_pp_percent": float(100 * np.mean(np.abs(error) <= 10)),
            })
            if model_name != "median_baseline":
                fitted.setdefault(model_name, {})[metal] = template.fit(x, y_array)

        model_metrics = [r for r in metric_rows if r["metal"] == metal and r["model"] != "median_baseline"]
        selected = sorted(model_metrics, key=lambda r: (-r["within_10_pp_percent"], r["mae_pp"]))[0]["model"]
        selected_prediction, selected_error = row_predictions[selected]
        result = labeled[["source_row_index", "mam_source_row_number", "experiment_group", *features]].copy()
        result["metal"] = metal
        result["measured_recovery_pct"] = y_array
        result["selected_model"] = selected
        result["predicted_recovery_pct"] = selected_prediction
        result["error_pp_predicted_minus_measured"] = selected_error
        result["absolute_error_pp"] = np.abs(selected_error)
        result["within_10_percentage_points"] = result.absolute_error_pp.le(10)
        result["data_review_status"] = np.where(
            result["within_10_percentage_points"], "consistent within 10 pp", "review mismatch over 10 pp"
        )
        for model_name, (predicted, error) in row_predictions.items():
            result[f"prediction_{model_name}_pct"] = predicted
            result[f"absolute_error_{model_name}_pp"] = np.abs(error)
        predictions.append(result)
        print(f"{metal}: {len(y)} labeled rows scored", flush=True)

    all_predictions = pd.concat(predictions, ignore_index=True)
    metrics = pd.DataFrame(metric_rows)
    # Join each source record once. Rows without target recovery remain in the complete review file.
    complete = source.copy()
    complete.insert(0, "mam_source_row_number", np.arange(1, len(source) + 1))
    complete["review_status"] = "no measured recovery in supplied cleaned file"
    complete["source_row_index"] = np.arange(len(source))
    for metal in METALS:
        complete[f"{metal}_predicted_pct"] = np.nan
        complete[f"{metal}_absolute_error_pp"] = np.nan
        complete[f"{metal}_review_status"] = "unscorable: recovery missing"
        complete[f"{metal}_selected_model"] = ""
    for row in all_predictions.itertuples(index=False):
        idx = int(row.source_row_index)
        metal = row.metal
        complete.loc[idx, f"{metal}_predicted_pct"] = row.predicted_recovery_pct
        complete.loc[idx, f"{metal}_absolute_error_pp"] = row.absolute_error_pp
        complete.loc[idx, f"{metal}_review_status"] = row.data_review_status
        complete.loc[idx, f"{metal}_selected_model"] = row.selected_model
        complete.loc[idx, "review_status"] = row.data_review_status
    complete.insert(0, "source_row_index_zero_based", complete.pop("source_row_index"))

    args.out.mkdir(parents=True, exist_ok=False)
    for model_name, per_metal in fitted.items():
        folder = args.out / "final_models" / model_name
        folder.mkdir(parents=True, exist_ok=True)
        for metal, model in per_metal.items():
            joblib.dump(model, folder / f"{metal}.joblib")
    all_predictions.to_csv(args.out / "labeled_rows_oof_predictions.csv", index=False)
    complete.to_csv(args.out / "all_4356_source_rows_data_review.csv", index=False)
    complete.loc[complete.review_status.eq("review mismatch over 10 pp")].to_csv(
        args.out / "review_mismatches_over_10pp.csv", index=False
    )
    metrics.to_csv(args.out / "five_fold_metrics_by_metal.csv", index=False)
    overview = all_predictions.groupby("metal").agg(
        labeled_rows=("measured_recovery_pct", "size"),
        within_10_pp_percent=("within_10_percentage_points", lambda s: 100 * s.mean()),
        mean_absolute_error_pp=("absolute_error_pp", "mean"),
        mismatches_over_10=("within_10_percentage_points", lambda s: int((~s).sum())),
    ).reset_index()
    overview.to_csv(args.out / "selected_model_accuracy_by_metal.csv", index=False)
    manifest = {
        "source_file": str(args.mam_source),
        "source_sha256": hashlib.sha256(args.mam_source.read_bytes()).hexdigest(),
        "source_rows": len(source),
        "prepared_labeled_rows": len(data),
        "validation": "Five-fold grouped OOF predictions, all labeled rows predicted by a model that did not train on that feed-and-acid proxy group",
        "selection": "Best candidate by the same five-fold within-10-pp score per metal; model selection scores are exploratory and optimistic",
        "group_column": "experiment_group (unverified feed-and-acid proxy)",
        "peroxide_note": "Used MAM supplied cleaned values as-is, including zeros for missing values",
        "missing_target_source_rows": int(sum(not data.source_row_index.eq(i).any() for i in range(len(source)))),
        "metrics": metrics.to_dict("records"),
    }
    (args.out / "run.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(overview.to_string(index=False))


if __name__ == "__main__":
    main()
