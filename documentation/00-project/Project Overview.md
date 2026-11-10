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

The project aims to predict the leaching recovery percentage of lithium (Li), cobalt (Co), nickel (Ni), and manganese (Mn) from spent lithium-ion battery material using battery/feed composition and leaching-process parameters.

## Evidence

- The project scope defines multi-metal recovery prediction as the central objective. Source: `00 - Project Overview/Project Scope and Objectives.md`.
- Hydrometallurgical leaching is the principal in-scope process. Upstream collection and downstream purification/precipitation are outside the core task unless the scope is explicitly extended.
- The selected base paper is Nogueira et al. (2026), but the literature review contains additional process families and methodological sources. Source: `04 - Research Gap/Base Paper Selection and Justification.md`.

## Implications

Treat each row as a documented leaching experiment or experiment-metal outcome. Keep provenance, experiment identity, feed chemistry, process route, target definition, and units. For prediction before a leaching run, use only information available before or during that run; post-leach measurements can leak the target.

## Current implementation boundary

The inspected project artifacts document inventory, cleaning, missingness reporting, and EDA for two source-specific datasets. The run summary does not provide evidence of completed model training, validation scores, or deployment. See [[Current Data Pipeline Status]] and [[Mini Project Evidence Register]].

## Open questions

- Should the prediction model be one model per metal, or a multi-output model where all four labels are measured on the same run?
- What is the final accepted canonical recovery definition and scale?
- Which independent source groups can support a credible external validation?
