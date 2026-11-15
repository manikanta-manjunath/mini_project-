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
    models = list(dict.fromkeys(metric.model))
    # 1: overall row-weighted tolerance score.
    overall = metric[metric.metal.isin(METALS)].groupby("model").apply(
        lambda g: np.average(g.accuracy_pct, weights=g.n), include_groups=False
    ).reindex(models)
    fig, ax = plt.subplots(figsize=(9, 5))
    overall.sort_values().plot.barh(ax=ax, color="#3274a1")
    ax.set(xlabel="Held-out predictions within ±10 percentage points (%)", ylabel="", title=f"{name}: overall tolerance accuracy")
    ax.set_xlim(0, 100); fig.tight_layout(); fig.savefig(folder / "01_overall_accuracy.png", dpi=180); plt.close(fig)
    # 2: accuracy heatmap by metal and algorithm.
    pivot = metric[metric.metal.isin(METALS)].pivot(index="model", columns="metal", values="accuracy_pct").reindex(index=models, columns=METALS)
    fig, ax = plt.subplots(figsize=(8, max(3.5, .55 * len(models))))
    heatmap(pivot, ax, title=f"{name}: accuracy by metal and model", cbar_label="Accuracy (%)", cmap="YlGnBu", fmt=".1f")
    fig.tight_layout(); fig.savefig(folder / "02_accuracy_by_metal_model.png", dpi=180); plt.close(fig)
    # 3: best observed accuracy model within each metal.
    subset = metric[metric.metal.isin(METALS)]
    best = subset.loc[subset.groupby("metal").accuracy_pct.idxmax()].set_index("metal").reindex(METALS)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    bars = ax.bar(best.index, best.accuracy_pct, color="#2a9d8f")
    for bar, model in zip(bars, best.model):
        ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+1, str(model), ha="center", va="bottom", fontsize=8, rotation=15)
    ax.set(ylim=(0, 110), ylabel="Within ±10 pp (%)", title=f"{name}: best model for each metal")
    fig.tight_layout(); fig.savefig(folder / "03_best_model_by_metal.png", dpi=180); plt.close(fig)
    # 4: MAE heatmap.
    if "mae_pp" in metric:
        p = metric[metric.metal.isin(METALS)].pivot(index="model", columns="metal", values="mae_pp").reindex(index=models, columns=METALS)
        fig, ax = plt.subplots(figsize=(8, max(3.5, .55 * len(models))))
        heatmap(p, ax, title=f"{name}: mean absolute error", cbar_label="MAE (percentage points)", cmap="magma_r", fmt=".1f")
        fig.tight_layout(); fig.savefig(folder / "04_mae_by_metal_model.png", dpi=180); plt.close(fig)
    # 5: held-out sample counts by metal/model.
    if "n" in metric:
        p = metric[metric.metal.isin(METALS)].pivot(index="model", columns="metal", values="n").reindex(index=models, columns=METALS)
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
            rows.append({"Cohort": cohort, "Metal": row.metal, "Model": row.model,
                         "Held-out n": int(row.n), "Accuracy within ±10 pp (%)": row.accuracy_pct,
                         "MAE (pp)": row.mae_pp})
    table = pd.DataFrame(rows)
    md_table = ["| Cohort | Metal | Model | Held-out n | Accuracy within ±10 pp (%) | MAE (pp) |", "|---|---|---|---:|---:|---:|"]
    md_table += [f"| {r['Cohort']} | {r['Metal']} | {r['Model']} | {int(r['Held-out n'])} | {r['Accuracy within ±10 pp (%)']:.1f} | {r['MAE (pp)']:.1f} |" for _, r in table.iterrows()]
    lines = ["---", "title: Model training and testing results", "created: 2026-11-16", "updated: 2026-11-16", "tags: [modeling, testing, results, synopsis]", "sources: [artifacts/mam-paper01-v1, artifacts/mam-paper18-v1, artifacts/mam-reagents-v1, artifacts/paper01-reagent-combined-v2]", "status: exploratory", "---", "", "# Model training and testing results", "", "## Summary", "", "The accuracy reported here is a regression tolerance score: the percentage of held-out recovery predictions within 10 percentage points of the measured value. It is not classification accuracy. Scores describe the saved evaluation runs listed below; they are exploratory and should not be read as expected performance on new laboratory batches.", "", "The cohort models were evaluated with different grouping schemes and feature preparation. Compare models within a cohort. Cross-cohort rankings are descriptive because the validation designs and eligible observations differ.", "", "## Accuracy for each metal and model", "", *md_table, "", "## Overall accuracy by cohort", "", "For each model, overall accuracy is the held-out-count-weighted mean of the four metal-specific tolerance rates. The source metrics use the available held-out counts for each metal.", ""]
    for cohort, slug in COHORTS.items():
        m = all_metrics[cohort]
        overall = m[m.metal.isin(METALS)].groupby("model").apply(lambda g: np.average(g.accuracy_pct, weights=g.n), include_groups=False).sort_values(ascending=False)
        lines += [f"### {cohort}", "", "| Model | Overall tolerance accuracy |", "|---|---:|"]
        lines += [f"| {model} | {score:.1f}% |" for model, score in overall.items()]
        lines += ["", f"![{cohort}: overall accuracy](model-results-figures/{slug}/01_overall_accuracy.png)", "", f"![{cohort}: accuracy by metal and model](model-results-figures/{slug}/02_accuracy_by_metal_model.png)", "", f"![{cohort}: best model by metal](model-results-figures/{slug}/03_best_model_by_metal.png)", "", f"![{cohort}: MAE by metal and model](model-results-figures/{slug}/04_mae_by_metal_model.png)", "", f"![{cohort}: held-out observations](model-results-figures/{slug}/05_heldout_counts.png)", ""]
    lines += ["## Evaluation notes", "", "- Paper 01 and Paper 18 results come from the saved `mam-*` grouped holdout runs. Their per-model metrics are in the corresponding artifact folders.", "- Reagent literature results use leave-one-cited-study-group-out evaluation and currently include KRR and Random Forest. The source has 45 included records from 53 rows; eligible observation counts vary by metal. See `artifacts/mam-reagents-v1/run.json` and `metrics.csv`.", "- The combined run uses Paper 01 and reagent data only. Its five-fold GroupKFold score and source-level breakdown are in `artifacts/paper01-reagent-combined-v2/metrics.csv` and `metrics_by_source.csv`. Paper 01 grouping is a proxy and nonexact overlap with reagent studies cannot be ruled out; this combined result is exploratory.", "- The best metal-specific model is selected from the reported held-out scores for descriptive reporting. It is not an independent confirmation of a winner.", "", "## Reproduction", "", "The figures and this report can be rebuilt with `python -m src.document_model_results`. The underlying training artifacts and row-level predictions are retained under `artifacts/`.", ""]
    (ROOT / "documentation/02-modeling/Model Training and Testing Results.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
