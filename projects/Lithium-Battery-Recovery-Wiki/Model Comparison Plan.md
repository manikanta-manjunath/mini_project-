---
title: Model Comparison Plan
created: 2026-11-07
updated: 2026-11-07
tags: [models, validation, metrics]
sources: ["../MODEL_EVALUATION_PLAN.md", "../../05 - Project Implementation/Model Training and Evaluation.md"]
status: draft
---

# Model Comparison Plan

## Models

The planned regressors are Random Forest (RF), Artificial Neural Network (ANN), Support Vector Regression (SVR), and Kernel Ridge Regression (KRR). RF provides a tree ensemble; ANN is a neural nonlinear model; SVR and KRR use kernel regression. These are a reasonable comparison set, not a guarantee of performance.

## Validation

- Use the same eligible rows and folds for each algorithm for each metal.
- Group replicates and metal-specific outcomes from the same physical experiment so they cannot cross folds.
- Where source count permits, hold out literature sources to assess cross-study transfer.
- Fit imputation, encoding, and scaling within each training fold.
- Scale features for ANN, SVR, and KRR; RF typically does not require scaling.
- Keep test/validation labels out of tuning and preprocessing.

## Metrics and project aspiration

Report MAE and RMSE in recovery percentage points, R², and the percentage of held-out predictions within ±10 percentage points. The current aspiration is 90% within tolerance; 80–85% is still informative. This is a regression task, so do not call R² or tolerance rate generic accuracy.

Choose based primarily on grouped-validation MAE, then check RMSE, R², tolerance rate, and performance by metal and source. Do not announce a winning model until the comparison is run.
