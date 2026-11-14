---
title: "Median Recovery Baseline"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, regression, battery-recovery]
sources:
  - "../../../src/train.py"
  - "../../../artifacts/paper01-exploratory-v1/run.json"
  - "../../../artifacts/paper18-exploratory-v1/run.json"
status: documented
---

# Median Recovery Baseline

## How it predicts

Compute the median recovery of the available **training** labels for one metal. Predict that same percentage for every held-out condition in the fold. Each metal has its own median and each fold recalculates it. A median minimizes the sum of absolute errors among constant predictions, which makes it a direct reference for MAE. [Trainer](../../../src/train.py)

## Why it matters

Suppose a cohort contains many high recovery results. A constant estimate can score well within ±10 points even while missing other operating regimes. Compare each candidate against the baseline on the same rows and inspect the lower-recovery cases as well. An apparent improvement should survive group holdout and have a clear explanation at the per-metal level. [Model lab](README.md)

## Recorded results by metal

| Metal | Paper 01 MAE | Paper 01 within ±10 pp | Paper 18 MAE | Paper 18 within ±10 pp |
|---|---:|---:|---:|---:|
| Li | 20.57 | 34.6% | 37.98 | 21.2% |
| Co | 26.94 | 16.9% | 37.14 | 4.7% |
| Ni | 29.78 | 11.7% | 41.07 | 6.9% |
| Mn | 29.21 | 15.0% | 41.12 | 7.3% |

MAE is in percentage points. These saved exploratory comparisons held out feed-and-acid proxy groups. Paper 01 scored 266 labels per metal and Paper 18 scored 274 per metal. The papers used different source-specific input contracts. The [model lab](README.md#follow-one-measured-run) shows a single prediction so you can compare it with these aggregate scores. [Evaluation guide](../05b-training-and-evaluation.md)
