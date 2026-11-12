---
title: Mini Project Evidence Register
created: 2026-11-09
updated: 2026-11-09
tags: [source-note, data-pipeline, implementation, provenance]
sources:
  - "../../college/mini project/README.md"
  - "../../college/mini project/src/data_preprocessing.py"
  - "../../college/mini project/reports/run_summary.md"
  - "../../college/mini project/reports/data_quality_report.csv"
  - "../../college/mini project/Data_sets/07_Model_Ready/PREPARATION_REPORT.md"
  - "../../college/mini project/00 - Project Overview/Project Scope and Objectives.md"
status: draft
---

# Mini Project Evidence Register

## Summary

This note records the local mini-project evidence consulted on 2026-11-09. The project aims to predict Li, Co, Ni, and Mn recovery from hydrometallurgical leaching. The inspected artifacts document data inventory, source-specific cleaning, preprocessing, and exploratory analysis; they do not establish completed predictive-model training or deployment.

## Evidence

### Documented project scope

- The stated targets are recovery yields for Li, Co, Ni, and Mn, with candidate inputs including temperature, time, acid concentration, hydrogen-peroxide concentration, and solid-to-liquid ratio. Upstream battery processing and downstream separation are outside the core scope. Source: `college/mini project/00 - Project Overview/Project Scope and Objectives.md`, sections 2, 5, and "In-Scope Elements".
- The architecture document proposes validation, domain-of-applicability checks, model evaluation, a prediction service, Streamlit interface, and SHAP explainability. These are design goals; the document's component statuses include "Specified" and "In Progress." Source: `college/mini project/05 - Project Implementation/System Architecture.md`, section 1.

### Documented preprocessing

- `src/data_preprocessing.py` inventories CSV, TXT, and Excel files under `Data_sets/`, processes two cleaned row-level leaching datasets separately, writes reports and EDA plots, and explicitly performs no model training or train/test split. Source: `college/mini project/src/data_preprocessing.py`, module docstring and `core_cleaned()`/`main()`.
- The generated run summary reports 2,837 inventoried files and states that Paper 01 and Paper 18 datasets remain separate because schemas, target definitions, and study domains differ. Literature summary tables, global benchmarks, and computer-vision labels are not joined to experimental leaching rows. Source: `college/mini project/reports/run_summary.md`, "Scientific integration decision".
- The quality report lists 913 Paper 01 rows with six exact duplicates and four recovery-percent targets; Paper 18 has 4,356 rows, no exact duplicates, and recovery percent/fraction targets. Source: `college/mini project/reports/data_quality_report.csv`.

### Model-ready artifact discrepancy

- `Data_sets/07_Model_Ready/PREPARATION_REPORT.md` describes 907 Paper 01 rows after removing six duplicates and 4,315 Paper 18 rows after excluding 41 rows without target values. It says numeric values were median-imputed and text values set to `Missing`.
- This differs from `src/data_preprocessing.py` and `reports/run_summary.md`, which describe missingness indicators while deferring imputation to a later validation-aware workflow. **Analysis:** the model-ready files appear to come from a separate preparation step. Confirm their script, execution order, and intended validation use before treating them as canonical model inputs.

## Implications

- Preserve source-specific tables until target definitions and feature compatibility are verified.
- Treat accuracy thresholds, SHAP results, UI behavior, cost/carbon values, and applicability-guard detection as objectives or test criteria until implementation artifacts and evaluation results exist.
- Fit imputation, scaling, encoding, and augmentation within training folds to avoid data leakage. Source: `college/mini project/03 - Dataset and Features/Dataset Quality and Leakage Risks.md`, section 2.

## Open questions

- Which script produced `Data_sets/07_Model_Ready/`, and should its imputation be moved into cross-validation folds?
- Are Paper 01 and Paper 18 targets sufficiently comparable for a common task, or should modeling remain source-specific?
- Which planned system modules now have runnable artifacts beyond preprocessing?
