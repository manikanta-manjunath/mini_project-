---
title: "Kernel Ridge Regression"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, regression, battery-recovery]
sources:
  - "../../../src/models/krr.py"
  - "../../../src/models/recovery.py"
  - "../../../artifacts/paper01-exploratory-v1/run.json"
  - "../../../artifacts/paper18-exploratory-v1/run.json"
  - "../../../artifacts/paper01-exploratory-v1/krr/Li/model.joblib"
status: documented
---

# Kernel Ridge Regression

## What the model learns

Kernel Ridge Regression uses a kernel to turn pairs of training rows into similarity scores. With `n` observations, the training matrix `K` has `n × n` entries. The algorithm fits coefficients using squared error and a regularization penalty. In dual form, the fitted coefficients solve `(K + alpha × I) a = y`, where `y` is the standardized target vector. For a new row, the prediction combines its training-row similarities using the fitted coefficients `a`.

The default candidate uses an RBF kernel, `alpha=1.0`, and `gamma=None`, which delegates the effective gamma to the kernel implementation. Increasing `alpha` strengthens regularization. As in SVR, larger gamma makes each row’s similarity decay more rapidly with distance. [Project pipeline](../../../src/models/krr.py)

## Follow the lithium estimate

The saved lithium fit has 641 coefficients, one associated with each training label. For the [two-minute run](README.md#follow-one-measured-run), the kernel-weighted sum produces about **−0.5695** on the standardized scale. The target transformer returns **67.48%**. This is 11.93 percentage points above the measured recovery. The coefficients can have different signs, so treat the sum as a fitted function.

## Why it can work for leaching

KRR can approximate a smooth nonlinear response over combinations of process conditions. The shared scaler helps prevent large numeric units from dominating distances. Kernel memory grows with the square of the number of training rows, and prediction generally uses the complete training set. Try comparing it with SVR on the same split. Both can use RBF similarity, while their loss functions and use of training observations differ.

## Recorded results by metal

| Metal | Paper 01 MAE | Paper 01 within ±10 pp | Paper 18 MAE | Paper 18 within ±10 pp |
|---|---:|---:|---:|---:|
| Li | 19.00 | 34.2% | 23.48 | 16.4% |
| Co | 19.94 | 33.8% | 19.00 | 16.8% |
| Ni | 20.22 | 37.6% | 24.09 | 13.9% |
| Mn | 18.94 | 39.5% | 21.21 | 14.2% |

MAE is in percentage points. These saved exploratory comparisons held out feed-and-acid proxy groups. Paper 01 scored 266 labels per metal and Paper 18 scored 274 per metal. The papers used different source-specific input contracts. The [model lab](README.md#follow-one-measured-run) shows a single prediction so you can compare it with these aggregate scores. [Evaluation guide](../05b-training-and-evaluation.md)

[Project implementation](../../../src/models/krr.py) · [Algorithm reference](https://scikit-learn.org/stable/modules/generated/sklearn.kernel_ridge.KernelRidge.html) · [All model lessons](README.md)
