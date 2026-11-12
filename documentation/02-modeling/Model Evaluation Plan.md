# Metal Recovery Model Evaluation Plan

## Project objective

Predict the recovery percentage of lithium (Li), cobalt (Co), nickel (Ni), and manganese (Mn) from spent lithium-ion batteries using experimental battery composition and leaching-process conditions.

This is a **regression** task: the outputs are continuous recovery values. The project will compare four regressors:

1. Random Forest Regressor
2. Artificial Neural Network (ANN) regressor
3. Support Vector Regression (SVR)
4. Kernel Ridge Regression (KRR)

No model is assumed to be best in advance. The final model will be selected from validation results.

## Evaluation approach

- Compare models using the same eligible records, target definition, and validation folds for each metal.
- Keep records from the same physical experiment or source group together in a fold. Where source identifiers are reliable, use grouped validation by experiment and assess generalization to unseen sources separately.
- Fit imputation, encoding, scaling, and other learned preprocessing steps using only each training fold. Apply the fitted transformations to that fold's validation data.
- Scale numeric inputs for ANN, SVR, and KRR within the preprocessing pipeline. Random Forest generally does not require feature scaling.
- Do not use training-set scores as the reported estimate of model performance.
- Report results separately for Li, Co, Ni, and Mn. Do not pool incompatible experimental conditions or target definitions merely to increase sample count.

## Metrics

Report the following on held-out validation predictions for every model and metal:

- **MAE (percentage points):** mean absolute difference between predicted and measured recovery. This is the primary selection metric; lower is better.
- **RMSE (percentage points):** root mean squared error, which gives larger errors more influence; lower is better.
- **R²:** proportion of target variation explained relative to a mean-value baseline; higher is better. R² may be negative when predictions are worse than that baseline.
- **Within-tolerance rate:** percentage of predictions whose absolute error is no more than 10 percentage points.

Recovery values must use one consistent scale during evaluation (either 0–100 percent or 0–1 fraction). If both forms exist in source data, verify that they are equivalent and evaluate against only one representation of each target.

## Project goal

The requested aspirational goal is for **95% of held-out predictions to fall within ±10 percentage points** of measured recovery, reported separately for each metal. This is a project target, not a guaranteed result. Report the achieved tolerance rate together with MAE, RMSE, and R²; never label the tolerance rate as generic accuracy or as classification precision.

## Model selection

Select the model with the lowest grouped-validation MAE for each metal, then review its RMSE, R², and within-tolerance rate. If different models perform best for different metals, report that clearly rather than forcing one model to win every target. Preserve fold-level results and document any limitations from small sample sizes, missing values, source differences, or limited generalization.

## Scope boundary

This plan covers model evaluation criteria and validation design. It does not claim that models have been trained or evaluated, and it includes no fabricated accuracy or performance results.
