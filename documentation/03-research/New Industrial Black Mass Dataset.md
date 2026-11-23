---
title: New Industrial Black Mass Dataset
created: 2026-11-07
updated: 2026-11-07
tags: [dataset, industrial, leaching]
sources: ["../../Data_sets/06_Data_Quality_Reports/Author_Contact_and_Access_Audit.md"]
status: draft
---

# New Industrial Black Mass Dataset

## Summary

The downloaded CSV and ODS files are associated with a 2024–2025 study of industrial mixed-LFP/NMC black mass. The CSV files use semicolon delimiters. The package includes leaching, ICP-OES, electrodialysis, precipitation, current logs, TGA, and XRD data.

## Compatibility assessment

The leaching ODS workbooks are candidate records, but their complex sheets require careful extraction and experiment-level mapping. Product-stream/solids concentrations are not automatically recovery percentages. A valid calculation needs matching feed and product masses/concentrations, volumes/dilutions, and experiment IDs. LFP and NMC should remain separate groups. Electrodialysis, current, TGA, XRD, and precipitation data are separate process stages or characterization unless linked to prediction-time inputs and a defined leaching target.

## Next action

Extract leaching sheets into a source-preserving interim table, record sheet/cell provenance, verify units and mass balance against the README/paper, and only then decide whether rows qualify for recovery model training.
