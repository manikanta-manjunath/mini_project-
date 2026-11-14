---
title: "Artificial Neural Network Regression"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, regression, battery-recovery]
sources:
  - "../../../src/models/ann.py"
  - "../../../src/models/recovery.py"
  - "../../../artifacts/paper01-exploratory-v1/run.json"
  - "../../../artifacts/paper18-exploratory-v1/run.json"
  - "../../../artifacts/paper01-exploratory-v1/ann/Li/model.joblib"
status: documented
---

# Artificial Neural Network Regression

## What the model learns

The project uses a **multilayer perceptron**, a feed-forward neural network. Each neuron combines values from the previous layer using learned weights and a bias. The hidden layers apply ReLU, `max(0, z)`, to the resulting values. This allows the network to combine process inputs nonlinearly. The final layer produces one continuous output for the selected metal. [Project builder](../../../src/models/ann.py)

Training compares the output with standardized measured recovery, computes a loss, and uses backpropagation to calculate how changes to each weight affect that loss. The Adam optimizer updates those weights. The builder sets hidden layers of **64 and 32 units**, a **1,000-iteration cap**, and the run seed.

## Follow the lithium estimate

The saved Paper 01 network receives a **20-component** vector after numeric processing and acid encoding. On the [two-minute run](README.md#follow-one-measured-run), 35 of the 64 first-layer activations and 16 of the 32 second-layer activations are positive. The last layer produces about **−0.4516** on the standardized target scale. Reversing the transformation gives `79.44 + 20.99 × (−0.4516) ≈ 69.96%`. The predicted recovery differs from the measured result by 14.40 percentage points.

## Why it can work for leaching

Hidden units can combine several related process inputs, such as time, temperature, and acid concentration. The network has many trainable weights relative to the number of independent study groups in small datasets. Check training and grouped validation error together. Repeat a run with several seeds to observe how much the fitted predictions vary. Keep feature scaling inside the fold and compare a smaller network when grouped performance is unstable.

## Recorded results by metal

| Metal | Paper 01 MAE | Paper 01 within ±10 pp | Paper 18 MAE | Paper 18 within ±10 pp |
|---|---:|---:|---:|---:|
| Li | 20.50 | 35.0% | 20.43 | 21.9% |
| Co | 19.20 | 36.8% | 20.07 | 27.7% |
| Ni | 20.42 | 36.1% | 22.37 | 23.4% |
| Mn | 24.73 | 34.2% | 19.30 | 36.5% |

MAE is in percentage points. These saved exploratory comparisons held out feed-and-acid proxy groups. Paper 01 scored 266 labels per metal and Paper 18 scored 274 per metal. The papers used different source-specific input contracts. The [model lab](README.md#follow-one-measured-run) shows a single prediction so you can compare it with these aggregate scores. [Evaluation guide](../05b-training-and-evaluation.md)

[Project implementation](../../../src/models/ann.py) · [Algorithm reference](https://scikit-learn.org/stable/modules/neural_networks_supervised.html) · [All model lessons](README.md)
