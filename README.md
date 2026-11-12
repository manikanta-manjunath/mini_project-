# Lithium-ion battery leaching recovery prediction

Five trainable regression candidates estimate metal recovery (0–100%) from feed chemistry and leaching conditions. The project has completed exploratory evaluations for Li, Co, Ni, and Mn. See the [project documentation](documentation/index.md) for the research and evaluation plan.

| Candidate | What it learns |
|---|---|
| Random Forest | An average of decision trees that captures interactions among operating conditions. |
| Gradient Boosting Regression | Builds trees sequentially to reduce prediction error. |
| Artificial Neural Network (ANN) | Learns nonlinear relationships with a multilayer perceptron. |
| SVR | An RBF kernel regressor that fits a nonlinear function with an error tolerance. |
| KRR | A regularized kernel regressor. Its training kernel requires quadratic memory in the row count. |

## Prepare your own dataset

1. Keep original files intact. Create a curated CSV with one row per experiment, documented units, and a group ID that keeps related experiments together.
2. Use measured recovery on a 0–100 scale. Use columns such as `recovery_Li_pct`, `recovery_Co_pct`, and `recovery_Ni_pct`. Select `Mn` for manganese or `Mg` for magnesium after confirming which metal was measured. Leave missing labels blank.
3. Map pre-leach inputs to the documented names in [the feature allowlist](src/models/krr.py). Leave missing inputs blank and exclude post-leach measurements, target aliases, and identifiers. Keep Paper 01 and Paper 18 separate. Reshape long-form records only when experiment IDs, units, and recovery definitions support it.
4. Before combining future datasets, verify equivalent recovery definitions, units, feed chemistry, leaching routes, and experiment independence. Preserve source provenance and group IDs. Keep incompatible cohorts separate.

Example input units are °C for `temperature_C`, minutes for `reaction_time_min`, mol/L for `acid_concentration_mol_L`, volume percent for `h2o2_concentration_vol_pct`, and g/L for `solid_to_liquid_ratio_g_L`. Confirm the peroxide concentration basis before mapping it.

## Train and compare after data approval

Use the [experiment CSV template](documentation/01-data/Experiment%20Dataset%20Template.csv) for new data and the [model card template](documentation/02-modeling/Model%20Card%20Template.md) to record verification before release.

The local mini-project dataset copy is under `data/mini-project/`. The two non-imputed source CSVs are in `data/mini-project/Data_sets/04_Cleaned_Datasets/`. To regenerate separate training inputs, run:

```bash
python -m src.prepare_experiments data/mini-project/Data_sets/04_Cleaned_Datasets data/prepared-v2
```

The existing `data/exploratory-v1/` also contains separate prepared inputs from the same source tables. The preparer preserves source row indices, removes exact duplicates, and uses feed composition plus leachant as a proxy for grouping. Paper 18 remains one row per metal measurement with unobserved target columns left blank. Scores from these proxy groups are exploratory and should be confirmed on an independent batch or study.

The copy also includes original workbooks, extracted tables, existing combined tables, quality reports, historical preprocessing outputs, and the SLiBR image dataset. Keep these as separate references. The pre-imputed `07_Model_Ready` files, combined tables, and SLiBR images are excluded from the recovery training workflow. The `data/` directory is ignored by Git.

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

## Exploratory results

| Evaluation | Held-out predictions per model | Result within ±10 percentage points |
|---|---:|---|
| Reagent literature only, one cited group held out at a time | 106 | Five models scored 84.9–87.7%. The median baseline scored 87.7%. |
| Paper 01, Paper 18, and reagents matched by acid, with exact source duplicates removed | 5,224 | Random Forest led at 40.6%. |
| Same matched sources with the largest group reserved for a separate check | 4,480 | Random Forest led at 36.3% across the remaining groups. |

The combined scores are exploratory. Paper 01 uses proxy groups, Paper 18 citation blocks were inferred, and possible overlap remains unresolved. The scores are pooled across metals. For a separate study-grouped comparison, see [Regularization Study Results](documentation/02-modeling/Regularization%20Study%20Results.md).

To reproduce the reagent evaluation, supply your local reagent literature CSV. To run the exploratory combined comparison, place the cleaned Paper 01 and Paper 18 CSVs in the local path above and prepare the reagent observations first.

```bash
python -m src.train_reagent_literature "path/to/Reagents Literature Records.csv" --regularized --out artifacts/reagent-literature-regularized-v1
python -m src.train_three_source_exploratory --match-reagent-acids --leave-one-group-out --out artifacts/combined-exploratory
```
