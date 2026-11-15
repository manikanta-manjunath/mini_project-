---
title: Dataset Groups and Compatibility
created: 2026-11-07
updated: 2026-11-09
tags: [datasets, compatibility, provenance]
sources: ["../../../college/mini project/03 - Dataset and Features/Dataset Inventory.md", "../../../college/mini project/Data_sets/06_Data_Quality_Reports/Master_Data_Quality_Report.md", "../../../college/mini project/Data_sets/06_Data_Quality_Reports/ML_Training_Suitability_Assessment.md"]
status: draft
---

# Dataset Groups and Compatibility

## Summary

The project sources use different schemas and cover different chemistries and process stages. Their presence in the repository does not make them compatible for training.

| Group | Current evidence | Modeling treatment |
|---|---|---|
| Paper 01 cleaned data | 913 rows; multi-metal columns; literature compilation | Core candidate; deduplicate after verifying duplicate semantics |
| Paper 18 cleaned data | 4,356 metal-specific rows; organic-acid NMC compilation | Core candidate; group metal outcomes from the same experiment |
| Extracted summary tables | Literature tables and aggregate benchmarks | Do not pool as individual experiments without reconstruction and provenance |
| 4TU industrial LFP/NMC data | Leaching, ICP, electrochemical, precipitation, TGA/XRD files | Separate source group; require experiment-linked conditions and recovery calculation |
| Battery SOH/RUL repositories | Cycling and capacity/degradation records | Not recovery training data; different target/problem |
| Bioleaching, roasting, DES, LTO sources | Distinct process/feed chemistry families | Keep separate unless explicit domain compatibility is justified |

## Integration rule

Combine rows only after checking the experimental unit, target definition, feature units, process boundary, feed chemistry, and source provenance. If these do not match, keep the datasets separate and compare them with stratified or grouped evaluation.

## Important caveat

Some earlier project reports render units incorrectly. Check numerical ranges against the raw records and publication tables before relying on those statements.

## Current derived artifacts

The [leaching dataset intake](Leaching%20Dataset%20Intake.md) records source-checked measurements and study counts by metal. Prepared blends, lab-cycled cells, industrial feeds, and distinct process families have explicit cohort labels. Use the intake counts to plan verification and check compatibility before pooling.

The preprocessing run documents separate derived outputs for Paper 01 and Paper 18. A separate model-ready report describes imputed outputs with 907 and 4,315 rows. Reconcile these workflows before modeling: the main preprocessing run defers imputation to future validation folds, while the model-ready report describes imputation. See [[Mini Project Evidence Register]].
