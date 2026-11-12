---
title: Conversation Decisions
created: 2026-11-07
updated: 2026-11-07
tags: [decisions, project-context]
sources: ["../../Plan/MODEL_EVALUATION_PLAN.md", "../../Plan/RESEARCH_PAPER_TO_PROJECT_GUIDE.md", "../../../college/mini project/00 - Project Overview/Project Scope and Objectives.md"]
status: active
---

# Conversation Decisions

## Purpose

This page preserves project decisions and clarifications made in project conversations so they inform later documentation and implementation. These notes record user intent; they do not replace source-paper evidence or validated dataset findings.

## Confirmed project goal

- Predict recovery of metals from spent lithium-ion batteries.
- Target metals: lithium (Li), cobalt (Co), nickel (Ni), manganese (Mn).
- The task is regression because recovery is a continuous measured quantity.

## Planned algorithm comparison

Compare the four user-selected regressors:

1. Random Forest (RF)
2. Artificial Neural Network (ANN)
3. Support Vector Regression (SVR)
4. Kernel Ridge Regression (KRR)

Do not declare a winner until they are evaluated on the same eligible data and leakage-safe folds. Scale inputs for ANN, SVR, and KRR within each training fold; RF generally does not require scaling.

## Agreed evaluation language

- Report MAE and RMSE in recovery percentage points and R² for each metal/model.
- Also report the percentage of held-out predictions within ±10 percentage points of the measured recovery.
- The user's aspiration is 90% within this tolerance; performance around 80–85% would still be useful progress.
- Do not describe this regression goal as generic “90% accuracy,” and do not promise a score before validation.
- Group records from the same physical experiment/source together where identifiers support it. Fit imputation, encoding, and scaling on training folds only.

## Data-source decisions

- The NASA SOH/RUL repository and the two GitHub SOH/RUL projects are about battery health or lifetime, not metal recovery. They are not additional recovery-training datasets. Their code may be educational only.
- Researchdata.se / 4TU industrial black-mass data may be useful if its leaching sheets link process conditions to comparable recovery targets. Keep its LFP and NMC records and downstream electrodialysis/characterization stages distinct until verified.
- Product or solids concentrations alone are not recovery percentages. A valid recovery requires matched feed/product measurements, mass/volume/dilution information, and experiment identifiers.
- New candidate datasets must be checked for source overlap, target definition, process family, chemistry, and units before integration.

## Documentation workflow decision

Use the LLM Wiki pattern for project documentation: preserve source files, maintain linked synthesis pages, cite claims, record uncertainty and conflicts, and update the wiki index and log. The wiki is a documentation layer, not evidence that model training or deployment has occurred.

## Open item from latest conversation

The latest user message ended with: “in the project we want to use …” The intended technology, method, or project component after “use” was not specified. Add it here once clarified; do not infer it.
