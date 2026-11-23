---
title: "Chapter 5C Training and Prediction Walkthrough"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, battery-recovery]
sources:
  - "mini-project_synopsis.docx, Chapter 5"
  - "REVIEW-1.pptx, slide 13"
  - "../../src/train.py"
  - "../../src/predict.py"
  - "../../README.md"
status: documented
---

# Chapter 5C Training and Prediction Walkthrough

## Fit one cohort and metal

Work through [dataset preparation](05a-data-preparation.md) first. The command below uses the measured Paper 01 cohort and focuses on lithium for a first run. The acid, concentration, temperature, time, and solids columns must match the prepared input. The group field in this example is a feed and acid proxy. To study an independent batch, use a curated table with actual batch IDs. [Generic trainer](../../src/train.py)

```bash
python -m src.train data/student-prepared/paper01.csv \
  --domain paper01-student-example \
  --group experiment_group \
  --metals Li \
  --features temperature_C reaction_time_min acid_concentration_mol_L solid_to_liquid_ratio_g_L acid_name \
  --out artifacts/student-paper01
```

Open `artifacts/student-paper01/run.json` to find the feature list, group column, seed, source hash, row indices, software version, and metrics. Each candidate directory includes metal-specific predictions, plots, and a Joblib model. Check the median baseline in the top-level manifest and document how you selected the candidate. [Generic trainer](../../src/train.py) · [Artifact writer](../../src/artifacts.py)

## Predict from a CSV

Create `data/student-conditions.csv` from documented pre-leach conditions for the chosen domain. Use these columns for the example model.

```csv
temperature_C,reaction_time_min,acid_concentration_mol_L,solid_to_liquid_ratio_g_L,acid_name
```

Add the rows you want to score. Use the same units and acid labels as the fitting data. Choose a trusted fitted pipeline and run the prediction command. This example shows the Random Forest artifact path. The output column `predicted_recovery_pct` has one row per input condition in the same order. [Prediction CLI](../../src/predict.py)

```bash
python -m src.predict artifacts/student-paper01/random_forest/Li/model.joblib \
  data/student-conditions.csv
```

| If this happens | Check |
|---|---|
| The command reports missing model inputs | Compare the CSV header with the saved feature list and the training unit contract. |
| A category or range is new to the training data | Compare the requested conditions against the fitted cohort’s coverage before using the estimate. |
| The model file cannot be loaded | Verify the file, repository revision, and dependency versions recorded for the run. |
| The output is near 0% or 100% | Check the measured training range and diagnostics. The inference command clips values to the output range. |
| You need a model for an unseen study | Use an appropriate study-holdout evaluation and verify with independent evidence before generalizing. |

[Prediction CLI](../../src/predict.py) · [README workflow](../../README.md) · [Evaluation guide](05b-training-and-evaluation.md)

## Paper 18 extension

The repository has two documented acetic acid workflows. One holds out cited studies and supports evaluation for new-study transfer under its stated limitations. The other predicts held-out operating conditions within a known study. Read each saved `run.json` for the feature contract and study-to-model mapping. [Paper 18 commands](../../README.md#paper-18-acetic-acid-model)
