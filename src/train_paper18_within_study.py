"""Train acetic acid interpolation models for previously measured Paper 18 studies."""

import argparse
import hashlib
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline, make_pipeline

from .models.krr import predict_krr
from .prepare_experiments import METALS, PAPER_18_FEED
from .train_paper18_acetic import ACID, PROCESS

FEATURES = PROCESS + PAPER_18_FEED


def build_model() -> Pipeline:
    return make_pipeline(
        SimpleImputer(strategy="median", keep_empty_features=True),
        ExtraTreesRegressor(n_estimators=250, random_state=42, n_jobs=2),
    )


def fit_models(rows: pd.DataFrame):
    for study_id, study in rows.groupby("study_id"):
        for metal in METALS:
            target = f"recovery_{metal}_pct"
            observations = study.dropna(subset=[target])
            if len(observations) < 2:
                raise ValueError(f"Study {study_id} needs at least two training labels for {metal}.")
            model = build_model().fit(observations[FEATURES], observations[target])
            yield study_id, metal, target, model


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prepared", type=Path)
    parser.add_argument("source_with_references", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    source = pd.read_csv(args.source_with_references)
    data = pd.read_csv(args.prepared)
    data = data.loc[data.acid_name.eq(ACID)].copy()
    if data.empty or not data.source_paper_id.eq("Paper_18_Ren_2025").all():
        raise ValueError("Provide the prepared Paper 18 acetic acid observations.")
    if not data.source_row_index.is_unique or not data.source_row_index.between(0, len(source) - 1).all():
        raise ValueError("Prepared source row indices must be unique and valid.")
    references = source.References.ffill()
    if references.isna().any():
        raise ValueError("The first source row must start a citation block.")
    study_ids, study_names = references.factorize()
    data["study_id"] = study_ids[data.source_row_index] + 1
    aligned = source.iloc[data.source_row_index].set_axis(data.index).copy()
    aligned["h2o2_concentration_vol_pct"] = aligned["Hydrogen peroxide concentration(v%)"]
    compare = FEATURES + ["acid_name"]
    pd.testing.assert_frame_equal(data[compare], aligned[compare], check_dtype=False, check_exact=False)
    for metal in METALS:
        target = f"recovery_{metal}_pct"
        expected = aligned.metal_recovery_pct.where(aligned.target_metal.eq(metal))
        pd.testing.assert_series_equal(data[target], expected, check_names=False, check_exact=False)

    # All replicates and metals at identical inputs stay together.
    groups = data.groupby(FEATURES, dropna=False).ngroup()
    splitter = GroupKFold(n_splits=5, shuffle=True, random_state=2026)
    predictions = []
    for fold, (train, test) in enumerate(splitter.split(data, groups=groups), start=1):
        test_rows = data.iloc[test]
        for study_id, metal, target, model in fit_models(data.iloc[train]):
            heldout = test_rows.loc[test_rows.study_id.eq(study_id)].dropna(subset=[target])
            if heldout.empty:
                continue
            estimates = predict_krr(model, heldout[FEATURES])
            predictions.append(pd.DataFrame({
                "fold": fold,
                "study_id": study_id,
                "metal": metal,
                "source_row_index": heldout.source_row_index,
                "condition_id": groups.loc[heldout.index],
                "measured_pct": heldout[target],
                "predicted_pct": estimates,
            }))

    results = pd.concat(predictions, ignore_index=True)
    if len(results) != len(data) or not results.source_row_index.is_unique:
        raise ValueError("Every observation must receive exactly one held-out prediction.")
    results["absolute_error_pp"] = (results.predicted_pct - results.measured_pct).abs()
    results["within_10_pp"] = 100 * results.absolute_error_pp.le(10)
    scores = results.groupby(["study_id", "metal"]).agg(
        rows=("measured_pct", "size"),
        mae_pp=("absolute_error_pp", "mean"),
        within_10_pp_percent=("within_10_pp", "mean"),
    )

    args.out.mkdir(parents=True, exist_ok=False)
    for study_id, metal, _, model in fit_models(data):
        folder = args.out / f"study-{study_id:02}"
        folder.mkdir(exist_ok=True)
        joblib.dump(model, folder / f"{metal}.joblib")
    results.to_csv(args.out / "heldout_predictions.csv", index=False)
    scores.to_csv(args.out / "metrics.csv")
    manifest = {
        "scope": "New acetic acid settings within the same measured study",
        "model": "Extra Trees",
        "features": FEATURES,
        "split": "Five folds grouped by identical model inputs, seed 2026",
        "validation_limit": "Model chosen using a separate split of the same data. New studies require independent validation.",
        "studies": {str(i): study_names[i - 1] for i in sorted(data.study_id.unique())},
        "rows": len(results),
        "input_sha256": {str(path): hashlib.sha256(path.read_bytes()).hexdigest()
                         for path in (args.prepared, args.source_with_references)},
        "mae_pp": float(results.absolute_error_pp.mean()),
        "within_10_pp_percent": float(results.within_10_pp.mean()),
        "equal_study_within_10_pp_percent": float(results.groupby("study_id").within_10_pp.mean().mean()),
    }
    (args.out / "run.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
