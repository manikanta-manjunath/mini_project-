# Exploratory Model Results

Paper 01 and Paper 18 were trained and evaluated separately with the same held-out groups across all five algorithms and a median baseline. The input was the cleaned, non-imputed CSV for each paper. Paper 01 retained 907 rows after removing six exact duplicates. Paper 18 retained 4,315 observed metal measurements and preserved blanks for missing peroxide dosage.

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

The highest within-tolerance rate across all candidates was 52.6% (Paper 01 lithium, Random Forest). No candidate reached the 95% goal. The lowest MAE and the highest within-tolerance rate can select different candidates.

The groups are proxies built from feed composition and leachant because the cleaned inputs lack complete independent experiment IDs. These results are exploratory. Use an independent batch or study with documented experiment IDs for final verification.

See the local `artifacts/paper01-exploratory-v1/` and `artifacts/paper18-exploratory-v1/` directories for complete metrics and ZIPs. Each algorithm ZIP contains trained pipelines, held-out predictions, and diagnostic graphs. Input datasets and trained artifacts are excluded from Git.
