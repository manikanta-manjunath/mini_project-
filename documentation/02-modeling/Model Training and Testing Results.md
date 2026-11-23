---
title: Model training and testing results
created: 2026-11-16
updated: 2026-11-16
tags: [modeling, testing, results, synopsis]
sources: [Dataset 1 supplied CSV, Dataset 2 supplied CSV, Reagents Literature Records.csv]
status: exploratory
---

# Model training and testing results

## Summary

Accuracy here means the share of held-out recovery predictions within 10 percentage points of the measured value. It is a regression tolerance score, not classification accuracy. Dataset 1 and Dataset 2 use the exact cleaned CSVs supplied for this run. Reagent results use the saved leave-one-study-out evaluation.

These results are exploratory. The grouped splits use proxy groups for Dataset 1 and Dataset 2, and there is no external lab validation.

## Results for each metal and model

| Dataset | Metal | Model | Held-out n | Accuracy within ±10 pp (%) | MAE (pp) | RMSE (pp) | R² |
|---|---|---|---:|---:|---:|---:|---:|
| Dataset 1 | Li | Neural network | 161 | 71.4 | 7.4 | 9.3 | 0.730 |
| Dataset 1 | Co | Neural network | 161 | 78.9 | 7.8 | 10.9 | 0.643 |
| Dataset 1 | Ni | Neural network | 161 | 91.9 | 4.9 | 6.1 | 0.679 |
| Dataset 1 | Mn | Neural network | 161 | 65.2 | 12.8 | 19.3 | -8.180 |
| Dataset 1 | Li | Gradient boosting | 161 | 91.9 | 4.4 | 5.6 | 0.902 |
| Dataset 1 | Co | Gradient boosting | 161 | 91.3 | 4.5 | 5.7 | 0.903 |
| Dataset 1 | Ni | Gradient boosting | 161 | 90.7 | 4.9 | 6.1 | 0.679 |
| Dataset 1 | Mn | Gradient boosting | 161 | 89.4 | 5.3 | 6.6 | -0.093 |
| Dataset 1 | Li | Kernel ridge | 161 | 70.8 | 8.3 | 11.0 | 0.615 |
| Dataset 1 | Co | Kernel ridge | 161 | 65.8 | 9.1 | 11.8 | 0.584 |
| Dataset 1 | Ni | Kernel ridge | 161 | 83.9 | 5.8 | 7.6 | 0.503 |
| Dataset 1 | Mn | Kernel ridge | 161 | 89.4 | 5.0 | 6.3 | 0.018 |
| Dataset 1 | Co | Median baseline | 161 | 27.3 | 17.1 | 19.6 | -0.148 |
| Dataset 1 | Li | Median baseline | 161 | 29.8 | 16.7 | 19.1 | -0.151 |
| Dataset 1 | Mn | Median baseline | 161 | 88.8 | 5.1 | 6.4 | -0.002 |
| Dataset 1 | Ni | Median baseline | 161 | 57.1 | 9.4 | 11.3 | -0.096 |
| Dataset 1 | Li | Random forest | 161 | 93.8 | 4.2 | 5.4 | 0.907 |
| Dataset 1 | Co | Random forest | 161 | 90.7 | 4.5 | 5.8 | 0.899 |
| Dataset 1 | Ni | Random forest | 161 | 91.3 | 4.9 | 6.0 | 0.693 |
| Dataset 1 | Mn | Random forest | 161 | 87.6 | 5.2 | 6.6 | -0.077 |
| Dataset 1 | Li | Support vector regression | 161 | 65.2 | 9.7 | 13.4 | 0.430 |
| Dataset 1 | Co | Support vector regression | 161 | 65.8 | 10.4 | 14.4 | 0.375 |
| Dataset 1 | Ni | Support vector regression | 161 | 75.8 | 7.0 | 9.1 | 0.286 |
| Dataset 1 | Mn | Support vector regression | 161 | 89.4 | 5.0 | 6.4 | -0.015 |
| Dataset 2 | Li | Neural network | 169 | 52.1 | 13.1 | 17.0 | -1.603 |
| Dataset 2 | Co | Neural network | 169 | 72.2 | 7.7 | 9.4 | 0.074 |
| Dataset 2 | Ni | Neural network | 169 | 66.9 | 7.7 | 9.7 | -0.907 |
| Dataset 2 | Mn | Neural network | 169 | 60.9 | 10.1 | 12.9 | -2.496 |
| Dataset 2 | Li | Gradient boosting | 169 | 89.3 | 5.0 | 6.2 | 0.651 |
| Dataset 2 | Co | Gradient boosting | 169 | 92.3 | 4.8 | 6.1 | 0.614 |
| Dataset 2 | Ni | Gradient boosting | 169 | 84.6 | 5.7 | 7.0 | 0.009 |
| Dataset 2 | Mn | Gradient boosting | 169 | 81.1 | 5.6 | 6.9 | 0.002 |
| Dataset 2 | Li | Kernel ridge | 169 | 63.3 | 8.6 | 10.6 | -0.018 |
| Dataset 2 | Co | Kernel ridge | 169 | 68.0 | 8.1 | 9.9 | -0.022 |
| Dataset 2 | Ni | Kernel ridge | 169 | 89.9 | 5.5 | 6.6 | 0.124 |
| Dataset 2 | Mn | Kernel ridge | 169 | 86.4 | 5.4 | 6.6 | 0.087 |
| Dataset 2 | Co | Median baseline | 169 | 42.6 | 12.5 | 14.8 | -1.306 |
| Dataset 2 | Li | Median baseline | 169 | 44.4 | 12.3 | 14.7 | -0.963 |
| Dataset 2 | Mn | Median baseline | 169 | 85.8 | 5.6 | 6.9 | -0.002 |
| Dataset 2 | Ni | Median baseline | 169 | 84.6 | 5.8 | 7.0 | -0.000 |
| Dataset 2 | Li | Random forest | 169 | 89.9 | 4.8 | 5.9 | 0.685 |
| Dataset 2 | Co | Random forest | 169 | 91.7 | 4.9 | 6.2 | 0.592 |
| Dataset 2 | Ni | Random forest | 169 | 87.0 | 5.7 | 6.9 | 0.034 |
| Dataset 2 | Mn | Random forest | 169 | 84.0 | 5.4 | 6.6 | 0.078 |
| Dataset 2 | Li | Support vector regression | 169 | 72.2 | 7.3 | 9.1 | 0.260 |
| Dataset 2 | Co | Support vector regression | 169 | 76.3 | 6.7 | 8.5 | 0.244 |
| Dataset 2 | Ni | Support vector regression | 169 | 81.7 | 5.9 | 7.2 | -0.060 |
| Dataset 2 | Mn | Support vector regression | 169 | 85.2 | 5.5 | 6.8 | 0.020 |
| Reagent | Li | Kernel ridge | 40 | 95.0 | 3.3 | 4.8 | -0.150 |
| Reagent | Li | Random forest | 40 | 95.0 | 3.6 | 4.7 | -0.122 |
| Reagent | Li | Gradient boosting | 40 | 97.5 | 3.5 | 4.9 | -0.191 |
| Reagent | Li | Neural network | 40 | 92.5 | 4.1 | 5.6 | -0.571 |
| Reagent | Li | Support vector regression | 40 | 95.0 | 3.2 | 4.8 | -0.171 |
| Reagent | Li | Median baseline | 40 | 97.5 | 3.2 | 4.7 | -0.089 |
| Reagent | Co | Kernel ridge | 38 | 84.2 | 6.4 | 9.0 | -0.136 |
| Reagent | Co | Random forest | 38 | 81.6 | 6.8 | 9.5 | -0.246 |
| Reagent | Co | Gradient boosting | 38 | 84.2 | 6.7 | 8.9 | -0.099 |
| Reagent | Co | Neural network | 38 | 78.9 | 6.3 | 9.3 | -0.206 |
| Reagent | Co | Support vector regression | 38 | 84.2 | 5.8 | 8.9 | -0.095 |
| Reagent | Co | Median baseline | 38 | 84.2 | 5.2 | 9.4 | -0.236 |
| Reagent | Ni | Kernel ridge | 14 | 85.7 | 5.7 | 9.5 | -0.168 |
| Reagent | Ni | Random forest | 14 | 85.7 | 6.3 | 9.6 | -0.189 |
| Reagent | Ni | Gradient boosting | 14 | 92.9 | 7.5 | 10.1 | -0.322 |
| Reagent | Ni | Neural network | 14 | 85.7 | 5.5 | 8.9 | -0.029 |
| Reagent | Ni | Support vector regression | 14 | 85.7 | 5.8 | 9.6 | -0.201 |
| Reagent | Ni | Median baseline | 14 | 85.7 | 5.3 | 9.1 | -0.080 |
| Reagent | Mn | Kernel ridge | 14 | 71.4 | 9.7 | 14.1 | -0.224 |
| Reagent | Mn | Random forest | 14 | 85.7 | 7.7 | 11.8 | 0.132 |
| Reagent | Mn | Gradient boosting | 14 | 64.3 | 9.0 | 13.0 | -0.049 |
| Reagent | Mn | Neural network | 14 | 78.6 | 11.4 | 17.3 | -0.862 |
| Reagent | Mn | Support vector regression | 14 | 71.4 | 9.1 | 13.6 | -0.154 |
| Reagent | Mn | Median baseline | 14 | 71.4 | 11.9 | 15.5 | -0.486 |

## Overall accuracy

Overall accuracy combines held-out predictions across the four metals, weighted by the number of held-out measurements. The intervals are 95% percentile bootstrap intervals from 1,000 resamples of held-out source rows, using seed 20261116. For Dataset 1, a sampled row keeps all its measured metals together; Dataset 2 and Reagent resample their measurement rows.

### Dataset 1

| Model | Overall accuracy within ±10 pp (95% CI) | Held-out n |
|---|---:|---:|
| Random forest | 90.8% (88.4–93.0) | 644 |
| Gradient boosting | 90.8% (88.7–93.0) | 644 |
| Kernel ridge | 77.5% (72.8–81.7) | 644 |
| Neural network | 76.9% (73.3–80.4) | 644 |
| Support vector regression | 74.1% (69.7–77.8) | 644 |
| Median baseline | 50.8% (46.3–55.0) | 644 |

![Dataset 1: overall accuracy with bootstrap intervals](model-results-figures/dataset1/01_overall_accuracy.png)

![Dataset 1: accuracy by metal and model](model-results-figures/dataset1/02_accuracy_by_metal_model.png)

![Dataset 1: top model by metal](model-results-figures/dataset1/03_best_model_by_metal.png)

![Dataset 1: MAE by metal and model](model-results-figures/dataset1/04_mae_by_metal_model.png)

![Dataset 1: held-out observations](model-results-figures/dataset1/05_heldout_counts.png)

### Dataset 2

| Model | Overall accuracy within ±10 pp (95% CI) | Held-out n |
|---|---:|---:|
| Random forest | 88.2% (85.7–90.5) | 676 |
| Gradient boosting | 86.8% (84.2–89.3) | 676 |
| Support vector regression | 78.8% (75.9–81.8) | 676 |
| Kernel ridge | 76.9% (73.8–80.3) | 676 |
| Median baseline | 64.3% (60.8–67.6) | 676 |
| Neural network | 63.0% (59.5–66.6) | 676 |

![Dataset 2: overall accuracy with bootstrap intervals](model-results-figures/dataset2/01_overall_accuracy.png)

![Dataset 2: accuracy by metal and model](model-results-figures/dataset2/02_accuracy_by_metal_model.png)

![Dataset 2: top model by metal](model-results-figures/dataset2/03_best_model_by_metal.png)

![Dataset 2: MAE by metal and model](model-results-figures/dataset2/04_mae_by_metal_model.png)

![Dataset 2: held-out observations](model-results-figures/dataset2/05_heldout_counts.png)

### Reagent

| Model | Overall accuracy within ±10 pp (95% CI) | Held-out n |
|---|---:|---:|
| Random forest | 87.7% (79.3–94.2) | 106 |
| Gradient boosting | 87.7% (80.2–94.7) | 106 |
| Median baseline | 87.7% (76.5–96.3) | 106 |
| Kernel ridge | 86.8% (78.5–95.0) | 106 |
| Support vector regression | 86.8% (76.2–95.8) | 106 |
| Neural network | 84.9% (76.7–92.6) | 106 |

![Reagent: overall accuracy with bootstrap intervals](model-results-figures/reagent/01_overall_accuracy.png)

![Reagent: accuracy by metal and model](model-results-figures/reagent/02_accuracy_by_metal_model.png)

![Reagent: top model by metal](model-results-figures/reagent/03_best_model_by_metal.png)

![Reagent: MAE by metal and model](model-results-figures/reagent/04_mae_by_metal_model.png)

![Reagent: held-out observations](model-results-figures/reagent/05_heldout_counts.png)

## Interpretation

- On Reagent overall, the median baseline is 87.7% and matches the best regressor (Random forest, 87.7%). 81.1% of held-out recoveries are at least 90%, which is consistent with many values clustering near the top of the scale. The baseline does not beat every regressor for every metal; see the comparison table.
- Rankings differ between Dataset 1 and Dataset 2. Dataset 1’s top score is shared by Random forest and Gradient boosting; Support vector regression ranks lowest. Dataset 2 ranks Random forest highest and Neural network lowest. The change is consistent with domain shift or grouped-holdout variation and does not establish one reliable winner.
- The table below compares each regressor’s ±10 pp accuracy with the median baseline separately for each metal. A model only counts as better when its held-out score is higher.

| Dataset | Model | Beats baseline on | Ties baseline on | Below baseline on |
|---|---|---|---|---|
| Dataset 1 | Neural network | Li, Co, Ni | none | Mn |
| Dataset 1 | Gradient boosting | Li, Co, Ni, Mn | none | none |
| Dataset 1 | Kernel ridge | Li, Co, Ni, Mn | none | none |
| Dataset 1 | Random forest | Li, Co, Ni | none | Mn |
| Dataset 1 | Support vector regression | Li, Co, Ni, Mn | none | none |
| Dataset 2 | Neural network | Li, Co | none | Ni, Mn |
| Dataset 2 | Gradient boosting | Li, Co | Ni | Mn |
| Dataset 2 | Kernel ridge | Li, Co, Ni, Mn | none | none |
| Dataset 2 | Random forest | Li, Co, Ni | none | Mn |
| Dataset 2 | Support vector regression | Li, Co | none | Ni, Mn |

## Methods details

### Dataset 1

- Source: `data/mini-project/Data_sets/04_Cleaned_Datasets/Paper_01_Nogueira_2026_Cleaned(1).csv` (908 rows; SHA-256 `3861a51153997fb17b589dec1bcb4a18f1d84775ff297ea3bfede9cbc5c78fbd`).
- Split: one GroupShuffleSplit holdout with 20% test-size target; seed 42. The split held 23 groups for training and 6 for testing, from 29 proxy groups.
- Grouping: Proxy groups from the three reported feed-composition fields and acid_name; no verified experiment or batch ID was present in the supplied file.
- Hyperparameter search: none. The five regressors use the fixed settings in `src/models/`; no model selection was done on the held-out rows.
- Features: `temperature_C`, `reaction_time_min`, `acid_concentration_mol_L`, `h2o2_concentration_vol_pct`, `solid_to_liquid_ratio_g_L`, `acid_name`, `inputNi`, `inputMn`, `inputCo`.

### Dataset 2

- Source: `data/mini-project/Data_sets/04_Cleaned_Datasets/Paper_18_Ren_2025_Cleaned(1).csv` (4356 rows; SHA-256 `935a7f3e7fb9d7952c52c677328e8b1f62f249323331164d6207c79da8a74b41`).
- Split: one GroupShuffleSplit holdout with 20% test-size target; seed 42. The split held 14 groups for training and 4 for testing, from 18 proxy groups.
- Grouping: Proxy groups from the four reported feed-composition fields and canonical_smiles, matching the project preparation rule; the meaning of source Groups is not recorded as a verified experiment or batch ID.
- Hyperparameter search: none. The five regressors use the fixed settings in `src/models/`; no model selection was done on the held-out rows.
- Features: `temperature_C`, `reaction_time_min`, `acid_concentration_mol_L`, `h2o2_concentration_vol_pct`, `solid_to_liquid_ratio_g_L`, `acid_name`, `Lithium content(%)`, `Cobalt content(%)`, `Nickel content(%)`, `Manganese content(%)`.

### Reagent

- Source: `Reagents Literature Records.csv` (45 included records from 53; SHA-256 `569db95fd30ac6ae708fe1ce79370bd020ed2aa6a8848593cd9ba4c4d64a5c1f`).
- Split: leave-one-cited-study-group-out; Li 36, Co 34, Ni 12, Mn 12 groups by metal, with one fold per group. Seed 42 for randomized estimators.
- Hyperparameter search: none. The regularized model settings are recorded in `artifacts/mam-reagents-v1/run.json`; the code fits each setting on the training studies in each fold.
- Features from `src/train_reagent_literature.py`: acid concentration, temperature, reaction time, solids loading, peroxide concentration, reagent system, reductant or pretreatment, and feed description.
- Nickel and manganese each have only 14 held-out predictions. One prediction changes their accuracy by about 7 percentage points.

## Limitations

- Reagent has only 14 held-out observations for nickel and 14 for manganese. Their accuracy changes by about 7 percentage points with one additional correct or incorrect prediction.
- The Dataset 1 and Dataset 2 holdouts contain a small number of proxy groups. Scores can move substantially with a different grouped split.
- The groups for Dataset 1 and Dataset 2 are proxies built from feed composition and acid identity; they are not verified experiment or batch IDs.
- All results are exploratory. No external laboratory batch was used for validation.

## Rebuilding the results

Run `python -m src.train_model_results_datasets` to train Dataset 1 and Dataset 2 from the supplied CSV paths, then run `python -m src.document_model_results` to rebuild this report and its figures. The reagent metrics and predictions are read from `artifacts/mam-reagents-v1/`.
