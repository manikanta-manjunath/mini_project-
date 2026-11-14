---
title: "Chapter 5A Dataset Preparation"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, battery-recovery]
sources:
  - "mini-project_synopsis.docx, Chapters 3 and 5"
  - "ML based_Lithium_Battery_Recycling_outline.pptx, slides 4 and 6"
  - "../01-data/Experiment Data Audit.md"
  - "../../src/prepare_experiments.py"
status: documented
---

# Chapter 5A Dataset Preparation

## Start with source evidence

Prepare a source register with the DOI, table or figure, feed type, leachant, measurement method, units, and any known study or batch identifiers. Preserve source row IDs and the original files. For each extracted recovery, record the metal, response definition, measurement time, and whether a numeric value can be traced to the original evidence. [Data intake](../01-data/Leaching%20Dataset%20Intake.md)

| Source | Input shape | How the project handles it |
|---|---|---|
| Paper 01 | 913 cleaned rows in the project audit, with separate columns for Li, Co, Ni and Mn | The standard preparer drops six exact duplicates. The combined workflow reshapes each metal value into its own observation and keeps the source row ID. |
| Paper 18 | 4,356 cleaned rows in the audit, each identifying one target metal | The preparer maps each measured value to its metal’s output column. It retains 4,315 labeled rows and preserves blanks for unreported peroxide in the source dosage column. |
| Reagent literature | Observations prepared from cited reagent studies | Preserve the cited group and check compatibility with the battery-feed cohorts. The combined runner joins observations through a shared feature schema. |

[Experiment data audit](../01-data/Experiment%20Data%20Audit.md) · [Combined runner](../../src/train_three_source_exploratory.py)

## Use a consistent feature contract

| Feature | Unit or definition |
|---|---|
| `temperature_C` | Degrees Celsius. Record any conversion from Kelvin. |
| `reaction_time_min` | Elapsed reaction time in minutes on the source’s sampling basis. |
| `acid_concentration_mol_L` | Moles per litre. Confirm which solution and stage the paper describes. |
| `solid_to_liquid_ratio_g_L` | Grams of solids per litre of liquid. For the same mass and volume basis, convert L/S in mL/g with `1000 ÷ L/S`. A mass percentage requires additional information before conversion. |
| `acid_name` | Standardized chemical name matched to the training contract. Retain the original name in provenance. |
| `h2o2_concentration_vol_pct` | Use only within a cohort where peroxide reporting is compatible. The combined feature set excludes peroxide because its basis differs across sources. |
| Feed composition | Use compatible metal content and chemistry fields for source-specific models, with the composition basis recorded. |

[Project feature allowlist](../../src/models/krr.py) · [Combined runner](../../src/train_three_source_exploratory.py)

Slide 4 of the outline reports a study-specific design of 0.5–2.1 M acid, 30–85 °C, 10–150 min, 0–5 vol% peroxide, and 10–65 mL/g L/S. It lists HCl, phosphoric, tartaric, citric, and oxalic acids. Treat these as literature design context. Use the training data and your approved experimental constraints to determine the domain of a new model. Record particle size, pretreatment, and feed composition when available. [Outline, slide 4](07-references.md#project-materials)

## Before training

1. Review ranges, units, and cohort membership. Use pre-leach predictors and keep post-leach assays and recovery aliases outside the feature list.
2. Keep blank targets unscored for that metal. Record true zeros only when supported by the source. Check that observed recoveries are percentages on a 0–100 scale.
3. Identify exact duplicate rows and retain valid replicates with a shared group. When related rows recur in multiple papers, trace the original study before evaluating.
4. Tabulate counts and missingness by metal, study, feed, and acid. Graph the coverage of continuous variables before deciding what conditions are represented.
5. Reserve verification groups before fitting. Paper 01 uses feed-and-acid proxy groups and the combined workflow infers Paper 18 groups from citation blocks. Record these limitations.

[Preparation script](../../src/prepare_experiments.py) · [Experiment dataset template](../01-data/Experiment%20Dataset%20Template.csv) · [Dataset compatibility](../01-data/Dataset%20Groups%20and%20Compatibility.md)

To regenerate separate training inputs, place the reviewed full-schema CSVs in a directory named `04_Cleaned_Datasets`. The preparer expects the two exact names below. Check the columns before staging a file from a different export. Paper 01 needs `canonical_smiles` for grouping, and Paper 18 needs its original peroxide dosage column to preserve blanks. [Preparation script](../../src/prepare_experiments.py)

| Input | Required filename |
|---|---|
| Paper 01 | `Paper_01_Nogueira_2026_Cleaned.csv` |
| Paper 18 | `Paper_18_Ren_2025_Cleaned.csv` |

From the repository root, run the command with the path to the staged directory.

```bash
python -m src.prepare_experiments data/mini-project/Data_sets/04_Cleaned_Datasets data/student-prepared
```

The output directory must be new. Check row counts and compare a few source-row IDs against the cleaned tables before fitting. If the project team provides the prepared `data/exploratory-v1/paper01.csv`, it can also be used directly in the [walkthrough](05c-prediction-walkthrough.md) by substituting that input path. [Preparation script](../../src/prepare_experiments.py) · [Saved exploratory inputs](../../README.md)
