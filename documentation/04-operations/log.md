# Activity log

## [2026-11-07] initialize | Battery recovery project wiki
- Created the initial linked wiki structure from the project’s existing research and implementation notes.
- Recorded evidence boundaries and open questions; no raw datasets were changed.

## [2026-11-07] apply method | Supplied LLM Wiki idea
- Added [[LLM Wiki Method]] to document the three layers and ingest/query/lint workflows for this battery-recovery knowledge base.
- Linked the method into the index and strengthened human-review rules in `AGENTS.md`.

## [2026-11-07] capture context | Project conversations
- Added [[Conversation Decisions]] with the user-confirmed prediction target, four planned regressors, evaluation goal, and dataset suitability decisions.
- Marked the unfinished “we want to use …” statement as an open item instead of guessing.

## [2026-11-09] ingest | College mini-project documentation and pipeline evidence
- Added [[Mini Project Evidence Register]] and [[Current Data Pipeline Status]] using the project overview, preprocessing code, and generated reports.
- Updated [[Project Overview]], [[Dataset Groups and Compatibility]], and the index.
- Recorded the unresolved discrepancy between deferred fold-local imputation and the separately described imputed model-ready artifacts.

## 2026-11-11 — Leaching data intake

- Added the [pretraining intake note](../01-data/Leaching%20Dataset%20Intake.md) and packaged the dataset, counts, dictionary, and blank lab holdout template. No training was run.

## 2026-11-11 — Study-grouped regularization analysis

- Added the nested regularization runner and the separate [exploratory results note](../02-modeling/Regularization%20Study%20Results.md).
- Diagnosed and compared five regressors on verified exact literature rows only; kept all outer and inner folds grouped by study. The fresh lab holdout template was not read.
- Saved diagnosis plots, per-metal and per-study scores, nested predictions, tuning decisions, baselines, and study-cluster bootstrap intervals under `../../artifacts/study-grouped-regularization-v3/`.
- Recorded that the strict gap-shrink plus non-worse held-out MAE condition was met in 6 of 20 model-metal cases; no claim of solved overfitting or 90% performance is made.

## 2026-11-15 — Cleaned up unwanted files in the project

## 2026-11-15 — Added the student learning guide

- Added a [synopsis-ordered Markdown guide](../student-guide/README.md) based on the synopsis, Review 1, and research outline. It links project evidence and includes a training and prediction walkthrough.
- Added the [metal recovery model lab](../student-guide/models/README.md) with worked predictions, model lessons, and per-metal evaluations.
- Added all 21 citations to the [student references](../student-guide/07-references.md) in mini-project tracker order, with Nogueira et al. as the base paper.
