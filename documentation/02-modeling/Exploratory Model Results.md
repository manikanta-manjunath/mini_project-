# Exploratory Model Results

Paper 01 and Paper 18 were evaluated separately. Each run used the same held-out groups for five algorithms and a median baseline, with the cleaned, non-imputed CSV as input. Paper 01 had 907 rows after six exact duplicates were removed. Paper 18 had 4,315 measured metal outcomes; missing peroxide doses remained blank.

| Dataset | Metal | Lowest-MAE algorithm | MAE (percentage points) | Within ±10 points | Held-out labels |
|---|---|---|---:|---:|---:|
| Paper 01 | Li | Random Forest | 15.77 | 52.6% | 266 |
| Paper 01 | Co | Random Forest | 14.44 | 48.1% | 266 |
| Paper 01 | Ni | Random Forest | 13.46 | 48.5% | 266 |
| Paper 01 | Mn | Random Forest | 13.30 | 46.2% | 266 |
| Paper 18 | Li | ANN | 20.43 | 21.9% | 274 |
| Paper 18 | Co | KRR | 19.00 | 16.8% | 274 |
| Paper 18 | Ni | ANN | 22.37 | 23.4% | 274 |
| Paper 18 | Mn | SVR | 17.95 | 36.1% | 274 |

The best within-tolerance rate was 52.6% for Paper 01 lithium with Random Forest. No candidate reached the 95% goal. The candidate with the lowest MAE may differ from the one with the highest within-tolerance rate.

The groups are proxies built from feed composition and leachant because the cleaned inputs lack complete independent experiment IDs. These results are exploratory. Use an independent batch or study with documented experiment IDs for final verification.

See the local `artifacts/paper01-exploratory-v1/` and `artifacts/paper18-exploratory-v1/` directories for complete metrics and ZIPs. Each algorithm ZIP contains trained pipelines, held-out predictions, and diagnostic graphs. Input datasets and trained artifacts are excluded from Git.
