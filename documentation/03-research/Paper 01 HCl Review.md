# Paper 01 review for the hydrochloric-acid prototype

[Nogueira et al.](https://doi.org/10.1039/D5GC04752H) compiled leaching measurements from multiple publications and supplemented them with project data. Their inputs include cathode composition and operating conditions, and their targets are Li, Co, Ni, and Mn leaching yields. The paper applies pairwise-difference learning and reports R² = 0.933 for its own test setup. Our prototype measures the share of predictions within ±10 recovery percentage points on held-out feed compositions, so the numbers answer different questions.

The local prepared table contains 346 hydrochloric-acid rows. The trial set aside 16 rows with `inputMn=2.0` pending confirmation of the composition basis. It grouped the remaining 330 rows by composition rounded to three decimal places to keep near-equivalent one-third compositions together. This yielded six proxy groups, with two held out. These groups do not establish an independent batch count.

The first prototype is scoped to hydrochloric-acid conditions represented in the source data. Peroxide dosage is recorded as zero throughout this subset. One feed composition appears only at 300 minutes, and another appears only at 4 mol/L and 20 g/L. Prioritize independent repeats and measurements that vary time and concentration within the feed compositions the prototype should cover. Record actual batch and experiment IDs and verify the flagged manganese composition basis before reusing those rows.

The local trial manifest is `artifacts/paper01-hcl-proxy-v1/run.json`. Keep Paper 18 separate for this version.
