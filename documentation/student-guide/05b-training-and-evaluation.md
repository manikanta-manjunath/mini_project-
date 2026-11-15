---
title: "Chapter 5B Model Training and Evaluation"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, battery-recovery]
sources:
  - "mini-project_synopsis.docx, Abstract and Chapter 5"
  - "ML based_Lithium_Battery_Recycling_outline.pptx, slide 5"
  - "../../src/train.py"
  - "../02-modeling/Exploratory Model Results.md"
status: documented
---

# Chapter 5B Model Training and Evaluation

## Compare models on the same data

The [model lab](models/README.md) follows one measured experiment through the five candidates. Its lessons explain each model, trace a saved prediction, and report results for Li, Co, Ni, and Mn. The lab also covers the median baseline and the two Paper 18 acetic acid workflows.

| Candidate | How it learns | Study question |
|---|---|---|
| Random Forest | Averages decision trees to capture interactions and nonlinear patterns. | Are errors concentrated in an acid or feed group? |
| Gradient Boosting Regression | Fits successive trees to improve the ensemble’s predictions. | Do improvements persist on groups excluded during training? |
| Artificial Neural Network | Fits a multilayer perceptron to nonlinear patterns. | Is there enough independent coverage to support its flexibility? |
| Support Vector Regression | Fits a kernel model with an error tolerance around its prediction function. | How sensitive are holdout scores to scaling and tuning? |
| Kernel Ridge Regression | Learns a regularized function using similarities between training observations. | Is the row count practical for kernel memory, and does regularization help holdout error? |
| Median baseline | Predicts the training-set median for the target metal. | Does the candidate improve on a simple prediction rule? |

[Candidate pipelines](../../src/models/recovery.py) · [Training runner](../../src/train.py) · [Outline, slide 5](07-references.md#project-materials)

## Choose an evaluation that fits the question

- **Within an existing study.** Hold out complete input combinations so repeated measurements for a setting stay together. Use the within-study result when the study and feed are known. [Paper 18 within-study runner](../../src/train_paper18_within_study.py)
- **A new batch or cited study.** Keep whole batches or studies outside training. Paper 18’s acetic acid runner uses leave-one-study-out. Reserve a fresh independent group if the study-level results also guide model selection. [Paper 18 acetic acid runner](../../src/train_paper18_acetic.py)
- **A first generic comparison.** The generic CLI uses a grouped shuffle split with 20% of groups held out by default. Each requested metal must have at least two observed labels on each side. Fit all learned transformations using the training side. [Generic trainer](../../src/train.py)

Use the same partition for each competitor and log the seed, source hash, features and group definition. When tuning repeatedly, use inner grouped folds for tuning and outer groups for performance estimation. Freeze the chosen pipeline before evaluating independent laboratory measurements. [Evaluation plan](../02-modeling/Model%20Evaluation%20Plan.md) · [Regularization results](../02-modeling/Regularization%20Study%20Results.md)

## Interpret the metrics

For a prediction `ŷ` and measured recovery `y`, the signed error is `ŷ − y`. The synopsis uses 77% predicted against 85% measured. The error is −8 percentage points and the absolute error is 8, so the prediction counts within ±10 percentage points. [Synopsis, Chapter 5](07-references.md#project-materials)

| Metric | Calculation and meaning |
|---|---|
| MAE | Mean absolute error in percentage points. All errors contribute in proportion to their size. |
| RMSE | Square root of the mean squared error, in percentage points. Large errors receive greater weight. |
| R² | `1 − residual sum of squares ÷ total sum of squares`. A negative score means the squared error exceeds that of a constant prediction at the held-out mean. The generic trainer leaves it unset for constant held-out labels. |
| Within ±10 points | Number of scorable predictions with absolute error ≤ 10 divided by the number of scorable predictions, expressed as a percentage. |

Read the score by metal and group alongside the measured-versus-predicted and residual plots. For example, the documented Paper 01 lithium Random Forest run had 266 held-out labels, MAE 15.77 points, and 52.6% within ±10 points. It used proxy groups and is an exploratory result. [Exploratory model results](../02-modeling/Exploratory%20Model%20Results.md)

## Student exercise

Compare one model with the median baseline using the same held-out subset. Report the numerator and denominator for the tolerance rate, then review the groups contributing the largest errors. Describe a study, process regime, or metal where the model needs further evidence before reuse. [Model card template](../02-modeling/Model%20Card%20Template.md)
