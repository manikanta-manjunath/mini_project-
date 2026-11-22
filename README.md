<div align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="assets/logo-animated-dark.svg"><img src="assets/logo-animated-light.svg" alt="Animated Li-Recovery ML battery recycling logo" width="120"></picture>
</div>

<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.svg">
    <img src="assets/header-light.svg" alt="ML-Based Lithium-Ion Battery Recycling Recovery Prediction System" width="100%">
  </picture>
  <br>
  <img src="https://img.shields.io/badge/Python-3.14-3b0ed1?style=flat-square&amp;labelColor=03071e" alt="Python 3.14">
  <img src="https://img.shields.io/badge/scikit--learn-1.9.1-6600a5?style=flat-square&amp;labelColor=03071e" alt="scikit-learn 1.9.1">
  <img src="https://img.shields.io/badge/license-not%20specified-6600a5?style=flat-square&amp;labelColor=03071e" alt="License not specified">
  <img src="https://img.shields.io/badge/verification-exploratory-ffaa00?style=flat-square&amp;labelColor=03071e" alt="Verification exploratory">
  <a href="https://github.com/manikanta-manjunath/mini_project-/actions/workflows/verify.yml"><img src="https://img.shields.io/github/actions/workflow/status/manikanta-manjunath/mini_project-/verify.yml?style=flat-square&amp;label=CI&amp;labelColor=03071e&amp;color=3b0ed1" alt="Data verification CI"></a>
  <img src="https://img.shields.io/badge/targets-Li%20Co%20Ni%20Mn-3b0ed1?style=flat-square&amp;labelColor=03071e" alt="Targets Li Co Ni Mn">
  <img src="https://img.shields.io/badge/seed-42-6600a5?style=flat-square&amp;labelColor=03071e" alt="Random seed 42">
  <br><br>
  <a href="#overview">Overview</a> ·
  <a href="#datasets">Data</a> ·
  <a href="#data-verification">Verification</a> ·
  <a href="#exploratory-results">Results</a> ·
  <a href="#how-to-reproduce">Run</a> ·
  <a href="#known-limitations">Limitations</a> ·
  <a href="#team">Team</a>
  <br>
  <a href="#features">Features</a> ·
  <a href="#tech-stack">Tech stack</a> ·
  <a href="#workflow-timeline">Workflow</a> ·
  <a href="#roadmap">Roadmap</a> ·
  <a href="#contributing">Contributing</a>
</div>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/divider-dark.svg">
  <img src="assets/divider-light.svg" alt="Section divider" width="100%">
</picture>

# Lithium-ion battery leaching recovery prediction

[![Data verification](https://github.com/manikanta-manjunath/mini_project-/actions/workflows/verify.yml/badge.svg)](https://github.com/manikanta-manjunath/mini_project-/actions/workflows/verify.yml)

The project compares five regression models that estimate metal recovery (0–100%) from feed chemistry and leaching conditions. Exploratory evaluations cover Li, Co, Ni, and Mn. See the [student learning guide](documentation/student-guide/README.md) or [project documentation](documentation/index.md).

| Candidate | What it learns |
|---|---|
| Random Forest | An average of decision trees that captures interactions among operating conditions. |
| Gradient Boosting Regression | Builds trees sequentially to reduce prediction error. |
| Artificial Neural Network (ANN) | Learns nonlinear relationships with a multilayer perceptron. |
| SVR | An RBF kernel regressor that fits a nonlinear function with an error tolerance. |
| KRR | A regularized kernel regressor. Its training kernel requires quadratic memory in the row count. |

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/section-title-data-verification-dark.svg"><img src="assets/section-title-data-verification-light.svg" alt="Data Verification section" width="100%"></picture>

## Data verification

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/verification-scan-dark.svg"><img src="assets/verification-scan-light.svg" alt="Decorative verification scan" width="100%"></picture>

| Current audit status | Count |
|---|---:|
| PASS | 4 |
| CAUTION | 6 |
| FAIL | 1 |
| SKIP | 0 |

The verifier checks dataset structure, preprocessing, leakage, grouped splits,
provenance, and saved model results. A real hash or filename mismatch remains a
`FAIL`. When the separately supplied, Git-ignored data are unavailable in public
CI, the affected checks report `SKIP` instead of pretending they ran.

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python -m src.verify_data --out outputs/verification
```

Use `--fast` for CI or a shorter local run. Use `--config path/to/config.json` to
override paths or expected shapes without editing the verifier.

| Check | What it proves |
|---:|---|
| 1 | Raw, cleaned, preprocessed, reagent, combined, and context-table shapes and schemas match the configured contract. |
| 2 | Missing values and duplicate removals are visible before and after preprocessing; Paper 18 preserves 116 missing peroxide values. |
| 3 | Measured targets remain on the 0–100 scale and structural target blanks are not imputed. |
| 4 | Approved features exclude targets/identifiers, preprocessing is fit on training rows only, and split/near-duplicate leakage is measured. |
| 5 | IQR outliers are flagged for source review rather than silently removed. |
| 6 | Cross-source ranges and KS/Wasserstein distribution shifts are quantified. |
| 7 | Paper-specific feature/target correlations and their differences are visualized. |
| 8 | Saved group splits have zero row/group overlap and complete leave-one-group-out coverage. |
| 9 | SHA-256 hashes, seeds, filenames, manifests, and the 116-cell legacy Paper 18 difference are checked. |
| 10 | Numeric/categorical preprocessing and target scaling have the expected train-fold statistics. |
| 11 | Saved grouped predictions produce model metrics, parity/residual plots, group errors, and held-out permutation importance. |

![Training-only leakage proof](documentation/assets/data-verification/04_leakage_proof.png)

![Missingness before and after preprocessing](documentation/assets/data-verification/02_missingness_before_after.png)

![Paper-specific correlation heatmaps](documentation/assets/data-verification/07a_feature_target_correlations.png)

![Cross-source distribution shift](documentation/assets/data-verification/06_distribution_shift.png)

The checked-in report and figures are available in the
[data verification documentation](documentation/01-data/Data%20Verification%20Report.md).
Each local run also produces:

- `outputs/verification/verification_summary.json`
- `outputs/verification/verification_report.md`
- `outputs/verification/plots/*.png`
- `docs/verification_report.html` (self-contained, with embedded plots)
- [dataset card](DATA_CARD.md)

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/section-title-repository-structure-dark.svg"><img src="assets/section-title-repository-structure-light.svg" alt="Repository Structure section" width="100%"></picture>

### Repository layout

```text
.
├── DATA_CARD.md
├── Makefile
├── data/                         # separately supplied; Git-ignored
├── artifacts/                    # saved local model evidence; Git-ignored
├── docs/
│   └── verification_report.html
├── documentation/
│   ├── 01-data/Data Verification Report.md
│   └── assets/data-verification/
├── outputs/
│   └── verification/
│       ├── plots/
│       ├── verification_report.md
│       └── verification_summary.json
├── src/
│   ├── verify_data.py
│   ├── prepare_experiments.py
│   ├── train.py
│   └── models/
├── tests/
│   └── test_verification.py
└── .github/workflows/verify.yml
```

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/section-title-how-to-run-dark.svg"><img src="assets/section-title-how-to-run-light.svg" alt="How to Run section" width="100%"></picture>

### How to reproduce

1. Clone the repository and create an isolated Python environment.
2. Install the exact versions in `requirements.txt`.
3. Place the separately supplied `data/` and `artifacts/` bundles at the repository root. Their relative paths must match the defaults at the top of `src/verify_data.py`.
4. Run `make test`, then `make verify`.
5. Review the JSON scoreboard and Markdown/HTML reports. A non-zero verification exit is expected while a genuine `FAIL` remains. Resolve the source evidence before changing that result.

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/section-title-known-limitations-dark.svg"><img src="assets/section-title-known-limitations-light.svg" alt="Known Limitations section" width="100%"></picture>

### Known limitations

- Results are verified for exploratory comparison, not production claims.
- Paper 01 and separate Paper 18 groups are partly feed-and-acid proxies rather than confirmed physical batches.
- Possible cross-paper duplicate experiments remain unresolved because Paper 01 lacks complete row-level citations.
- Source definitions and distributions differ, so the combined dataset is not treated as a homogeneous final training set.
- No locked independent laboratory or external study set has been evaluated after model selection.

## Prepare your own dataset

1. Keep original files intact. Create a curated CSV with one row per experiment, documented units, and a group ID that keeps related experiments together.
2. Use measured recovery on a 0–100 scale. Use columns such as `recovery_Li_pct`, `recovery_Co_pct`, and `recovery_Ni_pct`. Select `Mn` for manganese or `Mg` for magnesium after confirming which metal was measured. Leave missing labels blank.
3. Map pre-leach inputs to the documented names in [the feature allowlist](src/models/krr.py). Leave missing inputs blank and exclude post-leach measurements, target aliases, and identifiers. Keep Dataset 1 and Dataset 2 separate. Reshape long-form records only when experiment IDs, units, and recovery definitions support it.
4. Before combining future datasets, verify equivalent recovery definitions, units, feed chemistry, leaching routes, and experiment independence. Preserve source provenance and group IDs. Keep incompatible cohorts separate.

Example input units are °C for `temperature_C`, minutes for `reaction_time_min`, mol/L for `acid_concentration_mol_L`, volume percent for `h2o2_concentration_vol_pct`, and g/L for `solid_to_liquid_ratio_g_L`. Confirm the peroxide concentration basis before mapping it.

## Train and compare after data approval

Use the [experiment CSV template](documentation/01-data/Experiment%20Dataset%20Template.csv) for new data and the [model card template](documentation/02-modeling/Model%20Card%20Template.md) to record verification before release.

The local mini-project dataset copy is under `data/mini-project/`. The two non-imputed source CSVs are in `data/mini-project/Data_sets/04_Cleaned_Datasets/`. To regenerate separate training inputs, run:

```bash
python -m src.prepare_experiments data/mini-project/Data_sets/04_Cleaned_Datasets data/prepared-v2
```

The existing `data/exploratory-v1/` also contains separate prepared inputs from the source tables. The preparer preserves source row indices, removes exact duplicates, and uses feed composition plus leachant as a proxy for grouping. Dataset 2 remains one row per metal measurement with unobserved target columns left blank. Scores from these proxy groups are exploratory and should be confirmed on an independent batch or study.

The local copy also includes original workbooks, extracted research tables, and quality reports. Use measured recovery data for training and evaluation, and leave unreported values blank in the input CSV. Git ignores the local `data/` directory.

Install dependencies in an isolated Python environment with `python -m pip install -r requirements.txt`. Example for a dataset confirmed to measure manganese:

```bash
python -m src.train data/curated.csv --domain reviewed-batch-leaching --group experiment_group --metals Li Co Ni Mn --features temperature_C reaction_time_min acid_concentration_mol_L h2o2_concentration_vol_pct solid_to_liquid_ratio_g_L acid_name --out artifacts/first-comparison
```

The runner fits five candidates per metal. It fits preprocessing on the training groups and uses the same held-out groups for every candidate and the median baseline. It saves fitted pipelines and a run manifest containing the dataset hash, split, features, and metrics. Compare MAE, RMSE, R², and the proportion within ±10 recovery percentage points per metal. The 95% within-tolerance goal is an aspiration. Confirm the chosen model on fresh independent data, especially if the comparison informed model changes.

```bash
python -m src.predict artifacts/first-comparison/random_forest/Li/model.joblib data/new_conditions.csv
```

Use trusted model artifacts and input units that match training. Predictions are clipped to 0–100%. The current inference command checks required columns. It does not estimate uncertainty or detect extrapolation. Validate predictions against experiments before using them in chemical operations.

Each candidate gets its own results folder and ZIP archive, such as `random_forest/` and `random_forest.zip`. The archive includes the algorithm's metrics and run manifest. Each metal has its own subfolder containing `model.joblib`, `predictions.csv`, `actual_vs_predicted.png`, and `residuals.png`. The top-level `run.json` keeps the combined comparison and median baseline metrics.

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/section-title-model-results-dark.svg"><img src="assets/section-title-model-results-light.svg" alt="Model Results section" width="100%"></picture>

## Exploratory results

For held-out scores by metal and model, see the [model training and testing report](documentation/02-modeling/Model%20Training%20and%20Testing%20Results.md). It covers Dataset 1, Dataset 2, and Reagent, with five graphs for each. Here, accuracy means the share of predictions within ±10 percentage points of measured recovery. These results have not been independently confirmed on new lab batches.

| Evaluation | Held-out predictions per model | Result within ±10 percentage points |
|---|---:|---|
| Reagent literature only, one cited group held out at a time | 106 | Five models scored 84.9–87.7%. The median baseline scored 87.7%. |
For study-grouped diagnostics and regularization results, see [Regularization Study Results](documentation/02-modeling/Regularization%20Study%20Results.md).

To reproduce the reagent evaluation, supply your local reagent literature CSV.

```bash
python -m src.train_reagent_literature "path/to/Reagents Literature Records.csv" --regularized --out artifacts/reagent-literature-regularized-v1
```

## Dataset 2 acetic acid model

The dose-aware model uses reagent concentrations relative to solids loading and
checks acetic acid predictions by holding out one cited study at a time. Study
labels come from the citation blocks in the source table. The selection score is
the percentage within ±10 recovery percentage points, averaged equally across
studies and metals.

```bash
python -m src.train_paper18_acetic data/prepared-2026-11-14/paper18.csv \
  data/mini-project/Data_sets/04_Cleaned_Datasets_before_missing_row_removal/Paper_18_Ren_2025_Cleaned.csv \
  --out artifacts/paper18-acetic-dose-v1
python -m src.predict artifacts/paper18-acetic-dose-v1/Li.joblib data/acetic_conditions.csv
```

Use the original Dataset 2 input columns and units listed in the saved
`run.json`, with `acid_name` set to `Acetic_acid`. The trainer writes held-out
predictions and per-study scores alongside the fitted models. The reported
scores were used to select the model and still need independent validation.

### Predict new settings within a measured Dataset 2 study

The acetic acid interpolation workflow fits one Extra Trees model per study
and metal. Its validation holds out entire input combinations, including
replicates and measurements of other metals at those settings.

```bash
python -m src.train_paper18_within_study data/prepared-2026-11-14/paper18.csv \
  data/mini-project/Data_sets/04_Cleaned_Datasets_before_missing_row_removal/Paper_18_Ren_2025_Cleaned.csv \
  --out artifacts/paper18-acetic-within-study-v1
```

Use `run.json` to match the known study to its model directory. For example,
`python -m src.predict artifacts/paper18-acetic-within-study-v1/study-11/Li.joblib data/acetic_conditions.csv`
predicts lithium for acetic acid settings in study 11. These scores apply to
held-out settings within the six measured studies. The study-holdout results
above apply when predicting for a new study.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/divider-dark.svg">
  <img src="assets/divider-light.svg" alt="Section divider" width="100%">
</picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/section-title-overview-dark.svg"><img src="assets/section-title-overview-light.svg" alt="Overview section" width="100%"></picture>

## Overview

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/divider-dark.svg">
  <img src="assets/divider-light.svg" alt="Overview underline" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/elements-dark.svg">
  <img src="assets/elements-light.svg" alt="Lithium, cobalt, nickel, and manganese prediction targets" width="100%">
</picture>

| Project item | Description |
|---|---|
| Goal | Predict the percentage recovery of Li, Co, Ni, and Mn from feed composition and leaching conditions. |
| Task | Multi-target regression with measured outputs on a 0–100% scale. |
| Targets | `recovery_Li_pct`, `recovery_Co_pct`, `recovery_Ni_pct`, `recovery_Mn_pct` |
| Models | Random Forest, Gradient Boosting, ANN, SVR, Kernel Ridge, and a median baseline. |
| Metrics | MAE, RMSE, R², and the percentage of predictions within ±10 recovery points. |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/flow-dark.svg">
  <img src="assets/flow-light.svg" alt="Prediction flow from spent battery feed and leaching conditions to recovery percentage" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/divider-dark.svg">
  <img src="assets/divider-light.svg" alt="Section divider" width="100%">
</picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/section-title-datasets-dark.svg"><img src="assets/section-title-datasets-light.svg" alt="Datasets section" width="100%"></picture>

## Datasets

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/divider-dark.svg">
  <img src="assets/divider-light.svg" alt="Datasets underline" width="100%">
</picture>

| Dataset | Model-ready shape | Contribution | Current use |
|---|---:|---|---|
| Paper 01, Nogueira 2026 | 907 × 16 | Wide experiments with four metal-recovery targets, feed properties, and leaching conditions. | Paper-specific exploratory training and grouped evaluation. |
| Paper 18, Ren 2025 | 4,315 × 17 | Long-form organic-acid observations with one measured metal per row. | Paper-specific exploratory training with structural target blanks preserved. |
| Reagent literature | 106 × 13 | Citation-grouped reagent observations and reagent properties. | Reagent-only grouped evaluation and a shared exploratory feature source. |
| Shared combined dataset | 5,224 × 13 | Acid-matched Paper 01, Paper 18, and reagent observations in one long-form schema. | Exploratory leave-one-group-out comparison; not a homogeneous production dataset. |

```mermaid
flowchart LR
    P1R[Paper 01 raw<br/>913 × 21] --> P1C[cleaned<br/>908 × 33] --> P1P[preprocessed<br/>907 × 16]
    P18R[Paper 18 raw<br/>4,356 × 19] --> P18C[cleaned<br/>4,356 × 28] --> P18P[preprocessed<br/>4,315 × 17]
    RR[Reagent literature] --> RP[prepared<br/>106 × 13]
    P1P --> CAT[Schema alignment and concatenation<br/>not a key-based join]
    P18P --> CAT
    RP --> CAT
    CAT --> SHARED[Shared exploratory data<br/>5,224 × 13]
```

The shared table is assembled by reshaping Paper 01 to one observation per metal,
aligning compatible fields, acid matching, removing documented duplicate metal
observations, and concatenating rows. Peroxide and feed composition are excluded
from the shared predictors because their source bases are not proven equivalent.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/divider-dark.svg">
  <img src="assets/divider-light.svg" alt="Section divider" width="100%">
</picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/divider-1-dark.svg"><img src="assets/divider-1-light.svg" alt="Animated gradient wave divider" width="100%"></picture>

## Features

<table>
  <tr><td width="33%">🔋 <strong>Four recovery targets</strong><br>Li, Co, Ni, and Mn on a 0–100% scale.</td><td width="33%">🌲 <strong>Model comparison</strong><br>Five regressors plus a median baseline.</td><td width="33%">📚 <strong>Literature sources</strong><br>Paper 01, Paper 18, reagent records, and a shared exploratory set.</td></tr>
  <tr><td>🔍 <strong>Data verification</strong><br>Missingness, duplicates, outliers, leakage, and distribution shifts.</td><td>🧪 <strong>Grouped evaluation</strong><br>Leave-one-group-out scoring limits overstated generalization.</td><td>🧱 <strong>Fold-local preprocessing</strong><br>Imputation, scaling, and encoding are fitted on training rows.</td></tr>
  <tr><td>🔒 <strong>Reproducible runs</strong><br>Seed 42, SHA-256 hashes, and saved manifests.</td><td>📏 <strong>Measured reporting</strong><br>MAE, RMSE, R², and predictions within ±10 recovery points.</td><td></td></tr>
</table>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/divider-2-dark.svg"><img src="assets/divider-2-light.svg" alt="Animated neon line divider" width="100%"></picture>

## Tech stack

<div align="center">
  <img src="https://skillicons.dev/icons?i=python,github,githubactions" alt="Python, GitHub, and GitHub Actions" width="180"><br>
  <img src="https://img.shields.io/badge/Data-pandas%20%7C%20NumPy%20%7C%20SciPy-3b0ed1?style=for-the-badge&amp;labelColor=03071e" alt="Data stack: pandas, NumPy, SciPy" width="310">
  <img src="https://img.shields.io/badge/ML-scikit--learn-a10efd?style=for-the-badge&amp;labelColor=03071e" alt="Machine learning: scikit-learn" width="210">
  <img src="https://img.shields.io/badge/Plots-matplotlib%20%7C%20seaborn-6600a5?style=for-the-badge&amp;labelColor=03071e" alt="Plotting: matplotlib and seaborn" width="270">
  <img src="https://img.shields.io/badge/Tests-pytest-6600a5?style=for-the-badge&amp;labelColor=03071e" alt="Tests: pytest" width="130">
</div>
<details><summary>Text fallback</summary>Python 3.14; pandas, NumPy, SciPy, scikit-learn, matplotlib, seaborn, pytest, and GitHub Actions.</details>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/divider-3-dark.svg"><img src="assets/divider-3-light.svg" alt="Animated dotted divider" width="100%"></picture>

## Workflow timeline

~~~mermaid
%%{init: {"theme":"base","themeVariables":{"primaryColor":"#03071e","primaryTextColor":"#fafa0f","primaryBorderColor":"#a10efd","lineColor":"#ffaa00","secondaryColor":"#03071e","tertiaryColor":"#03071e"}}}%%
flowchart LR
    A[Raw Excel] --> B[Cleaned CSV] --> C[Source-specific model-ready CSV]
    C --> D[Paper 01 metal-level reshape and acid matching]
    D --> E[Row concatenation, not a key join] --> F[Fold-local preprocessing]
    F --> G[Five regressors and median baseline] --> H[Grouped evaluation] --> I[Verification report and plots]
~~~

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/divider-4-dark.svg"><img src="assets/divider-4-light.svg" alt="Animated pulsing bar divider" width="100%"></picture>

## Roadmap

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/progress-bar-dark.svg"><img src="assets/progress-bar-light.svg" alt="Roadmap with two completed items and three planned items" width="100%"></picture>

- [x] Run the automated verification suite and save its reports and plots.
- [x] Test the verifier in GitHub Actions.
- [ ] Replace proxy groups with verified experiment or batch identifiers.
- [ ] Resolve possible duplicate experiments across papers.
- [ ] Evaluate the selected model on a locked independent laboratory or study set.

<details><summary>Planned media previews</summary>
<table align="center"><tr><td><img src="assets/placeholders/demo.svg" alt="Placeholder for the project demo GIF" width="100%"></td><td><img src="assets/placeholders/architecture.svg" alt="Placeholder for the animated architecture GIF" width="100%"></td></tr></table>
<table align="center"><tr><td><img src="assets/placeholders/feature-preview-1.svg" alt="Placeholder for feature preview GIF one" width="100%"></td><td><img src="assets/placeholders/feature-preview-2.svg" alt="Placeholder for feature preview GIF two" width="100%"></td><td><img src="assets/placeholders/feature-preview-3.svg" alt="Placeholder for feature preview GIF three" width="100%"></td></tr></table>
</details>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/divider-5-dark.svg"><img src="assets/divider-5-light.svg" alt="Animated palette bar divider" width="100%"></picture>

## Contributing

Open an issue before changing a dataset schema, target definition, or grouping rule. Keep source citations and units with every new record, then run the checks below before opening a pull request.

~~~bash
make test
make verify
~~~

<a id="team"></a>
## Team

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/divider-dark.svg">
  <img src="assets/divider-light.svg" alt="Team underline" width="100%">
</picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/section-title-presented-by-dark.svg"><img src="assets/section-title-presented-by-light.svg" alt="Presented by section" width="100%"></picture>

### Presented by

<table align="center">
  <tr>
    <td align="center" width="25%">
      <!-- Original static placeholder retained for additive-only history.
      <picture><source media="(prefers-color-scheme: dark)" srcset="assets/avatar-placeholder.svg"><img src="assets/avatar-placeholder-light.svg" alt="Avatar placeholder for Janya Shree Preetham" width="90"></picture><br>
      -->
      <picture><source media="(prefers-color-scheme: dark)" srcset="assets/avatar-janya-shree-preetham-dark.svg"><img src="assets/avatar-janya-shree-preetham-light.svg" alt="Animated contributor frame for Janya Shree Preetham" width="180"></picture><br>
      <strong>Janya Shree Preetham</strong><br>
      1GA24CI123<br>
      Role: TBD
    </td>
    <td align="center" width="25%">
      <!-- Original static placeholder retained for additive-only history.
      <picture><source media="(prefers-color-scheme: dark)" srcset="assets/avatar-placeholder.svg"><img src="assets/avatar-placeholder-light.svg" alt="Avatar placeholder for Shravani T" width="90"></picture><br>
      -->
      <picture><source media="(prefers-color-scheme: dark)" srcset="assets/avatar-shravani-t-dark.svg"><img src="assets/avatar-shravani-t-light.svg" alt="Animated contributor frame for Shravani T" width="180"></picture><br>
      <strong>Shravani T</strong><br>
      1GA24CI098<br>
      Role: TBD
    </td>
    <td align="center" width="25%">
      <!-- Original static placeholder retained for additive-only history.
      <picture><source media="(prefers-color-scheme: dark)" srcset="assets/avatar-placeholder.svg"><img src="assets/avatar-placeholder-light.svg" alt="Avatar placeholder for Manikanta M" width="90"></picture><br>
      -->
      <picture><source media="(prefers-color-scheme: dark)" srcset="assets/avatar-manikanta-m-dark.svg"><img src="assets/avatar-manikanta-m-light.svg" alt="Animated contributor frame for Manikanta M" width="180"></picture><br>
      <strong>Manikanta M</strong><br>
      1GA24CI069<br>
      Role: TBD
    </td>
    <td align="center" width="25%">
      <!-- Original static placeholder retained for additive-only history.
      <picture><source media="(prefers-color-scheme: dark)" srcset="assets/avatar-placeholder.svg"><img src="assets/avatar-placeholder-light.svg" alt="Avatar placeholder for Lokesh L K" width="90"></picture><br>
      -->
      <picture><source media="(prefers-color-scheme: dark)" srcset="assets/avatar-lokesh-l-k-dark.svg"><img src="assets/avatar-lokesh-l-k-light.svg" alt="Animated contributor frame for Lokesh L K" width="180"></picture><br>
      <strong>Lokesh L K</strong><br>
      1GA25CI405<br>
      Role: TBD
    </td>
  </tr>
</table>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/section-title-under-the-guidance-dark.svg"><img src="assets/section-title-under-the-guidance-light.svg" alt="Under the guidance of section" width="100%"></picture>

### Under the guidance of

<table align="center">
  <tr>
    <td align="center" width="50%">
      <!-- Original static-size monogram retained for additive-only history.
      <picture><source media="(prefers-color-scheme: dark)" srcset="assets/monogram-SS.svg"><img src="assets/monogram-SS-light.svg" alt="SS monogram" width="90"></picture><br>
      -->
      <picture><source media="(prefers-color-scheme: dark)" srcset="assets/monogram-SS.svg"><img src="assets/monogram-SS-light.svg" alt="Animated guidance frame for Dr. Samiksha Shukla" width="180"></picture><br>
      <strong>Dr. Samiksha Shukla</strong><br>
      Professor, CSE (AI &amp; ML)
    </td>
    <td align="center" width="50%">
      <!-- Original static-size monogram retained for additive-only history.
      <picture><source media="(prefers-color-scheme: dark)" srcset="assets/monogram-RPN.svg"><img src="assets/monogram-RPN-light.svg" alt="RPN monogram" width="90"></picture><br>
      -->
      <picture><source media="(prefers-color-scheme: dark)" srcset="assets/monogram-RPN.svg"><img src="assets/monogram-RPN-light.svg" alt="Animated guidance frame for Dr. Remya P. Naryanan" width="180"></picture><br>
      <strong>Dr. Remya P. Naryanan</strong><br>
      Professor, Science and Humanities
    </td>
  </tr>
</table>

<div align="center">
  <strong>B.E. CSE (AI &amp; ML), Global Academy of Technology, Bengaluru</strong><br><br>
  Acknowledgements: source papers (Nogueira 2026, Ren 2025) and the reagent-literature studies used for this project.
</div>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/divider-1-dark.svg"><img src="assets/divider-1-light.svg" alt="Animated footer divider" width="100%"></picture>

<div align="center">
  <a href="https://github.com/manikanta-manjunath/mini_project-"><strong>Star this repository to follow the project</strong></a><br><br>
  <img src="https://capsule-render.vercel.app/api?type=slice&amp;color=0:3b0ed1,50:a10efd,100:ffaa00&amp;height=120&amp;section=footer&amp;text=Battery%20Recovery%20ML&amp;fontColor=fafa0f&amp;fontSize=24&amp;animation=fadeIn" alt="Animated Battery Recovery ML footer" width="100%">
  <details><summary>Local footer fallback</summary><picture><source media="(prefers-color-scheme: dark)" srcset="assets/footer-fallback-dark.svg"><img src="assets/footer-fallback-light.svg" alt="Local Battery Recovery ML footer" width="100%"></picture></details>
</div>
