---
title: "Metal Recovery Model Lab"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, regression, battery-recovery]
sources:
  - "../../../src/prepare_experiments.py"
  - "../../../src/models/krr.py"
  - "../../../src/models/recovery.py"
  - "../../../src/train.py"
  - "../../../data/exploratory-v1/paper01.csv, input row 1"
  - "../../../artifacts/paper01-exploratory-v1/run.json"
  - "../../../artifacts/paper01-exploratory-v1/<candidate>/<metal>/predictions.csv, input row 1"
status: documented
---

# Metal Recovery Model Lab

One measured run gave **55.55% lithium leaching and 25.50% manganese leaching** under the same process conditions. Why did the lithium models give five different answers, and what would change if the question were about cobalt? Use the run below to follow the calculation all the way from the CSV to each model’s output.

## Follow one measured run

Paper 01, prepared input row **1** using zero-based indexing, records a two-minute hydrochloric acid run. Its inputs include 40 °C, 2.1 mol/L HCl, zero recorded peroxide, 50 g/L solids, and the feed fields `inputNi = inputMn = inputCo = 0.3333` on the source's composition scale. All five models scored the row after its group was held out. [Preparation code](../../../src/prepare_experiments.py) · [Exploratory evaluation](../../02-modeling/Exploratory%20Model%20Results.md)

| Value | Li (%) | Co (%) | Ni (%) | Mn (%) |
|---|---:|---:|---:|---:|
| Measured | 55.55 | 27.66 | 35.05 | 25.50 |
| Random Forest | 53.57 | 27.04 | 27.39 | 22.63 |
| Gradient Boosting | 64.20 | 29.13 | 31.27 | 18.95 |
| Artificial Neural Network | 69.96 | 31.38 | 14.87 | 24.49 |
| Support Vector Regression | 72.74 | 23.24 | 27.03 | 33.67 |
| Kernel Ridge Regression | 67.48 | 37.03 | 36.06 | 33.05 |
| Training median | 84.74 | 52.66 | 69.65 | 57.31 |

Candidate values come from the saved `predictions.csv` files. The medians use the training row indices in `run.json`. The table rounds each value independently. Try finding the closest prediction for each metal before reading the model lessons. Then look at the full-run scores. A model can come closest on this condition while a different model has lower average error across the held-out groups. [Evaluation guide](../05b-training-and-evaluation.md)

## What the four predictions mean

The trainers fit a separate target model for each metal. The same operating row can enter four pipelines, each fitted against a different observed response. Each percentage refers to the starting amount of its own metal. The four values have different denominators and do not need to sum to 100. A leaching prediction estimates transfer to solution under the source's target definition. Estimating final isolated product or purity would require downstream measurements. [Data and targets](../../01-data/Data%20and%20Targets.md) · [Trainer](../../../src/train.py)

Paper 01 has several target columns per experiment. Paper 18 records a single metal measurement per source row. For a metal-specific fit, its missing target rows are skipped. Use the measured labels for each metal to ask a different question about performance.

| Metal | Read the prediction as | Question to ask of the evaluation |
|---|---|---|
| Lithium (Li) | Estimated percentage of initial Li leached | Does error increase in low-recovery conditions or when an entire group is held out? |
| Cobalt (Co) | Estimated percentage of initial Co leached | Can the model distinguish conditions that leach lithium from those that also leach cobalt? |
| Nickel (Ni) | Estimated percentage of initial Ni leached | How does error change across feed compositions and acid cohorts? |
| Manganese (Mn) | Estimated percentage of initial Mn leached | Which studies contribute the largest errors, and how many Mn labels support that conclusion? |

The questions are student diagnostics. For selectivity, compare predicted metal outcomes at the same conditions on a consistent measurement basis and verify the trade-off experimentally. [Data preparation](../05a-data-preparation.md) · [Expected outcomes](../06-expected-outcomes.md)

The model lessons report separate exploratory comparisons for Paper 01 and Paper 18. They hold out feed-and-acid proxy groups, scoring 266 labels per metal for Paper 01 and 274 for Paper 18. Each paper uses its own input contract, so read the scores within their source context.

## What all five pipelines do first

1. Choose the target metal and hold out entire related groups before fitting. Keep source identifiers for traceability.
2. Fit numeric imputation with training medians, record numeric missingness with indicators where applicable, and standardize the numeric fields. Fill missing categories using the most frequent training category and encode categories as indicator columns.
3. Fit the regressor to standardized **training** target values. The saved target transformer converts model output back to recovery percent. For example, the saved Paper 01 lithium target mean is 79.44% and its training standard deviation is 20.99 percentage points.
4. Apply the same fitted transformations when predicting. The prediction helper clips the returned estimate to the 0–100% range. Check input coverage separately before interpreting the result.

[Shared pipeline](../../../src/models/krr.py) · [Candidate registry](../../../src/models/recovery.py) · [Prediction command](../../../src/predict.py)

## Read the model lessons

| Lesson | What to look for |
|---|---|
| [Random Forest](random-forest.md) | Why 300 tree estimates differ and how their average is calculated. |
| [Gradient Boosting](gradient-boosting.md) | How successive trees move an initial prediction toward a better fit. |
| [Artificial Neural Network](neural-network.md) | How the inputs pass through two hidden layers to one recovery estimate. |
| [Support Vector Regression](support-vector-regression.md) | How a tolerance tube and support vectors shape the fitted curve. |
| [Kernel Ridge Regression](kernel-ridge.md) | How similarity and regularization work together. |
| [Median baseline](median-baseline.md) | How to check whether a model adds value over a constant estimate. |
| [Dose-aware Ridge Regression](dose-aware-ridge.md) | How reagent dose per gram of solids enters the Paper 18 study-holdout model. |
| [Within-study Extra Trees](extra-trees.md) | What recovery prediction means when a study is already known. |

> **Try it.** Pick one metal and find the models whose estimates are within 10 percentage points of the measured value above. Next, look at the same metal’s score in two lesson tables. Explain why a one-row result and a group-holdout score answer different questions.

<details>
<summary>Check your answer</summary>

For lithium, Random Forest and Gradient Boosting fall within 10 percentage points. All five candidates do for cobalt and manganese. For nickel, four candidates meet the tolerance. The neural network’s nickel estimate misses by 20.18 points.

Random Forest is closest for Li and Co on this row, Kernel Ridge for Ni, and the neural network for Mn. Random Forest has the lowest MAE for all four metals across the full Paper 01 holdout. [Exploratory results](../../02-modeling/Exploratory%20Model%20Results.md)

</details>
