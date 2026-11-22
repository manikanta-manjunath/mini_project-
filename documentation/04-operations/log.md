# Activity log

## [2026-11-07] Initialize the battery recovery wiki
- Set up linked pages for the project’s research and implementation notes.
- Recorded evidence limits and open questions. Raw datasets were left unchanged.

## [2026-11-07] Add the wiki method
- Added [[LLM Wiki Method]] with the three-layer structure and the intake, query, and review workflows.
- Linked it from the index and added human-review rules to `AGENTS.md`.

## [2026-11-07] Record project decisions
- Added [[Conversation Decisions]] with the target metals, planned regressors, evaluation goal, and dataset decisions confirmed in conversation.
- Left the unfinished “we want to use …” statement as an open question.

## [2026-11-09] Review the college mini-project files
- Added [[Mini Project Evidence Register]] and [[Current Data Pipeline Status]] from the project overview, preprocessing code, and generated reports.
- Updated [[Project Overview]], [[Dataset Groups and Compatibility]], and the index.
- Recorded the unresolved discrepancy between deferred fold-local imputation and the separately described imputed model-ready artifacts.

## 2026-11-11: Leaching data intake

- Added the [pretraining intake note](../01-data/Leaching%20Dataset%20Intake.md) and packaged the dataset, counts, dictionary, and blank lab holdout template. No training was run.

## 2026-11-11: Study-grouped regularization analysis

- Added the nested regularization runner and the separate [exploratory results note](../02-modeling/Regularization%20Study%20Results.md).
- Diagnosed and compared five regressors on verified exact literature rows only; kept all outer and inner folds grouped by study. The fresh lab holdout template was not read.
- Saved diagnosis plots, per-metal and per-study scores, nested predictions, tuning decisions, baselines, and study-cluster bootstrap intervals under `../../artifacts/study-grouped-regularization-v3/`.
- Recorded that the strict gap-shrink plus non-worse held-out MAE condition was met in 6 of 20 model-metal cases; no claim of solved overfitting or 90% performance is made.

## 2026-11-15: Project file cleanup

## 2026-11-15: Student learning guide

- Added a [synopsis-ordered Markdown guide](../student-guide/README.md) based on the synopsis, Review 1, and research outline. It links project evidence and includes a training and prediction walkthrough.
- Added the [metal recovery model lab](../student-guide/models/README.md) with worked predictions, model lessons, and per-metal evaluations.
- Added all 21 citations to the [student references](../student-guide/07-references.md) in mini-project tracker order, with Nogueira et al. as the base paper.

## 2026-11-15: Web integration guides

- Split the web integration plan into an [overview](../05-deployment/web-integration/README.md) and separate [frontend](../05-deployment/web-integration/frontend.md), [backend](../05-deployment/web-integration/backend.md), and [database](../05-deployment/web-integration/database.md) guides.
- Linked the guide from the index. No model training, cloud resource, or deployment was performed.

## 2026-11-15: Frontend design brief

- Added a [frontend-only work brief](../05-deployment/web-integration/frontend-design.md) with UI requirements, model-input cautions, and API handoff points for the group assignment. No application code was created.
- Linked the brief from the documentation index.

## 2026-11-15: Backend and database briefs

- Added separate [backend](../05-deployment/web-integration/backend-work-brief.md) and [database/cloud storage](../05-deployment/web-integration/database-work-brief.md) implementation briefs with scope, deliverables, and team handoffs.
- Linked both briefs from the documentation index. No application code or cloud resources were created.

## 2026-11-15: Documentation prose review

- Reviewed the project Markdown with the Humanizer skill and revised prose where it sounded templated or overly formal, including student guides, web integration briefs, generated reports, and source-adjacent Markdown.
- Kept raw datasets, source quotations, bibliography records, technical values, citations, commands, and links intact. Left the installed skill instructions unchanged. No application code or model outputs were changed.

## 2026-11-16: Model training and testing results

- Added a [model results report](../02-modeling/Model%20Training%20and%20Testing%20Results.md) with each metal’s tolerance score, overall scores by dataset, and five figures for each of the four saved runs.
- Built the 20 figures from the existing held-out metrics. The models were not retrained; their predictions and scores remain under `../../artifacts/`.
- Explained how the ±10 percentage-point score is calculated and why results from different dataset tests are difficult to compare directly.

## 2026-11-16: Remove combined training results from the synopsis

- Removed the combined dataset scores and graphs from the README and results report. The report now shows Dataset 1, Dataset 2, and Reagent separately, with five graphs for each.
- Kept the saved combined-run files under `artifacts/` for traceability; they are no longer presented as synopsis results.

## 2026-11-16: Retrain from supplied Dataset 1 and Dataset 2 files

- Trained the models using the exact cleaned CSV files supplied for Dataset 1 and Dataset 2. Added median baselines on the same grouped splits and regenerated the model results report and figures from those runs.
- Added R², RMSE, per-metal baseline comparisons, and 95% bootstrap intervals to the report. The earlier MAM-based scores are superseded.

## 2026-11-23 — Published preprocessing verification evidence

- Added the [data verification report](../01-data/Data%20Verification%20Report.md) to the wiki with the current 11-check scoreboard and the real provenance failure left visible.
- Added 17 tracked verification figures under `../assets/data-verification/` so GitHub can render the preprocessing, leakage, split, correlation, provenance, and model evidence without the local data bundle.
- Reworked the [dataset preparation chapter](../student-guide/05a-data-preparation.md) to explain source-specific reshaping, structural blanks, fold-local imputation and scaling, leakage controls, and the commands used to reproduce the audit.
- Updated the wiki index, repository README, and dataset card to link the checked-in evidence. No raw dataset was changed.
