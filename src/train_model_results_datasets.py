"""Train Dataset 1 and Dataset 2 from the exact user-supplied cleaned CSVs."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INPUT_DIR = ROOT / "data/mini-project/Data_sets/04_Cleaned_Datasets"
OUT = ROOT / "artifacts/model-results-corrected-v1"
SEED = 42
METALS = ("Li", "Co", "Ni", "Mn")
CONDITIONS = [
    "temperature_C", "reaction_time_min", "acid_concentration_mol_L",
    "h2o2_concentration_vol_pct", "solid_to_liquid_ratio_g_L",
]
DATASETS = {
    "dataset1": {
        "label": "Dataset 1",
        "source": INPUT_DIR / "Paper_01_Nogueira_2026_Cleaned(1).csv",
        "features": CONDITIONS + ["acid_name", "inputNi", "inputMn", "inputCo"],
        "group_fields": ["inputNi", "inputMn", "inputCo", "acid_name"],
        "grouping_method": "Proxy groups from the three reported feed-composition fields and acid_name; no verified experiment or batch ID was present in the supplied file.",
    },
    "dataset2": {
        "label": "Dataset 2",
        "source": INPUT_DIR / "Paper_18_Ren_2025_Cleaned(1).csv",
        "features": CONDITIONS + ["acid_name", "Lithium content(%)", "Cobalt content(%)", "Nickel content(%)", "Manganese content(%)"],
        "group_fields": ["Lithium content(%)", "Cobalt content(%)", "Nickel content(%)", "Manganese content(%)", "canonical_smiles"],
        "grouping_method": "Proxy groups from the four reported feed-composition fields and canonical_smiles, matching the project preparation rule; the meaning of source Groups is not recorded as a verified experiment or batch ID.",
    },
}


def prepare(key: str, spec: dict) -> tuple[pd.DataFrame, dict]:
    source = spec["source"]
    data = pd.read_csv(source, encoding="utf-8-sig", low_memory=False)
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    data = data.copy()
    data["source_row_index"] = np.arange(len(data), dtype=int)
    if key == "dataset2":
        if not data["target_metal"].isin(METALS).all():
            raise ValueError("Dataset 2 contains target_metal values outside Li, Co, Ni and Mn.")
        for metal in METALS:
            data[f"recovery_{metal}_pct"] = pd.to_numeric(
                data["metal_recovery_pct"], errors="raise"
            ).where(data["target_metal"].eq(metal))
    targets = [f"recovery_{metal}_pct" for metal in METALS]
    missing = set(spec["features"] + targets + spec["group_fields"]) - set(data.columns)
    if missing:
        raise ValueError(f"{spec['label']} is missing required columns: {sorted(missing)}")
    data["experiment_group"] = data.groupby(
        spec["group_fields"], dropna=False, sort=True
    ).ngroup().astype(str)
    prepared = data[["source_row_index", "experiment_group", *spec["features"], *targets]]
    if prepared["experiment_group"].nunique() < 3:
        raise ValueError(f"{spec['label']} has fewer than three usable proxy groups.")
    return prepared, {
        "source_file": str(source.relative_to(ROOT)),
        "source_sha256": source_hash,
        "source_rows": int(len(data)),
        "grouping_method": spec["grouping_method"],
        "group_count": int(prepared["experiment_group"].nunique()),
        "features": spec["features"],
        "targets": targets,
    }


def add_run_details(run_dir: Path, prepared: pd.DataFrame, spec: dict, source_info: dict) -> None:
    run_path = run_dir / "run.json"
    run = json.loads(run_path.read_text(encoding="utf-8"))
    train_rows = np.asarray(run["training_rows"], dtype=int)
    heldout_rows = np.asarray(run["heldout_rows"], dtype=int)
    groups = prepared["experiment_group"]
    run.update({
        **source_info,
        "display_name": spec["label"],
        "split_method": "GroupShuffleSplit",
        "n_splits": 1,
        "test_size": 0.2,
        "split_seed": SEED,
        "train_group_count": int(groups.iloc[train_rows].nunique()),
        "heldout_group_count": int(groups.iloc[heldout_rows].nunique()),
        "hyperparameter_tuning": "No tuning. Candidate estimator settings are fixed in src/models/; the same grouped holdout was used for all candidates.",
    })

    rows = []
    for metal in METALS:
        target = f"recovery_{metal}_pct"
        y = pd.to_numeric(prepared[target], errors="raise")
        training = y.iloc[train_rows].dropna()
        heldout = y.iloc[heldout_rows].dropna()
        if len(training) < 2 or len(heldout) < 2:
            raise ValueError(f"{spec['label']} {metal} needs at least two labels in each split.")
        median = float(training.median())
        for position, actual in heldout.items():
            rows.append({
                "row_id": int(prepared.loc[position, "source_row_index"]),
                "metal": metal,
                "model": "median_baseline",
                "y_true": float(actual),
                "y_pred": median,
            })

    for model_dir in sorted(p for p in run_dir.iterdir() if p.is_dir() and p.name != "median_baseline"):
        for metal_dir in sorted(p for p in model_dir.iterdir() if p.is_dir()):
            prediction_path = metal_dir / "predictions.csv"
            if not prediction_path.exists():
                continue
            prediction = pd.read_csv(prediction_path)
            for row in prediction.itertuples(index=False):
                rows.append({
                    "row_id": int(prepared.loc[int(row.input_row_index), "source_row_index"]),
                    "metal": metal_dir.name,
                    "model": model_dir.name,
                    "y_true": float(row.measured_recovery_pct),
                    "y_pred": float(row.predicted_recovery_pct),
                })
    pd.DataFrame(rows).to_csv(run_dir / "held_out_predictions.csv", index=False)
    baseline = pd.DataFrame(rows)
    baseline = baseline[baseline.model.eq("median_baseline")]
    metric_rows = []
    for metal, group in baseline.groupby("metal"):
        error = group.y_true - group.y_pred
        metric_rows.append({
            "metal": metal, "model": "median_baseline",
            "training_rows": int(pd.to_numeric(prepared[f"recovery_{metal}_pct"], errors="raise").iloc[train_rows].notna().sum()),
            "heldout_rows": len(group),
            "mae_pp": float(error.abs().mean()),
            "rmse_pp": float(np.sqrt(np.mean(error.to_numpy() ** 2))),
            "r2": float(1 - np.sum(error.to_numpy() ** 2) / np.sum((group.y_true - group.y_true.mean()).to_numpy() ** 2)) if group.y_true.nunique() > 1 else None,
            "within_10_pp_percent": float(100 * (error.abs() <= 10).mean()),
        })
    baseline_dir = run_dir / "median_baseline"
    baseline_dir.mkdir(exist_ok=True)
    pd.DataFrame(metric_rows).to_csv(baseline_dir / "metrics.csv", index=False)
    for metal, group in baseline.groupby("metal"):
        group[["row_id", "y_true", "y_pred"]].rename(columns={
            "row_id": "source_row_index",
            "y_true": "measured_recovery_pct",
            "y_pred": "predicted_recovery_pct",
        }).to_csv(baseline_dir / f"{metal}_predictions.csv", index=False)
    for model_dir in [p for p in run_dir.iterdir() if p.is_dir()]:
        if model_dir.name == "median_baseline":
            model_metrics = metric_rows
        else:
            model_metrics = [m for m in run["metrics"] if m["model"] == model_dir.name]
        model_run_path = model_dir / "run.json"
        if model_run_path.exists():
            model_run = json.loads(model_run_path.read_text(encoding="utf-8"))
            model_run.update({k: v for k, v in run.items() if k != "metrics"})
            model_run["metrics"] = model_metrics
            model_run_path.write_text(json.dumps(model_run, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    run["metrics"] = [m for m in run["metrics"] if m["model"] != "median_baseline"] + metric_rows
    run_path.write_text(json.dumps(run, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def main() -> None:
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUT}")
    prepared_dir = OUT / "prepared"
    prepared_dir.mkdir(parents=True)
    for key, spec in DATASETS.items():
        prepared, source_info = prepare(key, spec)
        csv_path = prepared_dir / f"{key}.csv"
        prepared.to_csv(csv_path, index=False)
        run_dir = OUT / key
        command = [
            sys.executable, "-m", "src.train", str(csv_path),
            "--domain", f"{spec['label']} supplied cleaned CSV",
            "--group", "experiment_group",
            "--metals", *METALS,
            "--features", *spec["features"],
            "--out", str(run_dir),
            "--seed", str(SEED),
        ]
        subprocess.run(command, cwd=ROOT, check=True)
        add_run_details(run_dir, prepared, spec, source_info)
        print(f"Trained {spec['label']} from {source_info['source_file']} ({len(prepared)} rows, {source_info['group_count']} proxy groups).")


if __name__ == "__main__":
    main()
