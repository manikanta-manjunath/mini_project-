---
title: "Gradient Boosting Regression"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, regression, battery-recovery]
sources:
  - "../../../src/models/gradient_boosting.py"
  - "../../../src/models/recovery.py"
  - "../../../artifacts/paper01-exploratory-v1/run.json"
  - "../../../artifacts/paper18-exploratory-v1/run.json"
  - "../../../artifacts/paper01-exploratory-v1/gradient_boosting/Li/model.joblib"
status: documented
---

# Gradient Boosting Regression

## What the model learns

The squared-error regressor starts with a constant estimate. It fits a tree to the residuals of the current ensemble. For a measured recovery `y` and a current estimate `ŷ`, the residual used here is `y − ŷ` on the model’s target scale. The next tree estimates which correction to add under different input conditions.

The update is `new estimate = previous estimate + learning rate × tree correction`. Lower learning rates make smaller updates. Tree depth controls how many conditions a correction can combine. Tree count controls how many update steps the model takes. The repository uses scikit-learn’s `GradientBoostingRegressor(random_state=seed)`; the saved candidate uses 100 stages and a learning rate of 0.1. [Project builder](../../../src/models/gradient_boosting.py)

## Follow the lithium estimate

On the original recovery scale, the saved model starts at **79.44%**. For the [two-minute run](README.md#follow-one-measured-run), the first four stages produce **76.25%, 73.12%, 72.18%, and 71.47%**. The final prediction is **64.20%**, 8.65 points above the observed value. Those stages describe one held-out condition. The trees were fitted using errors on the training rows.

## Why it can work for leaching

Successive corrections can account for parts of the process space where early trees systematically overpredict or underpredict. For example, students can check whether errors remain larger at short times or for a particular acid cohort. Plot the score against the number of stages using grouped inner validation. Choosing the stage count from held-out performance requires another independent group for final evaluation.

## Recorded results by metal

| Metal | Paper 01 MAE | Paper 01 within ±10 pp | Paper 18 MAE | Paper 18 within ±10 pp |
|---|---:|---:|---:|---:|
| Li | 16.16 | 48.5% | 25.20 | 19.7% |
| Co | 14.95 | 35.3% | 21.54 | 15.7% |
| Ni | 16.56 | 37.6% | 27.32 | 19.3% |
| Mn | 13.37 | 47.7% | 21.14 | 24.1% |

MAE is in percentage points. These saved exploratory comparisons held out feed-and-acid proxy groups. Paper 01 scored 266 labels per metal and Paper 18 scored 274 per metal. The papers used different source-specific input contracts. The [model lab](README.md#follow-one-measured-run) shows a single prediction so you can compare it with these aggregate scores. [Evaluation guide](../05b-training-and-evaluation.md)

[Project implementation](../../../src/models/gradient_boosting.py) · [Algorithm reference](https://scikit-learn.org/stable/modules/ensemble.html#gradient-boosting) · [All model lessons](README.md)
