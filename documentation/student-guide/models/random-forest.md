---
title: "Random Forest Regression"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, regression, battery-recovery]
sources:
  - "../../../src/models/random_forest.py"
  - "../../../src/models/recovery.py"
  - "../../../artifacts/paper01-exploratory-v1/run.json"
  - "../../../artifacts/paper18-exploratory-v1/run.json"
  - "../../../artifacts/paper01-exploratory-v1/random_forest/Li/model.joblib"
status: documented
---

# Random Forest Regression

## What the model learns

A regression tree repeatedly divides the training rows by feature thresholds. At each node, it compares candidate splits that could make the recovery values in the resulting groups more similar. A terminal node, or leaf, estimates recovery from the training targets that reached it. A new condition travels down each tree using the fitted thresholds.

A Random Forest builds many trees from bootstrap samples, which draw training rows with replacement. Trees built from different samples can learn different boundaries and produce different estimates. Averaging their estimates reduces dependence on the quirks of a single tree. The project requests **300 trees**, a minimum of **two samples per leaf**, and a fixed run seed. [Project builder](../../../src/models/random_forest.py)

## Follow the lithium estimate

The first five trees in the saved Paper 01 model estimate **48.73%, 36.65%, 59.27%, 57.27%, and 45.84%** for the [two-minute run](README.md#follow-one-measured-run), after reversing target scaling. Every tree contributes equally. Averaging all 300 estimates gives **53.57%**, which is 1.98 percentage points below the measured **55.55%**. The range of a few tree estimates helps you see how the ensemble works. A calibrated uncertainty interval requires a separate method and validation.

## Why it can work for leaching

Tree paths naturally represent interactions. A split based on solids loading can have separate temperature splits underneath it. The model can learn different patterns across acid categories through their encoded indicators. Which splits actually matter depends on the training domain. Inspect performance by group to see where the model has enough evidence.

Outside the measured region, a tree still sends the row to an existing leaf. It has no rule for continuing a physical trend beyond that leaf. A useful sensitivity exercise is to compare a model with larger and smaller `min_samples_leaf` values on the same grouped folds. Larger leaves pool more training labels at each terminal estimate.

## Recorded results by metal

| Metal | Paper 01 MAE | Paper 01 within ±10 pp | Paper 18 MAE | Paper 18 within ±10 pp |
|---|---:|---:|---:|---:|
| Li | 15.77 | 52.6% | 27.22 | 18.2% |
| Co | 14.44 | 48.1% | 22.53 | 12.4% |
| Ni | 13.46 | 48.5% | 25.76 | 14.2% |
| Mn | 13.30 | 46.2% | 20.44 | 13.9% |

MAE is in percentage points. These saved exploratory comparisons held out feed-and-acid proxy groups. Paper 01 scored 266 labels per metal and Paper 18 scored 274 per metal. The papers used different source-specific input contracts. The [model lab](README.md#follow-one-measured-run) shows a single prediction so you can compare it with these aggregate scores. [Evaluation guide](../05b-training-and-evaluation.md)

[Project implementation](../../../src/models/random_forest.py) · [Algorithm reference](https://scikit-learn.org/stable/modules/ensemble.html#forests-of-randomized-trees) · [All model lessons](README.md)
