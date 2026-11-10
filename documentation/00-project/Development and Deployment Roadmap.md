---
title: Development and Deployment Roadmap
created: 2026-11-07
updated: 2026-11-07
tags: [development, testing, deployment]
sources: ["../../../college/mini project/05 - Project Implementation/Testing and Evaluation Plan.md", "../../../college/mini project/05 - Project Implementation/Proposed System Architecture.md", "../../../college/mini project/05 - Project Implementation/Prediction Interface.md"]
status: draft
---

# Development and Deployment Roadmap

1. **Data contract:** Define row unit, target formula, units, source IDs, and permitted prediction-time inputs.
2. **Source audit:** Resolve duplicates, missing labels, source overlap, and compatibility groups; preserve raw data.
3. **Preprocessing pipeline:** Use reproducible per-source transforms; defer fitted imputation/scaling to CV pipelines.
4. **Model comparison:** Train RF, ANN, SVR, KRR with grouped validation; report MAE, RMSE, R², tolerance rate for each metal.
5. **Diagnostics:** Review residuals, target bounds, source/chemistry subgroups, and out-of-domain inputs.
6. **User interface:** Collect only validated inputs with explicit units and provide recovery estimates plus domain warnings.
7. **Deployment verification:** Package preprocessing with estimator, pin dependencies, and compare deployed outputs with known local pipeline examples.

No model training, scores, or deployment should be represented as completed until artifacts and evidence exist.
