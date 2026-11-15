"""Build a synopsis report and five diagnostic figures for each saved cohort run."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "artifacts"
OUT = ROOT / "documentation/02-modeling/model-results-figures"
METALS = ["Li", "Co", "Ni", "Mn"]
COHORTS = {
    "Paper 01": "mam-paper01-v1",
    "Paper 18": "mam-paper18-v1",
    "Reagent literature": "mam-reagents-v1",
    "Combined Paper 01 + reagents": "paper01-reagent-combined-v2",
}
MODEL_LABELS = {
    "ann": "Neural network",
    "gradient_boosting": "Gradient boosting",
    "krr": "Kernel ridge",
    "random_forest": "Random forest",
    "svr": "Support vector regression",
    "median_baseline": "Median baseline",
}
plt.style.use("seaborn-v0_8-whitegrid")


def heatmap(frame, ax, *, title, cbar_label, cmap, fmt):
    values = frame.to_numpy(float)
    image = ax.imshow(values, aspect="auto", cmap=cmap)
    ax.set_xticks(range(len(frame.columns)), frame.columns)
    ax.set_yticks(range(len(frame.index)), frame.index)
    ax.set_title(title); ax.set_xlabel("Metal"); ax.set_ylabel("Model")
    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            if np.isfinite(values[i, j]):
                ax.text(j, i, format(values[i, j], fmt), ha="center", va="center", fontsize=9)
    ax.figure.colorbar(image, ax=ax, label=cbar_label)


def collect(name, slug):
    base = ART / slug
    if slug.startswith("mam-paper"):
        frames = [pd.read_csv(p) for p in sorted(base.glob("*/metrics.csv"))]
        m = pd.concat(frames, ignore_index=True)
        return m.rename(columns={"within_10_pp_percent": "accuracy_pct", "heldout_rows": "n"})
    if slug == "mam-reagents-v1":
        m = pd.read_csv(base / "metrics.csv")
        return m.rename(columns={"within_10_pp_pct": "accuracy_pct", "observations": "n"})
    m = pd.read_csv(base / "metrics.csv")
    return m.rename(columns={"within_10_pct": "accuracy_pct"})


def plot_cohort(name, slug, metrics):
    folder = OUT / slug
    folder.mkdir(parents=True, exist_ok=True)
    metric = metrics.copy()
    metric["metal"] = metric["metal"].astype(str)
    models = [MODEL_LABELS.get(model, model) for model in dict.fromkeys(metric.model)]
    # 1: overall row-weighted tolerance score.
    overall = metric[metric.metal.isin(METALS)].groupby("model").apply(
        lambda g: np.average(g.accuracy_pct, weights=g.n), include_groups=False
    ).rename(index=MODEL_LABELS).reindex(models)
    fig, ax = plt.subplots(figsize=(9, 5))
    overall.sort_values().plot.barh(ax=ax, color="#3274a1")
    ax.set(xlabel="Held-out predictions within ±10 percentage points (%)", ylabel="", title=f"{name}: overall tolerance accuracy")
    ax.set_xlim(0, 100); fig.tight_layout(); fig.savefig(folder / "01_overall_accuracy.png", dpi=180); plt.close(fig)
    # 2: accuracy heatmap by metal and algorithm.
    pivot = metric[metric.metal.isin(METALS)].pivot(index="model", columns="metal", values="accuracy_pct").rename(index=MODEL_LABELS).reindex(index=models, columns=METALS)
    fig, ax = plt.subplots(figsize=(8, max(3.5, .55 * len(models))))
    heatmap(pivot, ax, title=f"{name}: accuracy by metal and model", cbar_label="Accuracy (%)", cmap="YlGnBu", fmt=".1f")
    fig.tight_layout(); fig.savefig(folder / "02_accuracy_by_metal_model.png", dpi=180); plt.close(fig)
    # 3: best observed accuracy model within each metal.
    subset = metric[metric.metal.isin(METALS)]
    best = subset.loc[subset.groupby("metal").accuracy_pct.idxmax()].set_index("metal").reindex(METALS)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    bars = ax.bar(best.index, best.accuracy_pct, color="#2a9d8f")
    for bar, model in zip(bars, best.model):
        ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+1, MODEL_LABELS.get(model, model), ha="center", va="bottom", fontsize=8, rotation=15)
    ax.set(ylim=(0, 110), ylabel="Within ±10 pp (%)", title=f"{name}: best model for each metal")
    fig.tight_layout(); fig.savefig(folder / "03_best_model_by_metal.png", dpi=180); plt.close(fig)
    # 4: MAE heatmap.
    if "mae_pp" in metric:
        p = metric[metric.metal.isin(METALS)].pivot(index="model", columns="metal", values="mae_pp").rename(index=MODEL_LABELS).reindex(index=models, columns=METALS)
        fig, ax = plt.subplots(figsize=(8, max(3.5, .55 * len(models))))
        heatmap(p, ax, title=f"{name}: mean absolute error", cbar_label="MAE (percentage points)", cmap="magma_r", fmt=".1f")
        fig.tight_layout(); fig.savefig(folder / "04_mae_by_metal_model.png", dpi=180); plt.close(fig)
    # 5: held-out sample counts by metal/model.
    if "n" in metric:
        p = metric[metric.metal.isin(METALS)].pivot(index="model", columns="metal", values="n").rename(index=MODEL_LABELS).reindex(index=models, columns=METALS)
        fig, ax = plt.subplots(figsize=(8, max(3.5, .55 * len(models))))
        heatmap(p, ax, title=f"{name}: held-out observations", cbar_label="Held-out observations", cmap="Blues", fmt="g")
        fig.tight_layout(); fig.savefig(folder / "05_heldout_counts.png", dpi=180); plt.close(fig)
    return metric


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    all_metrics = {}
    for name, slug in COHORTS.items():
        all_metrics[name] = plot_cohort(name, slug, collect(name, slug))
    rows = []
    for cohort, m in all_metrics.items():
        for _, row in m[m.metal.isin(METALS)].iterrows():
            rows.append({"Cohort": cohort, "Metal": row.metal, "Model": MODEL_LABELS.get(row.model, row.model),
                         "Held-out n": int(row.n), "Accuracy within ±10 pp (%)": row.accuracy_pct,
                         "MAE (pp)": row.mae_pp})
    table = pd.DataFrame(rows)
    md_table = ["| Cohort | Metal | Model | Held-out n | Accuracy within ±10 pp (%) | MAE (pp) |", "|---|---|---|---:|---:|---:|"]
    md_table += [f"| {r['Cohort']} | {r['Metal']} | {r['Model']} | {int(r['Held-out n'])} | {r['Accuracy within ±10 pp (%)']:.1f} | {r['MAE (pp)']:.1f} |" for _, r in table.iterrows()]
    lines = ["---", "title: Model training and testing results", "created: 2026-11-16", "updated: 2026-11-16", "tags: [modeling, testing, results, synopsis]", "sources: [artifacts/mam-paper01-v1, artifacts/mam-paper18-v1, artifacts/mam-reagents-v1, artifacts/paper01-reagent-combined-v2]", "status: exploratory", "---", "", "# Model training and testing results", "", "## Summary", "", "In this report, accuracy means the share of held-out recovery predictions that fall within 10 percentage points of the measured value. It is a regression score, not classification accuracy. These results come from the project’s saved evaluation runs. They are exploratory and should not be treated as a forecast of performance on new lab batches.", "", "Each dataset was tested with its own grouping scheme and eligible observations. Compare models within the same dataset. Scores across datasets are harder to compare because the data and validation setups differ.", "", "## Results for each metal and model", "", *md_table, "", "## Overall accuracy by dataset", "", "Each model’s overall score is the weighted average of its four metal scores. Metals with more held-out observations contribute more to that average.", ""]
    for cohort, slug in COHORTS.items():
        m = all_metrics[cohort]
        overall = m[m.metal.isin(METALS)].groupby("model").apply(lambda g: np.average(g.accuracy_pct, weights=g.n), include_groups=False).sort_values(ascending=False)
        lines += [f"### {cohort}", "", "| Model | Overall accuracy within ±10 pp |", "|---|---:|"]
        lines += [f"| {MODEL_LABELS.get(model, model)} | {score:.1f}% |" for model, score in overall.items()]
        lines += ["", f"![{cohort}: overall accuracy](model-results-figures/{slug}/01_overall_accuracy.png)", "", f"![{cohort}: accuracy by metal and model](model-results-figures/{slug}/02_accuracy_by_metal_model.png)", "", f"![{cohort}: best model by metal](model-results-figures/{slug}/03_best_model_by_metal.png)", "", f"![{cohort}: MAE by metal and model](model-results-figures/{slug}/04_mae_by_metal_model.png)", "", f"![{cohort}: held-out observations](model-results-figures/{slug}/05_heldout_counts.png)", ""]
    lines += ["## How the results were tested", "", "- Paper 01 and Paper 18 use the saved grouped holdout runs in `artifacts/mam-paper01-v1/` and `artifacts/mam-paper18-v1/`. The run folders contain the metrics for each model.", "- The reagent dataset was tested by holding out one cited study group at a time. The run includes five regressors and a median baseline. It uses 45 of the 53 source records, and the number of usable observations differs by metal. See `artifacts/mam-reagents-v1/run.json` and `metrics.csv`.", "- The combined dataset contains Paper 01 and reagent records. It was evaluated with five-fold GroupKFold. Its scores by source are in `artifacts/paper01-reagent-combined-v2/metrics_by_source.csv`. Paper 01 groups are proxies, and the available records do not let us rule out overlap with reagent studies. Treat the combined result as exploratory.", "- The graph naming the top model for each metal reflects these held-out scores only. It does not confirm that model will perform best on new data.", "", "## Rebuilding the report", "", "Run `python -m src.document_model_results` to rebuild the report and figures. The original metrics and row-level predictions are kept under `artifacts/`.", ""]
    (ROOT / "documentation/02-modeling/Model Training and Testing Results.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
