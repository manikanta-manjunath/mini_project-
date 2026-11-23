---
title: "Extra Trees Regression Within a Known Study"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, regression, battery-recovery]
sources:
  - "../../../src/train_paper18_within_study.py"
  - "../../../artifacts/paper18-acetic-within-study-v1/run.json"
  - "../../../artifacts/paper18-acetic-within-study-v1/heldout_predictions.csv, source row 2024 and per-metal aggregation"
status: documented
---

# Extra Trees Regression Within a Known Study

## How the trees learn

Extra Trees builds an ensemble of regression trees and averages their outputs. At a node, it proposes random thresholds for candidate features and selects the best of those proposals using the split criterion. The Paper 18 implementation uses 250 trees with a fixed seed and fits median imputation before the regressor. It uses the estimator’s default of no bootstrapping. Each known study and metal gets a separate pipeline. To make a prediction, use the corresponding study directory and that metal’s saved model. [Project trainer](../../../src/train_paper18_within_study.py) · [Extra Trees reference](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.ExtraTreesRegressor.html)

## Follow the same Paper 18 measurement

For source row **2024**, the study-11 lithium model predicted **48.96%** against **50.59% measured**. The absolute error was **1.62 percentage points**. The model could learn from other settings in that study because the evaluation withheld the input combination. Rows with identical inputs, including measurements for other metals at that combination, went into the same fold. The [Ridge lesson](dose-aware-ridge.md#follow-a-real-paper-18-row) shows the same row scored when the entire study was withheld. The two results answer different deployment questions. [Grouped split implementation](../../../src/train_paper18_within_study.py)

## Recorded within-study results

| Metal | Held-out observations | MAE (percentage points) | Within ±10 percentage points |
|---|---:|---:|---:|
| Li | 393 | 2.93 | 94.4% |
| Co | 393 | 3.06 | 92.6% |
| Ni | 393 | 2.71 | 93.6% |
| Mn | 393 | 3.13 | 93.6% |

These are row-weighted results across six known acetic acid studies. Model selection used a separate split of the same data. Before choosing this workflow for a new condition, check the study identity and its measured input coverage. The saved predictions establish performance within the measured studies under the documented split. [Paper 18 commands](../../../README.md#predict-new-settings-within-a-measured-paper-18-study)
