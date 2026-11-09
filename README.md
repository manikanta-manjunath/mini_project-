# Lithium-ion battery leaching recovery prediction

Four trainable regression candidates estimate metal recovery (0–100%) from feed chemistry and leaching conditions. The new dataset, fitted models, and performance results are pending. See the [project documentation](documentation/index.md) for the research and evaluation plan.

| Candidate | What it learns |
|---|---|
| Random Forest | An average of decision trees that captures interactions among operating conditions. |
| ANN | A multilayer perceptron that learns nonlinear relationships between inputs and recovery. |
| SVR | An RBF kernel regressor that fits a nonlinear function with an error tolerance. |
| KRR | A regularized kernel regressor. Its training kernel requires quadratic memory in the row count. |

## Prepare your own dataset

1. Keep original files intact. Create a curated CSV with one row per experiment, documented units, and a group ID that keeps related experiments together.
2. Use measured recovery on a 0–100 scale. Use columns such as `recovery_Li_pct`, `recovery_Co_pct`, and `recovery_Ni_pct`. Select `Mn` for manganese or `Mg` for magnesium after confirming which metal was measured. Leave missing labels blank.
3. Map pre-leach inputs to the documented names in [the feature allowlist](src/models/krr.py). Leave missing inputs blank and exclude post-leach measurements, target aliases, and identifiers. Keep Paper 01 and Paper 18 separate. Reshape long-form records only when experiment IDs, units, and recovery definitions support it.
4. Before combining future datasets, verify equivalent recovery definitions, units, feed chemistry, leaching routes, and experiment independence. Preserve source provenance and group IDs. Keep incompatible cohorts separate.

Example input units are °C for `temperature_C`, minutes for `reaction_time_min`, mol/L for `acid_concentration_mol_L`, volume percent for `h2o2_concentration_vol_pct`, and g/L for `solid_to_liquid_ratio_g_L`. Confirm the peroxide concentration basis before mapping it.

## Train and compare after data approval

Install dependencies in an isolated Python environment with `python -m pip install -r requirements.txt`. Example for a dataset confirmed to measure manganese:

```bash
python -m src.train data/curated.csv --domain reviewed-batch-leaching --group experiment_group --metals Li Co Ni Mn --features temperature_C reaction_time_min acid_concentration_mol_L h2o2_concentration_vol_pct solid_to_liquid_ratio_g_L acid_name --out artifacts/first-comparison
```

The runner fits four candidates per metal. It fits preprocessing on the training groups and uses the same held-out groups for every candidate and the median baseline. It saves fitted pipelines and a run manifest containing the dataset hash, split, features, and metrics. Compare MAE, RMSE, R², and the proportion within ±10 recovery percentage points per metal. The 95% within-tolerance goal is an aspiration. Confirm the chosen model on fresh independent data, especially if the comparison informed model changes.

```bash
python -m src.predict artifacts/first-comparison/Li_random_forest.joblib data/new_conditions.csv
```

Use trusted model artifacts and input units that match training. Predictions are clipped to 0–100%. The current inference command checks required columns. It does not estimate uncertainty or detect extrapolation. Validate predictions against experiments before using them in chemical operations.
