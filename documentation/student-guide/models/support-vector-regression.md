---
title: "Support Vector Regression"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, regression, battery-recovery]
sources:
  - "../../../src/models/svr.py"
  - "../../../src/models/recovery.py"
  - "../../../artifacts/paper01-exploratory-v1/run.json"
  - "../../../artifacts/paper18-exploratory-v1/run.json"
  - "../../../artifacts/paper01-exploratory-v1/svr/Li/model.joblib"
status: documented
---

# Support Vector Regression

## What the model learns

Support Vector Regression balances model smoothness against errors outside a tolerance band around the prediction function. A residual inside the epsilon band contributes zero to the epsilon-insensitive loss. Outside the band, the excess contributes to the fitting objective. Some training points receive nonzero coefficients and become **support vectors**.

The radial basis function kernel measures proximity in transformed feature space. For input vectors `x` and `z`, the kernel is `exp(−gamma × squared_distance(x, z))`. Nearby support vectors typically contribute more strongly to the estimate. `C` controls how costly violations of the band are, and `gamma` controls how quickly similarity falls with distance. [Project builder](../../../src/models/svr.py)

## Follow the lithium estimate

The builder configures `C=10`, `epsilon=0.1`, and an RBF kernel. The saved Paper 01 lithium model uses 488 support vectors from 641 training labels. The fitted function combines signed support-vector contributions with an intercept. For the [two-minute run](README.md#follow-one-measured-run), the output is about **−0.3190** standardized units, which converts to **72.74%**.

The fitting band is 0.1 standardized units. With the saved lithium training scale of 20.99 points, that is roughly **2.10 percentage points**. The project’s ±10 point metric is a separate evaluation threshold applied after the prediction is converted back to percent.

## Why it can work for leaching

A smooth kernel can model gradual responses to changes in operating conditions when the training data cover those conditions. A change in feature scaling or acid encoding changes the distances used by the kernel. Examine which groups have few nearby training observations and compare errors there. Tune `C`, `epsilon`, and `gamma` on training-side grouped folds.

## Recorded results by metal

| Metal | Paper 01 MAE | Paper 01 within ±10 pp | Paper 18 MAE | Paper 18 within ±10 pp |
|---|---:|---:|---:|---:|
| Li | 19.25 | 46.6% | 23.47 | 20.4% |
| Co | 20.05 | 31.2% | 19.50 | 35.4% |
| Ni | 19.88 | 34.2% | 22.99 | 31.4% |
| Mn | 19.79 | 34.6% | 17.95 | 36.1% |

MAE is in percentage points. These saved exploratory comparisons held out feed-and-acid proxy groups. Paper 01 scored 266 labels per metal and Paper 18 scored 274 per metal. The papers used different source-specific input contracts. The [model lab](README.md#follow-one-measured-run) shows a single prediction so you can compare it with these aggregate scores. [Evaluation guide](../05b-training-and-evaluation.md)

[Project implementation](../../../src/models/svr.py) · [Algorithm reference](https://scikit-learn.org/stable/modules/svm.html#regression) · [All model lessons](README.md)
