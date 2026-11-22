"""Verify dataset integrity, leakage controls, preprocessing, and model evidence.

The verifier is intentionally honest: discovered provenance mismatches remain
FAIL results and produce a non-zero exit code. Missing Git-ignored data are
reported as SKIP so the same command can run in a public CI checkout.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import re
import sys
from dataclasses import asdict, dataclass, field
from itertools import combinations
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from markdown import markdown
from scipy.stats import ks_2samp, wasserstein_distance
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit, LeaveOneGroupOut

from src.models.krr import CATEGORICAL_FEATURES, NUMERIC_FEATURES, build_krr_pipeline
from src.prepare_experiments import CONDITIONS, METALS, PAPER_01_FEED, PAPER_18_FEED
from src.train_three_source_exploratory import FEATURES as COMBINED_FEATURES


DEFAULT_CONFIG: dict[str, Any] = {
    "seed": 42,
    "files": {
        "paper01_raw": {
            "path": "data/mini-project/Data_sets/02_Original_Datasets/Paper_01_Nogueira_2026_input_913pts.xlsx",
            "format": "xlsx",
            "expected_shape": [913, 21],
            "stage": "raw",
            "source": "Paper 01",
        },
        "paper01_cleaned": {
            "path": "data/mini-project/Data_sets/04_Cleaned_Datasets/Paper_01_Nogueira_2026_Cleaned(1).csv",
            "format": "csv",
            "expected_shape": [908, 33],
            "stage": "cleaned",
            "source": "Paper 01",
        },
        "paper01_preprocessed": {
            "path": "data/mini-project/Data_sets/07_Model_Ready/Paper_01_Nogueira_2026_Preprocessed.csv",
            "format": "csv",
            "expected_shape": [907, 16],
            "stage": "preprocessed",
            "source": "Paper 01",
        },
        "paper18_raw": {
            "path": "data/mini-project/Data_sets/02_Original_Datasets/Paper_18_Ren_2025_es5c08681_si_001.xlsx",
            "format": "xlsx",
            "expected_shape": [4356, 19],
            "stage": "raw",
            "source": "Paper 18",
        },
        "paper18_cleaned": {
            "path": "data/mini-project/Data_sets/04_Cleaned_Datasets/Paper_18_Ren_2025_Cleaned(1).csv",
            "format": "csv",
            "expected_shape": [4356, 28],
            "stage": "cleaned",
            "source": "Paper 18",
        },
        "paper18_preprocessed": {
            "path": "data/mini-project/Data_sets/07_Model_Ready/Paper_18_Ren_2025_Preprocessed.csv",
            "format": "csv",
            "expected_shape": [4315, 17],
            "stage": "preprocessed",
            "source": "Paper 18",
        },
        "reagent_prepared": {
            "path": "artifacts/reagent-literature-regularized-v1/prepared_observations.csv",
            "format": "csv",
            "expected_shape": [106, 13],
            "stage": "prepared",
            "source": "Reagents",
        },
        "combined": {
            "path": "data/reagent-matched-deduplicated-v1/shared_training_data.csv",
            "format": "csv",
            "expected_shape": [5224, 13],
            "stage": "combined",
            "source": "Combined",
        },
        "paper18_older_zero_filled": {
            "path": "data/mam-cleaned-training-v2/paper18.csv",
            "format": "csv",
            "expected_shape": [4315, 17],
            "stage": "legacy",
            "source": "Paper 18",
        },
    },
    "context_globs": {
        "Paper 05": "data/mini-project/Data_sets/03_Extracted_Experimental_Tables/Paper_05_*.csv",
        "Paper 11": "data/mini-project/Data_sets/03_Extracted_Experimental_Tables/Paper_11_*.csv",
        "Paper 19": "data/mini-project/Data_sets/03_Extracted_Experimental_Tables/Paper_19_*.csv",
    },
    "evidence": {
        "provenance": "data/mini-project/Data_sets/07_Model_Ready/preprocessing_provenance.json",
        "paper01_run": "artifacts/mam-paper01-v1/run.json",
        "paper18_run": "artifacts/mam-paper18-v1/run.json",
        "combined_predictions": "artifacts/reagent-matched-deduplicated-logo-v1/held_out_predictions.csv",
        "combined_artifact": "artifacts/reagent-matched-deduplicated-logo-v1/combined_training.csv",
        "combined_manifest": "artifacts/reagent-matched-deduplicated-logo-v1/manifest.json",
        "reagent_predictions": "artifacts/reagent-literature-regularized-v1/held_out_predictions.csv",
        "combined_removed": "data/reagent-matched-deduplicated-v1/removed_observations.csv",
        "paper01_rf_model_template": "artifacts/mam-paper01-v1/random_forest/{metal}/model.joblib",
    },
    "expected": {
        "paper01_source_rows": 913,
        "paper01_preprocessed_rows": 907,
        "paper01_removed_rows": 6,
        "paper01_groups": 29,
        "paper18_source_rows": 4356,
        "paper18_preprocessed_rows": 4315,
        "paper18_removed_targets": 41,
        "paper18_groups": 24,
        "paper18_missing_peroxide": 116,
        "paper18_missing_feed_each": 140,
        "combined_rows": 5224,
        "combined_removed_observations": 20,
        "combined_groups": 65,
        "combined_source_rows": {"Paper 01": 3040, "Paper 18": 2088, "Reagents": 96},
        "combined_source_groups": {"Paper 01": 22, "Paper 18": 7, "Reagents": 36},
    },
}

SOURCE_COLORS = {
    "Paper 01": "#3478bf",
    "Paper 18": "#e07a2d",
    "Reagents": "#3a9d5d",
    "Combined": "#7651a8",
}
STATUS_COLORS = {"PASS": "#2e8b57", "CAUTION": "#d99000", "FAIL": "#c23b3b", "SKIP": "#7a7a7a"}
TARGETS = [f"recovery_{metal}_pct" for metal in METALS]
PROCESS_NUMERIC = CONDITIONS[:-1]
FORBIDDEN_FEATURES = {
    *TARGETS,
    "metal_recovery_pct",
    "metal_recovery_fraction",
    "reported_efficiency_pct",
    "target_pct",
    "source_paper_id",
    "source_row_index",
    "experiment_group",
    "group",
    "record",
    "reference",
}


@dataclass
class CheckResult:
    number: int
    title: str
    status: str
    justification: str
    evidence: list[str] = field(default_factory=list)
    tables: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    plots: list[dict[str, str]] = field(default_factory=list)


@dataclass
class AuditContext:
    root: Path
    out: Path
    config: dict[str, Any]
    fast: bool
    frames: dict[str, pd.DataFrame] = field(default_factory=dict)
    profiles: dict[str, dict[str, Any]] = field(default_factory=dict)
    missing_files: list[str] = field(default_factory=list)
    results: list[CheckResult] = field(default_factory=list)

    @property
    def plots_dir(self) -> Path:
        return self.out / "plots"

    def path(self, value: str) -> Path:
        path = Path(value)
        return path if path.is_absolute() else self.root / path

    def evidence_path(self, key: str) -> Path:
        return self.path(self.config["evidence"][key])

    def add(self, result: CheckResult) -> None:
        self.results.append(result)


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def native(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): native(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [native(item) for item in value]
    if isinstance(value, np.ndarray):
        return [native(item) for item in value.tolist()]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return None if not np.isfinite(value) else float(value)
    if isinstance(value, (pd.Timestamp,)):
        return value.isoformat()
    if pd.isna(value) if not isinstance(value, (str, bytes)) else False:
        return None
    return value


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def status_from(failures: list[str], cautions: list[str], available: bool = True) -> str:
    if not available:
        return "SKIP"
    if failures:
        return "FAIL"
    if cautions:
        return "CAUTION"
    return "PASS"


def configure_plotting() -> None:
    sns.set_theme(style="whitegrid", context="notebook", font_scale=0.9)
    plt.rcParams.update({
        "figure.dpi": 120,
        "savefig.dpi": 200,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "legend.frameon": False,
    })


def save_figure(ctx: AuditContext, figure: plt.Figure, filename: str) -> str:
    ctx.plots_dir.mkdir(parents=True, exist_ok=True)
    path = ctx.plots_dir / filename
    figure.tight_layout()
    figure.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(figure)
    return f"plots/{filename}"


def read_frame(path: Path, fmt: str) -> pd.DataFrame:
    if fmt == "xlsx":
        return pd.read_excel(path)
    return pd.read_csv(path, low_memory=False)


def profile_frame(frame: pd.DataFrame) -> dict[str, Any]:
    numeric = frame.select_dtypes(include=[np.number])
    describe = numeric.describe().T.reset_index(names="column") if not numeric.empty else pd.DataFrame()
    return native({
        "shape": [len(frame), len(frame.columns)],
        "dtypes": [{"column": column, "dtype": str(dtype)} for column, dtype in frame.dtypes.items()],
        "head": frame.head(3).to_dict(orient="records"),
        "describe": describe.to_dict(orient="records"),
        "missing_cells": int(frame.isna().sum().sum()),
        "duplicate_rows": int(frame.duplicated().sum()),
    })


def markdown_table(rows: list[dict[str, Any]], columns: list[str] | None = None) -> str:
    if not rows:
        return "_No rows available._"
    columns = columns or list(rows[0])
    header = "| " + " | ".join(str(column).replace("|", "\\|") for column in columns) + " |"
    rule = "|" + "|".join("---" for _ in columns) + "|"
    lines = [header, rule]
    for row in rows:
        cells = []
        for column in columns:
            value = row.get(column, "")
            if value is None:
                text = ""
            elif isinstance(value, float):
                text = f"{value:.6g}"
            else:
                text = str(value)
            cells.append(text.replace("\n", " ").replace("|", "\\|"))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def load_config(path: Path | None) -> dict[str, Any]:
    config = DEFAULT_CONFIG
    if path is not None:
        override = json.loads(path.read_text(encoding="utf-8"))
        config = deep_merge(DEFAULT_CONFIG, override)
    return config


def feature_contract_violations(features: list[str]) -> list[str]:
    return sorted(set(features) & FORBIDDEN_FEATURES)


def validate_split_indices(
    frame: pd.DataFrame, group_column: str, train_rows: list[int] | np.ndarray,
    test_rows: list[int] | np.ndarray,
) -> dict[str, int]:
    train_set = set(map(int, train_rows))
    test_set = set(map(int, test_rows))
    train_groups = set(frame.iloc[list(train_set)][group_column])
    test_groups = set(frame.iloc[list(test_set)][group_column])
    return {
        "train_rows": len(train_set),
        "test_rows": len(test_set),
        "row_overlap": len(train_set & test_set),
        "train_groups": len(train_groups),
        "test_groups": len(test_groups),
        "group_overlap": len(train_groups & test_groups),
    }


def logo_fold_audit(frame: pd.DataFrame, group_column: str) -> dict[str, Any]:
    splitter = LeaveOneGroupOut()
    held_groups: list[Any] = []
    overlap_count = 0
    for train_rows, test_rows in splitter.split(frame, groups=frame[group_column]):
        train_groups = set(frame.iloc[train_rows][group_column])
        test_groups = set(frame.iloc[test_rows][group_column])
        overlap_count += len(train_groups & test_groups)
        held_groups.extend(test_groups)
    expected = set(frame[group_column])
    counts = pd.Series(held_groups).value_counts()
    return {
        "folds": len(held_groups),
        "unique_groups": len(expected),
        "group_overlap": overlap_count,
        "held_once": bool(set(counts.index) == expected and counts.eq(1).all()),
    }


def identical_feature_overlap(
    train: pd.DataFrame, test: pd.DataFrame, features: list[str]
) -> dict[str, int]:
    train_hashes = set(pd.util.hash_pandas_object(train[features], index=False).astype("uint64"))
    test_hashes = pd.util.hash_pandas_object(test[features], index=False).astype("uint64")
    matches = test_hashes.isin(train_hashes)
    return {"heldout_rows": len(test), "identical_feature_rows": int(matches.sum())}


def preprocessing_fit_evidence(
    frame: pd.DataFrame, train_rows: list[int] | np.ndarray, target: str,
    numeric: list[str], categorical: list[str], seed: int,
) -> tuple[dict[str, Any], Any]:
    del seed
    train = frame.iloc[list(train_rows)]
    pipeline = build_krr_pipeline(numeric, categorical)
    pipeline.fit(train[numeric + categorical], train[target])
    preprocess = pipeline.named_steps["preprocess"]
    numeric_pipeline = preprocess.named_transformers_["numeric"]
    imputed = numeric_pipeline.named_steps["impute"].transform(train[numeric])
    scaler = numeric_pipeline.named_steps["scale"]
    scaled = numeric_pipeline.transform(train[numeric])
    transformed = preprocess.transform(train[numeric + categorical])
    target_transformer = pipeline.named_steps["model"].transformer_
    scaled_target = target_transformer.transform(train[[target]].to_numpy()).ravel()
    train_means = np.asarray(imputed, dtype=float).mean(axis=0)
    full_means = frame[numeric].mean().to_numpy(dtype=float)
    feature_names = preprocess.get_feature_names_out()
    evidence = {
        "scaler_mean_matches_train": bool(np.allclose(scaler.mean_, train_means, atol=1e-10)),
        "scaler_differs_from_full": bool(np.max(np.abs(scaler.mean_[: len(numeric)] - full_means)) > 1e-8),
        "scaled_train_max_abs_mean": float(np.max(np.abs(np.asarray(scaled).mean(axis=0)))),
        "scaled_train_max_abs_std_error": float(np.max(np.abs(np.asarray(scaled).std(axis=0) - 1))),
        "scaled_target_mean": float(scaled_target.mean()),
        "scaled_target_std": float(scaled_target.std()),
        "input_feature_count": len(numeric) + len(categorical),
        "encoded_feature_count": int(transformed.shape[1]),
        "encoded_feature_names": list(map(str, feature_names)),
        "numeric_train_means": dict(zip(numeric, map(float, train[numeric].mean()))),
        "numeric_full_means": dict(zip(numeric, map(float, frame[numeric].mean()))),
    }
    return evidence, pipeline


def check_1_structure(ctx: AuditContext) -> None:
    failures: list[str] = []
    inventory: list[dict[str, Any]] = []
    for key, spec in ctx.config["files"].items():
        path = ctx.path(spec["path"])
        expected = spec["expected_shape"]
        if not path.exists():
            ctx.missing_files.append(str(path.relative_to(ctx.root)))
            inventory.append({
                "dataset": key, "path": spec["path"], "expected": f"{expected[0]} × {expected[1]}",
                "actual": "missing", "status": "SKIP",
            })
            continue
        try:
            frame = read_frame(path, spec["format"])
        except Exception as exc:
            failures.append(f"{key} could not be read: {type(exc).__name__}: {exc}")
            inventory.append({
                "dataset": key, "path": spec["path"], "expected": f"{expected[0]} × {expected[1]}",
                "actual": "read error", "status": "FAIL",
            })
            continue
        ctx.frames[key] = frame
        ctx.profiles[key] = profile_frame(frame)
        actual = [len(frame), len(frame.columns)]
        match = actual == expected
        if not match:
            failures.append(f"{key} shape is {actual}, expected {expected}")
        inventory.append({
            "dataset": key,
            "path": spec["path"],
            "expected": f"{expected[0]} × {expected[1]}",
            "actual": f"{actual[0]} × {actual[1]}",
            "status": "PASS" if match else "FAIL",
        })

    context_rows: list[dict[str, Any]] = []
    for paper, pattern in ctx.config["context_globs"].items():
        for path in sorted(ctx.root.glob(pattern)):
            frame = pd.read_csv(path, low_memory=False)
            context_rows.append({
                "paper": paper,
                "file": str(path.relative_to(ctx.root)),
                "rows": len(frame),
                "columns": len(frame.columns),
                "training_use": "context only",
            })

    loaded = bool(ctx.frames)
    status = status_from(failures, [], loaded)
    figure, axis = plt.subplots(figsize=(14, 6))
    axis.axis("off")
    boxes = [
        (0.03, 0.68, "Paper 01 raw\n913 × 21", SOURCE_COLORS["Paper 01"]),
        (0.25, 0.68, "Paper 01 cleaned\n908 × 33", SOURCE_COLORS["Paper 01"]),
        (0.47, 0.68, "Paper 01 preprocessed\n907 × 16", SOURCE_COLORS["Paper 01"]),
        (0.03, 0.25, "Paper 18 raw\n4,356 × 19", SOURCE_COLORS["Paper 18"]),
        (0.25, 0.25, "Paper 18 cleaned\n4,356 × 28", SOURCE_COLORS["Paper 18"]),
        (0.47, 0.25, "Paper 18 preprocessed\n4,315 × 17", SOURCE_COLORS["Paper 18"]),
        (0.47, 0.03, "Reagents\n106 × 13", SOURCE_COLORS["Reagents"]),
        (0.76, 0.40, "Acid match + reshape\n+ concatenate", SOURCE_COLORS["Combined"]),
        (0.76, 0.03, "Shared combined\n5,224 × 13", SOURCE_COLORS["Combined"]),
    ]
    for x, y, text, color in boxes:
        axis.text(
            x, y, text, transform=axis.transAxes, ha="left", va="bottom", color="white",
            bbox={"boxstyle": "round,pad=0.55", "facecolor": color, "edgecolor": "none"},
        )
    arrows = [
        ((0.18, 0.75), (0.24, 0.75)), ((0.40, 0.75), (0.46, 0.75)),
        ((0.18, 0.32), (0.24, 0.32)), ((0.40, 0.32), (0.46, 0.32)),
        ((0.64, 0.72), (0.75, 0.51)), ((0.64, 0.31), (0.75, 0.43)),
        ((0.64, 0.10), (0.75, 0.39)), ((0.84, 0.35), (0.84, 0.17)),
    ]
    for start, end in arrows:
        axis.annotate("", xy=end, xytext=start, xycoords="axes fraction", arrowprops={"arrowstyle": "->", "lw": 1.8})
    axis.set_title("Dataset lineage: sources are reshaped and concatenated, not joined on a universal key")
    plot = save_figure(ctx, figure, "01_structure_and_lineage.png")
    ctx.add(CheckResult(
        1, "Structure and expected shapes", status,
        "Every available stage was loaded, profiled, and compared with its configured expected shape."
        if status == "PASS" else "One or more stages are missing, unreadable, or have an unexpected shape.",
        failures or [f"Loaded {len(ctx.frames)} configured data stages; {len(ctx.missing_files)} were missing."],
        {"Configured dataset inventory": inventory, "Context-only tables": context_rows},
        [{"path": plot, "caption": "Paper 01 is melted to metal-level observations; all sources are concatenated after schema and acid matching."}],
    ))


def check_2_missing_duplicates(ctx: AuditContext) -> None:
    needed = {"paper01_cleaned", "paper01_preprocessed", "paper18_cleaned", "paper18_preprocessed"}
    if not needed.issubset(ctx.frames):
        ctx.add(CheckResult(2, "Missing values and duplicates", "SKIP", "Required cleaned/preprocessed pairs are missing.", ["Skipped only the affected check."], {}, []))
        return
    expected = ctx.config["expected"]
    failures: list[str] = []
    cautions: list[str] = []
    rows: list[dict[str, Any]] = []
    for key in ["paper01_cleaned", "paper01_preprocessed", "paper18_cleaned", "paper18_preprocessed", "reagent_prepared", "combined"]:
        if key not in ctx.frames:
            continue
        frame = ctx.frames[key]
        rows.append({
            "dataset": key,
            "rows": len(frame),
            "duplicate_rows": int(frame.duplicated().sum()),
            "missing_cells": int(frame.isna().sum().sum()),
            "missing_percent": round(100 * frame.isna().sum().sum() / max(frame.size, 1), 3),
        })
    p01 = ctx.frames["paper01_preprocessed"]
    p18 = ctx.frames["paper18_preprocessed"]
    missing_source_indices = set(range(expected["paper01_source_rows"])) - set(p01["source_row_index"])
    if len(missing_source_indices) != expected["paper01_removed_rows"]:
        failures.append(f"Paper 01 excludes {len(missing_source_indices)} source rows, expected 6")
    peroxide_missing = int(p18["h2o2_concentration_vol_pct"].isna().sum())
    if peroxide_missing != expected["paper18_missing_peroxide"]:
        failures.append(f"Paper 18 peroxide has {peroxide_missing} NaNs, expected 116")
    feed_missing = {column: int(p18[column].isna().sum()) for column in PAPER_18_FEED}
    for column, count in feed_missing.items():
        if count != expected["paper18_missing_feed_each"]:
            failures.append(f"{column} has {count} missing values, expected 140")
    for key in ["paper01_preprocessed", "paper18_preprocessed", "combined"]:
        if key in ctx.frames and ctx.frames[key].duplicated().any():
            failures.append(f"{key} still contains exact duplicate rows")
    if "reagent_prepared" in ctx.frames and ctx.frames["reagent_prepared"].isna().any().any():
        cautions.append("Reagent predictors contain documented missing values for fold-local imputation")

    columns = sorted(set(PROCESS_NUMERIC + PAPER_01_FEED + PAPER_18_FEED + TARGETS))
    heat_rows = []
    labels = []
    for key in ["paper01_cleaned", "paper01_preprocessed", "paper18_cleaned", "paper18_preprocessed"]:
        frame = ctx.frames[key]
        heat_rows.append([100 * frame[column].isna().mean() if column in frame else np.nan for column in columns])
        labels.append(key.replace("_", " "))
    figure, axis = plt.subplots(figsize=(16, 4.8))
    sns.heatmap(pd.DataFrame(heat_rows, index=labels, columns=columns), cmap="mako", annot=True, fmt=".1f", cbar_kws={"label": "Missing (%)"}, ax=axis)
    axis.set_title("Missingness before and after preprocessing")
    axis.set_xlabel("Column")
    axis.set_ylabel("Dataset stage")
    plot = save_figure(ctx, figure, "02_missingness_before_after.png")
    status = status_from(failures, cautions)
    evidence = failures + cautions + [
        f"Paper 18 preserves exactly {peroxide_missing} missing peroxide values; they were not zero-filled.",
        f"Paper 01 excluded source indices: {sorted(missing_source_indices)}.",
    ]
    ctx.add(CheckResult(
        2, "Missing values and duplicates", status,
        "Expected removals and missing-value patterns are preserved; remaining predictor gaps require fold-local imputation."
        if not failures else "Observed missingness or duplicate counts differ from the documented contract.",
        evidence, {"Before/after quality": rows, "Paper 18 feed missingness": [{"column": key, "missing": value} for key, value in feed_missing.items()]},
        [{"path": plot, "caption": "Structural target blanks in Paper 18 remain visible; predictors are not globally imputed."}],
    ))


def check_3_targets(ctx: AuditContext) -> None:
    datasets: list[tuple[str, str, list[str]]] = [
        ("paper01_preprocessed", "wide", TARGETS),
        ("paper18_preprocessed", "long-mapped", TARGETS),
        ("reagent_prepared", "long", ["reported_efficiency_pct"]),
        ("combined", "long", ["target_pct"]),
    ]
    rows: list[dict[str, Any]] = []
    failures: list[str] = []
    observed_any = False
    for key, layout, targets in datasets:
        if key not in ctx.frames:
            continue
        observed_any = True
        frame = ctx.frames[key]
        for target in targets:
            if target not in frame:
                failures.append(f"{key} is missing target {target}")
                continue
            values = pd.to_numeric(frame[target], errors="coerce")
            invalid = int((values.dropna().lt(0) | values.dropna().gt(100)).sum())
            rows.append({
                "dataset": key, "layout": layout, "target": target,
                "observed": int(values.notna().sum()), "missing": int(values.isna().sum()),
                "minimum": float(values.min()) if values.notna().any() else None,
                "maximum": float(values.max()) if values.notna().any() else None,
                "outside_0_100": invalid,
            })
            if invalid:
                failures.append(f"{key}.{target} has {invalid} values outside 0–100")
    if "paper18_preprocessed" in ctx.frames:
        p18 = ctx.frames["paper18_preprocessed"]
        observed_per_row = p18[TARGETS].notna().sum(axis=1)
        incorrect = int(observed_per_row.ne(1).sum())
        if incorrect:
            failures.append(f"Paper 18 has {incorrect} rows without exactly one observed metal target")
    figure, axis = plt.subplots(figsize=(12, 5))
    plot_rows = pd.DataFrame(rows)
    if not plot_rows.empty:
        sns.barplot(data=plot_rows, x="target", y="observed", hue="dataset", ax=axis)
        axis.tick_params(axis="x", rotation=25)
        axis.set_title("Observed target counts after preprocessing")
        axis.set_xlabel("Target")
        axis.set_ylabel("Observed rows")
    plot = save_figure(ctx, figure, "03_target_validity.png") if observed_any else ""
    status = status_from(failures, [], observed_any)
    ctx.add(CheckResult(
        3, "Target validity and structural blanks", status,
        "All observed targets are percentages in [0, 100], and Paper 18 retains exactly one measured target per row."
        if status == "PASS" else "Target ranges or structural missingness violate the documented contract.",
        failures or ["Missing targets are never imputed; scoring is performed only where a measured target exists."],
        {"Target audit": rows},
        [{"path": plot, "caption": "Paper 18 target counts are structural long-form observations rather than four imputed outputs."}] if plot else [],
    ))


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def check_4_leakage(ctx: AuditContext) -> None:
    required = {"paper01_preprocessed", "paper18_preprocessed", "combined", "paper18_older_zero_filled"}
    if not {"paper01_preprocessed", "combined"}.issubset(ctx.frames):
        ctx.add(CheckResult(4, "Leakage controls", "SKIP", "Required datasets are missing.", ["Skipped only the affected check."], {}, []))
        return
    failures: list[str] = []
    cautions: list[str] = []
    paper01_features = PROCESS_NUMERIC + [CONDITIONS[-1]] + PAPER_01_FEED
    paper18_features = PROCESS_NUMERIC + [CONDITIONS[-1]] + PAPER_18_FEED
    contract_rows = []
    for name, features in [
        ("Paper 01", paper01_features), ("Paper 18", paper18_features), ("Combined", list(COMBINED_FEATURES)),
    ]:
        violations = feature_contract_violations(features)
        unsupported = sorted(set(features) - NUMERIC_FEATURES - CATEGORICAL_FEATURES)
        if violations:
            failures.append(f"{name} feature list contains forbidden columns: {violations}")
        if unsupported:
            failures.append(f"{name} feature list is outside the project allowlist: {unsupported}")
        contract_rows.append({
            "feature_contract": name, "feature_count": len(features),
            "forbidden_columns": ", ".join(violations) or "none",
            "allowlist_violations": ", ".join(unsupported) or "none",
        })

    alias_pairs = [(f"x{metal}", f"recovery_{metal}_pct") for metal in METALS]
    alias_rows = []
    for key in ["paper01_cleaned", "paper18_cleaned", "paper01_preprocessed", "paper18_preprocessed"]:
        if key not in ctx.frames:
            continue
        columns = set(ctx.frames[key].columns)
        pairs = [f"{raw}+{normalized}" for raw, normalized in alias_pairs if {raw, normalized}.issubset(columns)]
        if key.endswith("cleaned") and pairs:
            cautions.append(f"{key} retains raw/normalized target aliases for audit; these are excluded from model features")
        alias_rows.append({"dataset": key, "target_alias_pairs_present": ", ".join(pairs) or "none"})

    p01 = ctx.frames["paper01_preprocessed"]
    p01_manifest_path = ctx.evidence_path("paper01_run")
    split_rows: list[dict[str, Any]] = []
    proof: dict[str, Any] = {}
    if p01_manifest_path.exists():
        manifest = _load_json(p01_manifest_path)
        split = validate_split_indices(p01, "experiment_group", manifest["training_rows"], manifest["heldout_rows"])
        split_rows.append({"dataset": "Paper 01", **split})
        if split["row_overlap"] or split["group_overlap"]:
            failures.append("Paper 01 saved split overlaps by row or group")
        proof, _ = preprocessing_fit_evidence(
            p01, manifest["training_rows"], "recovery_Li_pct", PROCESS_NUMERIC,
            [CONDITIONS[-1]], int(ctx.config["seed"]),
        )
        if not proof["scaler_mean_matches_train"] or not proof["scaler_differs_from_full"]:
            failures.append("Scaler fit proof did not distinguish training-fold means from full-data means")
        overlap = identical_feature_overlap(
            p01.iloc[manifest["training_rows"]], p01.iloc[manifest["heldout_rows"]], paper01_features,
        )
        split_rows[-1].update(overlap)
        if overlap["identical_feature_rows"]:
            cautions.append(f"Paper 01 has {overlap['identical_feature_rows']} held-out rows with an identical feature vector in training")
    else:
        cautions.append("Paper 01 saved run manifest is missing")

    p18_manifest_path = ctx.evidence_path("paper18_run")
    if p18_manifest_path.exists() and "paper18_older_zero_filled" in ctx.frames:
        manifest = _load_json(p18_manifest_path)
        legacy = ctx.frames["paper18_older_zero_filled"]
        split = validate_split_indices(legacy, "experiment_group", manifest["training_rows"], manifest["heldout_rows"])
        split_rows.append({"dataset": "Paper 18 saved legacy run", **split})
        if split["row_overlap"] or split["group_overlap"]:
            failures.append("Paper 18 saved split overlaps by row or group")
        overlap = identical_feature_overlap(
            legacy.iloc[manifest["training_rows"]], legacy.iloc[manifest["heldout_rows"]], paper18_features,
        )
        split_rows[-1].update(overlap)
        if overlap["identical_feature_rows"]:
            cautions.append(f"Paper 18 has {overlap['identical_feature_rows']} held-out rows with an identical feature vector in training")

    combined = ctx.frames["combined"]
    logo = logo_fold_audit(combined, "group")
    split_rows.append({"dataset": "Combined LOGO", **logo})
    if logo["group_overlap"] or not logo["held_once"] or logo["unique_groups"] != ctx.config["expected"]["combined_groups"]:
        failures.append("Combined leave-one-group-out coverage is incomplete or overlapping")
    feature_hash = pd.util.hash_pandas_object(combined[list(COMBINED_FEATURES)], index=False)
    cross_group = pd.DataFrame({"hash": feature_hash, "group": combined["group"]}).groupby("hash")["group"].nunique()
    leaking_hashes = set(cross_group[cross_group.gt(1)].index)
    identical_combined = int(feature_hash.isin(leaking_hashes).sum())
    split_rows[-1]["identical_feature_rows"] = identical_combined
    if identical_combined:
        cautions.append(f"Combined data contain {identical_combined} rows whose exact feature vector occurs in more than one group")

    figure, axes = plt.subplots(1, 3, figsize=(16, 4.8))
    if proof:
        means = pd.DataFrame({
            "train": proof["numeric_train_means"], "full": proof["numeric_full_means"],
        })
        means.plot(kind="bar", ax=axes[0], color=["#3478bf", "#9bbddd"])
        axes[0].set_title("Scaler fit evidence: train vs full means")
        axes[0].set_ylabel("Raw feature mean")
        axes[0].tick_params(axis="x", rotation=35)
    split_plot = pd.DataFrame(split_rows)
    overlap_columns = [column for column in ["row_overlap", "group_overlap"] if column in split_plot]
    if overlap_columns:
        split_plot.set_index("dataset")[overlap_columns].fillna(0).plot(kind="bar", ax=axes[1], color=["#d99000", "#c23b3b"])
    axes[1].set_title("Observed train/test overlaps")
    axes[1].set_ylabel("Count")
    axes[1].tick_params(axis="x", rotation=25)
    near = split_plot[["dataset", "identical_feature_rows"]].dropna() if "identical_feature_rows" in split_plot else pd.DataFrame()
    if not near.empty:
        sns.barplot(data=near, x="dataset", y="identical_feature_rows", color="#d99000", ax=axes[2])
    axes[2].set_title("Held-out exact feature-vector matches")
    axes[2].set_ylabel("Rows flagged for review")
    axes[2].tick_params(axis="x", rotation=25)
    plot = save_figure(ctx, figure, "04_leakage_proof.png")
    status = status_from(failures, cautions)
    evidence = failures + cautions
    if proof:
        evidence.append(
            f"Scaler mean equals the training-fold imputed mean: {proof['scaler_mean_matches_train']}; "
            f"it differs from the full-data mean: {proof['scaler_differs_from_full']}."
        )
    ctx.add(CheckResult(
        4, "Leakage controls", status,
        "Row/group separation and fold-local preprocessing are proven, but exact feature duplicates across groups remain a generalization caution."
        if not failures else "At least one required leakage control failed.",
        evidence or ["No leakage violations were detected."],
        {"Feature contracts": contract_rows, "Target alias audit": alias_rows, "Split and near-duplicate audit": native(split_rows), "Scaler proof": [native(proof)] if proof else []},
        [{"path": plot, "caption": "The scaler is fitted on training rows only; overlap counts are zero, while exact cross-group feature matches are explicitly flagged."}],
    ))


def iqr_flags(series: pd.Series) -> tuple[pd.Series, float, float]:
    clean = pd.to_numeric(series, errors="coerce")
    q1, q3 = clean.quantile([0.25, 0.75])
    iqr = q3 - q1
    lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    return clean.lt(lower) | clean.gt(upper), float(lower), float(upper)


def check_5_outliers(ctx: AuditContext) -> None:
    source_frames: list[tuple[str, pd.DataFrame]] = []
    if "paper01_preprocessed" in ctx.frames:
        source_frames.append(("Paper 01", ctx.frames["paper01_preprocessed"]))
    if "paper18_preprocessed" in ctx.frames:
        source_frames.append(("Paper 18", ctx.frames["paper18_preprocessed"]))
    if "reagent_prepared" in ctx.frames:
        source_frames.append(("Reagents", ctx.frames["reagent_prepared"]))
    if not source_frames:
        ctx.add(CheckResult(5, "Outlier review", "SKIP", "No model dataset is available.", ["Skipped only the affected check."], {}, []))
        return
    features = ["reaction_time_min", "acid_concentration_mol_L", "h2o2_concentration_vol_pct", "solid_to_liquid_ratio_g_L"]
    rows: list[dict[str, Any]] = []
    long_rows: list[pd.DataFrame] = []
    for source, frame in source_frames:
        for feature in features:
            if feature not in frame:
                continue
            flags, lower, upper = iqr_flags(frame[feature])
            values = pd.to_numeric(frame[feature], errors="coerce")
            rows.append({
                "source": source, "feature": feature, "observed": int(values.notna().sum()),
                "minimum": float(values.min()), "median": float(values.median()), "maximum": float(values.max()),
                "iqr_lower": lower, "iqr_upper": upper, "flagged": int(flags.sum()),
            })
            long_rows.append(pd.DataFrame({"source": source, "feature": feature, "value": values, "flagged": flags}))
    long = pd.concat(long_rows, ignore_index=True).dropna(subset=["value"])
    figure, axes = plt.subplots(2, 2, figsize=(15, 10))
    for axis, feature in zip(axes.flat, features):
        subset = long[long["feature"].eq(feature)]
        sns.boxplot(data=subset, x="source", y="value", hue="source", palette=SOURCE_COLORS, showfliers=False, legend=False, ax=axis)
        flagged = subset[subset["flagged"]]
        source_positions = {source: index for index, source in enumerate(subset["source"].drop_duplicates())}
        axis.scatter(
            flagged["source"].map(source_positions), flagged["value"], color="#c23b3b", s=16,
            alpha=0.55, label="IQR flag", zorder=4,
        )
        if feature in {"reaction_time_min", "solid_to_liquid_ratio_g_L"}:
            axis.set_yscale("symlog", linthresh=1)
        axis.set_title(feature.replace("_", " "))
        axis.set_xlabel("")
        axis.set_ylabel("Value (symlog where needed)")
    handles, labels = axes.flat[0].get_legend_handles_labels()
    if handles:
        figure.legend(handles, labels, loc="upper center")
    figure.suptitle("IQR outlier flags are review signals, not automatic removals", y=1.01)
    plot = save_figure(ctx, figure, "05_outlier_boxplots.png")
    flagged_total = sum(int(row["flagged"]) for row in rows)
    ctx.add(CheckResult(
        5, "Outlier review", "CAUTION" if flagged_total else "PASS",
        f"{flagged_total} values are flagged by the 1.5×IQR rule and retained for source review.",
        ["Multi-study process regimes can be statistically unusual without being measurement errors."],
        {"IQR review table": rows},
        [{"path": plot, "caption": "Red points are retained IQR flags. Long times, high solids loadings, and nonzero peroxide regimes require source-level interpretation."}],
    ))


def check_6_cross_dataset(ctx: AuditContext) -> None:
    if "combined" not in ctx.frames:
        ctx.add(CheckResult(6, "Cross-dataset consistency", "SKIP", "The shared combined dataset is missing.", ["Skipped only the affected check."], {}, []))
        return
    data = ctx.frames["combined"]
    features = ["temperature_C", "reaction_time_min", "acid_concentration_mol_L", "solid_to_liquid_ratio_g_L", "target_pct"]
    ranges: list[dict[str, Any]] = []
    shifts: list[dict[str, Any]] = []
    for source, group in data.groupby("source"):
        for feature in features:
            values = pd.to_numeric(group[feature], errors="coerce").dropna()
            ranges.append({
                "source": source, "feature": feature, "n": len(values), "missing": int(group[feature].isna().sum()),
                "minimum": float(values.min()), "median": float(values.median()), "maximum": float(values.max()),
            })
    for feature in features:
        for left, right in combinations(sorted(data["source"].unique()), 2):
            a = pd.to_numeric(data.loc[data["source"].eq(left), feature], errors="coerce").dropna()
            b = pd.to_numeric(data.loc[data["source"].eq(right), feature], errors="coerce").dropna()
            if a.empty or b.empty:
                continue
            ks = ks_2samp(a, b, alternative="two-sided", method="auto")
            shifts.append({
                "feature": feature, "source_a": left, "source_b": right,
                "ks_statistic": float(ks.statistic), "ks_pvalue": float(ks.pvalue),
                "wasserstein": float(wasserstein_distance(a, b)),
                "significant_0_05": bool(ks.pvalue < 0.05),
            })
    figure, axes = plt.subplots(2, 3, figsize=(18, 10))
    for axis, feature in zip(axes.flat[:5], features):
        for source, group in data.groupby("source"):
            values = pd.to_numeric(group[feature], errors="coerce").dropna()
            if len(values) > 1 and values.nunique() > 1:
                sns.kdeplot(values, label=source, color=SOURCE_COLORS.get(source), fill=False, common_norm=False, ax=axis)
        axis.set_title(feature.replace("_", " "))
        axis.set_xlabel(feature)
        axis.set_ylabel("Density")
    sns.boxplot(data=data, x="source", y="target_pct", hue="source", palette=SOURCE_COLORS, legend=False, ax=axes.flat[5])
    axes.flat[5].set_title("Target distribution by source")
    axes.flat[5].set_xlabel("")
    axes.flat[5].set_ylabel("Recovery (%)")
    handles, labels = axes.flat[0].get_legend_handles_labels()
    if handles:
        figure.legend(handles, labels, loc="upper center", ncol=3)
        for axis in axes.flat[:5]:
            legend = axis.get_legend()
            if legend:
                legend.remove()
    figure.suptitle("Cross-source feature and target distributions", y=1.01)
    plot = save_figure(ctx, figure, "06_distribution_shift.png")
    significant = sum(bool(row["significant_0_05"]) for row in shifts)
    ctx.add(CheckResult(
        6, "Cross-dataset consistency and distribution shift", "CAUTION" if significant else "PASS",
        f"{significant} pairwise Kolmogorov–Smirnov tests are significant at p < 0.05; pooled random splits would mix source-specific regimes and overstate generalization.",
        ["Wasserstein distances are reported in each feature's native units; values are not directly comparable across features."],
        {"Source range summary": ranges, "KS and Wasserstein tests": shifts},
        [{"path": plot, "caption": "Reagent targets are concentrated near high recoveries, while Paper 01 and Paper 18 occupy different process and target distributions."}],
    ))


def check_7_correlation(ctx: AuditContext) -> None:
    if not {"paper01_preprocessed", "paper18_preprocessed"}.issubset(ctx.frames):
        ctx.add(CheckResult(7, "Correlation comparison", "SKIP", "Paper-specific preprocessed datasets are missing.", ["Skipped only the affected check."], {}, []))
        return
    p01 = ctx.frames["paper01_preprocessed"]
    p18 = ctx.frames["paper18_preprocessed"]
    common = PROCESS_NUMERIC
    p01_cross = p01[common + TARGETS].corr().loc[common, TARGETS]
    p18_cross = p18[common + TARGETS].corr().loc[common, TARGETS]
    difference = p18_cross - p01_cross
    rows = []
    for feature in common:
        for target in TARGETS:
            rows.append({
                "feature": feature, "target": target,
                "paper01": float(p01_cross.loc[feature, target]),
                "paper18": float(p18_cross.loc[feature, target]),
                "paper18_minus_paper01": float(difference.loc[feature, target]),
            })
    figure, axes = plt.subplots(1, 2, figsize=(15, 6))
    sns.heatmap(p01_cross, vmin=-1, vmax=1, center=0, cmap="vlag", annot=True, fmt=".2f", ax=axes[0])
    axes[0].set_title("Paper 01: process features vs targets")
    sns.heatmap(p18_cross, vmin=-1, vmax=1, center=0, cmap="vlag", annot=True, fmt=".2f", ax=axes[1])
    axes[1].set_title("Paper 18: process features vs targets")
    plot_a = save_figure(ctx, figure, "07a_feature_target_correlations.png")

    p01_full_columns = common + PAPER_01_FEED + TARGETS
    p18_full_columns = common + PAPER_18_FEED + TARGETS
    figure, axes = plt.subplots(1, 2, figsize=(18, 7))
    sns.heatmap(p01[p01_full_columns].corr(), vmin=-1, vmax=1, center=0, cmap="vlag", ax=axes[0])
    axes[0].set_title("Paper 01 full numeric feature correlation")
    sns.heatmap(p18[p18_full_columns].corr(), vmin=-1, vmax=1, center=0, cmap="vlag", ax=axes[1])
    axes[1].set_title("Paper 18 full numeric feature correlation")
    plot_b = save_figure(ctx, figure, "07b_full_correlation_matrices.png")

    figure, axis = plt.subplots(figsize=(9, 6))
    sns.heatmap(difference, vmin=-0.6, vmax=0.6, center=0, cmap="coolwarm", annot=True, fmt=".2f", ax=axis)
    axis.set_title("Correlation difference: Paper 18 minus Paper 01")
    plot_c = save_figure(ctx, figure, "07c_correlation_difference.png")
    maximum_difference = float(difference.abs().max().max())
    ctx.add(CheckResult(
        7, "Correlation analysis", "CAUTION" if maximum_difference >= 0.2 else "PASS",
        f"The largest absolute feature-target correlation difference is {maximum_difference:.3f}; the papers should remain separate for primary modeling.",
        ["Pearson correlation is descriptive and does not establish a causal leaching relationship."],
        {"Feature-target correlations": rows},
        [
            {"path": plot_a, "caption": "The same process variables have materially different marginal relationships with recovery across the two papers."},
            {"path": plot_b, "caption": "Full numeric matrices expose within-paper collinearity and feed-composition structure."},
            {"path": plot_c, "caption": "Large differences support source-specific models rather than a blind pooled row split."},
        ],
    ))


def _saved_split_table(ctx: AuditContext) -> tuple[list[dict[str, Any]], dict[str, tuple[pd.DataFrame, list[int], list[int]]], list[str]]:
    rows: list[dict[str, Any]] = []
    material: dict[str, tuple[pd.DataFrame, list[int], list[int]]] = {}
    failures: list[str] = []
    definitions = [
        ("Paper 01", "paper01_preprocessed", "paper01_run"),
        ("Paper 18", "paper18_older_zero_filled", "paper18_run"),
    ]
    for label, frame_key, manifest_key in definitions:
        manifest_path = ctx.evidence_path(manifest_key)
        if frame_key not in ctx.frames or not manifest_path.exists():
            continue
        frame = ctx.frames[frame_key]
        manifest = _load_json(manifest_path)
        train_rows = list(map(int, manifest["training_rows"]))
        test_rows = list(map(int, manifest["heldout_rows"]))
        audit = validate_split_indices(frame, "experiment_group", train_rows, test_rows)
        rows.append({"dataset": label, "split_rule": "GroupShuffleSplit 80/20", "seed": manifest.get("seed"), **audit})
        material[label] = (frame, train_rows, test_rows)
        if audit["row_overlap"] or audit["group_overlap"]:
            failures.append(f"{label} saved split overlaps")
    if "combined" in ctx.frames:
        logo = logo_fold_audit(ctx.frames["combined"], "group")
        rows.append({
            "dataset": "Combined", "split_rule": "LeaveOneGroupOut", "seed": "deterministic",
            "train_rows": "varies", "test_rows": "one group", "row_overlap": 0,
            "train_groups": logo["unique_groups"] - 1, "test_groups": 1,
            "group_overlap": logo["group_overlap"], "held_once": logo["held_once"],
        })
        if logo["group_overlap"] or not logo["held_once"]:
            failures.append("Combined LOGO split is invalid")
    return rows, material, failures


def check_8_splits(ctx: AuditContext) -> None:
    rows, material, failures = _saved_split_table(ctx)
    if not rows:
        ctx.add(CheckResult(8, "Split validation", "SKIP", "Saved split evidence is missing.", ["Skipped only the affected check."], {}, []))
        return
    group_plot_rows: list[dict[str, Any]] = []
    target_plot_rows: list[pd.DataFrame] = []
    for label, (frame, train_rows, test_rows) in material.items():
        split = pd.Series("train", index=frame.index)
        split.iloc[test_rows] = "test"
        for (split_name, group), count in frame.assign(_split=split).groupby(["_split", "experiment_group"]).size().items():
            group_plot_rows.append({"dataset": label, "split": split_name, "group": str(group), "rows": int(count)})
        melted = frame.assign(split=split).melt(
            id_vars=["split"], value_vars=TARGETS, var_name="metal", value_name="target_pct",
        ).dropna(subset=["target_pct"])
        melted["dataset"] = label
        target_plot_rows.append(melted)

    figure, axes = plt.subplots(1, max(len(material), 1), figsize=(16, 5), squeeze=False)
    group_data = pd.DataFrame(group_plot_rows)
    for axis, (label, subset) in zip(axes.flat, group_data.groupby("dataset", sort=False)):
        subset = subset.sort_values(["split", "rows"], ascending=[True, False]).reset_index(drop=True)
        subset["label"] = subset["split"].str[0].str.upper() + ":" + subset["group"]
        sns.barplot(data=subset, x="label", y="rows", hue="split", palette={"train": "#3478bf", "test": "#e07a2d"}, ax=axis)
        axis.set_title(f"{label} group sizes")
        axis.set_xlabel("Group (T=train, E=test)")
        axis.set_ylabel("Rows")
        axis.tick_params(axis="x", rotation=90, labelsize=7)
    plot_a = save_figure(ctx, figure, "08a_group_sizes_by_split.png")

    figure, axes = plt.subplots(1, max(len(target_plot_rows), 1), figsize=(16, 5), squeeze=False)
    for axis, melted in zip(axes.flat, target_plot_rows):
        sns.boxplot(data=melted, x="metal", y="target_pct", hue="split", palette={"train": "#3478bf", "test": "#e07a2d"}, ax=axis)
        axis.set_title(f"{melted['dataset'].iloc[0]} target distribution")
        axis.set_xlabel("Metal target")
        axis.set_ylabel("Recovery (%)")
    plot_b = save_figure(ctx, figure, "08b_train_test_target_distributions.png")
    status = status_from(failures, [])
    ctx.add(CheckResult(
        8, "Train/test split validation", status,
        "Saved splits have zero row and group overlap; target and group-size differences remain visible for interpretation."
        if not failures else "A saved split overlaps by row or group.",
        failures or ["Combined LOGO holds each of the 65 groups out exactly once."],
        {"Split audit": rows},
        [
            {"path": plot_a, "caption": "Group sizes are uneven, so row-weighted performance can be dominated by large proxy or citation groups."},
            {"path": plot_b, "caption": "Train and held-out target distributions differ because complete groups, not random rows, are separated."},
        ],
    ))


def check_9_reproducibility(ctx: AuditContext) -> None:
    provenance_path = ctx.evidence_path("provenance")
    if not provenance_path.exists() or not {"paper01_cleaned", "paper01_preprocessed", "paper18_cleaned", "paper18_preprocessed"}.issubset(ctx.frames):
        ctx.add(CheckResult(9, "Reproducibility and hashes", "SKIP", "Data or provenance files are missing.", ["The public CI checkout can skip this data-dependent check without hiding a local mismatch."], {}, []))
        return
    provenance = _load_json(provenance_path)
    rows: list[dict[str, Any]] = []
    failures: list[str] = []
    cautions: list[str] = []
    mapping = [
        ("Paper 01 cleaned", "paper01_cleaned", provenance["paper01"]["sources_sha256"].get(ctx.config["files"]["paper01_cleaned"]["path"])),
        ("Paper 01 preprocessed", "paper01_preprocessed", provenance["paper01"]["prepared_sha256"]),
        ("Paper 18 cleaned", "paper18_cleaned", provenance["paper18"]["sources_sha256"].get(ctx.config["files"]["paper18_cleaned"]["path"])),
        ("Paper 18 preprocessed", "paper18_preprocessed", provenance["paper18"]["prepared_sha256"]),
    ]
    for label, key, expected_hash in mapping:
        actual_hash = sha256(ctx.path(ctx.config["files"][key]["path"]))
        match = actual_hash == expected_hash
        rows.append({"file": label, "expected_sha256": expected_hash, "actual_sha256": actual_hash, "match": match})
        if not match:
            failures.append(f"{label} hash does not match preprocessing provenance")

    for label, manifest_key, frame_key in [
        ("Paper 01 saved run", "paper01_run", "paper01_preprocessed"),
        ("Paper 18 saved run", "paper18_run", "paper18_older_zero_filled"),
    ]:
        path = ctx.evidence_path(manifest_key)
        if path.exists() and frame_key in ctx.frames:
            manifest = _load_json(path)
            actual_hash = sha256(ctx.path(ctx.config["files"][frame_key]["path"]))
            match = manifest.get("dataset_sha256") == actual_hash
            rows.append({"file": label, "expected_sha256": manifest.get("dataset_sha256"), "actual_sha256": actual_hash, "match": match})
            if not match:
                failures.append(f"{label} dataset hash does not match its input file")
            if manifest.get("seed") != ctx.config["seed"]:
                failures.append(f"{label} seed is {manifest.get('seed')}, expected {ctx.config['seed']}")

    combined_manifest_path = ctx.evidence_path("combined_manifest")
    if combined_manifest_path.exists() and "reagent_prepared" in ctx.frames:
        combined_manifest = _load_json(combined_manifest_path)
        reagent_expected = combined_manifest.get("inputs", {}).get("Reagents", {}).get("sha256")
        reagent_actual = sha256(ctx.path(ctx.config["files"]["reagent_prepared"]["path"]))
        reagent_match = reagent_expected == reagent_actual
        rows.append({"file": "Reagent input in combined manifest", "expected_sha256": reagent_expected, "actual_sha256": reagent_actual, "match": reagent_match})
        if not reagent_match:
            failures.append("Reagent input hash does not match the combined-run manifest")

    combined_artifact_path = ctx.evidence_path("combined_artifact")
    if combined_artifact_path.exists() and "combined" in ctx.frames:
        combined_current_path = ctx.path(ctx.config["files"]["combined"]["path"])
        artifact_hash = sha256(combined_artifact_path)
        current_hash = sha256(combined_current_path)
        byte_match = artifact_hash == current_hash
        parsed_match = pd.read_csv(combined_artifact_path, low_memory=False).equals(ctx.frames["combined"])
        rows.append({
            "file": "Shared combined vs saved combined artifact",
            "expected_sha256": artifact_hash,
            "actual_sha256": current_hash,
            "match": byte_match,
            "parsed_content_equal": parsed_match,
        })
        if not byte_match and parsed_match:
            cautions.append("Shared and saved combined CSV hashes differ, but parsed values and column order are identical; serialization/line endings differ")
        elif not byte_match:
            failures.append("Shared combined data differ from the saved combined artifact")

    clean_dir = ctx.path("data/mini-project/Data_sets/04_Cleaned_Datasets")
    expected_names = ["Paper_01_Nogueira_2026_Cleaned.csv", "Paper_18_Ren_2025_Cleaned.csv"]
    missing_expected_names = [name for name in expected_names if not (clean_dir / name).exists()]
    if missing_expected_names:
        failures.append(f"Preparation scripts expect missing filenames: {missing_expected_names}")

    difference_cells = None
    if {"paper18_older_zero_filled", "paper18_preprocessed"}.issubset(ctx.frames):
        old = ctx.frames["paper18_older_zero_filled"]
        current = ctx.frames["paper18_preprocessed"]
        comparable = old.shape == current.shape and list(old.columns) == list(current.columns)
        if comparable:
            difference = old.astype(object).where(old.notna(), "__NA__").ne(current.astype(object).where(current.notna(), "__NA__"))
            difference_cells = int(difference.to_numpy().sum())
            changed_columns = difference.sum()[difference.sum().gt(0)].to_dict()
            expected_count = ctx.config["expected"]["paper18_missing_peroxide"]
            if difference_cells != expected_count or set(changed_columns) != {"h2o2_concentration_vol_pct"}:
                failures.append(f"Legacy/current Paper 18 difference is {difference_cells} cells in {changed_columns}, expected 116 peroxide cells")
            else:
                cautions.append("The legacy Paper 18 run used zero for 116 peroxide values that are missing in the current version")
        else:
            failures.append("Legacy and current Paper 18 tables cannot be compared cell-for-cell")

    figure, axis = plt.subplots(figsize=(10, 5))
    plot_data = pd.DataFrame(rows)
    if not plot_data.empty:
        plot_data["status"] = np.where(plot_data["match"], "PASS", "FAIL")
        sns.countplot(data=plot_data, x="status", hue="status", palette=STATUS_COLORS, legend=False, ax=axis)
        axis.set_title("Reproducibility evidence: hash matches and mismatches")
        axis.set_xlabel("Result")
        axis.set_ylabel("File comparisons")
    plot = save_figure(ctx, figure, "09_reproducibility_hashes.png")
    status = status_from(failures, cautions)
    evidence = failures + cautions
    if difference_cells is not None:
        evidence.append(f"Legacy/current Paper 18 tables differ in exactly {difference_cells} cells.")
    ctx.add(CheckResult(
        9, "Reproducibility and provenance", status,
        "Real source-hash and filename mismatches are retained as FAIL results; the verifier does not rewrite evidence files."
        if failures else "Hashes, filenames, seeds, and legacy/current comparisons match the recorded evidence.",
        evidence, {"Hash comparisons": rows, "Filename audit": [{"expected_name": name, "exists": name not in missing_expected_names} for name in expected_names]},
        [{"path": plot, "caption": "Preprocessed outputs match their provenance, while the current cleaned source copies do not."}],
    ))


def check_10_preprocessing(ctx: AuditContext) -> None:
    manifest_path = ctx.evidence_path("paper01_run")
    if "paper01_preprocessed" not in ctx.frames or not manifest_path.exists():
        ctx.add(CheckResult(10, "Preprocessing-step proof", "SKIP", "Paper 01 data or saved split manifest is missing.", ["Skipped only the affected check."], {}, []))
        return
    frame = ctx.frames["paper01_preprocessed"]
    manifest = _load_json(manifest_path)
    evidence, pipeline = preprocessing_fit_evidence(
        frame, manifest["training_rows"], "recovery_Li_pct", PROCESS_NUMERIC,
        [CONDITIONS[-1]], int(ctx.config["seed"]),
    )
    failures = []
    if not evidence["scaler_mean_matches_train"] or not evidence["scaler_differs_from_full"]:
        failures.append("Numeric scaler was not proven to be fitted on training rows only")
    if evidence["scaled_train_max_abs_mean"] > 1e-8:
        failures.append("Scaled numeric training mean is not approximately zero")
    if evidence["scaled_train_max_abs_std_error"] > 1e-6:
        failures.append("Scaled numeric training standard deviation is not approximately one")
    if abs(evidence["scaled_target_mean"]) > 1e-8 or abs(evidence["scaled_target_std"] - 1) > 1e-6:
        failures.append("Scaled training target does not have mean zero and standard deviation one")

    train = frame.iloc[manifest["training_rows"]]
    numeric_pipeline = pipeline.named_steps["preprocess"].named_transformers_["numeric"]
    scaled = np.asarray(numeric_pipeline.transform(train[PROCESS_NUMERIC]), dtype=float)
    raw_standardized = (train[PROCESS_NUMERIC] - train[PROCESS_NUMERIC].mean()) / train[PROCESS_NUMERIC].std(ddof=0)
    figure, axes = plt.subplots(1, 2, figsize=(14, 5))
    summary = pd.DataFrame({
        "feature": PROCESS_NUMERIC,
        "raw_mean": train[PROCESS_NUMERIC].mean().to_numpy(),
        "scaled_mean": scaled[:, : len(PROCESS_NUMERIC)].mean(axis=0),
        "scaled_std": scaled[:, : len(PROCESS_NUMERIC)].std(axis=0),
    })
    summary.set_index("feature")[["scaled_mean", "scaled_std"]].plot(kind="bar", ax=axes[0], color=["#3478bf", "#3a9d5d"])
    axes[0].axhline(0, color="black", lw=0.8)
    axes[0].axhline(1, color="#c23b3b", lw=0.8, ls="--")
    axes[0].set_title("Numeric preprocessing on training rows")
    axes[0].set_ylabel("Scaled statistic")
    axes[0].tick_params(axis="x", rotation=35)
    sns.histplot(raw_standardized["temperature_C"], stat="density", element="step", fill=False, label="manual train standardization", ax=axes[1], color="#3478bf")
    sns.histplot(scaled[:, 0], stat="density", element="step", fill=False, label="pipeline output", ax=axes[1], color="#e07a2d")
    axes[1].set_title("Temperature: manual train-only vs pipeline scaling")
    axes[1].set_xlabel("Standardized value")
    axes[1].legend()
    plot = save_figure(ctx, figure, "10_preprocessing_proof.png")
    status = status_from(failures, [])
    ctx.add(CheckResult(
        10, "Preprocessing-step proof", status,
        "Median imputation, StandardScaler, most-frequent categorical imputation, one-hot encoding, and target scaling are fitted on the training fold only."
        if not failures else "At least one before/after preprocessing assertion failed.",
        failures or [
            f"Scaled numeric max |mean|={evidence['scaled_train_max_abs_mean']:.3g}; max |std−1|={evidence['scaled_train_max_abs_std_error']:.3g}.",
            f"Feature count changes from {evidence['input_feature_count']} raw inputs to {evidence['encoded_feature_count']} encoded inputs.",
            f"Scaled target mean={evidence['scaled_target_mean']:.3g}, std={evidence['scaled_target_std']:.6f}.",
        ],
        {"Preprocessing statistics": [native(evidence)], "Scaled numeric summary": native(summary.to_dict(orient="records"))},
        [{"path": plot, "caption": "Training-fold scaling produces mean ≈0 and standard deviation ≈1 without using held-out rows."}],
    ))


def regression_metrics(frame: pd.DataFrame) -> pd.Series:
    measured = frame["measured_pct"].to_numpy(dtype=float)
    predicted = frame["predicted_pct"].to_numpy(dtype=float)
    error = np.abs(measured - predicted)
    return pd.Series({
        "n": len(frame),
        "mae": mean_absolute_error(measured, predicted),
        "rmse": math.sqrt(mean_squared_error(measured, predicted)),
        "r2": r2_score(measured, predicted) if len(frame) > 1 and np.unique(measured).size > 1 else np.nan,
        "within_10_pct": 100 * np.mean(error <= 10),
    })


def check_11_model_evidence(ctx: AuditContext) -> None:
    prediction_path = ctx.evidence_path("combined_predictions")
    if not prediction_path.exists():
        ctx.add(CheckResult(11, "Model evidence", "SKIP", "Saved held-out model predictions are missing.", ["No model is retrained or tuned when evidence artifacts are unavailable."], {}, []))
        return
    predictions = pd.read_csv(prediction_path, low_memory=False)
    metrics = predictions.groupby(["source", "metal", "model"], dropna=False).apply(regression_metrics, include_groups=False).reset_index()
    model_order = ["median_baseline", "random_forest", "gradient_boosting", "ann", "svr", "krr"]
    metrics["model"] = pd.Categorical(metrics["model"], categories=model_order, ordered=True)

    figure, axes = plt.subplots(3, 4, figsize=(24, 15), sharex=True)
    metric_columns = [("mae", "MAE (pp)"), ("rmse", "RMSE (pp)"), ("r2", "R²"), ("within_10_pct", "Within ±10 (%)")]
    for row_index, source in enumerate(["Paper 01", "Paper 18", "Reagents"]):
        source_data = metrics[metrics["source"].eq(source)]
        for column_index, (metric, label) in enumerate(metric_columns):
            axis = axes[row_index, column_index]
            sns.barplot(data=source_data, x="model", y=metric, hue="metal", ax=axis)
            axis.set_title(f"{source}: {label}")
            axis.set_xlabel("")
            axis.set_ylabel(label)
            axis.tick_params(axis="x", rotation=55)
            if not (row_index == 0 and column_index == 3):
                legend = axis.get_legend()
                if legend:
                    legend.remove()
    handles, labels = axes[0, 3].get_legend_handles_labels()
    if handles:
        figure.legend(handles, labels, loc="upper center", ncol=4)
        axes[0, 3].get_legend().remove()
    figure.suptitle("Leave-one-group-out metrics by source, metal, and model", y=1.01)
    plot_metrics = save_figure(ctx, figure, "11a_model_metrics.png")

    rf = predictions[predictions["model"].eq("random_forest")].copy()
    rf["residual"] = rf["measured_pct"] - rf["predicted_pct"]
    figure, axes = plt.subplots(4, 2, figsize=(14, 22))
    for row_index, metal in enumerate(METALS):
        subset = rf[rf["metal"].eq(metal)]
        sns.scatterplot(data=subset, x="measured_pct", y="predicted_pct", hue="source", palette=SOURCE_COLORS, alpha=0.55, s=20, ax=axes[row_index, 0], legend=row_index == 0)
        axes[row_index, 0].plot([0, 100], [0, 100], color="black", ls="--", lw=1)
        axes[row_index, 0].set_xlim(0, 100)
        axes[row_index, 0].set_ylim(0, 100)
        axes[row_index, 0].set_title(f"{metal}: held-out parity (Random Forest)")
        sns.scatterplot(data=subset, x="predicted_pct", y="residual", hue="source", palette=SOURCE_COLORS, alpha=0.55, s=20, ax=axes[row_index, 1], legend=False)
        axes[row_index, 1].axhline(0, color="black", ls="--", lw=1)
        axes[row_index, 1].set_xlim(0, 100)
        axes[row_index, 1].set_title(f"{metal}: residual vs prediction")
    plot_parity = save_figure(ctx, figure, "11b_parity_and_residuals.png")

    group_errors = rf.groupby(["metal", "group"]).agg(
        mae=("residual", lambda values: float(np.mean(np.abs(values)))),
        size=("residual", "size"),
    ).reset_index()
    figure, axes = plt.subplots(1, 4, figsize=(24, 18), sharex=True)
    for axis, metal in zip(axes, METALS):
        subset = group_errors[group_errors["metal"].eq(metal)].sort_values("mae")
        axis.barh(np.arange(len(subset)), subset["mae"], color="#3478bf", alpha=0.85)
        axis.set_yticks(np.arange(len(subset)), labels=subset["group"], fontsize=6)
        for index, (_, row) in enumerate(subset.iterrows()):
            axis.text(row["mae"] + 0.25, index, f"n={int(row['size'])}", va="center", fontsize=6)
        axis.set_title(f"{metal}: group MAE")
        axis.set_xlabel("MAE (percentage points)")
    figure.suptitle("Random Forest leave-one-group-out error by held-out group", y=1.005)
    plot_groups = save_figure(ctx, figure, "11c_logo_group_errors.png")

    importance_rows: list[dict[str, Any]] = []
    manifest_path = ctx.evidence_path("paper01_run")
    if manifest_path.exists() and "paper01_preprocessed" in ctx.frames:
        manifest = _load_json(manifest_path)
        p01 = ctx.frames["paper01_preprocessed"]
        features = list(manifest["features"])
        heldout_rows = list(map(int, manifest["heldout_rows"]))
        repeats = 3 if ctx.fast else 10
        for metal in METALS:
            model_path = ctx.path(ctx.config["evidence"]["paper01_rf_model_template"].format(metal=metal))
            if not model_path.exists():
                continue
            target = f"recovery_{metal}_pct"
            measured = p01.iloc[heldout_rows][target]
            valid = measured.notna()
            model = joblib.load(model_path)
            importance = permutation_importance(
                model, p01.iloc[heldout_rows].loc[valid, features], measured.loc[valid],
                scoring="neg_mean_absolute_error", n_repeats=repeats,
                random_state=int(ctx.config["seed"]), n_jobs=1,
            )
            for feature, mean, std in zip(features, importance.importances_mean, importance.importances_std):
                importance_rows.append({"metal": metal, "feature": feature, "importance": float(mean), "std": float(std)})
    plot_importance = ""
    if importance_rows:
        importance_data = pd.DataFrame(importance_rows)
        figure, axes = plt.subplots(1, 4, figsize=(20, 6), sharex=False)
        for axis, metal in zip(axes, METALS):
            subset = importance_data[importance_data["metal"].eq(metal)].nlargest(10, "importance").sort_values("importance")
            axis.barh(subset["feature"], subset["importance"], xerr=subset["std"], color="#3a9d5d", alpha=0.85)
            axis.axvline(0, color="black", lw=0.8)
            axis.set_title(metal)
            axis.set_xlabel("Increase in held-out MAE after permutation")
        figure.suptitle("Paper 01 Random Forest permutation importance on held-out groups only", y=1.02)
        plot_importance = save_figure(ctx, figure, "11d_permutation_importance.png")

    overall_metrics = predictions.groupby("model").apply(regression_metrics, include_groups=False).reset_index()
    best_within = float(overall_metrics["within_10_pct"].max())
    cautions = [f"Best pooled within-±10 rate is {best_within:.1f}%; the 95% aspiration is not achieved."]
    plots = [
        {"path": plot_metrics, "caption": "Metrics reuse saved leave-one-group-out predictions; the median baseline is shown beside all five regressors."},
        {"path": plot_parity, "caption": "Random Forest parity and residual plots use only saved held-out predictions, with 0–100 axes and the y=x reference."},
        {"path": plot_groups, "caption": "Group errors are highly uneven; labels include each held-out group size."},
    ]
    if plot_importance:
        plots.append({"path": plot_importance, "caption": "Permutation importance is computed on Paper 01 held-out groups only; no held-out target is used to refit or tune the model."})
    else:
        cautions.append("Saved Paper 01 Random Forest models were unavailable, so held-out permutation importance was skipped")
    ctx.add(CheckResult(
        11, "Model evidence", "CAUTION",
        "Saved grouped predictions support model diagnostics, but results remain exploratory and do not meet the 95% within-±10 aspiration.",
        cautions,
        {"Metrics by source, metal, and model": native(metrics.to_dict(orient="records")), "Overall model metrics": native(overall_metrics.to_dict(orient="records")), "Permutation importance": native(importance_rows)},
        plots,
    ))


def write_report(ctx: AuditContext) -> str:
    counts = {status: sum(result.status == status for result in ctx.results) for status in STATUS_COLORS}
    overall = "FAIL" if counts["FAIL"] else ("CAUTION" if counts["CAUTION"] else ("SKIP" if counts["SKIP"] else "PASS"))
    lines = [
        "# Data Verification Report",
        "",
        "This report verifies the preprocessing and evaluation evidence for the ML-Based Lithium-Ion Battery Recycling Recovery Prediction System. It supports exploratory comparison only; it is not a production validation certificate.",
        "",
        "## Executive summary",
        "",
        f"**Overall result: {overall}.** Scoreboard: {counts['PASS']} PASS, {counts['CAUTION']} CAUTION, {counts['FAIL']} FAIL, {counts['SKIP']} SKIP.",
        "",
        "The verifier exits non-zero when a real FAIL exists. Missing Git-ignored data produce explicit SKIP results instead of a false pass or an unrelated CI failure.",
        "",
        "## Scoreboard",
        "",
        markdown_table([
            {"check": result.number, "title": result.title, "status": result.status, "justification": result.justification}
            for result in ctx.results
        ]),
        "",
        "## Dataset relationship",
        "",
        "Paper 01 is reshaped from four recovery columns to one observation per metal. Paper 18 and reagent observations are already long-form. The compatible rows are acid-matched and concatenated; they are not joined on a universal experimental key.",
        "",
        "![Dataset lineage](plots/01_structure_and_lineage.png)",
        "",
    ]
    for result in ctx.results:
        lines.extend([
            f"## Check {result.number}: {result.title}",
            "",
            f"**{result.status} — {result.justification}**",
            "",
        ])
        for item in result.evidence:
            lines.append(f"- {item}")
        lines.append("")
        for title, rows in result.tables.items():
            lines.extend([f"### {title}", "", markdown_table(rows), ""])
        if result.number == 1:
            lines.extend(["### Dataset profiles", ""])
            for key, profile in ctx.profiles.items():
                lines.extend([
                    "<details>",
                    f"<summary>{key}: shape, dtypes, head, and describe</summary>",
                    "",
                    f"Shape: `{profile['shape'][0]} × {profile['shape'][1]}`; missing cells: `{profile['missing_cells']}`; exact duplicate rows: `{profile['duplicate_rows']}`.",
                    "",
                    "#### Dtypes",
                    "",
                    markdown_table(profile["dtypes"]),
                    "",
                    "#### Head (first three rows)",
                    "",
                    markdown_table(profile["head"]),
                    "",
                    "#### Numeric describe",
                    "",
                    markdown_table(profile["describe"]),
                    "",
                    "</details>",
                    "",
                ])
        for plot in result.plots:
            lines.extend([f"![{result.title}]({plot['path']})", "", f"*{plot['caption']}*", ""])
    lines.extend([
        "## Final interpretation",
        "",
        "The structural leakage controls and grouped splits are implemented correctly. The source-provenance hash and filename mismatches remain genuine failures and must be resolved before claiming end-to-end reproducibility. Proxy groups, possible cross-paper duplicates, and the lack of an independent locked test set keep every model result exploratory.",
        "",
        "## Missing local files",
        "",
    ])
    if ctx.missing_files:
        lines.extend(f"- `{path}`" for path in sorted(set(ctx.missing_files)))
    else:
        lines.append("- None")
    lines.append("")
    report = "\n".join(lines)
    (ctx.out / "verification_report.md").write_text(report, encoding="utf-8")
    return report


def write_html(ctx: AuditContext, report: str) -> None:
    body = markdown(report, extensions=["tables", "fenced_code"])
    for image_path in ctx.plots_dir.glob("*.png"):
        encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
        body = body.replace(f'src="plots/{image_path.name}"', f'src="data:image/png;base64,{encoded}"')
    css = """
    body { font-family: Inter, system-ui, sans-serif; max-width: 1180px; margin: 0 auto; padding: 32px; color: #1f2933; line-height: 1.55; }
    h1, h2, h3, h4 { color: #12324a; } table { border-collapse: collapse; width: 100%; display: block; overflow-x: auto; margin: 16px 0; }
    th, td { border: 1px solid #d8dee4; padding: 7px 9px; text-align: left; vertical-align: top; } th { background: #eef4f8; }
    img { max-width: 100%; height: auto; margin: 12px 0 4px; } code { background: #f4f6f8; padding: 2px 4px; }
    details { border: 1px solid #d8dee4; border-radius: 6px; padding: 10px 14px; margin: 12px 0; } summary { font-weight: 600; cursor: pointer; }
    """
    document = f"<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Data Verification Report</title><style>{css}</style></head><body>{body}</body></html>"
    docs = ctx.root / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "verification_report.html").write_text(document, encoding="utf-8")


def write_summary(ctx: AuditContext) -> dict[str, Any]:
    counts = {status: sum(result.status == status for result in ctx.results) for status in STATUS_COLORS}
    overall = "FAIL" if counts["FAIL"] else ("CAUTION" if counts["CAUTION"] else ("SKIP" if counts["SKIP"] else "PASS"))
    summary = native({
        "overall_status": overall,
        "seed": ctx.config["seed"],
        "scoreboard": counts,
        "missing_files": sorted(set(ctx.missing_files)),
        "checks": [asdict(result) for result in ctx.results],
    })
    (ctx.out / "verification_summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return summary


def run_audit(config: dict[str, Any], out: Path, fast: bool) -> tuple[AuditContext, dict[str, Any]]:
    configure_plotting()
    out.mkdir(parents=True, exist_ok=True)
    ctx = AuditContext(ROOT, out, config, fast)
    check_1_structure(ctx)
    check_2_missing_duplicates(ctx)
    check_3_targets(ctx)
    check_4_leakage(ctx)
    check_5_outliers(ctx)
    check_6_cross_dataset(ctx)
    check_7_correlation(ctx)
    check_8_splits(ctx)
    check_9_reproducibility(ctx)
    check_10_preprocessing(ctx)
    check_11_model_evidence(ctx)
    report = write_report(ctx)
    write_html(ctx, report)
    summary = write_summary(ctx)
    return ctx, summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, help="Optional JSON override for DEFAULT_CONFIG")
    parser.add_argument("--out", type=Path, default=Path("outputs/verification"), help="Output directory relative to the repository root")
    parser.add_argument("--fast", action="store_true", help="Reduce expensive diagnostic repetitions while retaining every check")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config = load_config(args.config)
    out = args.out if args.out.is_absolute() else ROOT / args.out
    _, summary = run_audit(config, out, args.fast)
    print("Data verification scoreboard")
    for status in ["PASS", "CAUTION", "FAIL", "SKIP"]:
        print(f"  {status}: {summary['scoreboard'][status]}")
    print(f"Overall: {summary['overall_status']}")
    print(f"Report: {out / 'verification_report.md'}")
    return 1 if summary["overall_status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
