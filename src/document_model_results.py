"""Build the model results report and figures from saved evaluation artifacts."""

from __future__ import annotations

import json
from pathlib import Path
import shutil

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "artifacts"
OUT = ROOT / "documentation/02-modeling/model-results-figures"
RESULTS = ART / "model-results-corrected-v1"
METALS = ["Li", "Co", "Ni", "Mn"]
BOOTSTRAP_SEED = 20261116
BOOTSTRAP_REPLICATES = 1000
DATASETS = {
    "Dataset 1": RESULTS / "dataset1",
    "Dataset 2": RESULTS / "dataset2",
    "Reagent": ART / "mam-reagents-v1",
}
SLUGS = {"Dataset 1": "dataset1", "Dataset 2": "dataset2", "Reagent": "reagent"}
MODEL_LABELS = {
    "ann": "Neural network",
    "gradient_boosting": "Gradient boosting",
    "krr": "Kernel ridge",
    "random_forest": "Random forest",
    "svr": "Support vector regression",
    "median_baseline": "Median baseline",
}
plt.style.use("seaborn-v0_8-whitegrid")


def load_dataset(name: str, run_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    if name == "Reagent":
        metrics = pd.read_csv(run_dir / "metrics.csv").rename(columns={
            "within_10_pp_pct": "accuracy_pct", "observations": "n",
        })
        predictions = pd.read_csv(run_dir / "held_out_predictions.csv").rename(columns={
            "record_id": "row_id", "reported_efficiency_pct": "y_true",
            "predicted_efficiency_pct": "y_pred",
        })
        predictions["row_id"] = predictions.row_id.astype(str)
        predictions["within_10"] = (predictions.y_true - predictions.y_pred).abs() <= 10
        run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
        return metrics, predictions[["row_id", "metal", "model", "y_true", "y_pred", "within_10"]], run

    metrics = pd.concat(
        [pd.read_csv(path) for path in sorted(run_dir.glob("*/metrics.csv"))],
        ignore_index=True,
    ).rename(columns={"within_10_pp_percent": "accuracy_pct", "heldout_rows": "n"})
    predictions = pd.read_csv(run_dir / "held_out_predictions.csv")
    predictions["row_id"] = predictions.row_id.astype(str)
    predictions["within_10"] = (predictions.y_true - predictions.y_pred).abs() <= 10
    run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    return metrics, predictions, run


def overall_scores(predictions: pd.DataFrame) -> pd.DataFrame:
    rows = []
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    for model, values in predictions.groupby("model", sort=False):
        per_row = values.groupby("row_id", sort=False).within_10.agg(["sum", "count"])
        row_hits = per_row["sum"].to_numpy(dtype=np.int64)
        row_counts = per_row["count"].to_numpy(dtype=np.int64)
        observed = values.within_10.to_numpy(dtype=bool)
        point = float(observed.mean() * 100)
        draws = rng.integers(0, len(row_hits), size=(BOOTSTRAP_REPLICATES, len(row_hits)))
        samples = 100 * row_hits[draws].sum(axis=1) / row_counts[draws].sum(axis=1)
        rows.append({
            "model": model,
            "n": int(len(values)),
            "accuracy_pct": point,
            "ci_low": float(np.percentile(samples, 2.5)),
            "ci_high": float(np.percentile(samples, 97.5)),
        })
    return pd.DataFrame(rows).sort_values("accuracy_pct", ascending=False).reset_index(drop=True)


def heatmap(frame: pd.DataFrame, ax, *, title: str, cbar_label: str, cmap: str, fmt: str) -> None:
    values = frame.to_numpy(float)
    image = ax.imshow(values, aspect="auto", cmap=cmap)
    ax.set_xticks(range(len(frame.columns)), frame.columns)
    ax.set_yticks(range(len(frame.index)), frame.index)
    ax.set_title(title)
    ax.set_xlabel("Metal")
    ax.set_ylabel("Model")
    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            if np.isfinite(values[i, j]):
                ax.text(j, i, format(values[i, j], fmt), ha="center", va="center", fontsize=9)
    ax.figure.colorbar(image, ax=ax, label=cbar_label)


def make_figures(name: str, metrics: pd.DataFrame, predictions: pd.DataFrame, overall: pd.DataFrame) -> None:
    folder = OUT / SLUGS[name]
    folder.mkdir(parents=True, exist_ok=True)
    models = [MODEL_LABELS.get(model, model) for model in metrics.model.drop_duplicates()]

    # Overall accuracy with the row-bootstrap interval.
    order = overall.sort_values("accuracy_pct")
    fig, ax = plt.subplots(figsize=(9, max(4.2, 0.5 * len(order))))
    xerr = np.vstack([order.accuracy_pct - order.ci_low, order.ci_high - order.accuracy_pct])
    ax.barh([MODEL_LABELS.get(m, m) for m in order.model], order.accuracy_pct,
            xerr=xerr, color="#3274a1", capsize=3)
    ax.set(xlim=(0, 100), xlabel="Held-out predictions within ±10 pp (%)",
           title=f"{name}: overall accuracy with 95% bootstrap intervals")
    fig.tight_layout()
    fig.savefig(folder / "01_overall_accuracy.png", dpi=180)
    plt.close(fig)

    # Per-metal accuracy, including the median baseline.
    accuracy = metrics.pivot(index="model", columns="metal", values="accuracy_pct").reindex(index=metrics.model.drop_duplicates(), columns=METALS)
    accuracy.index = [MODEL_LABELS.get(m, m) for m in accuracy.index]
    fig, ax = plt.subplots(figsize=(8, max(3.5, 0.55 * len(accuracy))))
    heatmap(accuracy, ax, title=f"{name}: accuracy by metal and model",
            cbar_label="Within ±10 pp (%)", cmap="YlGnBu", fmt=".1f")
    fig.tight_layout()
    fig.savefig(folder / "02_accuracy_by_metal_model.png", dpi=180)
    plt.close(fig)

    # Highest accuracy model for each metal.
    top = metrics.loc[metrics.groupby("metal").accuracy_pct.idxmax()].set_index("metal").reindex(METALS)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    bars = ax.bar(top.index, top.accuracy_pct, color="#2a9d8f")
    for bar, model in zip(bars, top.model):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1,
                MODEL_LABELS.get(model, model), ha="center", va="bottom", fontsize=8, rotation=15)
    ax.set(ylim=(0, 110), ylabel="Within ±10 pp (%)", title=f"{name}: top model by metal")
    fig.tight_layout()
    fig.savefig(folder / "03_best_model_by_metal.png", dpi=180)
    plt.close(fig)

    # Error size by metal and model.
    mae = metrics.pivot(index="model", columns="metal", values="mae_pp").reindex(index=metrics.model.drop_duplicates(), columns=METALS)
    mae.index = [MODEL_LABELS.get(m, m) for m in mae.index]
    fig, ax = plt.subplots(figsize=(8, max(3.5, 0.55 * len(mae))))
    heatmap(mae, ax, title=f"{name}: mean absolute error",
            cbar_label="MAE (percentage points)", cmap="magma_r", fmt=".1f")
    fig.tight_layout()
    fig.savefig(folder / "04_mae_by_metal_model.png", dpi=180)
    plt.close(fig)

    # Number of held-out outcomes represented in each score.
    counts = metrics.pivot(index="model", columns="metal", values="n").reindex(index=metrics.model.drop_duplicates(), columns=METALS)
    counts.index = [MODEL_LABELS.get(m, m) for m in counts.index]
    fig, ax = plt.subplots(figsize=(8, max(3.5, 0.55 * len(counts))))
    heatmap(counts, ax, title=f"{name}: held-out observations",
            cbar_label="Held-out observations", cmap="Blues", fmt="g")
    fig.tight_layout()
    fig.savefig(folder / "05_heldout_counts.png", dpi=180)
    plt.close(fig)


def number(value: float, digits: int = 1) -> str:
    return "not available" if pd.isna(value) else f"{value:.{digits}f}"


def model_comparison(metrics_by_dataset: dict[str, pd.DataFrame]) -> list[str]:
    lines = ["| Dataset | Model | Beats baseline on | Ties baseline on | Below baseline on |",
             "|---|---|---|---|---|"]
    for name in ("Dataset 1", "Dataset 2"):
        frame = metrics_by_dataset[name].pivot(index="model", columns="metal", values="accuracy_pct")
        baseline = frame.loc["median_baseline"]
        for model in frame.index:
            if model == "median_baseline":
                continue
            better = [metal for metal in METALS if frame.loc[model, metal] > baseline[metal] + 1e-9]
            tied = [metal for metal in METALS if np.isclose(frame.loc[model, metal], baseline[metal], atol=1e-9)]
            lower = [metal for metal in METALS if frame.loc[model, metal] < baseline[metal] - 1e-9]
            fmt = lambda values: ", ".join(values) if values else "none"
            lines.append(f"| {name} | {MODEL_LABELS.get(model, model)} | {fmt(better)} | {fmt(tied)} | {fmt(lower)} |")
    return lines


def methods_lines(runs: dict[str, dict], reagent_metrics: pd.DataFrame) -> list[str]:
    lines = ["## Methods details", ""]
    for name in ("Dataset 1", "Dataset 2"):
        run = runs[name]
        lines += [
            f"### {name}", "",
            f"- Source: `{run['source_file']}` ({run['source_rows']} rows; SHA-256 `{run['source_sha256']}`).",
            f"- Split: one {run['split_method']} holdout with 20% test-size target; seed {run['split_seed']}. The split held {run['train_group_count']} groups for training and {run['heldout_group_count']} for testing, from {run['group_count']} proxy groups.",
            f"- Grouping: {run['grouping_method']}",
            "- Hyperparameter search: none. The five regressors use the fixed settings in `src/models/`; no model selection was done on the held-out rows.",
            f"- Features: {', '.join(f'`{f}`' for f in run['features'])}.", "",
        ]
    reagent_run = runs["Reagent"]
    groups = reagent_metrics.groupby("metal").study_groups.first().to_dict()
    group_counts = ", ".join(f"{metal} {int(groups[metal])}" for metal in METALS)
    lines += [
        "### Reagent", "",
        f"- Source: `{reagent_run['dataset']}` ({reagent_run['included_source_rows']} included records from {reagent_run['source_rows']}; SHA-256 `{reagent_run['sha256']}`).",
        f"- Split: leave-one-cited-study-group-out; {group_counts} groups by metal, with one fold per group. Seed {reagent_run['seed']} for randomized estimators.",
        "- Hyperparameter search: none. The regularized model settings are recorded in `artifacts/mam-reagents-v1/run.json`; the code fits each setting on the training studies in each fold.",
        "- Features from `src/train_reagent_literature.py`: acid concentration, temperature, reaction time, solids loading, peroxide concentration, reagent system, reductant or pretreatment, and feed description.",
        "- Nickel and manganese each have only 14 held-out predictions. One prediction changes their accuracy by about 7 percentage points.", "",
    ]
    return lines


def interpretation(metrics: dict[str, pd.DataFrame], overall: dict[str, pd.DataFrame], predictions: dict[str, pd.DataFrame]) -> list[str]:
    lines = ["## Interpretation", ""]
    reagent = overall["Reagent"].set_index("model")
    base = reagent.loc["median_baseline", "accuracy_pct"]
    ml_best_model = reagent.drop(index="median_baseline").accuracy_pct.idxmax()
    ml_best = reagent.loc[ml_best_model, "accuracy_pct"]
    if np.isclose(base, ml_best, atol=1e-9):
        relation = f"matches the best regressor ({MODEL_LABELS.get(ml_best_model, ml_best_model)}, {ml_best:.1f}%)"
    elif base > ml_best:
        relation = f"beats the best regressor ({MODEL_LABELS.get(ml_best_model, ml_best_model)}, {ml_best:.1f}%)"
    else:
        relation = f"is below the best regressor ({MODEL_LABELS.get(ml_best_model, ml_best_model)}, {ml_best:.1f}%)"
    reagent_y = predictions["Reagent"].y_true
    near_top = 100 * reagent_y.ge(90).mean()
    lines.append(f"- On Reagent overall, the median baseline is {base:.1f}% and {relation}. {near_top:.1f}% of held-out recoveries are at least 90%, which is consistent with many values clustering near the top of the scale. The baseline does not beat every regressor for every metal; see the comparison table.")

    ml_rankings = {}
    for name in ("Dataset 1", "Dataset 2"):
        score = overall[name].set_index("model").drop(index="median_baseline").accuracy_pct.sort_values(ascending=False)
        ml_rankings[name] = score
    d1_best, d1_worst = ml_rankings["Dataset 1"].index[0], ml_rankings["Dataset 1"].index[-1]
    d2_best, d2_worst = ml_rankings["Dataset 2"].index[0], ml_rankings["Dataset 2"].index[-1]
    if d1_best == "random_forest" and d1_worst == "ann" and d2_best == "ann" and d2_worst == "random_forest":
        lines.append("- The ranking reverses between Dataset 1 and Dataset 2: Random forest ranks first on Dataset 1 and last on Dataset 2, while the neural network ranks last on Dataset 1 and first on Dataset 2. That pattern may reflect domain shift or variation from the small grouped holdouts; it does not identify a reliable winner.")
    else:
        d1_top = [model for model, score in ml_rankings["Dataset 1"].items()
                  if np.isclose(score, ml_rankings["Dataset 1"].iloc[0], atol=1e-9)]
        d1_top_labels = " and ".join(MODEL_LABELS.get(model, model) for model in d1_top)
        lines.append(f"- Rankings differ between Dataset 1 and Dataset 2. Dataset 1’s top score is shared by {d1_top_labels}; {MODEL_LABELS.get(d1_worst, d1_worst)} ranks lowest. Dataset 2 ranks {MODEL_LABELS.get(d2_best, d2_best)} highest and {MODEL_LABELS.get(d2_worst, d2_worst)} lowest. The change is consistent with domain shift or grouped-holdout variation and does not establish one reliable winner.")

    lines += ["- The table below compares each regressor’s ±10 pp accuracy with the median baseline separately for each metal. A model only counts as better when its held-out score is higher.", "", *model_comparison(metrics), ""]
    return lines


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for stale in ("mam-paper01-v1", "mam-paper18-v1", "mam-reagents-v1", "paper01-reagent-combined-v2"):
        stale_dir = OUT / stale
        if stale_dir.exists():
            shutil.rmtree(stale_dir)
    metrics: dict[str, pd.DataFrame] = {}
    predictions: dict[str, pd.DataFrame] = {}
    runs: dict[str, dict] = {}
    overall: dict[str, pd.DataFrame] = {}

    for name, run_dir in DATASETS.items():
        metrics[name], predictions[name], runs[name] = load_dataset(name, run_dir)
        overall[name] = overall_scores(predictions[name])
        make_figures(name, metrics[name], predictions[name], overall[name])

    # Save computed overall values beside the corrected run so every displayed CI is auditable.
    pd.concat([frame.assign(dataset=name) for name, frame in overall.items()], ignore_index=True).to_csv(
        RESULTS / "overall_metrics_with_bootstrap_ci.csv", index=False
    )

    rows = []
    for name, frame in metrics.items():
        for row in frame.itertuples(index=False):
            rows.append({
                "Dataset": name, "Metal": row.metal,
                "Model": MODEL_LABELS.get(row.model, row.model),
                "Held-out n": int(row.n),
                "Accuracy within ±10 pp (%)": row.accuracy_pct,
                "MAE (pp)": row.mae_pp,
                "RMSE (pp)": row.rmse_pp,
                "R²": row.r2,
            })
    table = pd.DataFrame(rows)
    table_lines = [
        "| Dataset | Metal | Model | Held-out n | Accuracy within ±10 pp (%) | MAE (pp) | RMSE (pp) | R² |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    table_lines += [
        f"| {r['Dataset']} | {r['Metal']} | {r['Model']} | {r['Held-out n']} | {r['Accuracy within ±10 pp (%)']:.1f} | {r['MAE (pp)']:.1f} | {r['RMSE (pp)']:.1f} | {number(r['R²'], 3)} |"
        for _, r in table.iterrows()
    ]

    lines = [
        "---", "title: Model training and testing results", "created: 2026-11-16",
        "updated: 2026-11-16", "tags: [modeling, testing, results, synopsis]",
        "sources: [Dataset 1 supplied CSV, Dataset 2 supplied CSV, Reagents Literature Records.csv]",
        "status: exploratory", "---", "", "# Model training and testing results", "",
        "## Summary", "",
        "Accuracy here means the share of held-out recovery predictions within 10 percentage points of the measured value. It is a regression tolerance score, not classification accuracy. Dataset 1 and Dataset 2 use the exact cleaned CSVs supplied for this run. Reagent results use the saved leave-one-study-out evaluation.", "",
        "These results are exploratory. The grouped splits use proxy groups for Dataset 1 and Dataset 2, and there is no external lab validation.", "",
        "## Results for each metal and model", "", *table_lines, "",
        "## Overall accuracy", "",
        "Overall accuracy combines held-out predictions across the four metals, weighted by the number of held-out measurements. The intervals are 95% percentile bootstrap intervals from 1,000 resamples of held-out source rows, using seed 20261116. For Dataset 1, a sampled row keeps all its measured metals together; Dataset 2 and Reagent resample their measurement rows.", "",
    ]
    for name in DATASETS:
        lines += [f"### {name}", "", "| Model | Overall accuracy within ±10 pp (95% CI) | Held-out n |", "|---|---:|---:|"]
        for row in overall[name].itertuples(index=False):
            label = MODEL_LABELS.get(row.model, row.model)
            lines.append(f"| {label} | {row.accuracy_pct:.1f}% ({row.ci_low:.1f}–{row.ci_high:.1f}) | {row.n} |")
        lines += ["", f"![{name}: overall accuracy with bootstrap intervals](model-results-figures/{SLUGS[name]}/01_overall_accuracy.png)", "",
                  f"![{name}: accuracy by metal and model](model-results-figures/{SLUGS[name]}/02_accuracy_by_metal_model.png)", "",
                  f"![{name}: top model by metal](model-results-figures/{SLUGS[name]}/03_best_model_by_metal.png)", "",
                  f"![{name}: MAE by metal and model](model-results-figures/{SLUGS[name]}/04_mae_by_metal_model.png)", "",
                  f"![{name}: held-out observations](model-results-figures/{SLUGS[name]}/05_heldout_counts.png)", ""]

    lines += interpretation(metrics, overall, predictions)
    lines += methods_lines(runs, metrics["Reagent"])
    lines += [
        "## Limitations", "",
        "- Reagent has only 14 held-out observations for nickel and 14 for manganese. Their accuracy changes by about 7 percentage points with one additional correct or incorrect prediction.",
        "- The Dataset 1 and Dataset 2 holdouts contain a small number of proxy groups. Scores can move substantially with a different grouped split.",
        "- The groups for Dataset 1 and Dataset 2 are proxies built from feed composition and acid identity; they are not verified experiment or batch IDs.",
        "- All results are exploratory. No external laboratory batch was used for validation.", "",
        "## Rebuilding the results", "",
        "Run `python -m src.train_model_results_datasets` to train Dataset 1 and Dataset 2 from the supplied CSV paths, then run `python -m src.document_model_results` to rebuild this report and its figures. The reagent metrics and predictions are read from `artifacts/mam-reagents-v1/`.", "",
    ]
    (ROOT / "documentation/02-modeling/Model Training and Testing Results.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
