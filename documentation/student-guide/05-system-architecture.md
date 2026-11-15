---
title: "Chapter 5 System Architecture"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, battery-recovery]
sources:
  - "mini-project_synopsis.docx, Chapter 5"
  - "REVIEW-1.pptx, slide 13"
  - "../../src/train.py"
  - "../../src/train_three_source_exploratory.py"
  - "../../src/predict.py"
status: documented
---

# Chapter 5 System Architecture

## Summary

The code has separate training and prediction entry points. Training uses a curated table with measured targets and group IDs. Prediction uses a conditions CSV and the fitted pipeline for one metal. The workflow keeps source and group IDs for evaluation and traceability. [Synopsis, Chapter 5 and Review 1, slide 13](07-references.md#project-materials)

See how the fitted pipelines turn the same operating conditions into different recovery estimates. [Metal recovery model lab](models/README.md)

```mermaid
flowchart TD
    A["Paper 01, Paper 18, and reagent records"] --> B["Audit, harmonize, and retain source IDs"]
    B --> C["Select cohort and split whole groups"]
    C --> D["Fit preprocessing and regressors on training groups"]
    D --> E["Score held-out predictions against measured recovery"]
    E --> F["Save metrics and the split manifest"]
    E --> G["Save the fitted pipeline for each metal"]
    H["New conditions CSV"] --> I["Check required columns"]
    G --> I
    I --> J["Predict recovery from 0 to 100 percent"]
```

## Components and handoffs

| Component | Inputs and outputs | Repository entry point |
|---|---|---|
| Prepare source data | Cleaned Paper 01 and Paper 18 CSVs become two prepared cohort tables. | [prepare_experiments.py](../../src/prepare_experiments.py) |
| Train on one reviewed cohort | A prepared CSV, metal list, group column, and predictor list produce a grouped split, fitted candidates, and metrics. | [train.py](../../src/train.py) |
| Compare selected sources | Paper tables and reagent observations become per-metal rows with eligibility decisions and source-aware groups for an exploratory comparison. | [train_three_source_exploratory.py](../../src/train_three_source_exploratory.py) |
| Evaluate an acetic acid model | Prepared Paper 18 measurements and the citation-bearing source table support separate study holdout and within-study workflows. | [Study holdout](../../src/train_paper18_acetic.py) · [Within-study](../../src/train_paper18_within_study.py) |
| Share preprocessing | Numeric median imputation, missingness indicators and scaling, plus categorical imputation and encoding, are fitted inside pipelines. | [Pipeline definitions](../../src/models/krr.py) |
| Predict from conditions | The saved model checks required columns, transforms inputs, and outputs one clipped estimate per CSV row. | [predict.py](../../src/predict.py) |

## What the saved model represents

The combined workflow evaluates each fold, then refits models on the full eligible cohort for export. The generic trainer saves pipelines fitted on the training side of its split. In both cases, evaluation scores are calculated from held-out predictions. Link each model file to its manifest, feature units, metal, and split design before reusing it. [Combined runner](../../src/train_three_source_exploratory.py) · [Generic runner](../../src/train.py)

The default prediction interface is the CLI. Its range clipping constrains numbers to 0–100%. A compatible input schema, known feed and leachant domain, and independently tested performance are separate checks students should make before drawing conclusions from an estimate. [Prediction walkthrough](05c-prediction-walkthrough.md)
