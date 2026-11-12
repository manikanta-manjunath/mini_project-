---
title: Leaching Dataset Intake
created: 2026-11-11
updated: 2026-11-11
tags: [dataset, provenance, verification]
sources: ["../../artifacts/leaching-dataset-intake-v1/README.md", "../../artifacts/leaching-dataset-intake-v1/counts_by_metal.csv"]
status: pretraining-review
---

# Leaching dataset intake

## Summary

The pretraining package contains 388 source-checked point values across six cited studies, with counts by metal and study. The broad totals are 104 each for Li, Co and Ni and 76 for Mn. The package distinguishes laboratory reference blends and lab-cycled cells from spent and industrial feeds. The 20-study requirement remains open for all four metals. See the [package evidence and counts](../../artifacts/leaching-dataset-intake-v1/README.md).

## Evidence

Native merged ranges in the Ren supplementary workbook tie its rows to 18 primary DOIs. Primary table or figure locations and measurement methods still require row-level verification. These records remain in quarantine. The Nogueira workbook combines tabular, digitized, and consortium data without a primary-source identifier on each row. See [quarantined evidence](../../artifacts/leaching-dataset-intake-v1/README.md#quarantined-evidence).

## Implications and open questions

Confirm process compatibility and duplicate-study relationships before training. Prioritize original Ni and Mn tables with linked run IDs. Collect fresh lab batches in the separate holdout template and keep their results outside development.
