# Experiment Data Audit

This audit compares the two cleaned CSVs in `data/mini-project/Data_sets/04_Cleaned_Datasets/` with the prepared CSVs in `data/exploratory-v1/`. The row mapping comes from `src/prepare_experiments.py`.

| Source | Cleaned rows | Prepared rows | Grouping evidence |
|---|---:|---:|---|
| Paper 01 | 913 | 907 | Six exact duplicates removed. No experiment or batch ID in the cleaned CSV. |
| Paper 18 | 4,356 | 4,315 | One row per metal measurement. Forty-one rows lack measured recovery. The `Groups` field has 150 distinct values and one blank. Its meaning needs confirmation. Only 20 rows have a populated `References` field. |

## Column decisions

- Candidate inputs are temperature, reaction time, acid concentration, peroxide dosage, solid-to-liquid ratio, leachant, and reported feed composition. The prepared headers label the operating units as °C, min, mol/L, vol%, and g/L, respectively. Verify the source unit basis before combining datasets.
- Targets are measured percent recovery for Li, Co, Ni, and Mn. Keep recovery aliases and all post-leach measurements out of the predictors. Keep paper and row identifiers for tracing records.
- Paper 18 has 116 missing peroxide doses in the source dosage column. The prepared table keeps these blank. The four feed composition fields each have 140 missing values in the prepared table.
- The existing 30 Paper 01 groups and 24 Paper 18 groups are proxies based on feed composition and leachant. They do not identify independent experiments or batches.

## Questions for the teacher

1. Can each row be mapped to an experiment, batch, or study ID? For Paper 18, what does `Groups` represent, and can it link metal measurements from the same run?
2. What formula and assay were used for recovery? Are the feed composition values fractions, mass percentages, or another basis?
3. What is the basis of the peroxide concentration and the direction of the solid-to-liquid ratio? Does a blank peroxide field mean unreported or no reagent added?

Keep Paper 01 and Paper 18 separate until the measurement definitions and process conditions can be reconciled. Use verified experiment IDs to plan the next evaluation split when available.
