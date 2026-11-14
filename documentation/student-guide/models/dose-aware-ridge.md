---
title: "Dose Aware Ridge Regression"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, regression, battery-recovery]
sources:
  - "../../../src/train_paper18_acetic.py"
  - "../../../src/models/recovery.py"
  - "../../../data/prepared-2026-11-14/paper18.csv, source row 2024"
  - "../../../artifacts/paper18-acetic-dose-v1/metrics.csv"
  - "../../../artifacts/paper18-acetic-dose-v1/heldout_predictions.csv, source row 2024"
status: documented
---

# Dose Aware Ridge Regression

## Why dose matters

Two conditions can have the same acid concentration but different amounts of acid available per gram of solids. This Paper 18 model calculates acid concentration divided by solids loading and adds a corresponding peroxide-to-solids input. The implementation multiplies the ratios by 100 before applying `log1p`, the natural logarithm of one plus the input. It also applies `log1p` to the individual operating conditions. There are separate features for reagent concentration and dose per gram. [Dose feature code](../../../src/models/recovery.py)

## How Ridge learns

Ridge predicts a weighted sum of processed features plus an intercept. It minimizes squared prediction error plus `alpha × sum of squared feature weights`. The penalty discourages large coefficients when features are correlated, as concentration and dose can be. The selected model uses `Ridge(alpha=10)` and trains separately on acetic acid labels for each metal. Its linear equation operates on the transformed features. Coefficients describe the fitted prediction and should be interpreted in that feature space. [Project trainer](../../../src/train_paper18_acetic.py) · [Ridge reference](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html)

## Follow a real Paper 18 row

Source row **2024** records 5 mol/L acetic acid, 50 g/L solids, zero recorded peroxide, 60 °C, and 120 minutes. The acid ratio is `5 ÷ 50 = 0.1 mol/g`, so the engineered feature before the fitted scaler is `log1p(100 × 0.1) ≈ 2.398`. The peroxide dose feature is zero. With the entire cited study withheld, the model predicted **69.47% Li** against **50.59% measured**, an absolute error of **18.88 percentage points**. [Study-holdout workflow](../../../src/train_paper18_acetic.py)

## Recorded study-holdout results

| Metal | MAE (percentage points) | Within ±10 percentage points |
|---|---:|---:|
| Li | 15.77 | 36.8% |
| Co | 23.01 | 37.3% |
| Ni | 15.13 | 58.0% |
| Mn | 21.22 | 29.1% |

Each metal’s metrics give equal weight to each inferred study that contributes held-out predictions for that metal. Candidate selection used these exploratory folds. The score shows how the model performed across withheld studies in the compilation. Fresh independent data are needed to estimate performance in a new setting. Compare the same source row in the [Extra Trees lesson](extra-trees.md). [Paper 18 commands](../../../README.md#paper-18-acetic-acid-model)
