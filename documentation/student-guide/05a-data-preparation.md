---
title: "Chapter 5A Dataset Preparation"
created: 2026-11-15
updated: 2026-11-23
tags: [student-guide, battery-recovery, preprocessing, leakage]
sources:
  - "mini-project_synopsis.docx, Chapters 3 and 5"
  - "ML based_Lithium_Battery_Recycling_outline.pptx, slides 4 and 6"
  - "../01-data/Experiment Data Audit.md"
  - "../01-data/Data Verification Report.md"
  - "../../src/prepare_experiments.py"
  - "../../src/models/krr.py"
  - "../../src/verify_data.py"
status: verified-with-cautions
---

# Chapter 5A Dataset Preparation

## Summary

Dataset preparation has two jobs in this project. First, it turns each source
into a consistent, traceable table without inventing measurements. Second, it
keeps learned preprocessing inside the training fold so information from a
held-out group cannot influence the fitted model.

The raw, cleaned, and model-ready files are separate stages. Cleaning standardizes
names and units while retaining source evidence. Preparation selects approved
columns, removes documented exact duplicates, keeps source-row identifiers, and
creates grouping fields. Median imputation, scaling, and one-hot encoding happen
later inside the model pipeline, after the split.

![Dataset stages and row lineage](../assets/data-verification/01_structure_and_lineage.png)

## Evidence from each source

Start with a source register containing the DOI, table or figure, feed type,
leachant, measurement method, units, and any known study or batch identifiers.
Keep the original files unchanged. For every recovery value, record the metal,
response definition, measurement time, and source row. [Data intake](../01-data/Leaching%20Dataset%20Intake.md)

| Source | Stages used in this project | What preparation does |
|---|---|---|
| Paper 01 | 913 × 21 raw workbook → 908 × 33 cleaned CSV → 907 × 16 preprocessed CSV | Standardizes process fields, retains source indices, removes six documented duplicate source rows, and keeps four recovery targets in the paper-specific table. For the shared table, the four targets are reshaped into one row per metal. |
| Paper 18 | 4,356 × 19 raw workbook → 4,356 × 28 cleaned CSV → 4,315 × 17 preprocessed CSV | Maps the measured leaching rate to the correct metal target, removes rows without a usable measured target, and leaves the other three metal targets structurally blank. |
| Reagent literature | 106 × 13 prepared observations | Keeps the citation-based `study_group`, reagent description, measured metal, and missing input values for fold-local handling. |
| Shared exploratory data | 5,224 × 13 long-form rows | Aligns a smaller common schema, acid-matches the three sources, removes 20 documented duplicate metal observations, and concatenates rows. It does not join sources on a universal experiment key. |

[Experiment data audit](../01-data/Experiment%20Data%20Audit.md) ·
[Automated verification report](../01-data/Data%20Verification%20Report.md) ·
[Combined runner](../../src/train_three_source_exploratory.py)

### Paper 01: wide to long

The paper-specific table keeps one experiment per row with four recovery
columns: `recovery_Li_pct`, `recovery_Co_pct`, `recovery_Ni_pct`, and
`recovery_Mn_pct`. The shared exploratory workflow melts those columns into a
long table with `metal` and `target_pct`. One Paper 01 experiment can therefore
contribute as many as four metal observations while retaining its source row and
group.

### Paper 18: structural blanks are meaningful

Paper 18 already records one measured metal per row. Preparation writes that
measurement to the matching recovery column and leaves the other metal targets
blank. These are structural blanks, not missing labels to estimate.

The current model-ready table also contains exactly 116 blank peroxide values.
They remain blank because the source did not report a dose. Replacing them with
zero would claim that no peroxide was used. An older saved training copy made
that replacement; the verifier reports the 116-cell difference so it cannot be
mistaken for the current input.

![Missing values before and after preparation](../assets/data-verification/02_missingness_before_after.png)

![Observed targets and structural target blanks](../assets/data-verification/03_target_validity.png)

## Use a consistent feature contract

| Feature | Unit or definition |
|---|---|
| `temperature_C` | Degrees Celsius. Record any conversion from Kelvin. |
| `reaction_time_min` | Elapsed reaction time in minutes on the source's sampling basis. |
| `acid_concentration_mol_L` | Moles per litre. Confirm which solution and process stage the paper describes. |
| `solid_to_liquid_ratio_g_L` | Grams of solids per litre of liquid. For the same mass and volume basis, convert L/S in mL/g with `1000 ÷ L/S`. A mass percentage needs more information before conversion. |
| `acid_name` | Standardized chemical name used by the training contract. Keep the reported name in provenance. |
| `h2o2_concentration_vol_pct` | Use only within a cohort whose peroxide basis is compatible. The shared feature set excludes peroxide because equivalence across sources is not established. |
| Feed composition | Use source-specific metal content or chemistry fields only when their analytical basis is recorded. |

[Project feature allowlist](../../src/models/krr.py) ·
[Combined runner](../../src/train_three_source_exploratory.py)

Slide 4 of the outline describes a study range of 0.5–2.1 M acid, 30–85 °C,
10–150 min, 0–5 vol% peroxide, and 10–65 mL/g L/S. It lists HCl,
phosphoric, tartaric, citric, and oxalic acids. These values describe that study;
they are not automatic limits for every source or future model. Record particle
size, pretreatment, and feed composition whenever the source provides them.
[Outline, slide 4](07-references.md#project-materials)

## Fit learned preprocessing after the split

The split happens before the pipeline learns a median, category vocabulary, or
scaling statistic. Each training fold follows this sequence:

1. Select the training groups and the held-out group or groups.
2. Fit numeric median imputation on training rows. Missing-value indicator
   columns are added where needed.
3. Fit `StandardScaler` on the imputed training rows.
4. Fit most-frequent categorical imputation and
   `OneHotEncoder(handle_unknown="ignore")` on training rows.
5. Fit target scaling on the observed training targets for the current metal.
6. Transform the held-out rows with the already fitted pipeline, predict, and
   inverse-transform the target.

Identifiers, source labels, references, group columns, target aliases, and
measured recovery values are not predictors. Groups are used only to decide
which rows belong to training and held-out sets.

![Training-only preprocessing and leakage checks](../assets/data-verification/04_leakage_proof.png)

![Before-and-after preprocessing statistics](../assets/data-verification/10_preprocessing_proof.png)

In the automated check, the scaled training means are effectively zero and the
standard deviations are effectively one. Encoding expands six raw inputs to 15
transformed features in the checked fold. The exact encoded count can change
when a training fold contains a different set of categories.

## Review the data before training

1. Check ranges, units, and source membership. Keep post-leach assays and every
   recovery alias outside the predictor list.
2. Leave unobserved targets blank and score only measured targets. Record a true
   zero only when the source supports it.
3. Identify exact duplicates. Keep valid replicates together under the same
   group, and trace related rows back to their original study before evaluation.
4. Summarize counts and missingness by metal, study, feed, and acid. Plot the
   continuous variables before describing the model's operating domain.
5. Reserve verification groups before fitting anything. Paper 01 uses
   feed-and-acid proxy groups, while the combined Paper 18 workflow infers groups
   from citation blocks. Neither is a substitute for a verified batch ID.
6. Treat IQR outliers as rows to review, not rows to delete automatically.

![Flagged process outliers](../assets/data-verification/05_outlier_boxplots.png)

[Preparation script](../../src/prepare_experiments.py) ·
[Experiment dataset template](../01-data/Experiment%20Dataset%20Template.csv) ·
[Dataset compatibility](../01-data/Dataset%20Groups%20and%20Compatibility.md)

## Reproduce and verify the prepared files

To regenerate the separate Paper 01 and Paper 18 inputs, place reviewed
full-schema CSVs in `04_Cleaned_Datasets`. The preparer expects the filenames
below. The current local copies include `(1)`, so the filename mismatch must be
resolved by selecting and staging the intended source copies. Do not rename a
file merely to silence the provenance check.

| Input | Filename expected by the preparer |
|---|---|
| Paper 01 | `Paper_01_Nogueira_2026_Cleaned.csv` |
| Paper 18 | `Paper_18_Ren_2025_Cleaned.csv` |

Paper 01 needs `canonical_smiles` for grouping. Paper 18 needs its original
peroxide dosage column so blanks remain distinguishable from measured zeros.

```bash
python -m src.prepare_experiments data/mini-project/Data_sets/04_Cleaned_Datasets data/student-prepared
```

The output directory must be new. Check row counts and trace several source-row
IDs back to the cleaned tables before training. Then run the automated audit:

```bash
python -m pytest -q
python -m src.verify_data --fast --out outputs/verification
```

The current audit returns a non-zero exit code because the cleaned Paper 01 and
Paper 18 hashes do not match the hashes in `preprocessing_provenance.json`, and
the expected filenames are absent. That failure is evidence to resolve, not a
software error to suppress.

## Implications

The preparation code provides a leakage-aware path from source tables to grouped
model evaluation. It is suitable for coursework and exploratory comparison.
Production use still needs canonical source files, verified experiment or batch
groups, equivalent target definitions, and a locked independent dataset.

## Open questions

- Which cleaned Paper 01 and Paper 18 files should become the canonical inputs?
- Can the cleaned files recorded in `preprocessing_provenance.json` be restored?
- Can Paper 01 rows be linked to original study or batch identifiers?
- Are Paper 18 acid-concentration zeros documented controls or extraction
  artifacts?
- Do the sources use equivalent recovery definitions and mass-balance bases?
