---
title: Model training and testing results
created: 2026-11-16
updated: 2026-11-16
tags: [modeling, testing, results, synopsis]
sources: [artifacts/mam-paper01-v1, artifacts/mam-paper18-v1, artifacts/mam-reagents-v1, artifacts/paper01-reagent-combined-v2]
status: exploratory
---

# Model training and testing results

## Summary

In this report, accuracy means the share of held-out recovery predictions that fall within 10 percentage points of the measured value. It is a regression score, not classification accuracy. These results come from the project’s saved evaluation runs. They are exploratory and should not be treated as a forecast of performance on new lab batches.

Each dataset was tested with its own grouping scheme and eligible observations. Compare models within the same dataset. Scores across datasets are harder to compare because the data and validation setups differ.

## Results for each metal and model

| Cohort | Metal | Model | Held-out n | Accuracy within ±10 pp (%) | MAE (pp) |
|---|---|---|---:|---:|---:|
| Paper 01 | Li | Neural network | 160 | 33.1 | 20.1 |
| Paper 01 | Co | Neural network | 160 | 40.6 | 19.7 |
| Paper 01 | Ni | Neural network | 160 | 20.0 | 34.8 |
| Paper 01 | Mn | Neural network | 160 | 29.4 | 33.6 |
| Paper 01 | Li | Gradient boosting | 160 | 53.8 | 11.6 |
| Paper 01 | Co | Gradient boosting | 160 | 53.1 | 15.2 |
| Paper 01 | Ni | Gradient boosting | 160 | 48.8 | 16.9 |
| Paper 01 | Mn | Gradient boosting | 160 | 43.8 | 21.6 |
| Paper 01 | Li | Kernel ridge | 160 | 36.2 | 15.4 |
| Paper 01 | Co | Kernel ridge | 160 | 46.2 | 19.1 |
| Paper 01 | Ni | Kernel ridge | 160 | 32.5 | 20.8 |
| Paper 01 | Mn | Kernel ridge | 160 | 45.6 | 20.8 |
| Paper 01 | Li | Random forest | 160 | 57.5 | 10.4 |
| Paper 01 | Co | Random forest | 160 | 61.9 | 13.6 |
| Paper 01 | Ni | Random forest | 160 | 50.6 | 16.7 |
| Paper 01 | Mn | Random forest | 160 | 43.1 | 22.4 |
| Paper 01 | Li | Support vector regression | 160 | 28.1 | 21.7 |
| Paper 01 | Co | Support vector regression | 160 | 39.4 | 28.0 |
| Paper 01 | Ni | Support vector regression | 160 | 30.6 | 27.1 |
| Paper 01 | Mn | Support vector regression | 160 | 35.0 | 26.7 |
| Paper 18 | Li | Neural network | 274 | 33.2 | 16.0 |
| Paper 18 | Co | Neural network | 274 | 42.7 | 15.4 |
| Paper 18 | Ni | Neural network | 274 | 42.3 | 19.5 |
| Paper 18 | Mn | Neural network | 274 | 46.4 | 16.3 |
| Paper 18 | Li | Gradient boosting | 274 | 22.3 | 26.1 |
| Paper 18 | Co | Gradient boosting | 274 | 19.7 | 21.5 |
| Paper 18 | Ni | Gradient boosting | 274 | 18.2 | 29.8 |
| Paper 18 | Mn | Gradient boosting | 274 | 24.5 | 21.0 |
| Paper 18 | Li | Kernel ridge | 274 | 17.2 | 23.5 |
| Paper 18 | Co | Kernel ridge | 274 | 15.7 | 19.0 |
| Paper 18 | Ni | Kernel ridge | 274 | 14.2 | 24.0 |
| Paper 18 | Mn | Kernel ridge | 274 | 14.6 | 20.8 |
| Paper 18 | Li | Random forest | 274 | 17.2 | 27.5 |
| Paper 18 | Co | Random forest | 274 | 11.7 | 22.6 |
| Paper 18 | Ni | Random forest | 274 | 13.1 | 27.8 |
| Paper 18 | Mn | Random forest | 274 | 14.6 | 20.1 |
| Paper 18 | Li | Support vector regression | 274 | 19.0 | 24.0 |
| Paper 18 | Co | Support vector regression | 274 | 32.8 | 20.1 |
| Paper 18 | Ni | Support vector regression | 274 | 30.3 | 23.4 |
| Paper 18 | Mn | Support vector regression | 274 | 38.7 | 17.7 |
| Reagent literature | Li | Kernel ridge | 40 | 95.0 | 3.3 |
| Reagent literature | Li | Random forest | 40 | 95.0 | 3.6 |
| Reagent literature | Li | Gradient boosting | 40 | 97.5 | 3.5 |
| Reagent literature | Li | Neural network | 40 | 92.5 | 4.1 |
| Reagent literature | Li | Support vector regression | 40 | 95.0 | 3.2 |
| Reagent literature | Li | Median baseline | 40 | 97.5 | 3.2 |
| Reagent literature | Co | Kernel ridge | 38 | 84.2 | 6.4 |
| Reagent literature | Co | Random forest | 38 | 81.6 | 6.8 |
| Reagent literature | Co | Gradient boosting | 38 | 84.2 | 6.7 |
| Reagent literature | Co | Neural network | 38 | 78.9 | 6.3 |
| Reagent literature | Co | Support vector regression | 38 | 84.2 | 5.8 |
| Reagent literature | Co | Median baseline | 38 | 84.2 | 5.2 |
| Reagent literature | Ni | Kernel ridge | 14 | 85.7 | 5.7 |
| Reagent literature | Ni | Random forest | 14 | 85.7 | 6.3 |
| Reagent literature | Ni | Gradient boosting | 14 | 92.9 | 7.5 |
| Reagent literature | Ni | Neural network | 14 | 85.7 | 5.5 |
| Reagent literature | Ni | Support vector regression | 14 | 85.7 | 5.8 |
| Reagent literature | Ni | Median baseline | 14 | 85.7 | 5.3 |
| Reagent literature | Mn | Kernel ridge | 14 | 71.4 | 9.7 |
| Reagent literature | Mn | Random forest | 14 | 85.7 | 7.7 |
| Reagent literature | Mn | Gradient boosting | 14 | 64.3 | 9.0 |
| Reagent literature | Mn | Neural network | 14 | 78.6 | 11.4 |
| Reagent literature | Mn | Support vector regression | 14 | 71.4 | 9.1 |
| Reagent literature | Mn | Median baseline | 14 | 71.4 | 11.9 |
| Combined Paper 01 + reagents | Co | Neural network | 945 | 35.3 | 18.5 |
| Combined Paper 01 + reagents | Co | Gradient boosting | 945 | 18.2 | 25.0 |
| Combined Paper 01 + reagents | Co | Kernel ridge | 945 | 29.2 | 20.3 |
| Combined Paper 01 + reagents | Co | Median baseline | 945 | 23.8 | 33.9 |
| Combined Paper 01 + reagents | Co | Random forest | 945 | 35.7 | 16.6 |
| Combined Paper 01 + reagents | Co | Support vector regression | 945 | 33.9 | 19.6 |
| Combined Paper 01 + reagents | Li | Neural network | 947 | 49.8 | 14.9 |
| Combined Paper 01 + reagents | Li | Gradient boosting | 947 | 42.9 | 16.2 |
| Combined Paper 01 + reagents | Li | Kernel ridge | 947 | 37.7 | 16.4 |
| Combined Paper 01 + reagents | Li | Median baseline | 947 | 51.7 | 18.5 |
| Combined Paper 01 + reagents | Li | Random forest | 947 | 51.7 | 12.9 |
| Combined Paper 01 + reagents | Li | Support vector regression | 947 | 46.5 | 15.6 |
| Combined Paper 01 + reagents | Mn | Neural network | 921 | 26.9 | 25.6 |
| Combined Paper 01 + reagents | Mn | Gradient boosting | 921 | 11.7 | 29.1 |
| Combined Paper 01 + reagents | Mn | Kernel ridge | 921 | 20.8 | 27.1 |
| Combined Paper 01 + reagents | Mn | Median baseline | 921 | 16.2 | 36.0 |
| Combined Paper 01 + reagents | Mn | Random forest | 921 | 30.9 | 25.0 |
| Combined Paper 01 + reagents | Mn | Support vector regression | 921 | 27.4 | 24.5 |
| Combined Paper 01 + reagents | Ni | Neural network | 921 | 23.5 | 25.8 |
| Combined Paper 01 + reagents | Ni | Gradient boosting | 921 | 15.7 | 27.2 |
| Combined Paper 01 + reagents | Ni | Kernel ridge | 921 | 20.1 | 25.6 |
| Combined Paper 01 + reagents | Ni | Median baseline | 921 | 28.8 | 32.7 |
| Combined Paper 01 + reagents | Ni | Random forest | 921 | 31.9 | 21.9 |
| Combined Paper 01 + reagents | Ni | Support vector regression | 921 | 23.9 | 24.3 |

## Overall accuracy by dataset

Each model’s overall score is the weighted average of its four metal scores. Metals with more held-out observations contribute more to that average.

### Paper 01

| Model | Overall accuracy within ±10 pp |
|---|---:|
| Random forest | 53.3% |
| Gradient boosting | 49.8% |
| Kernel ridge | 40.2% |
| Support vector regression | 33.3% |
| Neural network | 30.8% |

![Paper 01: overall accuracy](model-results-figures/mam-paper01-v1/01_overall_accuracy.png)

![Paper 01: accuracy by metal and model](model-results-figures/mam-paper01-v1/02_accuracy_by_metal_model.png)

![Paper 01: best model by metal](model-results-figures/mam-paper01-v1/03_best_model_by_metal.png)

![Paper 01: MAE by metal and model](model-results-figures/mam-paper01-v1/04_mae_by_metal_model.png)

![Paper 01: held-out observations](model-results-figures/mam-paper01-v1/05_heldout_counts.png)

### Paper 18

| Model | Overall accuracy within ±10 pp |
|---|---:|
| Neural network | 41.1% |
| Support vector regression | 30.2% |
| Gradient boosting | 21.2% |
| Kernel ridge | 15.4% |
| Random forest | 14.1% |

![Paper 18: overall accuracy](model-results-figures/mam-paper18-v1/01_overall_accuracy.png)

![Paper 18: accuracy by metal and model](model-results-figures/mam-paper18-v1/02_accuracy_by_metal_model.png)

![Paper 18: best model by metal](model-results-figures/mam-paper18-v1/03_best_model_by_metal.png)

![Paper 18: MAE by metal and model](model-results-figures/mam-paper18-v1/04_mae_by_metal_model.png)

![Paper 18: held-out observations](model-results-figures/mam-paper18-v1/05_heldout_counts.png)

### Reagent literature

| Model | Overall accuracy within ±10 pp |
|---|---:|
| Gradient boosting | 87.7% |
| Median baseline | 87.7% |
| Random forest | 87.7% |
| Kernel ridge | 86.8% |
| Support vector regression | 86.8% |
| Neural network | 84.9% |

![Reagent literature: overall accuracy](model-results-figures/mam-reagents-v1/01_overall_accuracy.png)

![Reagent literature: accuracy by metal and model](model-results-figures/mam-reagents-v1/02_accuracy_by_metal_model.png)

![Reagent literature: best model by metal](model-results-figures/mam-reagents-v1/03_best_model_by_metal.png)

![Reagent literature: MAE by metal and model](model-results-figures/mam-reagents-v1/04_mae_by_metal_model.png)

![Reagent literature: held-out observations](model-results-figures/mam-reagents-v1/05_heldout_counts.png)

### Combined Paper 01 + reagents

| Model | Overall accuracy within ±10 pp |
|---|---:|
| Random forest | 37.7% |
| Neural network | 34.0% |
| Support vector regression | 33.0% |
| Median baseline | 30.2% |
| Kernel ridge | 27.0% |
| Gradient boosting | 22.3% |

![Combined Paper 01 + reagents: overall accuracy](model-results-figures/paper01-reagent-combined-v2/01_overall_accuracy.png)

![Combined Paper 01 + reagents: accuracy by metal and model](model-results-figures/paper01-reagent-combined-v2/02_accuracy_by_metal_model.png)

![Combined Paper 01 + reagents: best model by metal](model-results-figures/paper01-reagent-combined-v2/03_best_model_by_metal.png)

![Combined Paper 01 + reagents: MAE by metal and model](model-results-figures/paper01-reagent-combined-v2/04_mae_by_metal_model.png)

![Combined Paper 01 + reagents: held-out observations](model-results-figures/paper01-reagent-combined-v2/05_heldout_counts.png)

## How the results were tested

- Paper 01 and Paper 18 use the saved grouped holdout runs in `artifacts/mam-paper01-v1/` and `artifacts/mam-paper18-v1/`. The run folders contain the metrics for each model.
- The reagent dataset was tested by holding out one cited study group at a time. The run includes five regressors and a median baseline. It uses 45 of the 53 source records, and the number of usable observations differs by metal. See `artifacts/mam-reagents-v1/run.json` and `metrics.csv`.
- The combined dataset contains Paper 01 and reagent records. It was evaluated with five-fold GroupKFold. Its scores by source are in `artifacts/paper01-reagent-combined-v2/metrics_by_source.csv`. Paper 01 groups are proxies, and the available records do not let us rule out overlap with reagent studies. Treat the combined result as exploratory.
- The graph naming the top model for each metal reflects these held-out scores only. It does not confirm that model will perform best on new data.

## Rebuilding the report

Run `python -m src.document_model_results` to rebuild the report and figures. The original metrics and row-level predictions are kept under `artifacts/`.
