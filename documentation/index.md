---
title: Battery Recovery Project Wiki Index
created: 2026-11-07
updated: 2026-11-23
tags: [index, battery-recovery]
status: active
---

# Battery Recovery Project Wiki

Use this index to find the project’s research, datasets, modeling decisions, and implementation notes.

## Student learning guide

Follow the synopsis from abstract to references and run the documented data preparation, training, and prediction exercises. [Student guide and table of contents](student-guide/README.md)

For a worked explanation of raw, cleaned, model-ready, and fold-local processing,
see [Dataset preparation](student-guide/05a-data-preparation.md).

Work through the regression algorithms using measured runs and per-metal results. [Metal recovery model lab](student-guide/models/README.md)

## Project foundation (`00-project/`)
- [[00-project/Project Overview|Project Overview]]: Objective, scope, prediction targets, and boundaries.
- [[00-project/Conversation Decisions|Conversation Decisions]]: User-confirmed project choices and data-source decisions.
- [[00-project/Development and Deployment Roadmap|Development and Deployment Roadmap]]: Work from data audit through deployment.

## Data (`01-data/`)
- [[01-data/Data and Targets|Data and Targets]]: Candidate inputs, target definitions, and unit cautions.
- [[01-data/Dataset Groups and Compatibility|Dataset Groups and Compatibility]]: Which data sources can and cannot be combined.
- [[01-data/Current Data Pipeline Status|Current Data Pipeline Status]]: Preprocessing evidence and the current boundary before model work.
- [Data Verification Report](01-data/Data%20Verification%20Report.md): Automated scoreboard, preprocessing proof, leakage checks, provenance findings, and GitHub-ready graphs.
- [[01-data/Leaching Dataset Intake|Leaching Dataset Intake]]: Verified literature measurements, quarantine status, and pretraining coverage.
- [[01-data/Mini Project Evidence Register|Mini Project Evidence Register]]: Evidence from the college mini-project files and generated reports.

## Modeling and evaluation (`02-modeling/`)
- [[02-modeling/Model Comparison Plan|Model Comparison Plan]]: RF, ANN, SVR, KRR, validation, metrics, and tolerance goal.
- [[02-modeling/Model Evaluation Plan|Model Evaluation Plan]]: Metric definitions and validation protocol.
- [[02-modeling/Regularization Study Results|Regularization Study Results]]: Nested study-grouped diagnostics, regularization, and limitations.
- [[02-modeling/Model Training and Testing Results|Model Training and Testing Results]]: Held-out results for each metal and model on Dataset 1, Dataset 2, and Reagent, with 15 graphs.

## Research and source material (`03-research/`)
- [Research bibliography](student-guide/07-references.md) · Paper 01 is the base paper and Papers 02–21 are supporting papers.
- [[03-research/Literature Synthesis|Literature Synthesis]]: Findings and limits of the 21-paper tracker.
- [[03-research/New Industrial Black Mass Dataset|New Industrial Black Mass Dataset]]: Review of the downloaded industrial data.
- [[03-research/Research Paper to Project Guide|Research Paper to Project Guide]]: From literature review to implementation.
- [[03-research/Repository and Source Map|Repository and Source Map]]: Original project documents.

## Wiki operations (`04-operations/`)
- [[04-operations/LLM Wiki Method|LLM Wiki Method]]: How the wiki is maintained.
- [[04-operations/Open Questions|Open Questions]]: Decisions awaiting evidence or project-owner review.
- [[04-operations/log|Activity log]]: Record of wiki changes.

## Deployment (`05-deployment/`)
- [[05-deployment/web-integration/README|Web Integration Overview]]: Overview of the frontend, backend, and database guides.
- [[05-deployment/web-integration/frontend|Frontend Guide]]: HTML, CSS, and JavaScript form and results display.
- [[05-deployment/web-integration/frontend-design|Frontend Design Work Brief]]: Frontend tasks, interface requirements, and API handoff.
- [[05-deployment/web-integration/backend|Backend Guide]]: FastAPI, model loading, request validation, and deployment.
- [[05-deployment/web-integration/backend-work-brief|Backend Work Brief]]: Backend tasks, API contract, model integration, and team handoffs.
- [[05-deployment/web-integration/database|Database Guide]]: PostgreSQL, cloud connection, and private model storage.
- [[05-deployment/web-integration/database-work-brief|Database and Cloud Storage Work Brief]]: Database tasks, proposed tables, migrations, secrets, and backend handoff.

`AGENTS.md` in this folder defines evidence, citation, and maintenance rules.
