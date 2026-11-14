---
title: "Abstract"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, battery-recovery]
sources:
  - "mini-project_synopsis.docx, Abstract and Chapters 3 and 5"
  - "REVIEW-1.pptx, slides 3 and 11"
  - "ML based_Lithium_Battery_Recycling_outline.pptx, slides 3, 6 and 8"
  - "../../README.md"
status: documented
---

# Abstract

## Summary

This mini project uses supervised regression to estimate the percentage of lithium (Li), cobalt (Co), nickel (Ni), and manganese (Mn) leached from lithium-ion battery material under recorded operating conditions. The goal is to screen conditions and prioritize follow-up experiments. Inputs can include acid identity and concentration, reaction temperature and time, solids loading, and, where the data support them, feed composition and hydrogen peroxide dose.

## How the project works

Students collect measured leaching records and document how each source defines its inputs and targets. They then fit separate regressors for each metal and compare held-out predictions with observed recovery. Related measurements stay in the same group during evaluation. The scripts compare Random Forest, Gradient Boosting Regression, an artificial neural network, Support Vector Regression, and Kernel Ridge Regression against a median baseline. Evaluation reports MAE and RMSE in percentage points, R² when defined, and the share of predictions within ±10 percentage points. [Repository workflow](../../README.md)

The broader proposal covers copper (Cu) and aluminium (Al), interpretation of model predictions, multi-objective optimization, and targeted laboratory validation. These are follow-up objectives. The present four-metal workflow provides a starting point and records exploratory results with limits on transfer to new studies, feeds, and acid systems. [Objectives](03-problem-and-objectives.md) · [Expected outcomes](06-expected-outcomes.md)
