---
title: Future Dataset Training Prompt
created: 2026-11-09
updated: 2026-11-09
tags: [modeling, data-intake, evaluation]
sources: ["../../README.md", "../../src/train.py", "../../src/artifacts.py"]
status: draft
---

# Future Dataset Training Prompt

Copy the prompt below into a new request when the teacher's data arrives. Fill in the dataset path and any information supplied with it.

---

Work in the existing lithium-ion battery leaching recovery project. The new dataset is at `[path]`. Its data dictionary, experiment notes, or source references are at `[paths or unknown]`. Predict measured recovery on a 0–100% scale from pre-leach inputs. Compare Gradient Boosting Regression, Support Vector Regression, Kernel Ridge Regression, Artificial Neural Network Regression, and Random Forest Regression. Preserve the separate algorithm files.

**Start with intake and preparation only.** Do not fit, tune, cross-validate, test, or generate model results until I explicitly authorize training. If I authorize development training, keep the final verification data locked until I separately authorize the final check.

## 1. Confirm the data contract and clean the data

- Identify lithium (Li), cobalt (Co), nickel (Ni), and the fourth measured metal. Confirm manganese (Mn) versus magnesium (Mg) from the source schema. Ask if ambiguous.
- Identify the physical experiment, related batch or study, feed chemistry, leachant, operating conditions, measured targets, units, and recovery definition. Verify the peroxide concentration basis. Keep provenance and group IDs outside the predictors.
- Preserve original files. Create a separate curated dataset and a cleaning log. Flag missing targets, invalid ranges, duplicate records, and uncertain units. Leave missing predictors blank for training-fold imputation. Exclude post-leach measurements and target aliases from predictors.
- Combine sources only after checking recovery definitions, units, feed chemistry, leaching routes, and overlapping experiments. Keep Paper 01 and Paper 18 separate. Record the reason for each merge or exclusion and stop if a required conversion or join cannot be verified.

## 2. Reserve independent experiments for final verification

- Propose and record a group-based split before fitting. Keep replicate runs, related conditions, and multiple metal labels from the same physical experiment together. Prefer an independent batch or study for final verification when the data supports it.
- Use the same development groups across all five candidates. Fit preprocessing and tune settings using development training folds only. The existing comparison split is a starting point. Add a separate locked final split if needed.
- Report if too few independent groups or observed labels prevent a meaningful comparison. Keep final verification groups out of model selection and code revisions informed by results.

## 3. Compare models and package results after approval

- Fit one candidate per algorithm and metal. Compare against a median baseline. Rank by MAE in recovery percentage points and report RMSE, R² where defined, and the percentage within ±10 recovery percentage points. Treat 95% within tolerance as an aspiration. Report actual scores, sample counts, and differences by metal.
- Generate a single comparison table with the strongest candidate per metal. Explain any trade-off if recommending one algorithm for all metals. Evaluate the chosen setup on the locked final groups only when authorized.
- Keep a separate folder and ZIP for each algorithm. Include its metrics, run manifest, and per-metal fitted pipelines, held-out predictions, measured-versus-predicted graphs, and residual plots. Keep source datasets and confidential artifacts out of GitHub.

## 4. Flag unfamiliar inputs at prediction time

- Save the feature names, units, supported categories, and numerical ranges derived from training data only with each fitted model.
- Check incoming parameters for missing or invalid values, unfamiliar chemistry or leachant categories, and values beyond training ranges. Return warnings alongside any estimate and explain that even individually familiar values may form an unfamiliar combination.
- Keep recovery output in 0–100%. Present it as an estimate and document when experimental verification is required before operational use.

For the intake stage, deliver the schema and units, cleaning decisions, curated output paths, unresolved questions, and proposed split. Pause before starting training.
