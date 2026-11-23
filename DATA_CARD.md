# Dataset Card: Lithium-Ion Battery Leaching Recovery

## Summary

This repository uses multi-target regression for lithium (Li), cobalt (Co),
nickel (Ni), and manganese (Mn) recovery from spent lithium-ion battery feed and
hydrometallurgical leaching conditions. Targets are measured recovery or
leaching-efficiency percentages on a 0–100 scale.

The datasets are suitable for exploratory model comparison and teaching. They
are not a validated production dataset, and predictions should not be used to
set chemical operating conditions without independent experiments.

## Sources and provenance

| Source | Local file | Shape | Role |
|---|---|---:|---|
| Nogueira et al. (Paper 01) raw workbook | `data/mini-project/Data_sets/02_Original_Datasets/Paper_01_Nogueira_2026_input_913pts.xlsx` | 913 × 21 populated columns | Wide multi-metal source evidence |
| Paper 01 cleaned | `data/mini-project/Data_sets/04_Cleaned_Datasets/Paper_01_Nogueira_2026_Cleaned(1).csv` | 908 × 33 | Standardized aliases and metadata |
| Paper 01 preprocessed | `data/mini-project/Data_sets/07_Model_Ready/Paper_01_Nogueira_2026_Preprocessed.csv` | 907 × 16 | Paper-specific exploratory modeling |
| Ren et al. (Paper 18) raw workbook | `data/mini-project/Data_sets/02_Original_Datasets/Paper_18_Ren_2025_es5c08681_si_001.xlsx` | 4,356 × 19 | Long-form organic-acid source evidence |
| Paper 18 cleaned | `data/mini-project/Data_sets/04_Cleaned_Datasets/Paper_18_Ren_2025_Cleaned(1).csv` | 4,356 × 28 | Standardized aliases and metadata |
| Paper 18 preprocessed | `data/mini-project/Data_sets/07_Model_Ready/Paper_18_Ren_2025_Preprocessed.csv` | 4,315 × 17 | Paper-specific exploratory modeling |
| Reagent literature | `artifacts/reagent-literature-regularized-v1/prepared_observations.csv` | 106 × 13 | Citation-grouped reagent evidence |
| Acid-matched shared data | `data/reagent-matched-deduplicated-v1/shared_training_data.csv` | 5,224 × 13 | Exploratory cross-source comparison |

Paper 05, Paper 11, and Paper 19 extracted tables provide descriptive or
qualitative context. They are not treated as row-level training experiments.

Bibliographic details are maintained in
[`documentation/student-guide/07-references.md`](documentation/student-guide/07-references.md)
and the source tracker under `data/mini-project/`.

## Dataset relationships

Paper 01 is reshaped from four recovery columns into one observation per metal.
Paper 18 and reagent observations are already long-form. The shared dataset is
created by aligning a common feature schema, matching acid identities, removing
documented exact duplicate metal observations, and concatenating rows. It is not
joined on a universal experimental key.

The shared predictors are temperature, reaction time, acid concentration,
solid-to-liquid ratio, and normalized acid identity. Peroxide dosage and feed
composition are excluded from the shared feature set because the source bases are
not proven equivalent.

## Features and units

| Feature | Unit or definition |
|---|---|
| `temperature_C` | degrees Celsius |
| `reaction_time_min` | minutes |
| `acid_concentration_mol_L` | mol/L |
| `h2o2_concentration_vol_pct` | reported volume percent; basis must be checked per source |
| `solid_to_liquid_ratio_g_L` | grams of solid per litre of liquid |
| `acid_name` | normalized categorical leachant identity |
| `inputNi`, `inputMn`, `inputCo` | Paper 01 feed fractions on the source basis |
| `Lithium content(%)`, `Cobalt content(%)`, `Nickel content(%)`, `Manganese content(%)` | Paper 18 feed contents on the source percentage basis |

Source, row, record, reference, and group fields are retained for audit and
splitting but are not predictors.

## Targets

- `recovery_Li_pct`
- `recovery_Co_pct`
- `recovery_Ni_pct`
- `recovery_Mn_pct`

Long-form derived tables use `metal_recovery_pct`,
`reported_efficiency_pct`, or `target_pct`. Missing targets are never imputed.
Paper 18 has one observed metal target per row; the other three target columns are
structurally blank.

## Known data-quality issues

- Paper 01 and the separate Paper 18 prepared tables use feed-and-acid proxy
  groups rather than verified physical batch identifiers.
- The combined Paper 18 workflow infers groups from citation blocks.
- Paper 01 lacks complete row-level citations, so cross-paper duplicate
  experiments cannot be ruled out.
- Paper 01 feed fractions and Paper 18 feed percentages do not have a confirmed
  common analytical basis.
- Paper 18 preserves 116 missing peroxide values and 140 missing values in each
  feed-content column.
- Reagent observations have substantial missing peroxide and solids-loading data.
- The current cleaned source hashes do not match the hashes in the preprocessing
  provenance record. The current preprocessed hashes do match.
- An older Paper 18 training copy represents 116 missing peroxide values as zero;
  it is retained only to reproduce the saved historical run.
- Source regimes and target distributions differ materially. A pooled random-row
  split would overstate generalization.

## Intended use

- exploratory grouped comparison of regression algorithms;
- teaching preprocessing, leakage prevention, and validation;
- planning new independent experiments;
- reviewing feature coverage and source compatibility.

## Out-of-scope use

- production control of a chemical process;
- safety, environmental, or economic guarantees;
- claims of performance on unseen industrial feeds;
- replacement of laboratory measurement or mass-balance verification;
- health, state-of-health, remaining-useful-life, or battery-failure prediction;
- blind pooling with unrelated recycling processes or feed chemistries.

## Validation and limitations

The project uses grouped holdouts, fold-local preprocessing, a fixed seed where
randomness is involved, and saved manifests. Existing evaluations remain
exploratory because the groups are partly proxies and no locked independent
laboratory or external study set has been evaluated after model selection.

Run the verifier with:

```bash
python -m src.verify_data --out outputs/verification
```

The command returns a non-zero exit code while local provenance mismatches
remain. See the checked-in
[`documentation/01-data/Data Verification Report.md`](documentation/01-data/Data%20Verification%20Report.md)
or the newly generated `outputs/verification/verification_report.md` for the
evidence.
