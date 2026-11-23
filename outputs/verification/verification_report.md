# Data Verification Report

This report verifies the preprocessing and evaluation evidence for the ML-Based Lithium-Ion Battery Recycling Recovery Prediction System. It supports exploratory comparison only; it is not a production validation certificate.

## Executive summary

**Overall result: FAIL.** Scoreboard: 4 PASS, 6 CAUTION, 1 FAIL, 0 SKIP.

The verifier exits non-zero when a real FAIL exists. Missing Git-ignored data produce explicit SKIP results instead of a false pass or an unrelated CI failure.

## Scoreboard

| check | title | status | justification |
|---|---|---|---|
| 1 | Structure and expected shapes | PASS | Every available stage was loaded, profiled, and compared with its configured expected shape. |
| 2 | Missing values and duplicates | CAUTION | Expected removals and missing-value patterns are preserved; remaining predictor gaps require fold-local imputation. |
| 3 | Target validity and structural blanks | PASS | All observed targets are percentages in [0, 100], and Paper 18 retains exactly one measured target per row. |
| 4 | Leakage controls | CAUTION | Row/group separation and fold-local preprocessing are proven, but exact feature duplicates across groups remain a generalization caution. |
| 5 | Outlier review | CAUTION | 1255 values are flagged by the 1.5×IQR rule and retained for source review. |
| 6 | Cross-dataset consistency and distribution shift | CAUTION | 14 pairwise Kolmogorov–Smirnov tests are significant at p < 0.05; pooled random splits would mix source-specific regimes and overstate generalization. |
| 7 | Correlation analysis | CAUTION | The largest absolute feature-target correlation difference is 0.498; the papers should remain separate for primary modeling. |
| 8 | Train/test split validation | PASS | Saved splits have zero row and group overlap; target and group-size differences remain visible for interpretation. |
| 9 | Reproducibility and provenance | FAIL | Real source-hash and filename mismatches are retained as FAIL results; the verifier does not rewrite evidence files. |
| 10 | Preprocessing-step proof | PASS | Median imputation, StandardScaler, most-frequent categorical imputation, one-hot encoding, and target scaling are fitted on the training fold only. |
| 11 | Model evidence | CAUTION | Saved grouped predictions support model diagnostics, but results remain exploratory and do not meet the 95% within-±10 aspiration. |

## Dataset relationship

Paper 01 is reshaped from four recovery columns to one observation per metal. Paper 18 and reagent observations are already long-form. The compatible rows are acid-matched and concatenated; they are not joined on a universal experimental key.

![Dataset lineage](plots/01_structure_and_lineage.png)

## Check 1: Structure and expected shapes

**PASS — Every available stage was loaded, profiled, and compared with its configured expected shape.**

- Loaded 9 configured data stages; 0 were missing.

### Configured dataset inventory

| dataset | path | expected | actual | status |
|---|---|---|---|---|
| paper01_raw | data/mini-project/Data_sets/02_Original_Datasets/Paper_01_Nogueira_2026_input_913pts.xlsx | 913 × 21 | 913 × 21 | PASS |
| paper01_cleaned | data/mini-project/Data_sets/04_Cleaned_Datasets/Paper_01_Nogueira_2026_Cleaned(1).csv | 908 × 33 | 908 × 33 | PASS |
| paper01_preprocessed | data/mini-project/Data_sets/07_Model_Ready/Paper_01_Nogueira_2026_Preprocessed.csv | 907 × 16 | 907 × 16 | PASS |
| paper18_raw | data/mini-project/Data_sets/02_Original_Datasets/Paper_18_Ren_2025_es5c08681_si_001.xlsx | 4356 × 19 | 4356 × 19 | PASS |
| paper18_cleaned | data/mini-project/Data_sets/04_Cleaned_Datasets/Paper_18_Ren_2025_Cleaned(1).csv | 4356 × 28 | 4356 × 28 | PASS |
| paper18_preprocessed | data/mini-project/Data_sets/07_Model_Ready/Paper_18_Ren_2025_Preprocessed.csv | 4315 × 17 | 4315 × 17 | PASS |
| reagent_prepared | artifacts/reagent-literature-regularized-v1/prepared_observations.csv | 106 × 13 | 106 × 13 | PASS |
| combined | data/reagent-matched-deduplicated-v1/shared_training_data.csv | 5224 × 13 | 5224 × 13 | PASS |
| paper18_older_zero_filled | data/mam-cleaned-training-v2/paper18.csv | 4315 × 17 | 4315 × 17 | PASS |

### Context-only tables

| paper | file | rows | columns | training_use |
|---|---|---|---|---|
| Paper 05 | data/mini-project/Data_sets/03_Extracted_Experimental_Tables/Paper_05_Vijayaraghavan_2026_Table_1_Descriptive_Statistics.csv | 8 | 6 | context only |
| Paper 11 | data/mini-project/Data_sets/03_Extracted_Experimental_Tables/Paper_11_Wagner_Wenz_2023_Table_1.csv | 2 | 3 | context only |
| Paper 11 | data/mini-project/Data_sets/03_Extracted_Experimental_Tables/Paper_11_Wagner_Wenz_2023_Table_10.csv | 57 | 5 | context only |
| Paper 11 | data/mini-project/Data_sets/03_Extracted_Experimental_Tables/Paper_11_Wagner_Wenz_2023_Table_2.csv | 37 | 2 | context only |
| Paper 11 | data/mini-project/Data_sets/03_Extracted_Experimental_Tables/Paper_11_Wagner_Wenz_2023_Table_3.csv | 15 | 5 | context only |
| Paper 11 | data/mini-project/Data_sets/03_Extracted_Experimental_Tables/Paper_11_Wagner_Wenz_2023_Table_4.csv | 43 | 7 | context only |
| Paper 11 | data/mini-project/Data_sets/03_Extracted_Experimental_Tables/Paper_11_Wagner_Wenz_2023_Table_5.csv | 5 | 10 | context only |
| Paper 11 | data/mini-project/Data_sets/03_Extracted_Experimental_Tables/Paper_11_Wagner_Wenz_2023_Table_6.csv | 169 | 3 | context only |
| Paper 11 | data/mini-project/Data_sets/03_Extracted_Experimental_Tables/Paper_11_Wagner_Wenz_2023_Table_7.csv | 139 | 6 | context only |
| Paper 11 | data/mini-project/Data_sets/03_Extracted_Experimental_Tables/Paper_11_Wagner_Wenz_2023_Table_8.csv | 68 | 5 | context only |
| Paper 11 | data/mini-project/Data_sets/03_Extracted_Experimental_Tables/Paper_11_Wagner_Wenz_2023_Table_9.csv | 58 | 3 | context only |
| Paper 19 | data/mini-project/Data_sets/03_Extracted_Experimental_Tables/Paper_19_Valizadeh_2024_Table_1.csv | 15 | 4 | context only |
| Paper 19 | data/mini-project/Data_sets/03_Extracted_Experimental_Tables/Paper_19_Valizadeh_2024_Table_2.csv | 7 | 4 | context only |
| Paper 19 | data/mini-project/Data_sets/03_Extracted_Experimental_Tables/Paper_19_Valizadeh_2024_Table_3.csv | 5 | 4 | context only |
| Paper 19 | data/mini-project/Data_sets/03_Extracted_Experimental_Tables/Paper_19_Valizadeh_2024_Table_4.csv | 5 | 5 | context only |

### Dataset profiles

<details>
<summary>paper01_raw: shape, dtypes, head, and describe</summary>

Shape: `913 × 21`; missing cells: `1944`; exact duplicate rows: `6`.

#### Dtypes

| column | dtype |
|---|---|
| inputNi | float64 |
| inputMn | float64 |
| inputCo | float64 |
| temp | float64 |
| pKa1 | float64 |
| pKa2 | float64 |
| pKa3 | float64 |
| SMILES | str |
| nProtons | int64 |
| acidC | float64 |
| H2O2_conc | float64 |
| solidToLiquid | float64 |
| time | float64 |
| sLi | float64 |
| sNi | float64 |
| sMn | float64 |
| sCo | float64 |
| xLi | float64 |
| xNi | float64 |
| xMn | float64 |
| xCo | float64 |

#### Head (first three rows)

| inputNi | inputMn | inputCo | temp | pKa1 | pKa2 | pKa3 | SMILES | nProtons | acidC | H2O2_conc | solidToLiquid | time | sLi | sNi | sMn | sCo | xLi | xNi | xMn | xCo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.3333 | 0.3333 | 0.3333 | 40 | -8 |  |  | Cl | 1 | 2.1 | 0 | 50 | 0 | 83.5 | 66.8 | 73.9 | 52.9 | 0 | 0 | 0 | 0 |
| 0.3333 | 0.3333 | 0.3333 | 40 | -8 |  |  | Cl | 1 | 2.1 | 0 | 50 | 2 | 83.5 | 66.8 | 73.9 | 52.9 | 0.555523 | 0.35052 | 0.255046 | 0.276596 |
| 0.3333 | 0.3333 | 0.3333 | 40 | -8 |  |  | Cl | 1 | 2.1 | 0 | 50 | 5 | 83.5 | 66.8 | 73.9 | 52.9 | 0.585334 | 0.392732 | 0.27774 | 0.30326 |

#### Numeric describe

| column | count | mean | std | min | 25% | 50% | 75% | max |
|---|---|---|---|---|---|---|---|---|
| inputNi | 913 | 0.363686 | 0.241627 | 0 | 0.3 | 0.3333 | 0.5 | 0.9 |
| inputMn | 913 | 0.251706 | 0.26523 | 0 | 0.1 | 0.3 | 0.3333 | 2 |
| inputCo | 913 | 0.402096 | 0.285197 | 0 | 0.2 | 0.3333 | 0.4 | 1 |
| temp | 913 | 58.5088 | 20.103 | 20 | 50 | 60 | 75 | 95 |
| pKa1 | 913 | -2.88775 | 4.78101 | -8 | -8 | -3 | 3.13 | 4.756 |
| pKa2 | 329 | 3.48571 | 3.07392 | 1.99 | 1.99 | 1.99 | 3.81 | 11.7 |
| pKa3 | 24 | 6.4 | 9.07281e-16 | 6.4 | 6.4 | 6.4 | 6.4 | 6.4 |
| nProtons | 913 | 1.38664 | 0.538554 | 1 | 1 | 1 | 2 | 3 |
| acidC | 913 | 2.43791 | 1.5926 | 0.05 | 1 | 2 | 4 | 8 |
| H2O2_conc | 913 | 0.707821 | 2.14021 | 0 | 0 | 0 | 0 | 21 |
| solidToLiquid | 913 | 39.5903 | 34.7142 | 2 | 20 | 25 | 50 | 333.333 |
| time | 913 | 141.612 | 420.981 | 0 | 20 | 60 | 120 | 4320 |
| sLi | 808 | 59.5184 | 23.5009 | 8 | 34.8 | 70.1 | 83.5 | 83.5 |
| sNi | 783 | 53.8617 | 23.8454 | 0.0012 | 44.4 | 66.8 | 66.8 | 94.2 |
| sMn | 783 | 71.2515 | 28.4997 | 0.028 | 62.9 | 73.9 | 73.9 | 139 |
| sCo | 807 | 45.7868 | 22.3386 | 2.697e-09 | 36.1 | 52.9 | 52.9 | 97.4 |
| xLi | 913 | 0.776924 | 0.229213 | 0 | 0.681463 | 0.8415 | 0.96 | 1 |
| xNi | 913 | 0.642445 | 0.318207 | 0 | 0.372093 | 0.656848 | 0.991697 | 1 |
| xMn | 913 | 0.582731 | 0.341995 | 0 | 0.2946 | 0.551786 | 0.96942 | 1 |
| xCo | 913 | 0.574678 | 0.302831 | 0 | 0.340698 | 0.52 | 0.884146 | 1 |

</details>

<details>
<summary>paper01_cleaned: shape, dtypes, head, and describe</summary>

Shape: `908 × 33`; missing cells: `471`; exact duplicate rows: `0`.

#### Dtypes

| column | dtype |
|---|---|
| inputNi | float64 |
| inputMn | float64 |
| inputCo | float64 |
| temp | float64 |
| pKa1 | float64 |
| nProtons | int64 |
| acidC | float64 |
| H2O2_conc | float64 |
| solidToLiquid | float64 |
| time | float64 |
| sLi | float64 |
| sNi | float64 |
| sMn | float64 |
| sCo | float64 |
| xLi | float64 |
| xNi | float64 |
| xMn | float64 |
| xCo | float64 |
| source_paper_id | str |
| doi | str |
| battery_chemistry | str |
| leachant_category | str |
| acid_name | str |
| temperature_C | float64 |
| temperature_K | float64 |
| acid_concentration_mol_L | float64 |
| h2o2_concentration_vol_pct | float64 |
| solid_to_liquid_ratio_g_L | float64 |
| reaction_time_min | float64 |
| recovery_Li_pct | float64 |
| recovery_Ni_pct | float64 |
| recovery_Mn_pct | float64 |
| recovery_Co_pct | float64 |

#### Head (first three rows)

| inputNi | inputMn | inputCo | temp | pKa1 | nProtons | acidC | H2O2_conc | solidToLiquid | time | sLi | sNi | sMn | sCo | xLi | xNi | xMn | xCo | source_paper_id | doi | battery_chemistry | leachant_category | acid_name | temperature_C | temperature_K | acid_concentration_mol_L | h2o2_concentration_vol_pct | solid_to_liquid_ratio_g_L | reaction_time_min | recovery_Li_pct | recovery_Ni_pct | recovery_Mn_pct | recovery_Co_pct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.3333 | 0.3333 | 0.3333 | 40 | -8 | 1 | 2.1 | 0 | 50 | 0 | 83.5 | 66.8 | 73.9 | 52.9 | 0.3092 | 0.5181 | 0.4646 | 0.2304 | Paper_01_Nogueira_2026 | 10.1039/D5GC04752H | NMC | Mineral_Acid | Hydrochloric_acid | 40 | 313.15 | 2.1 | 0 | 50 | 0 | 30.92 | 51.81 | 46.46 | 23.04 |
| 0.3333 | 0.3333 | 0.3333 | 40 | -8 | 1 | 2.1 | 0 | 50 | 2 | 83.5 | 66.8 | 73.9 | 52.9 | 0.3834 | 0.5647 | 0.4017 | 0.2445 | Paper_01_Nogueira_2026 | 10.1039/D5GC04752H | NMC | Mineral_Acid | Hydrochloric_acid | 40 | 313.15 | 2.1 | 0 | 50 | 2 | 38.34 | 56.47 | 40.17 | 24.45 |
| 0.3333 | 0.3333 | 0.3333 | 40 | -8 | 1 | 2.1 | 0 | 50 | 5 | 83.5 | 66.8 | 73.9 | 52.9 | 0.4715 | 0.5062 | 0.4049 | 0.2894 | Paper_01_Nogueira_2026 | 10.1039/D5GC04752H | NMC | Mineral_Acid | Hydrochloric_acid | 40 | 313.15 | 2.1 | 0 | 50 | 5 | 47.15 | 50.62 | 40.49 | 28.94 |

#### Numeric describe

| column | count | mean | std | min | 25% | 50% | 75% | max |
|---|---|---|---|---|---|---|---|---|
| inputNi | 908 | 0.36411 | 0.241346 | 0 | 0.3 | 0.3333 | 0.5 | 0.9 |
| inputMn | 908 | 0.252285 | 0.265724 | 0 | 0.1 | 0.3 | 0.3333 | 2 |
| inputCo | 908 | 0.40119 | 0.284762 | 0 | 0.2 | 0.3333 | 0.33333 | 1 |
| temp | 908 | 58.5502 | 20.1089 | 20 | 50 | 60 | 75 | 95 |
| pKa1 | 908 | -2.878 | 4.78786 | -8 | -8 | -3 | 3.13 | 4.756 |
| nProtons | 908 | 1.38656 | 0.538809 | 1 | 1 | 1 | 2 | 3 |
| acidC | 908 | 2.43536 | 1.59429 | 0.05 | 1 | 2 | 4 | 8 |
| H2O2_conc | 908 | 0.709516 | 2.14567 | 0 | 0 | 0 | 0 | 21 |
| solidToLiquid | 908 | 39.6349 | 34.7864 | 2 | 20 | 25 | 50 | 333.333 |
| time | 908 | 140.74 | 421.57 | 0 | 20 | 60 | 120 | 4320 |
| sLi | 803 | 59.5071 | 23.5083 | 8 | 34.8 | 70.1 | 83.5 | 83.5 |
| sNi | 778 | 53.8009 | 23.8642 | 0.0012 | 44.4 | 66.8 | 66.8 | 94.2 |
| sMn | 778 | 71.1791 | 28.4842 | 0.028 | 62.9 | 73.9 | 73.9 | 139 |
| sCo | 802 | 45.7289 | 22.3257 | 2.697e-09 | 36.1 | 52.9 | 52.9 | 97.4 |
| xLi | 908 | 0.711448 | 0.187959 | 0.3018 | 0.57705 | 0.71005 | 0.886825 | 1 |
| xNi | 908 | 0.596424 | 0.108261 | 0.3096 | 0.516 | 0.60435 | 0.6803 | 0.8717 |
| xMn | 908 | 0.48502 | 0.0660814 | 0.2521 | 0.43855 | 0.48355 | 0.5293 | 0.7269 |
| xCo | 908 | 0.571287 | 0.18783 | 0.1648 | 0.439575 | 0.56485 | 0.7432 | 0.9149 |
| temperature_C | 908 | 58.5502 | 20.1089 | 20 | 50 | 60 | 75 | 95 |
| temperature_K | 908 | 331.7 | 20.1089 | 293.15 | 323.15 | 333.15 | 348.15 | 368.15 |
| acid_concentration_mol_L | 908 | 2.43536 | 1.59429 | 0.05 | 1 | 2 | 4 | 8 |
| h2o2_concentration_vol_pct | 908 | 0.709516 | 2.14567 | 0 | 0 | 0 | 0 | 21 |
| solid_to_liquid_ratio_g_L | 908 | 39.6349 | 34.7864 | 2 | 20 | 25 | 50 | 333.333 |
| reaction_time_min | 908 | 140.74 | 421.57 | 0 | 20 | 60 | 120 | 4320 |
| recovery_Li_pct | 908 | 71.1448 | 18.7959 | 30.18 | 57.705 | 71.005 | 88.6825 | 100 |
| recovery_Ni_pct | 908 | 59.6424 | 10.8261 | 30.96 | 51.6 | 60.435 | 68.03 | 87.17 |
| recovery_Mn_pct | 908 | 48.502 | 6.60814 | 25.21 | 43.855 | 48.355 | 52.93 | 72.69 |
| recovery_Co_pct | 908 | 57.1287 | 18.783 | 16.48 | 43.9575 | 56.485 | 74.32 | 91.49 |

</details>

<details>
<summary>paper01_preprocessed: shape, dtypes, head, and describe</summary>

Shape: `907 × 16`; missing cells: `0`; exact duplicate rows: `0`.

#### Dtypes

| column | dtype |
|---|---|
| source_paper_id | str |
| source_row_index | int64 |
| experiment_group | int64 |
| temperature_C | float64 |
| reaction_time_min | float64 |
| acid_concentration_mol_L | float64 |
| h2o2_concentration_vol_pct | float64 |
| solid_to_liquid_ratio_g_L | float64 |
| acid_name | str |
| inputNi | float64 |
| inputMn | float64 |
| inputCo | float64 |
| recovery_Li_pct | float64 |
| recovery_Co_pct | float64 |
| recovery_Ni_pct | float64 |
| recovery_Mn_pct | float64 |

#### Head (first three rows)

| source_paper_id | source_row_index | experiment_group | temperature_C | reaction_time_min | acid_concentration_mol_L | h2o2_concentration_vol_pct | solid_to_liquid_ratio_g_L | acid_name | inputNi | inputMn | inputCo | recovery_Li_pct | recovery_Co_pct | recovery_Ni_pct | recovery_Mn_pct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Paper_01_Nogueira_2026 | 0 | 16 | 40 | 0 | 2.1 | 0 | 50 | Hydrochloric_acid | 0.3333 | 0.3333 | 0.3333 | 0 | 0 | 0 | 0 |
| Paper_01_Nogueira_2026 | 1 | 16 | 40 | 2 | 2.1 | 0 | 50 | Hydrochloric_acid | 0.3333 | 0.3333 | 0.3333 | 55.5523 | 27.6596 | 35.052 | 25.5046 |
| Paper_01_Nogueira_2026 | 2 | 16 | 40 | 5 | 2.1 | 0 | 50 | Hydrochloric_acid | 0.3333 | 0.3333 | 0.3333 | 58.5334 | 30.326 | 39.2732 | 27.774 |

#### Numeric describe

| column | count | mean | std | min | 25% | 50% | 75% | max |
|---|---|---|---|---|---|---|---|---|
| source_row_index | 907 | 456.034 | 263.683 | 0 | 228.5 | 457 | 683.5 | 912 |
| experiment_group | 907 | 16.6736 | 7.20125 | 0 | 13 | 18 | 22 | 28 |
| temperature_C | 907 | 58.5376 | 20.1164 | 20 | 50 | 60 | 75 | 95 |
| reaction_time_min | 907 | 137.72 | 411.857 | 0 | 20 | 60 | 120 | 4320 |
| acid_concentration_mol_L | 907 | 2.43049 | 1.58838 | 0.05 | 1 | 2 | 4 | 8 |
| h2o2_concentration_vol_pct | 907 | 0.710298 | 2.14673 | 0 | 0 | 0 | 0 | 21 |
| solid_to_liquid_ratio_g_L | 907 | 39.6235 | 34.8039 | 2 | 20 | 25 | 50 | 333.333 |
| inputNi | 907 | 0.36396 | 0.241437 | 0 | 0.3 | 0.3333 | 0.5 | 0.9 |
| inputMn | 907 | 0.252232 | 0.265866 | 0 | 0.1 | 0.3 | 0.3333 | 2 |
| inputCo | 907 | 0.401412 | 0.284841 | 0 | 0.2 | 0.3333 | 0.33333 | 1 |
| recovery_Li_pct | 907 | 77.5449 | 22.9249 | 0 | 68.0439 | 84.0299 | 95.8246 | 100 |
| recovery_Co_pct | 907 | 57.2328 | 30.2176 | 0 | 34.0349 | 51 | 87.82 | 100 |
| recovery_Ni_pct | 907 | 64.0543 | 31.8139 | 0 | 37.1806 | 65.3441 | 98.7844 | 100 |
| recovery_Mn_pct | 907 | 58.0489 | 34.171 | 0 | 29.0777 | 54.3934 | 96.5396 | 100 |

</details>

<details>
<summary>paper18_raw: shape, dtypes, head, and describe</summary>

Shape: `4356 × 19`; missing cells: `5054`; exact duplicate rows: `0`.

#### Dtypes

| column | dtype |
|---|---|
| Electron Affinity(kJ/mol) | float64 |
| Ionization Energy (kJ/mol) | float64 |
| Covalent Radius(pm) | int64 |
| Thermal Conductivity(W/mK) | float64 |
| Enthalpy of Fusion(kJ/mol) | float64 |
| Lithium content(%) | float64 |
| Cobalt content(%) | float64 |
| Manganese content(%) | float64 |
| Nickel content(%) | float64 |
| pKa | float64 |
| SMILES | str |
| Acid concentration(mol/L) | float64 |
| Hydrogen peroxide concentration(v%) | float64 |
| Time(min) | float64 |
| Temperature(K) | float64 |
| Pulp density(g/L) | float64 |
| Metal leaching rate(%) | float64 |
| Groups | float64 |
| References | str |

#### Head (first three rows)

| Electron Affinity(kJ/mol) | Ionization Energy (kJ/mol) | Covalent Radius(pm) | Thermal Conductivity(W/mK) | Enthalpy of Fusion(kJ/mol) | Lithium content(%) | Cobalt content(%) | Manganese content(%) | Nickel content(%) | pKa | SMILES | Acid concentration(mol/L) | Hydrogen peroxide concentration(v%) | Time(min) | Temperature(K) | Pulp density(g/L) | Metal leaching rate(%) | Groups | References |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 59.6 | 520.2 | 134 | 85 | 3 | 7.073 | 11.98 | 17.38 | 11.85 | 2.79 | C(C(=O)O)C(CC(=O)O)(C(=O)O)O | 0.3 |  | 40 | 363.15 | 20 | 100 |  | Zhuang, L.; Sun, C.; Zhou, T.; Li, H.; Dai, A. Recovery of Valuable Metals from LiNi0.5Co0.2Mn0.3O2 Cathode Materials of Spent Li-Ion Batteries Using Mild Mixed Acid as Leachant. Waste Manag. 2019, 85, 175–185. https://doi.org/10.1016/j.wasman.2018.12.034. |
| 59.6 | 520.2 | 134 | 85 | 3 | 7.073 | 11.98 | 17.38 | 11.85 | 2.79 | C(C(=O)O)C(CC(=O)O)(C(=O)O)O | 0.35 |  | 40 | 363.15 | 20 | 99.9452 | 1 |  |
| 59.6 | 520.2 | 134 | 85 | 3 | 7.073 | 11.98 | 17.38 | 11.85 | 2.79 | C(C(=O)O)C(CC(=O)O)(C(=O)O)O | 0.25 |  | 40 | 363.15 | 20 | 97.9198 | 1 |  |

#### Numeric describe

| column | count | mean | std | min | 25% | 50% | 75% | max |
|---|---|---|---|---|---|---|---|---|
| Electron Affinity(kJ/mol) | 4356 | 58.825 | 39.7296 | 0 | 44.7 | 61.65 | 75.775 | 112 |
| Ionization Energy (kJ/mol) | 4356 | 683.75 | 95.6609 | 520.2 | 668.025 | 727.2 | 742.925 | 760.4 |
| Covalent Radius(pm) | 4356 | 130 | 6.96499 | 121 | 124.75 | 130 | 135.25 | 139 |
| Thermal Conductivity(W/mK) | 4356 | 70.95 | 36.8527 | 7.8 | 65.7 | 88 | 93.25 | 100 |
| Enthalpy of Fusion(kJ/mol) | 4356 | 119.35 | 188.099 | 3 | 10.65 | 14.7 | 123.4 | 445 |
| Lithium content(%) | 4216 | 5.75388 | 1.57426 | 1.7 | 6.05 | 6.15 | 6.56 | 9.34 |
| Cobalt content(%) | 4216 | 19.3168 | 7.37469 | 5.04 | 17.68 | 18.65 | 20.26 | 35.52 |
| Manganese content(%) | 4216 | 16.174 | 5.93845 | 2.1 | 14.93 | 17.57 | 17.57 | 32.99 |
| Nickel content(%) | 4216 | 18.475 | 7.56011 | 1.21 | 14.85 | 18.32 | 19.87 | 48.19 |
| pKa | 4356 | 3.44454 | 1.38746 | 0.26 | 2.79 | 3.77 | 4.75 | 4.75 |
| Acid concentration(mol/L) | 4356 | 2.3724 | 1.49086 | 0 | 1.5 | 2 | 3 | 8 |
| Hydrogen peroxide concentration(v%) | 4240 | 2.45737 | 2.93697 | 0 | 0 | 1.5 | 4 | 20 |
| Time(min) | 4356 | 54.3498 | 55.6023 | 1.67876 | 20 | 40 | 60 | 300 |
| Temperature(K) | 4356 | 336.226 | 16.2838 | 288.15 | 323.15 | 333.15 | 348.15 | 368.15 |
| Pulp density(g/L) | 4356 | 38.6006 | 18.4566 | 5 | 20 | 40 | 50 | 109.858 |
| Metal leaching rate(%) | 4315 | 59.3091 | 31.6812 | 0.13 | 30.8841 | 63.3847 | 91.0429 | 100 |
| Groups | 4355 | 73.8723 | 42.1921 | 1 | 36 | 74 | 105 | 150 |

</details>

<details>
<summary>paper18_cleaned: shape, dtypes, head, and describe</summary>

Shape: `4356 × 28`; missing cells: `9273`; exact duplicate rows: `0`.

#### Dtypes

| column | dtype |
|---|---|
| Lithium content(%) | float64 |
| Cobalt content(%) | float64 |
| Manganese content(%) | float64 |
| Nickel content(%) | float64 |
| pKa | float64 |
| SMILES | float64 |
| Acid concentration(mol/L) | float64 |
| Hydrogen peroxide concentration(v%) | float64 |
| Time(min) | float64 |
| Temperature(K) | float64 |
| Pulp density(g/L) | float64 |
| Metal leaching rate(%) | float64 |
| Groups | float64 |
| source_paper_id | str |
| doi | str |
| battery_chemistry | str |
| leachant_category | str |
| acid_name | str |
| canonical_smiles | float64 |
| target_metal | str |
| temperature_K | float64 |
| temperature_C | int64 |
| acid_concentration_mol_L | float64 |
| h2o2_concentration_vol_pct | float64 |
| solid_to_liquid_ratio_g_L | float64 |
| reaction_time_min | float64 |
| metal_recovery_pct | float64 |
| metal_recovery_fraction | float64 |

#### Head (first three rows)

| Lithium content(%) | Cobalt content(%) | Manganese content(%) | Nickel content(%) | pKa | SMILES | Acid concentration(mol/L) | Hydrogen peroxide concentration(v%) | Time(min) | Temperature(K) | Pulp density(g/L) | Metal leaching rate(%) | Groups | source_paper_id | doi | battery_chemistry | leachant_category | acid_name | canonical_smiles | target_metal | temperature_K | temperature_C | acid_concentration_mol_L | h2o2_concentration_vol_pct | solid_to_liquid_ratio_g_L | reaction_time_min | metal_recovery_pct | metal_recovery_fraction |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 7.073 | 11.98 | 17.38 | 11.85 | 2.79 |  | 0.3 | 0 | 40 | 363.15 | 20 | 67.52 |  | Paper_18_Ren_2025 | 10.1021/acs.est.5c08681 | NMC_Ternary | Organic_Acid | Citric_acid |  | Li | 363.15 | 90 | 0.3 | 0 | 20 | 40 | 67.52 | 0.6752 |
| 7.073 | 11.98 | 17.38 | 11.85 | 2.79 |  | 0.35 | 0 | 40 | 363.15 | 20 | 68.16 | 1 | Paper_18_Ren_2025 | 10.1021/acs.est.5c08681 | NMC_Ternary | Organic_Acid | Citric_acid |  | Li | 363.15 | 90 | 0.35 | 0 | 20 | 40 | 68.16 | 0.6816 |
| 7.073 | 11.98 | 17.38 | 11.85 | 2.79 |  | 0.25 | 0 | 40 | 363.15 | 20 | 79.56 | 1 | Paper_18_Ren_2025 | 10.1021/acs.est.5c08681 | NMC_Ternary | Organic_Acid | Citric_acid |  | Li | 363.15 | 90 | 0.25 | 0 | 20 | 40 | 79.56 | 0.7956 |

#### Numeric describe

| column | count | mean | std | min | 25% | 50% | 75% | max |
|---|---|---|---|---|---|---|---|---|
| Lithium content(%) | 4216 | 5.75388 | 1.57426 | 1.7 | 6.05 | 6.15 | 6.56 | 9.34 |
| Cobalt content(%) | 4216 | 19.3168 | 7.37469 | 5.04 | 17.68 | 18.65 | 20.26 | 35.52 |
| Manganese content(%) | 4216 | 16.174 | 5.93845 | 2.1 | 14.93 | 17.57 | 17.57 | 32.99 |
| Nickel content(%) | 4216 | 18.475 | 7.56011 | 1.21 | 14.85 | 18.32 | 19.87 | 48.19 |
| pKa | 4356 | 3.44454 | 1.38746 | 0.26 | 2.79 | 3.77 | 4.75 | 4.75 |
| SMILES | 0 |  |  |  |  |  |  |  |
| Acid concentration(mol/L) | 4356 | 2.3724 | 1.49086 | 0 | 1.5 | 2 | 3 | 8 |
| Hydrogen peroxide concentration(v%) | 4356 | 2.39193 | 2.92448 | 0 | 0 | 1.5 | 4 | 20 |
| Time(min) | 4356 | 54.3498 | 55.6023 | 1.67876 | 20 | 40 | 60 | 300 |
| Temperature(K) | 4356 | 336.226 | 16.2838 | 288.15 | 323.15 | 333.15 | 348.15 | 368.15 |
| Pulp density(g/L) | 4356 | 38.6006 | 18.4566 | 5 | 20 | 40 | 50 | 109.858 |
| Metal leaching rate(%) | 4356 | 63.2974 | 13.8241 | 24.79 | 52.6875 | 63.915 | 72.5625 | 100 |
| Groups | 4355 | 73.8723 | 42.1921 | 1 | 36 | 74 | 105 | 150 |
| canonical_smiles | 0 |  |  |  |  |  |  |  |
| temperature_K | 4356 | 336.226 | 16.2838 | 288.15 | 323.15 | 333.15 | 348.15 | 368.15 |
| temperature_C | 4356 | 63.0762 | 16.2838 | 15 | 50 | 60 | 75 | 95 |
| acid_concentration_mol_L | 4356 | 2.3724 | 1.49086 | 0 | 1.5 | 2 | 3 | 8 |
| h2o2_concentration_vol_pct | 4356 | 2.39193 | 2.92448 | 0 | 0 | 1.5 | 4 | 20 |
| solid_to_liquid_ratio_g_L | 4356 | 38.6006 | 18.4566 | 5 | 20 | 40 | 50 | 109.858 |
| reaction_time_min | 4356 | 54.3498 | 55.6023 | 1.67876 | 20 | 40 | 60 | 300 |
| metal_recovery_pct | 4356 | 63.2974 | 13.8241 | 24.79 | 52.6875 | 63.915 | 72.5625 | 100 |
| metal_recovery_fraction | 4356 | 0.632974 | 0.138241 | 0.2479 | 0.526875 | 0.63915 | 0.725625 | 1 |

</details>

<details>
<summary>paper18_preprocessed: shape, dtypes, head, and describe</summary>

Shape: `4315 × 17`; missing cells: `13621`; exact duplicate rows: `0`.

#### Dtypes

| column | dtype |
|---|---|
| source_paper_id | str |
| source_row_index | int64 |
| experiment_group | int64 |
| temperature_C | int64 |
| reaction_time_min | float64 |
| acid_concentration_mol_L | float64 |
| h2o2_concentration_vol_pct | float64 |
| solid_to_liquid_ratio_g_L | float64 |
| acid_name | str |
| Lithium content(%) | float64 |
| Cobalt content(%) | float64 |
| Nickel content(%) | float64 |
| Manganese content(%) | float64 |
| recovery_Li_pct | float64 |
| recovery_Co_pct | float64 |
| recovery_Ni_pct | float64 |
| recovery_Mn_pct | float64 |

#### Head (first three rows)

| source_paper_id | source_row_index | experiment_group | temperature_C | reaction_time_min | acid_concentration_mol_L | h2o2_concentration_vol_pct | solid_to_liquid_ratio_g_L | acid_name | Lithium content(%) | Cobalt content(%) | Nickel content(%) | Manganese content(%) | recovery_Li_pct | recovery_Co_pct | recovery_Ni_pct | recovery_Mn_pct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Paper_18_Ren_2025 | 0 | 19 | 90 | 40 | 0.3 |  | 20 | Citric_acid | 7.073 | 11.98 | 11.85 | 17.38 | 100 |  |  |  |
| Paper_18_Ren_2025 | 1 | 19 | 90 | 40 | 0.35 |  | 20 | Citric_acid | 7.073 | 11.98 | 11.85 | 17.38 | 99.9452 |  |  |  |
| Paper_18_Ren_2025 | 2 | 19 | 90 | 40 | 0.25 |  | 20 | Citric_acid | 7.073 | 11.98 | 11.85 | 17.38 | 97.9198 |  |  |  |

#### Numeric describe

| column | count | mean | std | min | 25% | 50% | 75% | max |
|---|---|---|---|---|---|---|---|---|
| source_row_index | 4315 | 2194.85 | 1250.83 | 0 | 1119.5 | 2198 | 3276.5 | 4355 |
| experiment_group | 4315 | 11.7344 | 5.32843 | 0 | 9 | 12 | 15 | 23 |
| temperature_C | 4315 | 63.0591 | 16.3145 | 15 | 50 | 60 | 75 | 95 |
| reaction_time_min | 4315 | 53.7131 | 54.3095 | 1.67876 | 20 | 40 | 60 | 300 |
| acid_concentration_mol_L | 4315 | 2.37593 | 1.49749 | 0 | 1.5 | 2 | 3 | 8 |
| h2o2_concentration_vol_pct | 4199 | 2.44231 | 2.9473 | 0 | 0 | 1.5 | 4 | 20 |
| solid_to_liquid_ratio_g_L | 4315 | 38.8058 | 18.423 | 5 | 20 | 40 | 50 | 109.858 |
| Lithium content(%) | 4175 | 5.74871 | 1.5811 | 1.7 | 6.05 | 6.15 | 6.56 | 9.34 |
| Cobalt content(%) | 4175 | 19.1577 | 7.23299 | 5.04 | 17.68 | 18.65 | 20.26 | 35.52 |
| Nickel content(%) | 4175 | 18.5401 | 7.56844 | 1.21 | 14.85 | 18.32 | 19.87 | 48.19 |
| Manganese content(%) | 4175 | 16.2528 | 5.91379 | 2.1 | 14.93 | 17.57 | 17.57 | 32.99 |
| recovery_Li_pct | 1077 | 69.5005 | 26.9548 | 5.86748 | 48.8744 | 75.7313 | 95.0985 | 100 |
| recovery_Co_pct | 1078 | 54.0228 | 32.5039 | 0.23 | 21.5888 | 50.5209 | 88.1668 | 100 |
| recovery_Ni_pct | 1080 | 55.0547 | 33.8255 | 0.13 | 18.9202 | 56.4605 | 90.102 | 100 |
| recovery_Mn_pct | 1080 | 58.6768 | 30.6525 | 1.25268 | 32.6688 | 61.0156 | 89.6062 | 100 |

</details>

<details>
<summary>reagent_prepared: shape, dtypes, head, and describe</summary>

Shape: `106 × 13`; missing cells: `118`; exact duplicate rows: `0`.

#### Dtypes

| column | dtype |
|---|---|
| record_id | str |
| reference | str |
| study_group | str |
| metal | str |
| reported_efficiency_pct | float64 |
| acid_concentration_mol_L | float64 |
| temperature_C | float64 |
| reaction_time_min | int64 |
| solid_to_liquid_ratio_g_L | float64 |
| h2o2_concentration_vol_pct | float64 |
| reagent_system | str |
| reductant_or_pretreatment | str |
| feed_description | str |

#### Head (first three rows)

| record_id | reference | study_group | metal | reported_efficiency_pct | acid_concentration_mol_L | temperature_C | reaction_time_min | solid_to_liquid_ratio_g_L | h2o2_concentration_vol_pct | reagent_system | reductant_or_pretreatment | feed_description |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| REAG-01 | Abdollahi Darestani et al. (2026) | Abdollahi Darestani et al. (2026) | Li | 99.96 | 1.7 | 75 | 150 | 20 | 3 | HCl | H₂O₂ | Unspecified |
| REAG-01 | Abdollahi Darestani et al. (2026) | Abdollahi Darestani et al. (2026) | Co | 97.6 | 1.7 | 75 | 150 | 20 | 3 | HCl | H₂O₂ | Unspecified |
| REAG-01 | Abdollahi Darestani et al. (2026) | Abdollahi Darestani et al. (2026) | Ni | 95.84 | 1.7 | 75 | 150 | 20 | 3 | HCl | H₂O₂ | Unspecified |

#### Numeric describe

| column | count | mean | std | min | 25% | 50% | 75% | max |
|---|---|---|---|---|---|---|---|---|
| reported_efficiency_pct | 106 | 94.237 | 8.40847 | 50.2 | 93.55 | 97 | 99.1 | 100 |
| acid_concentration_mol_L | 98 | 2.46684 | 1.36633 | 0.3 | 1 | 2 | 4 | 6.5 |
| temperature_C | 103 | 74.0291 | 18.0693 | 25 | 60 | 80 | 90 | 95 |
| reaction_time_min | 106 | 199.623 | 302.5 | 10 | 60 | 120 | 180 | 1440 |
| solid_to_liquid_ratio_g_L | 53 | 51.9434 | 34.7958 | 8 | 20 | 50 | 100 | 100 |
| h2o2_concentration_vol_pct | 52 | 6.15577 | 5.46864 | 1 | 2.75 | 5 | 6.5 | 30 |

</details>

<details>
<summary>combined: shape, dtypes, head, and describe</summary>

Shape: `5224 × 13`; missing cells: `3092`; exact duplicate rows: `0`.

#### Dtypes

| column | dtype |
|---|---|
| record | str |
| reference | str |
| group | str |
| metal | str |
| target_pct | float64 |
| temperature_C | float64 |
| reaction_time_min | float64 |
| acid_concentration_mol_L | float64 |
| solid_to_liquid_ratio_g_L | float64 |
| acid_name | str |
| source | str |
| acid_as_reported | str |
| eligibility | str |

#### Head (first three rows)

| record | reference | group | metal | target_pct | temperature_C | reaction_time_min | acid_concentration_mol_L | solid_to_liquid_ratio_g_L | acid_name | source | acid_as_reported | eligibility |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 |  | p01-proxy:17 | Li | 0 | 40 | 0 | 2.1 | 50 | hydrochloric acid | Paper 01 | Hydrochloric_acid | eligible |
| 1 |  | p01-proxy:17 | Li | 55.5523 | 40 | 2 | 2.1 | 50 | hydrochloric acid | Paper 01 | Hydrochloric_acid | eligible |
| 2 |  | p01-proxy:17 | Li | 58.5334 | 40 | 5 | 2.1 | 50 | hydrochloric acid | Paper 01 | Hydrochloric_acid | eligible |

#### Numeric describe

| column | count | mean | std | min | 25% | 50% | 75% | max |
|---|---|---|---|---|---|---|---|---|
| target_pct | 5224 | 56.1029 | 31.5367 | 0 | 29.8187 | 53.2525 | 88.2464 | 100 |
| temperature_C | 5221 | 58.0079 | 17.5982 | 20 | 50 | 60 | 70 | 95 |
| reaction_time_min | 5224 | 75.1291 | 114.033 | 0 | 15 | 45 | 60.114 | 1080 |
| acid_concentration_mol_L | 5222 | 2.81163 | 1.54825 | 0.1 | 2 | 2.00189 | 4 | 8 |
| solid_to_liquid_ratio_g_L | 5177 | 43.0128 | 30.2107 | 2 | 20 | 40 | 50 | 333.333 |

</details>

<details>
<summary>paper18_older_zero_filled: shape, dtypes, head, and describe</summary>

Shape: `4315 × 17`; missing cells: `13505`; exact duplicate rows: `0`.

#### Dtypes

| column | dtype |
|---|---|
| source_paper_id | str |
| source_row_index | int64 |
| experiment_group | int64 |
| temperature_C | int64 |
| reaction_time_min | float64 |
| acid_concentration_mol_L | float64 |
| h2o2_concentration_vol_pct | float64 |
| solid_to_liquid_ratio_g_L | float64 |
| acid_name | str |
| Lithium content(%) | float64 |
| Cobalt content(%) | float64 |
| Nickel content(%) | float64 |
| Manganese content(%) | float64 |
| recovery_Li_pct | float64 |
| recovery_Co_pct | float64 |
| recovery_Ni_pct | float64 |
| recovery_Mn_pct | float64 |

#### Head (first three rows)

| source_paper_id | source_row_index | experiment_group | temperature_C | reaction_time_min | acid_concentration_mol_L | h2o2_concentration_vol_pct | solid_to_liquid_ratio_g_L | acid_name | Lithium content(%) | Cobalt content(%) | Nickel content(%) | Manganese content(%) | recovery_Li_pct | recovery_Co_pct | recovery_Ni_pct | recovery_Mn_pct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Paper_18_Ren_2025 | 0 | 19 | 90 | 40 | 0.3 | 0 | 20 | Citric_acid | 7.073 | 11.98 | 11.85 | 17.38 | 100 |  |  |  |
| Paper_18_Ren_2025 | 1 | 19 | 90 | 40 | 0.35 | 0 | 20 | Citric_acid | 7.073 | 11.98 | 11.85 | 17.38 | 99.9452 |  |  |  |
| Paper_18_Ren_2025 | 2 | 19 | 90 | 40 | 0.25 | 0 | 20 | Citric_acid | 7.073 | 11.98 | 11.85 | 17.38 | 97.9198 |  |  |  |

#### Numeric describe

| column | count | mean | std | min | 25% | 50% | 75% | max |
|---|---|---|---|---|---|---|---|---|
| source_row_index | 4315 | 2194.85 | 1250.83 | 0 | 1119.5 | 2198 | 3276.5 | 4355 |
| experiment_group | 4315 | 11.7344 | 5.32843 | 0 | 9 | 12 | 15 | 23 |
| temperature_C | 4315 | 63.0591 | 16.3145 | 15 | 50 | 60 | 75 | 95 |
| reaction_time_min | 4315 | 53.7131 | 54.3095 | 1.67876 | 20 | 40 | 60 | 300 |
| acid_concentration_mol_L | 4315 | 2.37593 | 1.49749 | 0 | 1.5 | 2 | 3 | 8 |
| h2o2_concentration_vol_pct | 4315 | 2.37665 | 2.93412 | 0 | 0 | 1.5 | 4 | 20 |
| solid_to_liquid_ratio_g_L | 4315 | 38.8058 | 18.423 | 5 | 20 | 40 | 50 | 109.858 |
| Lithium content(%) | 4175 | 5.74871 | 1.5811 | 1.7 | 6.05 | 6.15 | 6.56 | 9.34 |
| Cobalt content(%) | 4175 | 19.1577 | 7.23299 | 5.04 | 17.68 | 18.65 | 20.26 | 35.52 |
| Nickel content(%) | 4175 | 18.5401 | 7.56844 | 1.21 | 14.85 | 18.32 | 19.87 | 48.19 |
| Manganese content(%) | 4175 | 16.2528 | 5.91379 | 2.1 | 14.93 | 17.57 | 17.57 | 32.99 |
| recovery_Li_pct | 1077 | 69.5005 | 26.9548 | 5.86748 | 48.8744 | 75.7313 | 95.0985 | 100 |
| recovery_Co_pct | 1078 | 54.0228 | 32.5039 | 0.23 | 21.5888 | 50.5209 | 88.1668 | 100 |
| recovery_Ni_pct | 1080 | 55.0547 | 33.8255 | 0.13 | 18.9202 | 56.4605 | 90.102 | 100 |
| recovery_Mn_pct | 1080 | 58.6768 | 30.6525 | 1.25268 | 32.6688 | 61.0156 | 89.6062 | 100 |

</details>

![Structure and expected shapes](plots/01_structure_and_lineage.png)

*Paper 01 is melted to metal-level observations; all sources are concatenated after schema and acid matching.*

## Check 2: Missing values and duplicates

**CAUTION — Expected removals and missing-value patterns are preserved; remaining predictor gaps require fold-local imputation.**

- Reagent predictors contain documented missing values for fold-local imputation
- Paper 18 preserves exactly 116 missing peroxide values; they were not zero-filled.
- Paper 01 excluded source indices: [156, 194, 372, 373, 730, 880].

### Before/after quality

| dataset | rows | duplicate_rows | missing_cells | missing_percent |
|---|---|---|---|---|
| paper01_cleaned | 908 | 0 | 471 | 1.572 |
| paper01_preprocessed | 907 | 0 | 0 | 0 |
| paper18_cleaned | 4356 | 0 | 9273 | 7.603 |
| paper18_preprocessed | 4315 | 0 | 13621 | 18.569 |
| reagent_prepared | 106 | 0 | 118 | 8.563 |
| combined | 5224 | 0 | 3092 | 4.553 |

### Paper 18 feed missingness

| column | missing |
|---|---|
| Lithium content(%) | 140 |
| Cobalt content(%) | 140 |
| Nickel content(%) | 140 |
| Manganese content(%) | 140 |

![Missing values and duplicates](plots/02_missingness_before_after.png)

*Structural target blanks in Paper 18 remain visible; predictors are not globally imputed.*

## Check 3: Target validity and structural blanks

**PASS — All observed targets are percentages in [0, 100], and Paper 18 retains exactly one measured target per row.**

- Missing targets are never imputed; scoring is performed only where a measured target exists.

### Target audit

| dataset | layout | target | observed | missing | minimum | maximum | outside_0_100 |
|---|---|---|---|---|---|---|---|
| paper01_preprocessed | wide | recovery_Li_pct | 907 | 0 | 0 | 100 | 0 |
| paper01_preprocessed | wide | recovery_Co_pct | 907 | 0 | 0 | 100 | 0 |
| paper01_preprocessed | wide | recovery_Ni_pct | 907 | 0 | 0 | 100 | 0 |
| paper01_preprocessed | wide | recovery_Mn_pct | 907 | 0 | 0 | 100 | 0 |
| paper18_preprocessed | long-mapped | recovery_Li_pct | 1077 | 3238 | 5.86748 | 100 | 0 |
| paper18_preprocessed | long-mapped | recovery_Co_pct | 1078 | 3237 | 0.23 | 100 | 0 |
| paper18_preprocessed | long-mapped | recovery_Ni_pct | 1080 | 3235 | 0.13 | 100 | 0 |
| paper18_preprocessed | long-mapped | recovery_Mn_pct | 1080 | 3235 | 1.25268 | 100 | 0 |
| reagent_prepared | long | reported_efficiency_pct | 106 | 0 | 50.2 | 100 | 0 |
| combined | long | target_pct | 5224 | 0 | 0 | 100 | 0 |

![Target validity and structural blanks](plots/03_target_validity.png)

*Paper 18 target counts are structural long-form observations rather than four imputed outputs.*

## Check 4: Leakage controls

**CAUTION — Row/group separation and fold-local preprocessing are proven, but exact feature duplicates across groups remain a generalization caution.**

- paper01_cleaned retains raw/normalized target aliases for audit; these are excluded from model features
- Combined data contain 1554 rows whose exact feature vector occurs in more than one group
- Scaler mean equals the training-fold imputed mean: True; it differs from the full-data mean: True.

### Feature contracts

| feature_contract | feature_count | forbidden_columns | allowlist_violations |
|---|---|---|---|
| Paper 01 | 9 | none | none |
| Paper 18 | 10 | none | none |
| Combined | 5 | none | none |

### Target alias audit

| dataset | target_alias_pairs_present |
|---|---|
| paper01_cleaned | xLi+recovery_Li_pct, xCo+recovery_Co_pct, xNi+recovery_Ni_pct, xMn+recovery_Mn_pct |
| paper18_cleaned | none |
| paper01_preprocessed | none |
| paper18_preprocessed | none |

### Split and near-duplicate audit

| dataset | train_rows | test_rows | row_overlap | train_groups | test_groups | group_overlap | heldout_rows | identical_feature_rows |
|---|---|---|---|---|---|---|---|---|
| Paper 01 | 747 | 160 | 0 | 23 | 6 | 0 | 160 | 0 |
| Paper 18 saved legacy run | 3219 | 1096 | 0 | 19 | 5 | 0 | 1096 | 0 |
| Combined LOGO |  |  |  |  |  | 0 |  | 1554 |

### Scaler proof

| scaler_mean_matches_train | scaler_differs_from_full | scaled_train_max_abs_mean | scaled_train_max_abs_std_error | scaled_target_mean | scaled_target_std | input_feature_count | encoded_feature_count | encoded_feature_names | numeric_train_means | numeric_full_means |
|---|---|---|---|---|---|---|---|---|---|---|
| True | True | 2.17972e-15 | 6.66134e-15 | 3.80478e-16 | 1 | 6 | 15 | ['numeric__temperature_C', 'numeric__reaction_time_min', 'numeric__acid_concentration_mol_L', 'numeric__h2o2_concentration_vol_pct', 'numeric__solid_to_liquid_ratio_g_L', 'categorical__acid_name_Acetic_acid', 'categorical__acid_name_Ascorbic_acid', 'categorical__acid_name_Citric_acid', 'categorical__acid_name_Formic_acid', 'categorical__acid_name_Hydrochloric_acid', 'categorical__acid_name_Lactic_acid', 'categorical__acid_name_Malic_acid', 'categorical__acid_name_Nitric_acid', 'categorical__acid_name_Oxalic_acid', 'categorical__acid_name_Sulfuric_acid'] | {'temperature_C': 56.93248995983936, 'reaction_time_min': 89.71351628737172, 'acid_concentration_mol_L': 2.4129718875502006, 'h2o2_concentration_vol_pct': 0.8165736828490244, 'solid_to_liquid_ratio_g_L': 37.20541437537795} | {'temperature_C': 58.537563395810366, 'reaction_time_min': 137.71995222344728, 'acid_concentration_mol_L': 2.4304851157662624, 'h2o2_concentration_vol_pct': 0.7102982812439045, 'solid_to_liquid_ratio_g_L': 39.6234688038302} |

![Leakage controls](plots/04_leakage_proof.png)

*The scaler is fitted on training rows only; overlap counts are zero, while exact cross-group feature matches are explicitly flagged.*

## Check 5: Outlier review

**CAUTION — 1255 values are flagged by the 1.5×IQR rule and retained for source review.**

- Multi-study process regimes can be statistically unusual without being measurement errors.

### IQR review table

| source | feature | observed | minimum | median | maximum | iqr_lower | iqr_upper | flagged |
|---|---|---|---|---|---|---|---|---|
| Paper 01 | reaction_time_min | 907 | 0 | 60 | 4320 | -130 | 270 | 80 |
| Paper 01 | acid_concentration_mol_L | 907 | 0.05 | 2 | 8 | -3.5 | 8.5 | 0 |
| Paper 01 | h2o2_concentration_vol_pct | 907 | 0 | 0 | 21 | 0 | 0 | 193 |
| Paper 01 | solid_to_liquid_ratio_g_L | 907 | 2 | 25 | 333.333 | -25 | 95 | 96 |
| Paper 18 | reaction_time_min | 4315 | 1.67876 | 40 | 300 | -40 | 120 | 269 |
| Paper 18 | acid_concentration_mol_L | 4315 | 0 | 2 | 8 | -0.75 | 5.25 | 380 |
| Paper 18 | h2o2_concentration_vol_pct | 4199 | 0 | 1.5 | 20 | -6 | 10 | 108 |
| Paper 18 | solid_to_liquid_ratio_g_L | 4315 | 5 | 40 | 109.858 | -25 | 95 | 116 |
| Reagents | reaction_time_min | 106 | 10 | 120 | 1440 | -120 | 360 | 7 |
| Reagents | acid_concentration_mol_L | 98 | 0.3 | 2 | 6.5 | -3.5 | 8.5 | 0 |
| Reagents | h2o2_concentration_vol_pct | 52 | 1 | 5 | 30 | -2.875 | 12.125 | 6 |
| Reagents | solid_to_liquid_ratio_g_L | 53 | 8 | 50 | 100 | -100 | 220 | 0 |

![Outlier review](plots/05_outlier_boxplots.png)

*Red points are retained IQR flags. Long times, high solids loadings, and nonzero peroxide regimes require source-level interpretation.*

## Check 6: Cross-dataset consistency and distribution shift

**CAUTION — 14 pairwise Kolmogorov–Smirnov tests are significant at p < 0.05; pooled random splits would mix source-specific regimes and overstate generalization.**

- Wasserstein distances are reported in each feature's native units; values are not directly comparable across features.

### Source range summary

| source | feature | n | missing | minimum | median | maximum |
|---|---|---|---|---|---|---|
| Paper 01 | temperature_C | 3040 | 0 | 20 | 60 | 95 |
| Paper 01 | reaction_time_min | 3040 | 0 | 0 | 60 | 600 |
| Paper 01 | acid_concentration_mol_L | 3040 | 0 | 0.1 | 2 | 8 |
| Paper 01 | solid_to_liquid_ratio_g_L | 3040 | 0 | 2 | 25 | 333.333 |
| Paper 01 | target_pct | 3040 | 0 | 0 | 62.6444 | 100 |
| Paper 18 | temperature_C | 2088 | 0 | 30 | 60 | 95 |
| Paper 18 | reaction_time_min | 2088 | 0 | 1.67876 | 30 | 240 |
| Paper 18 | acid_concentration_mol_L | 2088 | 0 | 0.5 | 3 | 8 |
| Paper 18 | solid_to_liquid_ratio_g_L | 2088 | 0 | 5 | 50 | 100 |
| Paper 18 | target_pct | 2088 | 0 | 0.67656 | 40.6307 | 99.8935 |
| Reagents | temperature_C | 93 | 3 | 25 | 75 | 95 |
| Reagents | reaction_time_min | 96 | 0 | 10 | 120 | 1080 |
| Reagents | acid_concentration_mol_L | 94 | 2 | 0.3 | 2 | 6.5 |
| Reagents | solid_to_liquid_ratio_g_L | 49 | 47 | 10 | 50 | 100 |
| Reagents | target_pct | 96 | 0 | 50.2 | 97 | 100 |

### KS and Wasserstein tests

| feature | source_a | source_b | ks_statistic | ks_pvalue | wasserstein | significant_0_05 |
|---|---|---|---|---|---|---|
| temperature_C | Paper 01 | Paper 18 | 0.270276 | 4.76961e-80 | 9.27637 | True |
| temperature_C | Paper 01 | Reagents | 0.354315 | 1.23594e-10 | 16.104 | True |
| temperature_C | Paper 18 | Reagents | 0.562353 | 5.53822e-27 | 15.9767 | True |
| reaction_time_min | Paper 01 | Paper 18 | 0.233172 | 1.66661e-59 | 51.7605 | True |
| reaction_time_min | Paper 01 | Reagents | 0.378399 | 1.80533e-12 | 75.1443 | True |
| reaction_time_min | Paper 18 | Reagents | 0.591834 | 4.96538e-31 | 112.157 | True |
| acid_concentration_mol_L | Paper 01 | Paper 18 | 0.276739 | 5.95917e-84 | 0.739215 | True |
| acid_concentration_mol_L | Paper 01 | Reagents | 0.0835946 | 0.519213 | 0.188679 | False |
| acid_concentration_mol_L | Paper 18 | Reagents | 0.255931 | 1.10784e-05 | 0.787723 | True |
| solid_to_liquid_ratio_g_L | Paper 01 | Paper 18 | 0.440845 | 5.97003e-217 | 14.7589 | True |
| solid_to_liquid_ratio_g_L | Paper 01 | Reagents | 0.24718 | 0.00441398 | 19.2468 | True |
| solid_to_liquid_ratio_g_L | Paper 18 | Reagents | 0.309289 | 0.000145121 | 17.2546 | True |
| target_pct | Paper 01 | Paper 18 | 0.208859 | 9.56086e-48 | 14.9686 | True |
| target_pct | Paper 01 | Reagents | 0.601645 | 1.19494e-32 | 33.3722 | True |
| target_pct | Paper 18 | Reagents | 0.757064 | 1.36579e-54 | 48.2494 | True |

![Cross-dataset consistency and distribution shift](plots/06_distribution_shift.png)

*Reagent targets are concentrated near high recoveries, while Paper 01 and Paper 18 occupy different process and target distributions.*

## Check 7: Correlation analysis

**CAUTION — The largest absolute feature-target correlation difference is 0.498; the papers should remain separate for primary modeling.**

- Pearson correlation is descriptive and does not establish a causal leaching relationship.

### Feature-target correlations

| feature | target | paper01 | paper18 | paper18_minus_paper01 |
|---|---|---|---|---|
| temperature_C | recovery_Li_pct | 0.0577728 | 0.430212 | 0.372439 |
| temperature_C | recovery_Co_pct | 0.136521 | 0.499941 | 0.36342 |
| temperature_C | recovery_Ni_pct | 0.162137 | 0.504962 | 0.342826 |
| temperature_C | recovery_Mn_pct | 0.0348212 | 0.453035 | 0.418214 |
| reaction_time_min | recovery_Li_pct | 0.131481 | 0.231215 | 0.0997339 |
| reaction_time_min | recovery_Co_pct | 0.198109 | 0.10293 | -0.0951783 |
| reaction_time_min | recovery_Ni_pct | 0.159483 | 0.0869375 | -0.0725456 |
| reaction_time_min | recovery_Mn_pct | 0.161105 | 0.0968169 | -0.0642884 |
| acid_concentration_mol_L | recovery_Li_pct | 0.230253 | -0.121399 | -0.351652 |
| acid_concentration_mol_L | recovery_Co_pct | 0.318738 | -0.175727 | -0.494465 |
| acid_concentration_mol_L | recovery_Ni_pct | 0.188654 | -0.0617683 | -0.250423 |
| acid_concentration_mol_L | recovery_Mn_pct | 0.214604 | -0.283327 | -0.497931 |
| h2o2_concentration_vol_pct | recovery_Li_pct | 0.124631 | 0.235448 | 0.110817 |
| h2o2_concentration_vol_pct | recovery_Co_pct | 0.238146 | 0.15468 | -0.0834665 |
| h2o2_concentration_vol_pct | recovery_Ni_pct | 0.212276 | 0.160856 | -0.0514202 |
| h2o2_concentration_vol_pct | recovery_Mn_pct | 0.237862 | 0.181811 | -0.0560508 |
| solid_to_liquid_ratio_g_L | recovery_Li_pct | -0.182109 | -0.249401 | -0.0672918 |
| solid_to_liquid_ratio_g_L | recovery_Co_pct | -0.181503 | -0.351868 | -0.170365 |
| solid_to_liquid_ratio_g_L | recovery_Ni_pct | -0.205893 | -0.359503 | -0.15361 |
| solid_to_liquid_ratio_g_L | recovery_Mn_pct | -0.293554 | -0.399226 | -0.105671 |

![Correlation analysis](plots/07a_feature_target_correlations.png)

*The same process variables have materially different marginal relationships with recovery across the two papers.*

![Correlation analysis](plots/07b_full_correlation_matrices.png)

*Full numeric matrices expose within-paper collinearity and feed-composition structure.*

![Correlation analysis](plots/07c_correlation_difference.png)

*Large differences support source-specific models rather than a blind pooled row split.*

## Check 8: Train/test split validation

**PASS — Saved splits have zero row and group overlap; target and group-size differences remain visible for interpretation.**

- Combined LOGO holds each of the 65 groups out exactly once.

### Split audit

| dataset | split_rule | seed | train_rows | test_rows | row_overlap | train_groups | test_groups | group_overlap |
|---|---|---|---|---|---|---|---|---|
| Paper 01 | GroupShuffleSplit 80/20 | 42 | 747 | 160 | 0 | 23 | 6 | 0 |
| Paper 18 | GroupShuffleSplit 80/20 | 42 | 3219 | 1096 | 0 | 19 | 5 | 0 |
| Combined | LeaveOneGroupOut | deterministic | varies | one group | 0 | 64 | 1 | 0 |

![Train/test split validation](plots/08a_group_sizes_by_split.png)

*Group sizes are uneven, so row-weighted performance can be dominated by large proxy or citation groups.*

![Train/test split validation](plots/08b_train_test_target_distributions.png)

*Train and held-out target distributions differ because complete groups, not random rows, are separated.*

## Check 9: Reproducibility and provenance

**FAIL — Real source-hash and filename mismatches are retained as FAIL results; the verifier does not rewrite evidence files.**

- Paper 01 cleaned hash does not match preprocessing provenance
- Paper 18 cleaned hash does not match preprocessing provenance
- Preparation scripts expect missing filenames: ['Paper_01_Nogueira_2026_Cleaned.csv', 'Paper_18_Ren_2025_Cleaned.csv']
- Shared and saved combined CSV hashes differ, but parsed values and column order are identical; serialization/line endings differ
- The legacy Paper 18 run used zero for 116 peroxide values that are missing in the current version
- Legacy/current Paper 18 tables differ in exactly 116 cells.

### Hash comparisons

| file | expected_sha256 | actual_sha256 | match |
|---|---|---|---|
| Paper 01 cleaned | 381f73cdb4b396c5160f1dd3a252e26f0d831ecc890bfee876ab74c715d04ce2 | 3861a51153997fb17b589dec1bcb4a18f1d84775ff297ea3bfede9cbc5c78fbd | False |
| Paper 01 preprocessed | 3289cbc8fa8f31a01917a387486c2cc0d6979f73ee429b4103d70707f90a14cc | 3289cbc8fa8f31a01917a387486c2cc0d6979f73ee429b4103d70707f90a14cc | True |
| Paper 18 cleaned | 1e20fb4120e8f9d3daca90df5498105af43ff33a7795cc1cb37a7e3cb143aca4 | 935a7f3e7fb9d7952c52c677328e8b1f62f249323331164d6207c79da8a74b41 | False |
| Paper 18 preprocessed | 75654d1d013d3a08d1b2437250264ca6a41bb6a598cbefae5defcc566d965e16 | 75654d1d013d3a08d1b2437250264ca6a41bb6a598cbefae5defcc566d965e16 | True |
| Paper 01 saved run | 3289cbc8fa8f31a01917a387486c2cc0d6979f73ee429b4103d70707f90a14cc | 3289cbc8fa8f31a01917a387486c2cc0d6979f73ee429b4103d70707f90a14cc | True |
| Paper 18 saved run | 6781f687e99d67e98754b92b969efa41d616369a56329d201c370336f8d2efed | 6781f687e99d67e98754b92b969efa41d616369a56329d201c370336f8d2efed | True |
| Reagent input in combined manifest | 754ad186d1736672cae06e80513ee6de20f1f5f865bba67eeaee76a0be38afac | 754ad186d1736672cae06e80513ee6de20f1f5f865bba67eeaee76a0be38afac | True |
| Shared combined vs saved combined artifact | 6dfa5d982ce036a59b9fb8a247e6f9da1a46cd2d116e5af470f9789663a506e8 | 6cdc94d9be808292dc39279c973a49f9a730773fc1380fd570c9bbfaa64ed81e | False |

### Filename audit

| expected_name | exists |
|---|---|
| Paper_01_Nogueira_2026_Cleaned.csv | False |
| Paper_18_Ren_2025_Cleaned.csv | False |

![Reproducibility and provenance](plots/09_reproducibility_hashes.png)

*Preprocessed outputs match their provenance, while the current cleaned source copies do not.*

## Check 10: Preprocessing-step proof

**PASS — Median imputation, StandardScaler, most-frequent categorical imputation, one-hot encoding, and target scaling are fitted on the training fold only.**

- Scaled numeric max |mean|=2.18e-15; max |std−1|=6.66e-15.
- Feature count changes from 6 raw inputs to 15 encoded inputs.
- Scaled target mean=3.8e-16, std=1.000000.

### Preprocessing statistics

| scaler_mean_matches_train | scaler_differs_from_full | scaled_train_max_abs_mean | scaled_train_max_abs_std_error | scaled_target_mean | scaled_target_std | input_feature_count | encoded_feature_count | encoded_feature_names | numeric_train_means | numeric_full_means |
|---|---|---|---|---|---|---|---|---|---|---|
| True | True | 2.17972e-15 | 6.66134e-15 | 3.80478e-16 | 1 | 6 | 15 | ['numeric__temperature_C', 'numeric__reaction_time_min', 'numeric__acid_concentration_mol_L', 'numeric__h2o2_concentration_vol_pct', 'numeric__solid_to_liquid_ratio_g_L', 'categorical__acid_name_Acetic_acid', 'categorical__acid_name_Ascorbic_acid', 'categorical__acid_name_Citric_acid', 'categorical__acid_name_Formic_acid', 'categorical__acid_name_Hydrochloric_acid', 'categorical__acid_name_Lactic_acid', 'categorical__acid_name_Malic_acid', 'categorical__acid_name_Nitric_acid', 'categorical__acid_name_Oxalic_acid', 'categorical__acid_name_Sulfuric_acid'] | {'temperature_C': 56.93248995983936, 'reaction_time_min': 89.71351628737172, 'acid_concentration_mol_L': 2.4129718875502006, 'h2o2_concentration_vol_pct': 0.8165736828490244, 'solid_to_liquid_ratio_g_L': 37.20541437537795} | {'temperature_C': 58.537563395810366, 'reaction_time_min': 137.71995222344728, 'acid_concentration_mol_L': 2.4304851157662624, 'h2o2_concentration_vol_pct': 0.7102982812439045, 'solid_to_liquid_ratio_g_L': 39.6234688038302} |

### Scaled numeric summary

| feature | raw_mean | scaled_mean | scaled_std |
|---|---|---|---|
| temperature_C | 56.9325 | 1.09685e-16 | 1 |
| reaction_time_min | 89.7135 | 7.82135e-16 | 1 |
| acid_concentration_mol_L | 2.41297 | 2.17972e-15 | 1 |
| h2o2_concentration_vol_pct | 0.816574 | 9.14336e-16 | 1 |
| solid_to_liquid_ratio_g_L | 37.2054 | 6.27194e-17 | 1 |

![Preprocessing-step proof](plots/10_preprocessing_proof.png)

*Training-fold scaling produces mean ≈0 and standard deviation ≈1 without using held-out rows.*

## Check 11: Model evidence

**CAUTION — Saved grouped predictions support model diagnostics, but results remain exploratory and do not meet the 95% within-±10 aspiration.**

- Best pooled within-±10 rate is 40.6%; the 95% aspiration is not achieved.

### Metrics by source, metal, and model

| source | metal | model | n | mae | rmse | r2 | within_10_pct |
|---|---|---|---|---|---|---|---|
| Paper 01 | Co | ann | 760 | 20.2959 | 25.1231 | 0.251199 | 28.4211 |
| Paper 01 | Co | gradient_boosting | 760 | 16.931 | 20.9705 | 0.478283 | 34.0789 |
| Paper 01 | Co | krr | 760 | 20.1922 | 24.5285 | 0.286222 | 26.5789 |
| Paper 01 | Co | median_baseline | 760 | 25.3778 | 31.595 | -0.184288 | 29.4737 |
| Paper 01 | Co | random_forest | 760 | 15.2129 | 20.5182 | 0.500544 | 45.7895 |
| Paper 01 | Co | svr | 760 | 19.8407 | 25.5057 | 0.228216 | 36.0526 |
| Paper 01 | Li | ann | 760 | 15.6302 | 20.1273 | 0.261667 | 40.7895 |
| Paper 01 | Li | gradient_boosting | 760 | 12.797 | 16.4151 | 0.508901 | 47.1053 |
| Paper 01 | Li | krr | 760 | 14.2375 | 18.4485 | 0.379696 | 42.1053 |
| Paper 01 | Li | median_baseline | 760 | 18.5374 | 23.9708 | -0.0472463 | 33.4211 |
| Paper 01 | Li | random_forest | 760 | 11.5673 | 15.6656 | 0.552721 | 54.4737 |
| Paper 01 | Li | svr | 760 | 15.0685 | 20.266 | 0.251453 | 43.8158 |
| Paper 01 | Mn | ann | 760 | 25.2055 | 34.084 | -0.102425 | 28.5526 |
| Paper 01 | Mn | gradient_boosting | 760 | 22.0605 | 29.3387 | 0.183174 | 34.0789 |
| Paper 01 | Mn | krr | 760 | 24.5293 | 31.5415 | 0.0559154 | 25.5263 |
| Paper 01 | Mn | median_baseline | 760 | 29.0089 | 34.7011 | -0.142703 | 20.7895 |
| Paper 01 | Mn | random_forest | 760 | 20.9079 | 28.6984 | 0.218442 | 38.6842 |
| Paper 01 | Mn | svr | 760 | 23.2627 | 32.5801 | -0.00728502 | 39.8684 |
| Paper 01 | Ni | ann | 760 | 22.3136 | 30.0726 | 0.0190405 | 33.2895 |
| Paper 01 | Ni | gradient_boosting | 760 | 18.5842 | 24.1818 | 0.36571 | 35 |
| Paper 01 | Ni | krr | 760 | 22.4116 | 27.6779 | 0.169047 | 26.3158 |
| Paper 01 | Ni | median_baseline | 760 | 27.7943 | 33.1657 | -0.19313 | 20.7895 |
| Paper 01 | Ni | random_forest | 760 | 18.4671 | 25.5039 | 0.294458 | 41.4474 |
| Paper 01 | Ni | svr | 760 | 21.9248 | 29.8092 | 0.0361465 | 35.7895 |
| Paper 18 | Co | ann | 522 | 28.2054 | 34.9952 | -0.481669 | 25.0958 |
| Paper 18 | Co | gradient_boosting | 522 | 24.621 | 31.2779 | -0.183615 | 25.6705 |
| Paper 18 | Co | krr | 522 | 25.6709 | 31.5518 | -0.204431 | 23.5632 |
| Paper 18 | Co | median_baseline | 522 | 26.5434 | 30.5987 | -0.132768 | 20.8812 |
| Paper 18 | Co | random_forest | 522 | 24.6843 | 33.2133 | -0.334622 | 35.6322 |
| Paper 18 | Co | svr | 522 | 29.4598 | 38.938 | -0.834349 | 29.6935 |
| Paper 18 | Li | ann | 522 | 21.6999 | 26.574 | 0.119636 | 27.3946 |
| Paper 18 | Li | gradient_boosting | 522 | 22.3147 | 26.7315 | 0.109171 | 26.4368 |
| Paper 18 | Li | krr | 522 | 25.9147 | 29.345 | -0.0735354 | 18.3908 |
| Paper 18 | Li | median_baseline | 522 | 29.9892 | 35.8716 | -0.604169 | 13.9847 |
| Paper 18 | Li | random_forest | 522 | 22.2144 | 28.3337 | -0.000819841 | 33.1418 |
| Paper 18 | Li | svr | 522 | 27.4678 | 33.364 | -0.387733 | 20.3065 |
| Paper 18 | Mn | ann | 522 | 28.5879 | 35.1465 | -0.498294 | 18.5824 |
| Paper 18 | Mn | gradient_boosting | 522 | 25.1008 | 30.6671 | -0.140718 | 23.9464 |
| Paper 18 | Mn | krr | 522 | 26.8236 | 32.1145 | -0.250935 | 22.9885 |
| Paper 18 | Mn | median_baseline | 522 | 26.9024 | 30.9679 | -0.163207 | 20.6897 |
| Paper 18 | Mn | random_forest | 522 | 23.3999 | 30.8245 | -0.152457 | 34.2912 |
| Paper 18 | Mn | svr | 522 | 29.3076 | 38.0336 | -0.754556 | 24.5211 |
| Paper 18 | Ni | ann | 522 | 28.3385 | 34.111 | -0.132983 | 21.6475 |
| Paper 18 | Ni | gradient_boosting | 522 | 29.5667 | 35.9804 | -0.260566 | 22.7969 |
| Paper 18 | Ni | krr | 522 | 27.9197 | 32.9176 | -0.0550917 | 19.5402 |
| Paper 18 | Ni | median_baseline | 522 | 32.421 | 35.7067 | -0.241459 | 12.8352 |
| Paper 18 | Ni | random_forest | 522 | 29.1827 | 38.1356 | -0.416108 | 30.2682 |
| Paper 18 | Ni | svr | 522 | 29.8 | 39.8438 | -0.545812 | 33.3333 |
| Reagents | Co | ann | 34 | 21.579 | 29.2697 | -10.8787 | 26.4706 |
| Reagents | Co | gradient_boosting | 34 | 18.9958 | 24.0807 | -7.04028 | 32.3529 |
| Reagents | Co | krr | 34 | 20.9666 | 26.4852 | -8.72609 | 41.1765 |
| Reagents | Co | median_baseline | 34 | 50.1497 | 50.8633 | -34.8708 | 0 |
| Reagents | Co | random_forest | 34 | 17.6125 | 21.5895 | -5.46277 | 38.2353 |
| Reagents | Co | svr | 34 | 19.6395 | 25.373 | -7.92636 | 41.1765 |
| Reagents | Li | ann | 36 | 6.70562 | 9.36146 | -8.36441 | 72.2222 |
| Reagents | Li | gradient_boosting | 36 | 10.4814 | 14.646 | -21.9209 | 66.6667 |
| Reagents | Li | krr | 36 | 9.58856 | 13.2051 | -17.6328 | 66.6667 |
| Reagents | Li | median_baseline | 36 | 18.243 | 18.4975 | -35.5612 | 2.77778 |
| Reagents | Li | random_forest | 36 | 8.41923 | 12.3827 | -15.3842 | 77.7778 |
| Reagents | Li | svr | 36 | 9.64064 | 14.0463 | -20.0823 | 77.7778 |
| Reagents | Mn | ann | 13 | 22.3668 | 28.1192 | -3.73474 | 30.7692 |
| Reagents | Mn | gradient_boosting | 13 | 24.3296 | 28.9174 | -4.00735 | 23.0769 |
| Reagents | Mn | krr | 13 | 27.6058 | 31.9565 | -5.11516 | 15.3846 |
| Reagents | Mn | median_baseline | 13 | 46.8026 | 48.5533 | -13.1165 | 7.69231 |
| Reagents | Mn | random_forest | 13 | 20.843 | 23.9941 | -2.44744 | 30.7692 |
| Reagents | Mn | svr | 13 | 25.4969 | 31.107 | -4.79433 | 30.7692 |
| Reagents | Ni | ann | 13 | 16.3821 | 32.5725 | -57.6256 | 76.9231 |
| Reagents | Ni | gradient_boosting | 13 | 11.9089 | 15.7292 | -12.671 | 69.2308 |
| Reagents | Ni | krr | 13 | 20.0976 | 23.5023 | -29.5216 | 15.3846 |
| Reagents | Ni | median_baseline | 13 | 47.887 | 48.0756 | -126.713 | 0 |
| Reagents | Ni | random_forest | 13 | 7.31528 | 8.82711 | -3.30549 | 76.9231 |
| Reagents | Ni | svr | 13 | 16.1543 | 22.9837 | -28.1895 | 61.5385 |

### Overall model metrics

| model | n | mae | rmse | r2 | within_10_pct |
|---|---|---|---|---|---|
| ann | 5224 | 23.0979 | 29.9126 | 0.100174 | 29.2688 |
| gradient_boosting | 5224 | 20.6766 | 26.7192 | 0.282042 | 32.6378 |
| krr | 5224 | 22.784 | 28.2801 | 0.195712 | 26.7802 |
| median_baseline | 5224 | 26.9172 | 32.2522 | -0.0460936 | 22.0712 |
| random_forest | 5224 | 19.8076 | 27.3464 | 0.247943 | 40.6202 |
| svr | 5224 | 23.5452 | 31.8319 | -0.0190058 | 34.4372 |

### Permutation importance

| metal | feature | importance | std |
|---|---|---|---|
| Li | temperature_C | 1.13322 | 0.246905 |
| Li | reaction_time_min | 7.10229 | 0.298133 |
| Li | acid_concentration_mol_L | 2.35242 | 0.433887 |
| Li | h2o2_concentration_vol_pct | 0.0739016 | 0.098934 |
| Li | solid_to_liquid_ratio_g_L | 2.56232 | 0.667673 |
| Li | acid_name | 0.7765 | 0.0415627 |
| Li | inputNi | 0.187719 | 0.245909 |
| Li | inputMn | 0.233945 | 0.0209578 |
| Li | inputCo | 0.0541714 | 0.0556696 |
| Co | temperature_C | 2.08351 | 0.0626292 |
| Co | reaction_time_min | 5.48915 | 0.143987 |
| Co | acid_concentration_mol_L | 9.01343 | 1.14673 |
| Co | h2o2_concentration_vol_pct | 1.36004 | 0.324484 |
| Co | solid_to_liquid_ratio_g_L | 2.78135 | 0.32523 |
| Co | acid_name | 1.14002 | 0.120465 |
| Co | inputNi | 0.320762 | 0.108819 |
| Co | inputMn | 0.546847 | 0.1021 |
| Co | inputCo | 0.107872 | 0.0497466 |
| Ni | temperature_C | 2.1008 | 0.255 |
| Ni | reaction_time_min | 5.37254 | 0.480185 |
| Ni | acid_concentration_mol_L | 6.29625 | 0.326705 |
| Ni | h2o2_concentration_vol_pct | 1.30346 | 0.337417 |
| Ni | solid_to_liquid_ratio_g_L | 0.805488 | 0.092101 |
| Ni | acid_name | 0.63558 | 0.0823924 |
| Ni | inputNi | 1.06539 | 0.550184 |
| Ni | inputMn | -0.326651 | 0.0904927 |
| Ni | inputCo | 0.143286 | 0.146695 |
| Mn | temperature_C | -0.120471 | 0.351132 |
| Mn | reaction_time_min | 2.03379 | 0.468761 |
| Mn | acid_concentration_mol_L | 7.08718 | 1.06981 |
| Mn | h2o2_concentration_vol_pct | -0.0363169 | 0.136571 |
| Mn | solid_to_liquid_ratio_g_L | 1.41247 | 0.544784 |
| Mn | acid_name | -0.518843 | 0.162768 |
| Mn | inputNi | -0.224681 | 0.323116 |
| Mn | inputMn | 0.349541 | 0.0614206 |
| Mn | inputCo | 0.325571 | 0.263482 |

![Model evidence](plots/11a_model_metrics.png)

*Metrics reuse saved leave-one-group-out predictions; the median baseline is shown beside all five regressors.*

![Model evidence](plots/11b_parity_and_residuals.png)

*Random Forest parity and residual plots use only saved held-out predictions, with 0–100 axes and the y=x reference.*

![Model evidence](plots/11c_logo_group_errors.png)

*Group errors are highly uneven; labels include each held-out group size.*

![Model evidence](plots/11d_permutation_importance.png)

*Permutation importance is computed on Paper 01 held-out groups only; no held-out target is used to refit or tune the model.*

## Final interpretation

The structural leakage controls and grouped splits are implemented correctly. The source-provenance hash and filename mismatches remain genuine failures and must be resolved before claiming end-to-end reproducibility. Proxy groups, possible cross-paper duplicates, and the lack of an independent locked test set keep every model result exploratory.

## Missing local files

- None
