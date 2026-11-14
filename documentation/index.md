---
title: Battery Recovery Project Wiki Index
created: 2026-11-07
updated: 2026-11-15
tags: [index, battery-recovery]
status: active
---

# Battery Recovery Project Wiki

This index connects the project’s research, datasets, modeling decisions, and implementation notes.

## Student learning guide

Follow the synopsis from abstract to references and run the documented data preparation, training, and prediction exercises. [Student guide and table of contents](student-guide/README.md)

Work through the regression algorithms using measured runs and per-metal results. [Metal recovery model lab](student-guide/models/README.md)

## Project foundation — `00-project/`
- [[00-project/Project Overview|Project Overview]] — Objective, scope, prediction targets, and boundaries.
- [[00-project/Conversation Decisions|Conversation Decisions]] — User-confirmed project choices and data-source decisions.
- [[00-project/Development and Deployment Roadmap|Development and Deployment Roadmap]] — Work from data audit through deployment.

## Data — `01-data/`
- [[01-data/Data and Targets|Data and Targets]] — Candidate inputs, target definitions, and unit cautions.
- [[01-data/Dataset Groups and Compatibility|Dataset Groups and Compatibility]] — Which data sources can and cannot be combined.
- [[01-data/Current Data Pipeline Status|Current Data Pipeline Status]] — Implemented preprocessing evidence and the boundary before model work.
- [[01-data/Leaching Dataset Intake|Leaching Dataset Intake]] — Verified literature measurements, quarantine status, and pretraining coverage.
- [[01-data/Mini Project Evidence Register|Mini Project Evidence Register]] — Source note for the college mini-project files and generated data artifacts.

## Modeling and evaluation — `02-modeling/`
- [[02-modeling/Model Comparison Plan|Model Comparison Plan]] — RF, ANN, SVR, KRR, validation, metrics, and tolerance goal.
- [[02-modeling/Model Evaluation Plan|Model Evaluation Plan]] — Detailed metric and validation protocol.
- [[02-modeling/Regularization Study Results|Regularization Study Results]] — Nested study-grouped diagnostics, regularization, and limitations.

## Research and source material — `03-research/`
- [Research bibliography](student-guide/07-references.md) · Paper 01 is the base paper and Papers 02–21 are supporting papers.
- [[03-research/Literature Synthesis|Literature Synthesis]] — What the 21-paper tracker suggests and its evidence limits.
- [[03-research/New Industrial Black Mass Dataset|New Industrial Black Mass Dataset]] — Assessment of downloaded industrial data.
- [[03-research/Research Paper to Project Guide|Research Paper to Project Guide]] — Guide from literature to implementation.
- [[03-research/Repository and Source Map|Repository and Source Map]] — Links to original project documents.

## Wiki operations — `04-operations/`
- [[04-operations/LLM Wiki Method|LLM Wiki Method]] — How the persistent wiki pattern is applied.
- [[04-operations/Open Questions|Open Questions]] — Decisions that need evidence or project-owner review.
- [[04-operations/log|Activity log]] — Append-only wiki activity.
- Cleaned up unwanted files in the project.

`AGENTS.md` in this folder defines evidence, citation, and maintenance rules.
