---
title: Data and Targets
created: 2026-11-07
updated: 2026-11-07
tags: [data, features, targets]
sources: ["../../../college/mini project/03 - Dataset and Features/Input Features and Target Variables.md", "../../../college/mini project/03 - Dataset and Features/Data Cleaning and Preprocessing.md"]
status: draft
---

# Data and Targets

## Summary

The intended target is measured metal leaching/recovery yield, with a consistent percent definition for Li, Co, Ni, and Mn. Candidate inputs include feedstock chemistry and operating conditions, but inclusion depends on availability at prediction time and source compatibility.

## Candidate process inputs

| Feature family | Examples | Unit handling |
|---|---|---|
| Leaching conditions | Temperature, time, acid concentration, reductant dosage, S/L ratio | Canonical units only when original units are documented |
| Chemistry | Leachant identity, cathode/feed chemistry, metal composition | Preserve source label alongside normalized category |
| Traceability | Paper/source, experiment ID, batch, citation | Keep for auditing/group splits; exclude from predictors by default |

## Target cautions

- Do not confuse leaching efficiency with product purity, product-stream concentration, or battery state of health.
- Do not mix fractions (0–1) and percentages (0–100) without a documented conversion.
- A product concentration alone does not define recovery; a valid mass balance and matching initial feed measurement are required.
- Missing structurally inapplicable molecular descriptors are different from missing experimental measurements.

## Open questions

- Verify target formulas and analytical basis for every source.
- Confirm unit equivalence for temperature, acid/reductant concentration, and solid-to-liquid ratio.
- Identify predictors duplicated as aliases (for example, Celsius/Kelvin or fraction/percent pairs) to avoid redundancy/leakage.
