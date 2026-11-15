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

The accuracy reported here is a regression tolerance score: the percentage of held-out recovery predictions within 10 percentage points of the measured value. It is not classification accuracy. Scores describe the saved evaluation runs listed below; they are exploratory and should not be read as expected performance on new laboratory batches.

The cohort models were evaluated with different grouping schemes and feature preparation. Compare models within a cohort. Cross-cohort rankings are descriptive because the validation designs and eligible observations differ.

## Accuracy for each metal and model

| Cohort | Metal | Model | Held-out n | Accuracy within ±10 pp (%) | MAE (pp) |
|---|---|---|---:|---:|---:|
| Paper 01 | Li | ann | 160 | 33.1 | 20.1 |
| Paper 01 | Co | ann | 160 | 40.6 | 19.7 |
| Paper 01 | Ni | ann | 160 | 20.0 | 34.8 |
| Paper 01 | Mn | ann | 160 | 29.4 | 33.6 |
| Paper 01 | Li | gradient_boosting | 160 | 53.8 | 11.6 |
| Paper 01 | Co | gradient_boosting | 160 | 53.1 | 15.2 |
| Paper 01 | Ni | gradient_boosting | 160 | 48.8 | 16.9 |
| Paper 01 | Mn | gradient_boosting | 160 | 43.8 | 21.6 |
| Paper 01 | Li | krr | 160 | 36.2 | 15.4 |
| Paper 01 | Co | krr | 160 | 46.2 | 19.1 |
| Paper 01 | Ni | krr | 160 | 32.5 | 20.8 |
| Paper 01 | Mn | krr | 160 | 45.6 | 20.8 |
| Paper 01 | Li | random_forest | 160 | 57.5 | 10.4 |
| Paper 01 | Co | random_forest | 160 | 61.9 | 13.6 |
| Paper 01 | Ni | random_forest | 160 | 50.6 | 16.7 |
| Paper 01 | Mn | random_forest | 160 | 43.1 | 22.4 |
| Paper 01 | Li | svr | 160 | 28.1 | 21.7 |
| Paper 01 | Co | svr | 160 | 39.4 | 28.0 |
| Paper 01 | Ni | svr | 160 | 30.6 | 27.1 |
| Paper 01 | Mn | svr | 160 | 35.0 | 26.7 |
| Paper 18 | Li | ann | 274 | 33.2 | 16.0 |
| Paper 18 | Co | ann | 274 | 42.7 | 15.4 |
| Paper 18 | Ni | ann | 274 | 42.3 | 19.5 |
| Paper 18 | Mn | ann | 274 | 46.4 | 16.3 |
| Paper 18 | Li | gradient_boosting | 274 | 22.3 | 26.1 |
| Paper 18 | Co | gradient_boosting | 274 | 19.7 | 21.5 |
| Paper 18 | Ni | gradient_boosting | 274 | 18.2 | 29.8 |
| Paper 18 | Mn | gradient_boosting | 274 | 24.5 | 21.0 |
| Paper 18 | Li | krr | 274 | 17.2 | 23.5 |
| Paper 18 | Co | krr | 274 | 15.7 | 19.0 |
| Paper 18 | Ni | krr | 274 | 14.2 | 24.0 |
| Paper 18 | Mn | krr | 274 | 14.6 | 20.8 |
| Paper 18 | Li | random_forest | 274 | 17.2 | 27.5 |
| Paper 18 | Co | random_forest | 274 | 11.7 | 22.6 |
| Paper 18 | Ni | random_forest | 274 | 13.1 | 27.8 |
| Paper 18 | Mn | random_forest | 274 | 14.6 | 20.1 |
| Paper 18 | Li | svr | 274 | 19.0 | 24.0 |
| Paper 18 | Co | svr | 274 | 32.8 | 20.1 |
| Paper 18 | Ni | svr | 274 | 30.3 | 23.4 |
| Paper 18 | Mn | svr | 274 | 38.7 | 17.7 |
| Reagent literature | Li | krr | 40 | 95.0 | 3.3 |
| Reagent literature | Li | random_forest | 40 | 95.0 | 3.6 |
| Reagent literature | Li | gradient_boosting | 40 | 97.5 | 3.5 |
| Reagent literature | Li | ann | 40 | 92.5 | 4.1 |
| Reagent literature | Li | svr | 40 | 95.0 | 3.2 |
| Reagent literature | Li | median_baseline | 40 | 97.5 | 3.2 |
| Reagent literature | Co | krr | 38 | 84.2 | 6.4 |
| Reagent literature | Co | random_forest | 38 | 81.6 | 6.8 |
| Reagent literature | Co | gradient_boosting | 38 | 84.2 | 6.7 |
| Reagent literature | Co | ann | 38 | 78.9 | 6.3 |
| Reagent literature | Co | svr | 38 | 84.2 | 5.8 |
| Reagent literature | Co | median_baseline | 38 | 84.2 | 5.2 |
| Reagent literature | Ni | krr | 14 | 85.7 | 5.7 |
| Reagent literature | Ni | random_forest | 14 | 85.7 | 6.3 |
| Reagent literature | Ni | gradient_boosting | 14 | 92.9 | 7.5 |
| Reagent literature | Ni | ann | 14 | 85.7 | 5.5 |
| Reagent literature | Ni | svr | 14 | 85.7 | 5.8 |
| Reagent literature | Ni | median_baseline | 14 | 85.7 | 5.3 |
| Reagent literature | Mn | krr | 14 | 71.4 | 9.7 |
| Reagent literature | Mn | random_forest | 14 | 85.7 | 7.7 |
| Reagent literature | Mn | gradient_boosting | 14 | 64.3 | 9.0 |
| Reagent literature | Mn | ann | 14 | 78.6 | 11.4 |
| Reagent literature | Mn | svr | 14 | 71.4 | 9.1 |
| Reagent literature | Mn | median_baseline | 14 | 71.4 | 11.9 |
| Combined Paper 01 + reagents | Co | ann | 945 | 35.3 | 18.5 |
| Combined Paper 01 + reagents | Co | gradient_boosting | 945 | 18.2 | 25.0 |
| Combined Paper 01 + reagents | Co | krr | 945 | 29.2 | 20.3 |
| Combined Paper 01 + reagents | Co | median_baseline | 945 | 23.8 | 33.9 |
| Combined Paper 01 + reagents | Co | random_forest | 945 | 35.7 | 16.6 |
| Combined Paper 01 + reagents | Co | svr | 945 | 33.9 | 19.6 |
| Combined Paper 01 + reagents | Li | ann | 947 | 49.8 | 14.9 |
| Combined Paper 01 + reagents | Li | gradient_boosting | 947 | 42.9 | 16.2 |
| Combined Paper 01 + reagents | Li | krr | 947 | 37.7 | 16.4 |
| Combined Paper 01 + reagents | Li | median_baseline | 947 | 51.7 | 18.5 |
| Combined Paper 01 + reagents | Li | random_forest | 947 | 51.7 | 12.9 |
| Combined Paper 01 + reagents | Li | svr | 947 | 46.5 | 15.6 |
| Combined Paper 01 + reagents | Mn | ann | 921 | 26.9 | 25.6 |
| Combined Paper 01 + reagents | Mn | gradient_boosting | 921 | 11.7 | 29.1 |
| Combined Paper 01 + reagents | Mn | krr | 921 | 20.8 | 27.1 |
| Combined Paper 01 + reagents | Mn | median_baseline | 921 | 16.2 | 36.0 |
| Combined Paper 01 + reagents | Mn | random_forest | 921 | 30.9 | 25.0 |
| Combined Paper 01 + reagents | Mn | svr | 921 | 27.4 | 24.5 |
| Combined Paper 01 + reagents | Ni | ann | 921 | 23.5 | 25.8 |
| Combined Paper 01 + reagents | Ni | gradient_boosting | 921 | 15.7 | 27.2 |
| Combined Paper 01 + reagents | Ni | krr | 921 | 20.1 | 25.6 |
| Combined Paper 01 + reagents | Ni | median_baseline | 921 | 28.8 | 32.7 |
| Combined Paper 01 + reagents | Ni | random_forest | 921 | 31.9 | 21.9 |
| Combined Paper 01 + reagents | Ni | svr | 921 | 23.9 | 24.3 |

## Overall accuracy by cohort

For each model, overall accuracy is the held-out-count-weighted mean of the four metal-specific tolerance rates. The source metrics use the available held-out counts for each metal.

### Paper 01

| Model | Overall tolerance accuracy |
|---|---:|
| random_forest | 53.3% |
| gradient_boosting | 49.8% |
| krr | 40.2% |
| svr | 33.3% |
| ann | 30.8% |

![Paper 01: overall accuracy](model-results-figures/mam-paper01-v1/01_overall_accuracy.png)

![Paper 01: accuracy by metal and model](model-results-figures/mam-paper01-v1/02_accuracy_by_metal_model.png)

![Paper 01: best model by metal](model-results-figures/mam-paper01-v1/03_best_model_by_metal.png)

![Paper 01: MAE by metal and model](model-results-figures/mam-paper01-v1/04_mae_by_metal_model.png)

![Paper 01: held-out observations](model-results-figures/mam-paper01-v1/05_heldout_counts.png)

### Paper 18

| Model | Overall tolerance accuracy |
|---|---:|
| ann | 41.1% |
| svr | 30.2% |
| gradient_boosting | 21.2% |
| krr | 15.4% |
| random_forest | 14.1% |

![Paper 18: overall accuracy](model-results-figures/mam-paper18-v1/01_overall_accuracy.png)

![Paper 18: accuracy by metal and model](model-results-figures/mam-paper18-v1/02_accuracy_by_metal_model.png)

![Paper 18: best model by metal](model-results-figures/mam-paper18-v1/03_best_model_by_metal.png)

![Paper 18: MAE by metal and model](model-results-figures/mam-paper18-v1/04_mae_by_metal_model.png)

![Paper 18: held-out observations](model-results-figures/mam-paper18-v1/05_heldout_counts.png)

### Reagent literature

| Model | Overall tolerance accuracy |
|---|---:|
| gradient_boosting | 87.7% |
| median_baseline | 87.7% |
| random_forest | 87.7% |
| krr | 86.8% |
| svr | 86.8% |
| ann | 84.9% |

![Reagent literature: overall accuracy](model-results-figures/mam-reagents-v1/01_overall_accuracy.png)

![Reagent literature: accuracy by metal and model](model-results-figures/mam-reagents-v1/02_accuracy_by_metal_model.png)

![Reagent literature: best model by metal](model-results-figures/mam-reagents-v1/03_best_model_by_metal.png)

![Reagent literature: MAE by metal and model](model-results-figures/mam-reagents-v1/04_mae_by_metal_model.png)

![Reagent literature: held-out observations](model-results-figures/mam-reagents-v1/05_heldout_counts.png)

### Combined Paper 01 + reagents

| Model | Overall tolerance accuracy |
|---|---:|
| random_forest | 37.7% |
| ann | 34.0% |
| svr | 33.0% |
| median_baseline | 30.2% |
| krr | 27.0% |
| gradient_boosting | 22.3% |

![Combined Paper 01 + reagents: overall accuracy](model-results-figures/paper01-reagent-combined-v2/01_overall_accuracy.png)

![Combined Paper 01 + reagents: accuracy by metal and model](model-results-figures/paper01-reagent-combined-v2/02_accuracy_by_metal_model.png)

![Combined Paper 01 + reagents: best model by metal](model-results-figures/paper01-reagent-combined-v2/03_best_model_by_metal.png)

![Combined Paper 01 + reagents: MAE by metal and model](model-results-figures/paper01-reagent-combined-v2/04_mae_by_metal_model.png)

![Combined Paper 01 + reagents: held-out observations](model-results-figures/paper01-reagent-combined-v2/05_heldout_counts.png)

## Evaluation notes

- Paper 01 and Paper 18 results come from the saved `mam-*` grouped holdout runs. Their per-model metrics are in the corresponding artifact folders.
- Reagent literature results use leave-one-cited-study-group-out evaluation and currently include KRR and Random Forest. The source has 45 included records from 53 rows; eligible observation counts vary by metal. See `artifacts/mam-reagents-v1/run.json` and `metrics.csv`.
- The combined run uses Paper 01 and reagent data only. Its five-fold GroupKFold score and source-level breakdown are in `artifacts/paper01-reagent-combined-v2/metrics.csv` and `metrics_by_source.csv`. Paper 01 grouping is a proxy and nonexact overlap with reagent studies cannot be ruled out; this combined result is exploratory.
- The best metal-specific model is selected from the reported held-out scores for descriptive reporting. It is not an independent confirmation of a winner.

## Reproduction

The figures and this report can be rebuilt with `python -m src.document_model_results`. The underlying training artifacts and row-level predictions are retained under `artifacts/`.
