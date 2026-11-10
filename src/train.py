"""Compare recovery regressors on a user-supplied, curated dataset."""

import argparse
import hashlib
import json
from pathlib import Path
from shutil import make_archive

import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.dummy import DummyRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline

from .artifacts import export_model
from .models.krr import CATEGORICAL_FEATURES, NUMERIC_FEATURES, predict_krr
from .models.recovery import candidates

METALS = ("Li", "Co", "Ni", "Mn", "Mg")


def main() -> None:
    """Fit and score candidates only when the dataset and scope are supplied."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--domain", required=True, help="Reviewed source and process cohort")
    parser.add_argument("--group", required=True, help="Independent experiment, batch, or study ID column")
    parser.add_argument("--metals", nargs="+", choices=METALS, required=True)
    parser.add_argument("--features", nargs="+", required=True)
    parser.add_argument("--out", type=Path, required=True, help="New run directory")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--exploratory-holdout-acids", nargs="+",
        help="Allow a pooled exploratory run with these leachants held out across all sources",
    )
    args = parser.parse_args()

    if "07_Model_Ready" in args.csv.parts:
        parser.error("Provide curated data with original feature missingness.")
    if len(set(args.metals)) != len(args.metals):
        parser.error("List each target metal once.")
    if args.group in args.features:
        parser.error("The grouping column cannot be a predictor.")
    invalid = set(args.features) - NUMERIC_FEATURES - CATEGORICAL_FEATURES
    if invalid:
        parser.error(f"Unsupported predictors: {sorted(invalid)}")

    data = pd.read_csv(args.csv)
    if ("source_paper_id" in data and data["source_paper_id"].nunique() > 1
            and not args.exploratory_holdout_acids):
        parser.error("Run each paper separately.")
    if args.exploratory_holdout_acids and args.group != "acid_name":
        parser.error("The exploratory leachant holdout requires --group acid_name.")
    targets = {metal: f"recovery_{metal}_pct" for metal in args.metals}
    required = set(args.features) | set(targets.values()) | {args.group}
    missing = required - set(data.columns)
    if missing:
        parser.error(f"Missing columns: {sorted(missing)}")
    if data[args.group].isna().any() or data[args.group].nunique() < 3:
        parser.error("Provide at least three independent groups with no missing IDs.")
    numeric = [name for name in args.features if name in NUMERIC_FEATURES]
    categorical = [name for name in args.features if name in CATEGORICAL_FEATURES]
    data[numeric] = data[numeric].apply(pd.to_numeric, errors="raise")
    if np.isinf(data[numeric].to_numpy(dtype=float)).any():
        parser.error("Numeric predictors cannot contain infinity.")

    groups = data[args.group]
    if args.exploratory_holdout_acids:
        unknown = set(args.exploratory_holdout_acids) - set(groups)
        if unknown:
            parser.error(f"Holdout leachants not found: {sorted(unknown)}")
        mask = groups.isin(args.exploratory_holdout_acids).to_numpy()
        train_rows, heldout_rows = np.flatnonzero(~mask), np.flatnonzero(mask)
    else:
        splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=args.seed)
        train_rows, heldout_rows = next(splitter.split(data, groups=groups))
    tasks = {}
    for metal, target in targets.items():
        observed = pd.to_numeric(data[target], errors="raise")
        values = observed.dropna().to_numpy(dtype=float)
        if not values.size or not np.isfinite(values).all() or ((values < 0) | (values > 100)).any():
            parser.error(f"{target} must contain finite observed recovery percentages in [0, 100].")
        if values.max() <= 1:
            parser.error(f"{target} looks like a 0–1 fraction. Verify units.")
        train = observed.iloc[train_rows].dropna()
        heldout = observed.iloc[heldout_rows].dropna()
        if len(train) < 2 or len(heldout) < 2:
            parser.error(f"{target} needs at least two observed labels on each side of the split.")
        tasks[metal] = (train, heldout)

    models = {}
    metrics = []
    for metal, (train, heldout) in tasks.items():
        x_train = data.loc[train.index, args.features]
        x_heldout = data.loc[heldout.index, args.features]
        pipelines = candidates(numeric, categorical, args.seed)
        baseline = clone(pipelines["krr"].named_steps["preprocess"])
        pipelines["median_baseline"] = make_pipeline(baseline, DummyRegressor(strategy="median"))
        for name, pipeline in pipelines.items():
            pipeline.fit(x_train, train)
            prediction = predict_krr(pipeline, x_heldout)
            metrics.append({
                "metal": metal, "model": name,
                "training_rows": len(train), "heldout_rows": len(heldout),
                "mae_pp": float(mean_absolute_error(heldout, prediction)),
                "rmse_pp": float(np.sqrt(mean_squared_error(heldout, prediction))),
                "r2": float(r2_score(heldout, prediction)) if heldout.nunique() > 1 else None,
                "within_10_pp_percent": float(100 * np.mean(np.abs(heldout.to_numpy() - prediction) <= 10)),
            })
            if name != "median_baseline":
                models.setdefault(name, {})[metal] = (pipeline, heldout, prediction)

    args.out.mkdir(parents=True, exist_ok=False)
    manifest = {
        "exploratory_holdout_acids": args.exploratory_holdout_acids,
        "domain": args.domain, "dataset_sha256": hashlib.sha256(args.csv.read_bytes()).hexdigest(),
        "seed": args.seed, "group_column": args.group,
        "training_rows": train_rows.tolist(), "heldout_rows": heldout_rows.tolist(),
        "features": args.features, "targets": targets, "scikit_learn": sklearn.__version__,
        "metrics": metrics,
    }
    for name, metal_models in models.items():
        directory = args.out / name
        for metal, (pipeline, measured, predicted) in metal_models.items():
            export_model(directory / metal, name, metal, pipeline, measured, predicted)
        model_metrics = [row for row in metrics if row["model"] == name]
        pd.DataFrame(model_metrics).to_csv(directory / "metrics.csv", index=False)
        model_manifest = {**manifest, "metrics": model_metrics}
        (directory / "run.json").write_text(
            json.dumps(model_manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
        make_archive(str(args.out / name), "zip", root_dir=args.out, base_dir=name)
    (args.out / "run.json").write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
