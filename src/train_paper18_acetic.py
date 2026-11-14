"""Train acetic acid recovery models and evaluate on whole Paper 18 studies."""

import argparse
import hashlib
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer

from .models.gradient_boosting import build_gradient_boosting
from .models.krr import build_krr_pipeline, predict_krr
from .models.random_forest import build_random_forest
from .models.recovery import PAPER_18_DOSES, paper18_dose_features
from .models.svr import build_svr
from .prepare_experiments import CONDITIONS, METALS, PAPER_18_FEED

ACID = "Acetic_acid"
PROCESS = CONDITIONS[:-1]
FEATURES = CONDITIONS + PAPER_18_FEED


def build_model(name: str) -> Pipeline:
    """Build a fixed baseline or a dose-aware candidate."""
    numeric = PROCESS + PAPER_18_FEED
    baselines = {
        "pooled_svr": build_svr(),
        "pooled_gradient_boosting": build_gradient_boosting(42),
        "pooled_random_forest": build_random_forest(42).set_params(n_jobs=2),
    }
    if name in baselines:
        return build_krr_pipeline(numeric, ["acid_name"]).set_params(
            model__regressor=baselines[name]
        )

    acetic_only = name == "acetic_dose_ridge"
    pipeline = build_krr_pipeline(numeric, [] if acetic_only else ["acid_name"])
    preprocessor = pipeline.named_steps["preprocess"]
    numeric_name, scaler, _ = preprocessor.transformers[0]
    preprocessor.set_params(transformers=[
        (numeric_name, scaler, numeric + PAPER_18_DOSES),
        *preprocessor.transformers[1:],
    ])
    estimator = Ridge(alpha=10) if name.endswith("_ridge") else build_svr().set_params(C=100)
    pipeline.set_params(model__regressor=estimator)
    transformer = FunctionTransformer(paper18_dose_features, kw_args={"acetic_only": acetic_only})
    return Pipeline([("dose", transformer), *pipeline.steps])


def fit(name: str, rows: pd.DataFrame, target: str):
    if name == "acetic_dose_ridge":
        rows = rows.loc[rows.acid_name.eq(ACID)]
    return build_model(name).fit(rows[FEATURES], rows[target])


def evaluate(rows: pd.DataFrame, target: str, name: str) -> pd.DataFrame:
    results = []
    for train_idx, test_idx in LeaveOneGroupOut().split(rows, groups=rows.study):
        test = rows.iloc[test_idx].loc[lambda part: part.acid_name.eq(ACID)]
        if test.empty:
            continue
        model = fit(name, rows.iloc[train_idx], target)
        results.append(pd.DataFrame({
            "source_row_index": test.source_row_index,
            "study": test.study,
            "measured_pct": test[target],
            "predicted_pct": predict_krr(model, test[FEATURES]),
        }))
    return pd.concat(results, ignore_index=True)


def scores(predictions: pd.DataFrame) -> pd.DataFrame:
    errors = predictions.predicted_pct - predictions.measured_pct
    return predictions.assign(
        mae_pp=errors.abs(), overprediction_pp=errors,
        within_10_pp_percent=100 * errors.abs().le(10),
    ).groupby("study")[["mae_pp", "overprediction_pp", "within_10_pp_percent"]].mean()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prepared", type=Path)
    parser.add_argument("source_with_references", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    data = pd.read_csv(args.prepared)
    source = pd.read_csv(args.source_with_references)
    aligned = source.iloc[data.source_row_index].set_axis(data.index).copy()
    aligned["h2o2_concentration_vol_pct"] = aligned["Hydrogen peroxide concentration(v%)"]
    pd.testing.assert_frame_equal(data[FEATURES], aligned[FEATURES], check_dtype=False, check_exact=False)
    if not data.source_paper_id.eq("Paper_18_Ren_2025").all():
        raise ValueError("Provide the prepared Paper 18 data.")
    source_studies = source.References.ffill()
    if source_studies.isna().any():
        raise ValueError("The first Paper 18 row must start a citation block.")
    data["study"] = source_studies.iloc[data.source_row_index].to_numpy()
    for metal in METALS:
        target = f"recovery_{metal}_pct"
        expected = aligned.metal_recovery_pct.where(aligned.target_metal.eq(metal))
        pd.testing.assert_series_equal(data[target], expected, check_names=False, check_exact=False)

    names = (
        "pooled_svr", "pooled_gradient_boosting", "pooled_random_forest",
        "acetic_dose_ridge",
        "pooled_dose_ridge", "pooled_dose_svr",
    )
    predictions = []
    for metal in METALS:
        target = f"recovery_{metal}_pct"
        rows = data.dropna(subset=[target])
        for name in names:
            predictions.append(evaluate(rows, target, name).assign(metal=metal, model=name))
    results = pd.concat(predictions, ignore_index=True)
    metrics = []
    study_metrics = []
    for (model, metal), group in results.groupby(["model", "metal"]):
        per_study = scores(group)
        study_metrics.append(per_study.reset_index().assign(model=model, metal=metal))
        metrics.append({"model": model, "metal": metal, **per_study.mean().to_dict()})
    summary = pd.DataFrame(metrics)
    ranking = summary.groupby("model")[["within_10_pp_percent", "mae_pp"]].mean()
    selected = ranking.sort_values(["within_10_pp_percent", "mae_pp"], ascending=[False, True]).index[0]

    args.out.mkdir(parents=True, exist_ok=False)
    for metal in METALS:
        target = f"recovery_{metal}_pct"
        rows = data.dropna(subset=[target])
        joblib.dump(fit(selected, rows, target), args.out / f"{metal}.joblib")
    results.to_csv(args.out / "heldout_predictions.csv", index=False)
    pd.concat(study_metrics).to_csv(args.out / "study_metrics.csv", index=False)
    summary.to_csv(args.out / "metrics.csv", index=False)
    manifest = {
        "selected_model": selected, "scope": ACID, "features": FEATURES,
        "validation": "Leave one inferred citation study out, score only acetic acid rows, weight studies equally",
        "selection_metric": "Highest mean percent within ±10 percentage points, then lowest MAE",
        "selection_limit": "Candidate selection used these exploratory folds. Independent validation is pending.",
        "input_sha256": {str(path): hashlib.sha256(path.read_bytes()).hexdigest()
                         for path in (args.prepared, args.source_with_references)},
    }
    (args.out / "run.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(summary.groupby("model").mean(numeric_only=True).round(3).to_string())


if __name__ == "__main__":
    main()
