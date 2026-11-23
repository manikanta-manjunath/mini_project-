---
title: Data Verification Report
created: 2026-11-23
updated: 2026-11-23
tags: [data, verification, preprocessing, leakage, reproducibility]
sources:
  - "../../README.md"
  - "../../src/prepare_experiments.py"
  - "../../src/train.py"
  - "../../src/train_three_source_exploratory.py"
  - "../../src/models/krr.py"
  - "../../src/verify_data.py"
  - "../../outputs/verification/verification_summary.json"
  - "../../data/mini-project/Data_sets/"
  - "../../artifacts/reagent-literature-regularized-v1/"
  - "../../data/reagent-matched-deduplicated-v1/"
status: verified-with-provenance-failure
---

# Data Verification Report

## Executive summary

This project uses multi-target regression to predict the measured
recovery percentage of lithium, cobalt, nickel, and manganese from battery-feed
properties and hydrometallurgical leaching conditions. The implemented model
candidates are Random Forest, Gradient Boosting, Artificial Neural Network,
Support Vector Regression, and Kernel Ridge Regression. [Project README](../../README.md)

The current data and code pass the main structural leakage checks:

- recovery targets are not included in the approved predictor lists;
- numeric imputation, scaling, categorical imputation, and one-hot encoding are
  fitted inside each training pipeline;
- saved Paper 01 and Paper 18 splits have no row or group overlap;
- the combined leave-one-group-out evaluation assigns every group to exactly one
  held-out fold; and
- training uses the fixed seed `42` where a random split or stochastic model is
  involved. [Generic trainer](../../src/train.py) · [Pipeline definition](../../src/models/krr.py) · [Combined trainer](../../src/train_three_source_exploratory.py)

The audit also found four material limitations:

1. The current cleaned Paper 01 and Paper 18 CSV hashes do not match the hashes
   recorded in `preprocessing_provenance.json`. The preprocessed output hashes do
   match, but the exact source copies that generated them are no longer present.
2. The preparation and combined-training scripts expect cleaned filenames without
   `(1)`, while the available files include `(1)`. The commands are not directly
   reproducible without staging or renaming copies.
3. An older Paper 18 training copy converted 116 missing peroxide values to zero.
   The current preprocessed file correctly preserves those values as blank.
4. The 5,224-row combined dataset is scientifically **exploratory**. It combines
   sources only after acid matching and grouped safeguards, but equivalent target
   definitions, true batch IDs, and cross-paper independence are not fully proven.

The evidence supports exploratory model comparison and student demonstration. It
does not yet support a production claim or a claim of externally validated
recovery performance.

### Latest automated run

The local `--fast` audit on 2026-11-23 completed all 11 checks. Four passed, six
need review, and one failed. The failure is the provenance mismatch described
above; it has not been hidden or converted into a warning.

| Status | Count |
|---|---:|
| Pass | 4 |
| Caution | 6 |
| Fail | 1 |
| Skip | 0 |

Run the same audit with `python -m src.verify_data --fast --out outputs/verification`.
The command returns a non-zero exit code while the provenance failure remains.

---

## 1. Project basics

| Item | Verified description |
|---|---|
| Project title | **ML-Based Lithium-Ion Battery Recycling Recovery Prediction System** |
| One-line goal | Predict the percentage recovery of Li, Co, Ni, and Mn from feed composition and leaching-process conditions. |
| Task type | Regression; outputs are continuous values on a 0–100% scale. |
| Primary target columns | `recovery_Li_pct`, `recovery_Co_pct`, `recovery_Ni_pct`, `recovery_Mn_pct` |
| Long-form target aliases | `metal_recovery_pct`, `reported_efficiency_pct`, and `target_pct`, depending on the dataset stage |
| Prediction boundary | Use only information available before leaching; identifiers, source labels, and measured outcomes are retained for audit/splitting but excluded from predictors. |

Evidence: [README](../../README.md), [feature allowlist](../../src/models/krr.py),
and [data and target rules](Data%20and%20Targets.md).

---

## 2. Dataset inventory

### 2.1 Files and contribution

| Dataset | File and format | Rows × columns | Contribution | Current use |
|---|---|---:|---|---|
| Paper 01 raw | `Paper_01_Nogueira_2026_input_913pts.xlsx` | 913 × 21 populated columns | Wide multi-metal leaching data with feed fractions, conditions, acid descriptors, and four recovery targets stored as fractions. | Read-only source evidence |
| Paper 01 cleaned | `Paper_01_Nogueira_2026_Cleaned(1).csv` | 908 × 33 | Adds standardized units, source metadata, normalized acid labels, and recovery percentages while retaining raw aliases. | Source audit; not direct model input |
| Paper 01 preprocessed | `Paper_01_Nogueira_2026_Preprocessed.csv` | 907 × 16 | Compact, deduplicated multi-output table with provenance and proxy groups. | Paper-specific training/evaluation input |
| Paper 18 raw | `Paper_18_Ren_2025_es5c08681_si_001.xlsx` | 4,356 × 19 | Long-form organic-acid experiments, feed composition, conditions, one measured metal recovery per row, group field, and references. | Read-only source evidence |
| Paper 18 cleaned | `Paper_18_Ren_2025_Cleaned(1).csv` | 4,356 × 28 | Adds normalized process fields, source metadata, metal labels, and percent/fraction target aliases. | Source audit; not direct model input |
| Paper 18 preprocessed | `Paper_18_Ren_2025_Preprocessed.csv` | 4,315 × 17 | Maps each long-form measured metal to one of four target columns while preserving missing inputs. | Paper-specific training/evaluation input |
| Reagent literature | `prepared_observations.csv` | 106 × 13 | Adds verified literature observations, reagent systems, reductant/pretreatment notes, feed descriptions, and citation-based study groups. | Reagent-only grouped evaluation and combined exploratory input |
| Shared combined training | `shared_training_data.csv` | 5,224 × 13 | Reshapes and concatenates acid-matched Paper 01, Paper 18, and reagent observations into a common long-form schema. | Exploratory cross-source comparison |
| Paper 05 table | `Ultrasound_Assisted_RSM_Leaching_Dataset_Paper_05.csv` | 8 × 6 | Descriptive statistics for ultrasound-assisted Li and Co leaching. | Context only; not individual experiments |
| Paper 11 benchmark | `Global_Process_Benchmarks_Wagner_Wenz_Paper_11.csv` | 68 × 5 | Process-level recycling efficiency and purity benchmarks. | Context only; not compatible row-level leaching training data |
| Paper 19 tables | Four extracted CSV tables | 5–15 rows, 4–5 columns | Qualitative comparisons of recycling processes, data sources, metrics, and frameworks. | Literature context only |

File evidence: [original datasets](../../data/mini-project/Data_sets/02_Original_Datasets/),
[cleaned datasets](../../data/mini-project/Data_sets/04_Cleaned_Datasets/),
[preprocessed datasets](../../data/mini-project/Data_sets/07_Model_Ready/),
[reagent observations](../../artifacts/reagent-literature-regularized-v1/prepared_observations.csv),
and [shared combined data](../../data/reagent-matched-deduplicated-v1/shared_training_data.csv).

There is no active training file named Paper 02 or Paper 03 in the repository.
The numbered row-level sources currently used by models are Paper 01 and Paper
18. Papers 05, 11, and 19 are auxiliary extracted tables.

### 2.2 Original Paper 01 columns

| Columns | Type | Unit/meaning |
|---|---|---|
| `inputNi`, `inputMn`, `inputCo` | Numeric | Source feed-composition fractions; exact analytical basis requires confirmation |
| `temp` | Numeric | °C |
| `pKa1`, `pKa2`, `pKa3` | Numeric | Acid dissociation descriptors; unitless |
| `SMILES` | Categorical text | Molecular string representation |
| `nProtons` | Numeric integer | Number of acidic protons |
| `acidC` | Numeric | mol/L |
| `H2O2_conc` | Numeric | Reported peroxide concentration, vol% basis in the cleaned mapping |
| `solidToLiquid` | Numeric | g/L in the cleaned mapping |
| `time` | Numeric | minutes |
| `sLi`, `sNi`, `sMn`, `sCo` | Numeric | Source chemical/solubility descriptors; units are not established in the current documentation |
| `xLi`, `xNi`, `xMn`, `xCo` | Numeric targets | Recovery fractions on a 0–1 scale |

The workbook worksheet dimension extends to column `W`, but only 21 header
columns are populated. Evidence: [Paper 01 workbook](../../data/mini-project/Data_sets/02_Original_Datasets/Paper_01_Nogueira_2026_input_913pts.xlsx).

### 2.3 Original Paper 18 columns

| Column | Type | Unit/meaning |
|---|---|---|
| `Electron Affinity(kJ/mol)` | Numeric | kJ/mol |
| `Ionization Energy (kJ/mol)` | Numeric | kJ/mol |
| `Covalent Radius(pm)` | Numeric | pm |
| `Thermal Conductivity(W/mK)` | Numeric | W/(m·K) |
| `Enthalpy of Fusion(kJ/mol)` | Numeric | kJ/mol |
| `Lithium content(%)`, `Cobalt content(%)`, `Manganese content(%)`, `Nickel content(%)` | Numeric | Feed content, % on the source basis |
| `pKa` | Numeric | Unitless acid descriptor |
| `SMILES` | Categorical text | Molecular string representation |
| `Acid concentration(mol/L)` | Numeric | mol/L |
| `Hydrogen peroxide concentration(v%)` | Numeric | Reported volume percent |
| `Time(min)` | Numeric | minutes |
| `Temperature(K)` | Numeric | kelvin |
| `Pulp density(g/L)` | Numeric | g/L |
| `Metal leaching rate(%)` | Numeric target | Measured recovery/leaching percentage |
| `Groups` | Identifier | Source grouping field; one value is missing in the cleaned copy |
| `References` | Categorical text | Citation block/source reference |

Evidence: [Paper 18 workbook](../../data/mini-project/Data_sets/02_Original_Datasets/Paper_18_Ren_2025_es5c08681_si_001.xlsx).

### 2.4 Paper 01 preprocessed column dictionary

| Column | Type | Unit/role |
|---|---|---|
| `source_paper_id` | Categorical | Provenance identifier; not a predictor |
| `source_row_index` | Numeric integer | Zero-based source-row traceability; not a predictor |
| `experiment_group` | Numeric integer | Feed-and-acid proxy group used for splitting; not a predictor |
| `temperature_C` | Numeric | °C |
| `reaction_time_min` | Numeric | minutes |
| `acid_concentration_mol_L` | Numeric | mol/L |
| `h2o2_concentration_vol_pct` | Numeric | reported vol% |
| `solid_to_liquid_ratio_g_L` | Numeric | g/L |
| `acid_name` | Categorical | Standardized leachant label |
| `inputNi`, `inputMn`, `inputCo` | Numeric | Source feed-composition fractions; basis must remain source-specific |
| `recovery_Li_pct` | Numeric target | % |
| `recovery_Co_pct` | Numeric target | % |
| `recovery_Ni_pct` | Numeric target | % |
| `recovery_Mn_pct` | Numeric target | % |

Evidence: [Paper 01 preprocessed CSV](../../data/mini-project/Data_sets/07_Model_Ready/Paper_01_Nogueira_2026_Preprocessed.csv).

### 2.5 Paper 18 preprocessed column dictionary

| Column | Type | Unit/role |
|---|---|---|
| `source_paper_id` | Categorical | Provenance identifier; not a predictor |
| `source_row_index` | Numeric integer | Zero-based source-row traceability; not a predictor |
| `experiment_group` | Numeric integer | Feed-and-acid proxy group; not a verified batch ID |
| `temperature_C` | Numeric | °C |
| `reaction_time_min` | Numeric | minutes |
| `acid_concentration_mol_L` | Numeric | mol/L |
| `h2o2_concentration_vol_pct` | Numeric | reported vol%; 116 values remain blank |
| `solid_to_liquid_ratio_g_L` | Numeric | g/L |
| `acid_name` | Categorical | Standardized leachant label |
| `Lithium content(%)` | Numeric | Feed Li content, % on source basis |
| `Cobalt content(%)` | Numeric | Feed Co content, % on source basis |
| `Nickel content(%)` | Numeric | Feed Ni content, % on source basis |
| `Manganese content(%)` | Numeric | Feed Mn content, % on source basis |
| `recovery_Li_pct` | Numeric target | %, populated only for Li rows |
| `recovery_Co_pct` | Numeric target | %, populated only for Co rows |
| `recovery_Ni_pct` | Numeric target | %, populated only for Ni rows |
| `recovery_Mn_pct` | Numeric target | %, populated only for Mn rows |

Evidence: [Paper 18 preprocessed CSV](../../data/mini-project/Data_sets/07_Model_Ready/Paper_18_Ren_2025_Preprocessed.csv).

### 2.6 Reagent literature column dictionary

| Column | Type | Unit/role |
|---|---|---|
| `record_id` | Categorical identifier | Literature record ID |
| `reference` | Categorical text | Citation |
| `study_group` | Categorical identifier | Group used for leave-one-study-out evaluation |
| `metal` | Categorical | Li, Co, Ni, or Mn |
| `reported_efficiency_pct` | Numeric target | Literature-reported recovery/leaching efficiency, % |
| `acid_concentration_mol_L` | Numeric | mol/L |
| `temperature_C` | Numeric | °C |
| `reaction_time_min` | Numeric | minutes |
| `solid_to_liquid_ratio_g_L` | Numeric | g/L |
| `h2o2_concentration_vol_pct` | Numeric | reported vol% |
| `reagent_system` | Categorical text | Acid or reagent mixture as reported |
| `reductant_or_pretreatment` | Categorical text | Reductant or pretreatment description |
| `feed_description` | Categorical text | Feed/source description |

Evidence: [prepared reagent observations](../../artifacts/reagent-literature-regularized-v1/prepared_observations.csv).

### 2.7 Shared combined column dictionary

| Column | Type | Unit/role |
|---|---|---|
| `record` | Categorical/source-relative identifier | Original row or reagent record |
| `reference` | Categorical text | Citation when available |
| `group` | Categorical identifier | Proxy, citation, or study group used for validation |
| `metal` | Categorical | Li, Co, Ni, or Mn |
| `target_pct` | Numeric target | Recovery/leaching efficiency, % |
| `temperature_C` | Numeric | °C |
| `reaction_time_min` | Numeric | minutes |
| `acid_concentration_mol_L` | Numeric | mol/L |
| `solid_to_liquid_ratio_g_L` | Numeric | g/L |
| `acid_name` | Categorical | Normalized primary acid identity |
| `source` | Categorical | Paper 01, Paper 18, or Reagents; audit only |
| `acid_as_reported` | Categorical | Original acid/reagent label; audit only |
| `eligibility` | Categorical | Inclusion status; audit only |

Evidence: [shared combined training data](../../data/reagent-matched-deduplicated-v1/shared_training_data.csv).

---

## 3. Relationship between the datasets

### 3.1 Transformation chain

```text
Paper 01 Excel ──> cleaned Paper 01 CSV ──> Paper 01 preprocessed CSV
                                              │
                                              ├─ wide four-metal rows reshaped to long observations
                                              │
Paper 18 Excel ──> cleaned Paper 18 CSV ──> Paper 18 preprocessed CSV
                                              │
                                              ├─ already one measured metal per row
                                              │
Reagent source records ──> prepared reagent observations
                                              │
                                              ▼
                         acid matching + schema alignment + concatenation
                                              │
                                              ▼
                           shared_training_data.csv (5,224 rows)
```

![Dataset stages and row lineage](../assets/data-verification/01_structure_and_lineage.png)

*The lineage plot follows each source from its original table to the model-ready
or shared dataset. Paper 01 is reshaped to one observation per metal before the
three sources are concatenated.*

The combined data are **concatenated**, not joined by a universal experimental
key. Paper 01 is melted from four recovery columns into one observation per metal.
Paper 18 renames its metal label and recovery target. Reagent observations are
renamed into the same long-form contract. [Assembly code](../../src/train_three_source_exploratory.py)

### 3.2 Matching and grouping logic

- Common modeling fields are temperature, time, acid concentration, solids
  loading, and normalized acid identity.
- The acid-matched combined file keeps acetic, formic, hydrochloric, nitric, and
  sulfuric acid observations. Paper 18 contributes only acetic and formic acid to
  this matched subset.
- Peroxide dosage is excluded from the shared combined features because the
  reporting bases are not demonstrated to be equivalent.
- Feed composition is excluded from the combined feature set because Paper 01
  fractions and Paper 18 content percentages do not share a proven basis.
- Paper 01 uses feed-composition/acid proxy groups.
- Paper 18 uses inferred citation blocks in the combined workflow.
- A reagent group is assigned to a Paper 18 citation group only when a unique
  author-year match is found; otherwise its reagent study group remains separate.

Evidence: [combined manifest](../../artifacts/reagent-matched-deduplicated-logo-v1/manifest.json)
and [combined runner](../../src/train_three_source_exploratory.py).

### 3.3 Should everything become one final training set?

No final universal training set is currently approved. The recommended primary
analysis keeps Paper 01 and Paper 18 separate because their feed definitions,
acid families, grouping quality, and recovery provenance differ. The 5,224-row
combined file is useful for an exploratory generalization test after strict acid
matching, but it must not be presented as a scientifically homogeneous production
dataset. [Compatibility rules](Dataset%20Groups%20and%20Compatibility.md)

---

## 4. Verification checks

### 4.1 Data leakage audit

| Check | Result | Evidence and interpretation |
|---|---|---|
| Scaler/encoder fitted only on training data | **Pass** | The split is created first; each pipeline is fitted on `x_train` and applied to held-out rows afterward. [Trainer lines 70–104](../../src/train.py) |
| Imputation fitted only on training data | **Pass** | Numeric median imputation and categorical most-frequent imputation are inside the scikit-learn pipeline. [Pipeline lines 64–80](../../src/models/krr.py) |
| Train/test row overlap | **Pass** | Saved Paper 01 split: 747 train and 160 held-out rows, zero overlapping indices. Saved Paper 18 split: 3,219 train and 1,096 held-out rows, zero overlapping indices. [Paper 01 run](../../artifacts/mam-paper01-v1/run.json) · [Paper 18 run](../../artifacts/mam-paper18-v1/run.json) |
| Train/test group overlap | **Pass for recorded proxy groups** | Both saved paper-specific splits have zero overlapping `experiment_group` values. The combined evaluation also assigns each of its 65 groups to exactly one held-out fold. |
| Group quality | **Caution** | Paper 01 and the separate Paper 18 preparer use feed-and-acid proxies, not verified physical batch IDs. The combined Paper 18 evaluation uses inferred citation blocks. |
| Target leakage in approved features | **Pass** | Approved predictor lists contain process/feed inputs only. Targets, source IDs, row IDs, and group IDs are excluded. [Feature allowlist](../../src/models/krr.py) |
| Target aliases in cleaned source files | **Caution** | Cleaned files retain both raw and normalized target aliases, such as `xLi` and `recovery_Li_pct`, or `metal_recovery_fraction` and `metal_recovery_pct`. They must never be included together as predictors. The compact preprocessed tables remove this risk. |
| Cross-source record overlap | **Unresolved** | Paper 01 lacks complete row-level source citations, so the same original experiment may still be represented in another literature compilation. |
| Independent final test set | **Not completed** | Existing results use exploratory grouped holdouts. Fresh laboratory or independently collected verification data are still required. |

![Training-fold leakage checks](../assets/data-verification/04_leakage_proof.png)

*The scaler statistics come from training rows only, and the saved grouped
splits have no row or group overlap. The near-duplicate check still flags 1,554
combined rows whose feature vector appears in more than one group.*

### 4.2 Missing values and duplicates: before versus after

| Stage | Rows | Exact duplicates | Missingness result |
|---|---:|---:|---|
| Paper 01 raw workbook | 913 | Six source indices are excluded from the preprocessed output | Raw workbook includes missing descriptor fields. |
| Current Paper 01 cleaned CSV | 908 | 0 in the current copy | 471 missing cells, mainly retained source descriptor fields. |
| Paper 01 preprocessed CSV | 907 | 0 | No missing values in its selected predictors or four targets. |
| Paper 18 raw/cleaned CSV | 4,356 | 0 exact duplicates in the cleaned copy | Extensive missing reference/SMILES/group fields and 41 rows without a usable measured target. |
| Paper 18 preprocessed CSV | 4,315 | 0 | 116 missing peroxide values; 140 missing values in each feed-content column; blank recovery columns are structural because each row measures one metal only. |
| Reagent prepared observations | 106 | 0 | Peroxide missing in 54 rows, solids loading in 53, acid concentration in 8, and temperature in 3. |
| Combined candidate observations | 5,244 | 20 duplicated metal observations removed | Five duplicate Paper 01 source rows contributed four metal observations each. |
| Shared combined training data | 5,224 | 0 | 47 missing solids-loading values, 3 temperatures, and 2 acid concentrations; 3,040 blank references belong to Paper 01 rows without row-level citations. |

Evidence: [preprocessing report](../../data/mini-project/Data_sets/07_Model_Ready/PREPARATION_REPORT.md),
[reagent run manifest](../../artifacts/reagent-literature-regularized-v1/run.json),
and [combined deduplication note](../../data/reagent-matched-deduplicated-v1/README.md).

![Missing values before and after preparation](../assets/data-verification/02_missingness_before_after.png)

*The prepared Paper 18 table keeps 116 peroxide values blank. Those blanks are
handled inside each training fold rather than being changed to zero in the
dataset.*

#### Target validity

Every observed target in the active modeling tables is between 0 and 100%.
Paper 18 measures one metal per row, so its other three recovery columns are
structurally blank. The training code scores only observed targets and never
imputes a missing recovery value.

![Observed targets and structural blanks](../assets/data-verification/03_target_validity.png)

### 4.3 Outlier and physical-range checks

All observed targets in the four active modeling tables are within the required
0–100% range. IQR flags below identify unusual conditions; they are not automatic
errors because leaching experiments are multi-modal and intentionally cover
different process regimes.

| Dataset | Feature | Min | Median | Max | 1.5×IQR flags | Interpretation |
|---|---|---:|---:|---:|---:|---|
| Paper 01 | Temperature (°C) | 20 | 60 | 95 | 0 | Covered range is internally plausible. |
| Paper 01 | Time (min) | 0 | 60 | 4,320 | 80 | Very long kinetic runs require source confirmation, not automatic deletion. |
| Paper 01 | Acid concentration (mol/L) | 0.05 | 2.0 | 8.0 | 0 | Wide but within the recorded source domain. |
| Paper 01 | Peroxide (vol%) | 0 | 0 | 21 | 193 | The distribution is zero-heavy; any nonzero value is statistically unusual but may be valid. |
| Paper 01 | Solids loading (g/L) | 2 | 25 | 333.33 | 96 | High-loading experiments form a separate operating regime. |
| Paper 18 | Temperature (°C) | 15 | 60 | 95 | 0 | Covered range is internally plausible. |
| Paper 18 | Time (min) | 1.68 | 40 | 300 | 269 | Multiple study protocols create clustered time ranges. |
| Paper 18 | Acid concentration (mol/L) | 0 | 2.0 | 8.0 | 380 | Verify whether recorded zero means a true zero-dose/control experiment. |
| Paper 18 | Peroxide (vol%) | 0 | 1.5 | 20 | 108 | Missing and zero must remain distinct. |
| Paper 18 | Solids loading (g/L) | 5 | 40 | 109.86 | 116 | High values should be reviewed by citation block. |
| Reagent | Time (min) | 10 | 120 | 1,440 | 7 | Long-duration literature processes differ from the central paper cohorts. |
| Reagent | Peroxide (vol%) | 1 | 5 | 30 | 6 | Reporting basis and mixture definition require source-level review. |

![IQR outlier review by dataset](../assets/data-verification/05_outlier_boxplots.png)

*The marked points are review flags, not rows selected for automatic removal.
Several sources deliberately cover different process regimes.*

### 4.4 Cross-dataset consistency and feature distributions

The table below uses only the acid-matched 5,224-row combined dataset.

| Source | Rows | Groups | Temperature °C min/median/max | Time min min/median/max | Acid mol/L min/median/max | Solids g/L min/median/max |
|---|---:|---:|---|---|---|---|
| Paper 01 | 3,040 | 22 | 20 / 60 / 95 | 0 / 60 / 600 | 0.1 / 2.0 / 8.0 | 2 / 25 / 333.33 |
| Paper 18 | 2,088 | 7 | 30 / 60 / 95 | 1.68 / 30 / 240 | 0.5 / 3.0 / 8.0 | 5 / 50 / 100 |
| Reagents | 96 | 36 | 25 / 75 / 95 | 10 / 120 / 1,080 | 0.3 / 2.0 / 6.5 | 10 / 50 / 100; 47 missing |

Important distribution shift is visible in the targets:

| Source | Target observations | Minimum % | Median % | Maximum % |
|---|---:|---:|---:|---:|
| Paper 01 | 3,040 | 0.000 | 62.644 | 100.000 |
| Paper 18 | 2,088 | 0.677 | 40.631 | 99.893 |
| Reagents | 96 | 50.200 | 97.000 | 100.000 |

The reagent observations are concentrated at high reported efficiencies and are
small relative to the paper datasets. A pooled random row split would therefore
overstate generalization; source/study grouping is required.

![Cross-source feature and target distributions](../assets/data-verification/06_distribution_shift.png)

*The source distributions differ enough that a random pooled split would mix
nearby source regimes across training and test rows.*

### 4.5 Correlation matrices

Values are Pearson correlations between each process feature and each recovery
target. Correlation is descriptive and does not establish causation.

#### Paper 01

| Feature | Li recovery | Co recovery | Ni recovery | Mn recovery |
|---|---:|---:|---:|---:|
| Temperature | 0.058 | 0.137 | 0.162 | 0.035 |
| Reaction time | 0.131 | 0.198 | 0.159 | 0.161 |
| Acid concentration | 0.230 | 0.319 | 0.189 | 0.215 |
| Peroxide concentration | 0.125 | 0.238 | 0.212 | 0.238 |
| Solids loading | -0.182 | -0.182 | -0.206 | -0.294 |

#### Paper 18

| Feature | Li recovery | Co recovery | Ni recovery | Mn recovery |
|---|---:|---:|---:|---:|
| Temperature | 0.430 | 0.500 | 0.505 | 0.453 |
| Reaction time | 0.231 | 0.103 | 0.087 | 0.097 |
| Acid concentration | -0.121 | -0.176 | -0.062 | -0.283 |
| Peroxide concentration | 0.235 | 0.155 | 0.161 | 0.182 |
| Solids loading | -0.249 | -0.352 | -0.360 | -0.399 |

The different correlation patterns reinforce the decision to keep Paper 01 and
Paper 18 separate for primary modeling. They represent different acid families,
feeds, and study compositions.

![Feature-to-target correlations by paper](../assets/data-verification/07a_feature_target_correlations.png)

![Full feature correlation matrices](../assets/data-verification/07b_full_correlation_matrices.png)

![Difference between paper-specific correlations](../assets/data-verification/07c_correlation_difference.png)

*These are descriptive Pearson correlations. They show that the two papers do
not share one stable correlation structure, but they do not establish chemical
causation.*

### 4.6 Train/test split validation

| Evaluation | Split rule | Train rows | Held-out rows | Train groups | Held-out groups | Group overlap |
|---|---|---:|---:|---:|---:|---:|
| Paper 01 saved run | 80/20 `GroupShuffleSplit`, seed 42 | 747 | 160 | 23 | 6 | 0 |
| Paper 18 saved run | 80/20 `GroupShuffleSplit`, seed 42 | 3,219 | 1,096 | 19 | 5 | 0 |
| Combined exploratory run | Leave one group out | Varies by fold | One full group | 64 per fold | 1 per fold | 0 |
| Reagent-only run | Leave one cited study group out per metal | Varies by fold | One cited study group | Remaining studies | 1 | 0 by design |

The combined run contains 65 unique groups and 5,224 observations. For Random
Forest, each observation appears once in held-out predictions and no group is
assigned to more than one fold. [Combined held-out predictions](../../artifacts/reagent-matched-deduplicated-logo-v1/held_out_predictions.csv)

![Group sizes in training and held-out splits](../assets/data-verification/08a_group_sizes_by_split.png)

![Training and held-out target distributions](../assets/data-verification/08b_train_test_target_distributions.png)

*Group sizes are uneven, so target distributions can move between folds even
when the split is leakage-free. That variation is part of the evaluation rather
than something to correct using held-out data.*

### 4.7 Reproducibility audit

| Check | Result |
|---|---|
| Fixed random seed | Pass: seed 42 is recorded in generic and reagent run manifests. |
| Saved cleaned/preprocessed data | Pass locally: preprocessed CSVs and hashes are retained. Data are intentionally Git-ignored. |
| Saved model inputs and folds | Pass for existing runs: manifests contain dataset hashes, features, groups/split indices, library version, and metrics. |
| Preprocessed output hashes | Pass: current Paper 01 and Paper 18 preprocessed files match their recorded hashes. |
| Cleaned source hashes | **Fail:** current cleaned files do not match the source hashes in `preprocessing_provenance.json`. |
| Regeneration filenames | **Fail without staging:** scripts expect `Paper_01_Nogueira_2026_Cleaned.csv` and `Paper_18_Ren_2025_Cleaned.csv`; available files contain `(1)`. |
| Paper 18 input consistency | Caution: the older `mam-cleaned-training-v2/paper18.csv` differs from the current preprocessed file in exactly 116 peroxide cells, where missing values were replaced with zero. |
| External reproducibility | Incomplete: because `/data/` and `/artifacts/` are Git-ignored, another user needs the separately supplied data bundle and artifact archive. |

Current hashes:

| File | SHA-256 |
|---|---|
| Paper 01 cleaned current copy | `3861a51153997fb17b589dec1bcb4a18f1d84775ff297ea3bfede9cbc5c78fbd` |
| Paper 01 cleaned hash recorded in provenance | `381f73cdb4b396c5160f1dd3a252e26f0d831ecc890bfee876ab74c715d04ce2` |
| Paper 01 preprocessed | `3289cbc8fa8f31a01917a387486c2cc0d6979f73ee429b4103d70707f90a14cc` |
| Paper 18 cleaned current copy | `935a7f3e7fb9d7952c52c677328e8b1f62f249323331164d6207c79da8a74b41` |
| Paper 18 cleaned hash recorded in provenance | `1e20fb4120e8f9d3daca90df5498105af43ff33a7795cc1cb37a7e3cb143aca4` |
| Paper 18 preprocessed | `75654d1d013d3a08d1b2437250264ca6a41bb6a598cbefae5defcc566d965e16` |
| Reagent prepared observations | `754ad186d1736672cae06e80513ee6de20f1f5f865bba67eeaee76a0be38afac` |
| Shared combined training data | `6cdc94d9be808292dc39279c973a49f9a730773fc1380fd570c9bbfaa64ed81e` |

![Provenance hash and filename audit](../assets/data-verification/09_reproducibility_hashes.png)

*The red result is intentional: the current cleaned files do not match the
hashes recorded when the model-ready files were prepared.*

---

## 5. Models, metrics, and preprocessing

### 5.1 Models

| Model | Implementation role |
|---|---|
| Random Forest Regressor | Nonlinear tree ensemble; 300 trees and `min_samples_leaf=2` in the base project configuration |
| Gradient Boosting Regressor | Sequential boosted trees |
| Artificial Neural Network | Multilayer perceptron regressor |
| Support Vector Regression | RBF-kernel regression |
| Kernel Ridge Regression | Regularized kernel regression |
| Median baseline | Non-learning reference used to judge whether trained models add value |

Evidence: [model factory](../../src/models/recovery.py) and [README model list](../../README.md).

### 5.2 Reported metrics

- **MAE**, in recovery percentage points;
- **RMSE**, in recovery percentage points;
- **R²**;
- **percentage within ±10 recovery percentage points**; and
- a median baseline for comparison.

The project’s 95% within-±10 goal is aspirational, not an achieved accuracy claim.
Existing exploratory paper-specific results are documented in
[Exploratory Model Results](../02-modeling/Exploratory%20Model%20Results.md).

### 5.3 Preprocessing fitted inside each fold

| Data type | Applied method |
|---|---|
| Numeric features | `SimpleImputer(strategy="median", add_indicator=True)` followed by `StandardScaler` |
| Categorical features | Most-frequent imputation followed by `OneHotEncoder(handle_unknown="ignore")` |
| Targets | `StandardScaler` inside `TransformedTargetRegressor`, then inverse transformation after prediction |
| Predictions | Clipped to the physical 0–100% recovery interval |
| Missing targets | Excluded only for the affected metal; they are not imputed |
| Group identifiers | Used for splitting only, never as predictors |

The same preprocessing wrapper is used for all five model candidates. Scaling is
not required by tree models, but using the common wrapper keeps the feature
contract consistent. [Pipeline definition](../../src/models/krr.py) ·
[candidate factory](../../src/models/recovery.py)

![Before-and-after preprocessing statistics](../assets/data-verification/10_preprocessing_proof.png)

*On the training fold, numeric columns finish with means near zero and standard
deviations near one. One-hot encoding expands six raw inputs to 15 transformed
features for the checked fold.*

### 5.4 Saved model evidence

The plots below use saved grouped predictions or held-out folds. They document
the current models; they are not the result of tuning on the held-out rows. The
best pooled within-±10 rate is 40.6%, so the project has not reached its 95%
aspiration.

![Held-out metrics by model, metal, and source](../assets/data-verification/11a_model_metrics.png)

![Parity and residual plots from held-out predictions](../assets/data-verification/11b_parity_and_residuals.png)

![Leave-one-group-out errors](../assets/data-verification/11c_logo_group_errors.png)

![Held-out permutation importance](../assets/data-verification/11d_permutation_importance.png)

---

## 6. Final findings and required actions

### Verified strengths

1. The task and targets are correctly implemented as regression on 0–100%
   recovery values.
2. The current preprocessed Paper 01 and Paper 18 files contain no exact duplicate
   rows and preserve source-row provenance.
3. Leakage-sensitive transformations are fitted inside model pipelines.
4. Grouped splits, shared folds, fixed seeds, dataset hashes, and model artifacts
   are recorded for the main exploratory runs.
5. The combined workflow excludes incompatible peroxide/feed fields and retains
   source/group labels for auditing.

### Required before final model claims

1. Restore or archive the exact cleaned source files whose hashes appear in the
   preprocessing provenance, or regenerate the outputs and issue a new manifest.
2. Standardize the cleaned filenames so preparation commands run without manual
   intervention.
3. Retire the Paper 18 zero-filled peroxide copy and use only the version that
   preserves 116 missing values for fold-local imputation.
4. Replace proxy groups with verified experiment, batch, or study identifiers
   wherever source evidence permits.
5. Resolve possible cross-paper duplicate experiments using row-level citations.
6. Confirm target formulas and analytical basis for each source before pooling.
7. Evaluate the selected model once on a locked independent laboratory or external
   study set that was not used for feature design, tuning, or model selection.
8. Report performance separately by metal and source; do not present pooled
   within-10% rates as generic classification accuracy.

## Open questions

- Which cleaned CSV versions should be declared canonical for future runs?
- Can the missing Paper 18 citation-preserving source file referenced by the
  provenance manifest be restored?
- Which Paper 01 rows map to original cited studies or physical experiments?
- Are zero acid-concentration values in Paper 18 true controls or extraction
  artifacts?
- Do all sources define recovery/leaching efficiency using an equivalent mass
  balance and sampling time?
