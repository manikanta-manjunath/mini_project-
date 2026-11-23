---
title: Project Overview
created: 2026-11-07
updated: 2026-11-09
tags: [scope, objective, battery-recovery]
sources: ["../../../college/mini project/00 - Project Overview/Project Scope and Objectives.md"]
status: draft
---

# Project Overview

## Summary

The project predicts leaching recovery percentages for lithium (Li), cobalt (Co), nickel (Ni), and manganese (Mn) from spent lithium-ion battery material. Candidate inputs include feed composition and leaching conditions.

## Evidence

- The project scope defines multi-metal recovery prediction as the central objective. Source: `00 - Project Overview/Project Scope and Objectives.md`.
- Hydrometallurgical leaching is the principal in-scope process. Upstream collection and downstream purification/precipitation are outside the core task unless the scope is explicitly extended.
- The selected base paper is Nogueira et al. (2026), but the literature review contains additional process families and methodological sources. Source: `04 - Research Gap/Base Paper Selection and Justification.md`.

## Implications

Each row should represent a documented leaching experiment or one metal outcome from an experiment. Keep its source, experiment identity, feed chemistry, process route, target definition, and units. A prediction made before leaching must use only information available by that point. Post-leach measurements can reveal the target.

## Current implementation boundary

Project artifacts show inventory, cleaning, missingness reports, and exploratory analysis for two source-specific datasets. The run summary does not show completed model training, validation scores, or deployment. See [[Current Data Pipeline Status]] and [[Mini Project Evidence Register]].

## Open questions

- Should the prediction model be one model per metal, or a multi-output model where all four labels are measured on the same run?
- What is the final accepted canonical recovery definition and scale?
- Which independent source groups can support a credible external validation?
