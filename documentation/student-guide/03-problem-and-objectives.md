---
title: "Chapter 3 Problem Statement and Objectives"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, battery-recovery]
sources:
  - "mini-project_synopsis.docx, Chapter 3"
  - "REVIEW-1.pptx, slides 10\u201311"
  - "ML based_Lithium_Battery_Recycling_outline.pptx, slides 3 and 6\u20137"
  - "../../README.md"
status: documented
---

# Chapter 3 Problem Statement and Objectives

## 3.1 Problem statement

Given feed and process conditions from a reviewed leaching domain, estimate the measured leaching efficiency of each supported metal. Determine whether the estimates are accurate enough to screen conditions for the intended study, using experiments or studies withheld as groups. Repeated testing of interacting conditions takes time and resources. A structured prediction workflow can narrow the conditions selected for further experimental work. [Synopsis, Section 3.1 and Review 1, slide 10](07-references.md#project-materials)

## 3.2 Main objective

Build and evaluate a regression framework for Li, Co, Ni, and Mn recovery. The broader research objective is to improve lithium recovery and study selectivity in spent battery black mass, including Cu and Al when measured data and appropriate models are available. [Synopsis, Sections 3.2 and 5](07-references.md#project-materials) · [Current implementation](../../README.md)

## Specific objectives and evidence

| Objective | Task | Evidence for review |
|---|---|---|
| Investigate metal leaching | Describe feed and operating variables and define the response for each metal. | Source-linked experimental table and documented units. |
| Generate a structured dataset | Preserve source records and map compatible fields to a reproducible schema. | Data dictionary, provenance, group IDs, missingness summary, and exclusion log. |
| Develop predictive models | Compare the five candidates and the training median by metal. | Shared split manifest, held-out predictions, MAE, RMSE, R², and the tolerance rate. |
| Identify influential variables | Examine importance and interactions in the supported domain. | A repeatable interpretation procedure, coverage checks, and testable follow-up questions. |
| Explore operating conditions | Define a feasible search and recovery, selectivity, and resource objectives. | A set of candidate conditions with explicit trade-offs, subject to lab approval. |
| Validate selected predictions | Reserve independent assays and compare them to frozen predictions. | Per-metal predicted and measured values, absolute errors, and context for failures. |
| Assess resource use | Record chemical demand, duration, and energy for comparable conditions. | Documented comparison basis and measured or estimated inputs. |

[Synopsis, Section 3.2 and Review 1, slide 11](07-references.md#project-materials)

## Student handoff

Choose your supported metals and one cohort before preparing a dataset. State the intended prediction setting, such as a new operating combination within an existing study or a new study. Write that setting beside the metric you will use to choose a model. This determines the split design. [Model training and evaluation](05b-training-and-evaluation.md)
