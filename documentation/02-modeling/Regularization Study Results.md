---
title: Study-Grouped Regularization Results
created: 2026-11-11
updated: 2026-11-11
tags: [models, validation, regularization, exploratory]
sources: ["../../src/study_grouped_regularization.py", "../../artifacts/study-grouped-regularization-v3/nested/FINAL_REPORT.md", "../../artifacts/study-grouped-regularization-v3/diagnosis/DIAGNOSIS.md"]
status: exploratory
---

# Study-grouped regularization results

## Summary

**Analysis:** Five regressors were compared on source-checked exact literature observations using nested leave-one-study-out evaluation. The data filter was `verified=yes`, `censor_flag=exact`, and `data_partition=literature_review`. The target remained leaching recovery efficiency in percent; tolerance remained ±10 percentage points. No fresh lab holdout data was read or used.

The filtered input has Li 104, Co 104, Ni 104, and Mn 76 rows from six studies for Li/Co/Ni and five for Mn. Six of 20 model-metal comparisons had both a smaller absolute train-to-held-out MAE gap and held-out MAE no worse than the same-data unweighted fixed-default baseline. The results do not support claiming overfitting has been solved.

## Evidence

Pooled nested held-out results:

| Model | MAE (percentage points) | Within ±10 points |
|---|---:|---:|
| Random Forest | 29.11 | 55/388 (14.2%) |
| Gradient Boosting | 27.51 | 71/388 (18.3%) |
| ANN | 27.04 | 64/388 (16.5%) |
| SVR | 31.33 | 38/388 (9.8%) |
| KRR | 30.40 | 45/388 (11.6%) |
| Median baseline | 31.79 | 73/388 (18.8%) |
| Ridge baseline | 26.58 | 78/388 (20.1%) |
| Per-cohort ridge | 31.71 | 96/388 (24.7%) |
| Equal-weight five-model ensemble | 28.77 | 41/388 (10.6%) |

Ridge had the lowest pooled MAE among the five required regressors and baselines. The per-cohort ridge had the highest within-tolerance rate but larger MAE, so it represents a tradeoff. None of the five requested regressors beat ridge on pooled MAE or within-±10 rate.

The largest remaining study-specific errors include Mn on Panda-Mishra and Co/Ni on Grigoryev. See the artifact tables for exact results by metal, study, and bootstrap interval.

## Methods and leakage checks

- Outer evaluation holds out an entire cited study for each metal. Inner tuning uses leave-one-study-out folds drawn only from the outer training studies.
- Preprocessing (fold-local median imputation, missingness indicators, scaling, and one-hot encoding) is fit within each training fold. Predictors exclude IDs, source metadata, target/outcome fields, uncertainty fields, final pH, and post-leach fields.
- Sparse chemistry labels were collapsed to broad acid-system and cathode-family classes. Particle size, pretreatment, and stirring speed were omitted because of high missingness. Kinetic series remain together because the complete study is the grouping unit.
- Training rows receive equal total weight per study. Search sizes are small; the simplest candidate within one standard error of the best inner grouped MAE is selected. The five-model ensemble averages the outer-held-out predictions without selecting a winner from those held-out results.
- Predictions are clipped to 0–100. The ANN uses a small three-seed, L2-regularized MLP average. Scikit-learn's MLPRegressor does not provide dropout; row-random early stopping is disabled and model size/iteration count are chosen with grouped inner validation.
- Uncertainty intervals resample complete held-out studies. With only five or six studies, these intervals are rough and exploratory.

## Limitations and next evidence

Study count is far below the requested 20 independent studies per metal. Process families and feed chemistries are strongly confounded with study. The rows include linked kinetics and different waste/reference feed types. A fresh, teacher-approved independent lab batch remains necessary for final verification. Do not describe the current grouped-CV result as deployment accuracy or evidence of 90% performance.

## Artifact locations

- `../../artifacts/study-grouped-regularization-v3/diagnosis/DIAGNOSIS.md` — pre-change diagnosis and leakage review.
- `../../artifacts/study-grouped-regularization-v3/diagnosis/learning_curves_by_model.png` — score versus number of training studies.
- `../../artifacts/study-grouped-regularization-v3/diagnosis/validation_curves_by_model.png` — regularization validation curves.
- `../../artifacts/study-grouped-regularization-v3/nested/FINAL_REPORT.md` — full interpretation.
- `../../artifacts/study-grouped-regularization-v3/nested/before_after_metrics_by_metal.csv` — complete per-metal before/after scores and claim criterion.
- `../../artifacts/study-grouped-regularization-v3/nested/nested_per_study_errors.csv` — held-out errors by study.
- `../../artifacts/study-grouped-regularization-v3/nested/study_bootstrap_ci95.csv` — cluster bootstrap confidence intervals.
