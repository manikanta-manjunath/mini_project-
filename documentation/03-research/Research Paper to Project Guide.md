# Research Paper to Project Guide: Battery Metal Recovery Prediction

## 1. Purpose of this guide

This document translates the project’s selected base paper into an actionable plan for developing, evaluating, and deploying the college mini-project. It is based on the local paper PDF and notes for Nogueira et al. (2026), along with the project scope and the decisions made in this chat.

**Project goal:** predict leaching recovery (%) for lithium (Li), cobalt (Co), nickel (Ni), and manganese (Mn) from spent lithium-ion battery material using experimental feedstock and leaching-condition data.

**Selected base paper:** André Nogueira et al., “An applied machine learning framework for waste lithium-ion battery leaching with integrated preliminary environmental and economic assessment,” *Green Chemistry*, 2026, 28, 277–294. [DOI: 10.1039/D5GC04752H](https://doi.org/10.1039/D5GC04752H). The paper’s open toolkit/data archive is [Zenodo 16096943](https://doi.org/10.5281/zenodo.16096943).

## 2. What the paper contributes

The paper treats battery leaching as a supervised regression problem. It compiles measurements from literature, harmonizes experimental conditions, predicts metal extraction yields, and links predictions to preliminary reagent-cost and heating/environment indicators. It also studies pairwise-difference (PD) learning as a way to use relationships between experimental observations in a small-data domain.

The paper reports a test-set coefficient of determination of **R² = 0.933** for its developed framework. This is a result for that paper’s data, features, split, and model; it is not a performance guarantee for this project. The paper’s described comparison includes Random Forest, gradient-boosted trees (including GBR/XGBoost/LightGBM variants), and ANN/PD variants in its reported analyses. Confirm exact table-to-model results and preprocessing against the published article/toolkit before claiming a numerical reproduction.

### Why it is relevant

- It predicts the same four metal leaching outcomes in scope: Li, Co, Ni, and Mn.
- It uses process variables relevant to the current data: temperature, time, leachant concentration/type, reductant dosage, solid-to-liquid ratio, and feed/cathode chemistry.
- It explicitly addresses small, literature-compiled experimental datasets and heterogeneous reporting.
- It demonstrates why prediction should support process screening rather than be presented as a substitute for laboratory validation.

### What should not be copied uncritically

- Do not treat rows from different papers, battery chemistries, process stages, or target definitions as interchangeable.
- Do not create pairwise-difference observations across train/validation boundaries. The pairs must be generated inside each training fold only, otherwise derived pairs can leak held-out observations.
- Do not describe the paper’s R² as “93.3% accuracy.” R² is a regression metric and differs from a tolerance-based success rate.
- Do not assume its reported performance will transfer to the expanded local dataset or to the new industrial black-mass/electrodialysis source.
- Do not infer unreported units, target definitions, or missing experimental conditions.

## 3. Project decisions and model comparison

The project plans to compare four regression algorithms:

1. **Random Forest Regressor (RF):** nonlinear tree-ensemble baseline; usually no feature scaling needed.
2. **Artificial Neural Network (ANN):** flexible nonlinear function; scale numeric inputs and use regularization/early stopping because the dataset is small.
3. **Support Vector Regression (SVR):** kernel regressor suitable for small/medium tabular datasets; scale features and tune kernel/regularization parameters within CV.
4. **Kernel Ridge Regression (KRR):** regularized kernel method; scale inputs and tune kernel and regularization within CV.

This is a reasonable student-project comparison, but it differs from the base paper’s principal tree-boosting emphasis. State this as an adaptation: RF provides a tree baseline, while ANN/SVR/KRR compare neural and kernel methods. Optionally add Gradient Boosting as a paper-aligned benchmark only if project time and scope allow; it is not required for the four-model comparison already selected.

Use one model per metal or a multi-output design only if the available rows genuinely contain all four targets for the same experimental run. Paper 18 is long-form/metal-specific in the current project files, while Paper 01 contains multiple target columns; do not reshape or pool without explicitly preserving experiment IDs and defining target semantics.

## 4. Dataset contract: what one training record must mean

Before training, define one observation as one measured leaching experiment (or one experiment-metal measurement in a documented long table). Retain at minimum:

| Field group | Candidate content | Rule |
|---|---|---|
| Traceability | source paper/file, source row, DOI/reference, experiment/batch ID | Keep for audit and grouped validation; never use as a numeric predictor by default. |
| Feedstock | cathode chemistry, feed composition or elemental content, feed type | Retain if present and measured; distinguish LFP from NMC/LCO/LMO. |
| Leaching inputs | temperature, duration, acid/leachant identity and concentration, reductant and dosage, solid-to-liquid ratio | Standardize units only when source unit is known. |
| Targets | Li, Co, Ni, Mn extraction/leaching recovery (%) | Record definition, analytical basis, and whether value is measured or calculated. |
| Data-quality fields | missingness flags, source-unit fields, cleaning notes | Keep for provenance; do not silently replace missingness with zero. |

Keep the target definition specific: “leaching efficiency” usually means fraction of an element extracted to solution relative to its initial amount, but verify each paper’s formula and measurement basis. A product-stream concentration by itself is not a recovery percentage.

## 5. Dataset integration decision

### Current core datasets

- Paper 01: 913 source rows in the cleaned file; 6 exact duplicate rows were observed in the previous audit. It has four metal target columns and process/chemistry fields.
- Paper 18: 4,356 source rows in the cleaned file; metal-specific recovery outcomes and a different schema. Missing target values were observed in 41 rows in the prior audit.
- These sources may be compared through carefully mapped common fields, but should retain `source_paper_id`, source row, experiment grouping, and original feature/target fields. Confirm overlap and target definitions before vertically concatenating.

### New 4TU / Researchdata.se industrial-waste source

Files inspected from the user’s downloads include semicolon-delimited CSVs and ODS workbooks. The README describes 2024–2025 experimental work on mixed LFP/NMC black mass, leaching, precipitation, electrochemical purification, ICP-OES, and XRD.

- The leaching ODS sheets are potentially relevant, but their complex layouts need careful extraction and review. They are a **candidate source group**, not yet validated model rows.
- The 30-row black-mass CSV lists product streams, masses, and elemental concentrations; it does not alone establish a per-experiment recovery target paired to leaching conditions.
- The 11-row solids composition CSV is characterization data.
- The 23-row electrodialysis CSV and 3,007-row current log describe downstream purification runs, not the leaching target by themselves.
- The 1,413-row thermogravimetric CSV is material-analysis/time-series data, not direct leaching recovery data.
- Preserve LFP and NMC experimental conditions separately. Downstream process data should not be pooled with batch leaching unless the same experiment ID and a defensible recovery target can be linked.

Before accepting a new source, write a compatibility decision for its process, feedstock, units, and recovery formula. If no direct target exists, exclude it from supervised recovery modeling but keep it as contextual or future-work data.

## 6. Development workflow

### Stage A — Freeze source data and provenance

1. Store originals read-only in a raw/source directory and record source URL/DOI, retrieval date, license, and file checksum.
2. Build a source inventory: file, sheet/table, row count, columns, declared units, target availability, and source citation.
3. Assign stable source-row and experiment IDs. Never synthesize IDs from row order after sorting; derive them from stable source identifiers or a documented hash.
4. Keep a cleaning log that records each row removed, the rule, and its evidence.

### Stage B — Validate and harmonize

1. Parse delimiters and decimal conventions explicitly; the new source CSVs use semicolon delimiters.
2. Convert known units into canonical units: temperature °C, time min, acid concentration mol/L, S/L g/L, and recovery percent 0–100. Preserve original values and source units in separate columns or the raw archive.
3. Normalize categorical labels conservatively (e.g., acid identity and cathode chemistry), retaining original text.
4. Verify Celsius/Kelvin aliases agree where both occur. Check target percent/fraction pairs for equivalence.
5. Identify exact duplicates and likely repeated/related experiments. Remove only confirmed duplicates; repeated measurements may be valid replicates and should be grouped, not discarded.
6. Flag outliers with robust summaries/plots and investigate against the source. Do not delete a point only because it is statistically extreme.
7. Treat structurally inapplicable chemistry descriptors (for example, unavailable dissociation constants for acids with fewer ionizable protons) separately from accidental missing values. Use missingness indicators where justified.

### Stage C — Define prediction tasks

- Establish a single target scale and definition per source/metal.
- Primary options: one regressor per metal using only rows with that metal’s observed target, or a multi-output model only where all metal targets correspond to the same run.
- Keep source and experiment identifiers out of predictor features.
- Exclude post-leaching measurements, final product composition, calculated recovery, or any variable derived from the target from the feature set. These cause target leakage.
- If the intended use is predicting recovery before running the experiment, only use variables available before or at the start of leaching.

### Stage D — Build reproducible model pipelines

Use scikit-learn `Pipeline`/`ColumnTransformer` so imputation, encoding, and scaling are fit only on training folds.

- Numeric predictors: median imputation plus missingness flags where suitable.
- Categorical predictors: most-frequent imputation and one-hot encoding with unknown-category handling.
- Scaling: apply to ANN/SVR/KRR; no scaler required for RF. Keep preprocessing inside the CV pipeline.
- Bound predicted recoveries to the physically valid 0–100 range only if scientifically justified and applied consistently; report if clipping is used.
- Set and record all random seeds, package versions, hyperparameter ranges, and code commit.

### Stage E — Compare models fairly

1. Use identical eligible records and grouped folds for RF, ANN, SVR, and KRR for a given target.
2. Group repeated metal observations from the same physical experiment together. Prefer experiment/batch grouping. For a stronger transfer test, hold out a literature source/paper when there are enough independent sources.
3. Never random-split rows when related records, replicates, or multi-metal measurements can cross partitions.
4. Tune hyperparameters only within the training portion of each outer fold (nested grouped CV when feasible). Keep a final untouched source/holdout only if the dataset has enough independent groups.
5. Report fold-level results and mean with standard deviation; report each metal separately.

### Metrics and the agreed project goal

This is a regression task, not classification. Report:

- **MAE (percentage points):** primary model-selection metric; lower is better.
- **RMSE (percentage points):** highlights large misses; lower is better.
- **R²:** variance explained against the validation-fold mean baseline; higher is better and can be negative.
- **Within ±10 percentage points:** fraction of held-out recovery predictions within the agreed tolerance. The aspirational goal is 90%; 80–85% would still be informative. Never claim the goal before validation.

Report all four metrics per metal and model. Do not call R² or the tolerance rate generic “accuracy.”

## 7. Testing plan

### Data/pipeline tests

- Every target is numeric and within 0–100 after canonicalization.
- No blank target enters supervised training.
- Celsius/Kelvin aliases agree within a small numeric tolerance where both are present.
- Fraction targets map correctly to percentage targets where both are present.
- Source IDs and experiment groups are non-null and stable.
- No group appears in both train and validation partitions.
- No exact duplicate observation crosses partitions.
- Preprocessing is refit separately in every fold; validation values do not affect medians, encoders, or scalers.
- The pipeline can load each source and emits a clear error when expected columns are absent; do not silently guess columns.

### Model tests

- Compare against a simple training-fold mean/median baseline.
- Check residuals and predicted-vs-observed plots by metal, source, and chemistry.
- Check errors across target ranges, acid classes, and cathode chemistries; an overall score can hide poor subgroup behavior.
- Check predictions for physical bounds and flag out-of-domain inputs using the observed training ranges or a distance-based applicability check.
- Save trained pipelines, metadata, data hashes, fold definitions, and metrics together. Do not save a bare estimator without its preprocessing.

### Acceptance/reporting

Do not promise a minimum result. Report achieved grouped-CV MAE/RMSE/R²/within-tolerance rate and limitations. Treat ≥90% within ±10 points as a goal, not a pass criterion until supervisors agree it is scientifically meaningful for all four metals.

## 8. Deployment plan

Deployment is a later phase, after validation is complete.

1. Package one versioned preprocessing-plus-model pipeline per metal (or a validated multi-output pipeline).
2. Create an input schema with explicit units and acceptable ranges. Require acid/leachant identity, feed chemistry, and all features the selected pipeline expects.
3. Validate input types, missing fields, and units before prediction. Do not silently default missing values to zero.
4. Add domain-of-applicability warnings for conditions outside the training support. Show the warning beside the prediction.
5. Return metal recovery estimates, uncertainty/validation context where available, and units. Do not claim laboratory certainty.
6. Log model version and input schema without collecting unnecessary personal data.
7. Deploy as a small Streamlit app for a student demonstration; pin dependencies and include setup instructions. A FastAPI service is optional if API deployment is a stated requirement.
8. Test the deployed artifact against saved validation examples and confirm prediction parity with the local pipeline before release.
9. Document model card details: data sources/licenses, target definitions, performance by metal/source, intended use, limitations, and retraining procedure.

## 9. Suggested repository structure

```text
project/
├── data/
│   ├── raw/                 # original files; never edited
│   ├── interim/             # extracted, traceable tables
│   └── processed/           # source-specific canonical tables
├── src/
│   ├── inventory.py
│   ├── validate_data.py
│   ├── preprocess.py
│   ├── train_compare.py
│   ├── evaluate.py
│   └── app.py
├── reports/
│   ├── data_dictionary.md
│   ├── compatibility_decisions.md
│   └── model_card.md
├── models/                  # versioned complete pipelines
├── tests/
├── requirements.txt
└── README.md
```

## 10. Immediate next actions

1. Finish extracting the relevant leaching sheets from the 4TU ODS workbooks and verify condition-to-target mapping; keep this source separate pending that audit.
2. Reconcile target definitions and source-level overlap for Paper 01 and Paper 18.
3. Build per-metal canonical modeling tables with provenance and group IDs.
4. Implement grouped nested validation pipelines for RF, ANN, SVR, and KRR; use the same folds and report the agreed metrics.
5. Select the final model based on validation evidence, then build and test a small guarded interface.

## 11. Synthesis of the full 21-paper collection

The project tracker contains 21 records. The depth of analysis below reflects the evidence available in the project: six have dedicated paper notes, while the remaining records are summarized from the tracker and access audit. For the latter, treat the summary as a literature-screening note, not an independent full-text critical review. Verify claims against each article before citing detailed numerical findings.

| Paper | Focus documented in project | Value to this project | Use in workflow |
|---|---|---|---|
| 01 | Nogueira et al. (2026), multi-metal leaching ML, pairwise-difference method, cost/environment screening; open toolkit/data | Primary end-to-end methodological benchmark for Li/Co/Ni/Mn recovery | Reproduce data audit and benchmark concepts; keep pairwise augmentation inside training folds; adapt algorithm comparison to RF/ANN/SVR/KRR. |
| 02 | Niu et al. (2023), literature/lab leaching database, RF/XGBoost, parameter effects, GUI | Direct precedent for multi-metal leaching prediction and interpretable process screening | Use as methodological comparison; dataset is listed as author-request/proprietary, so do not claim reproduction from the paper summary alone. |
| 03 | E et al. (2025), reduction roasting followed by water leaching; ML for selective Li and transition-metal separation | Shows a distinct thermal pre-treatment pathway and feature interactions | Keep as a separate process family; do not merge with direct acid leaching unless pathway indicators and compatible targets exist. |
| 04 | Zhou et al. (2024), DES chemical descriptors, solubility and extraction; cGAN/XGBoost/RF/SVR | Informs solvent/chemical feature engineering and cautions about extrapolating to new solvent families | Use descriptors only when chemically defined and available for the modeled leachant; generative solvent design is out of current scope. |
| 05 | Zhang (2024), enterprise economic value prediction (NPV/CBR), SR-BPNN | Context for economic assessment, not metal recovery prediction | Do not use its financial records as training rows or its reported fit as evidence for recovery models. |
| 06 | Korde et al. (2026), review of AI across sorting, disassembly, leaching, and second-life | Provides lifecycle context and data-gap framing | Use for background/taxonomy; it is a review, not a primary recovery dataset. |
| 07 | Ebrahimzade et al. (2018), ANN and H₂SO₄–H₂O₂ leaching kinetics for Li/Co/Ni/Mn | Experimental kinetic precedent and mechanistic context | Extract tables only with explicit units/conditions and source identifiers; hold by experiment. |
| 08 | Ebrahimzade et al. (2019), PSO-ANN prediction of cobalt leaching; 42 runs per tracker | Direct single-metal Co benchmark | Compare reported methods conceptually; raw table extraction/permission status must be resolved before inclusion. |
| 09 | Ebrahimzade et al. (2021), gene-expression programming for Mn recovery | Mn-specific explicit-formula benchmark | Useful for understanding nonlinear recovery response; likely narrow acid/feed domain; keep source group. |
| 10 | Huang et al. (2026), interpretable ML for Li recovery in H₂SO₄–H₂O₂ leaching | Li-only process-effects and explainability comparison | Useful for Li feature effects; not a four-metal dataset. Underlying table access needs confirmation. |
| 11 | Wagner-Wenz et al. (2023), global recycling process and LCA benchmarks (10 extracted tables in project) | Contextual benchmarks for process efficiency and sustainability | Aggregate/comparative tables are not equivalent to individual experiment rows; use for discussion/secondary benchmark only. |
| 12 | Eray (2025), 269 literature-compiled citric-acid NMC records, RF/SHAP per tracker | Potential separate validation cohort for organic-acid leaching | Audit overlap with Papers 02/03 and the existing datasets; do not assume independent observations. |
| 13 | Wilamowska-Zawłocka et al. (2026), KRR for Li/Ni/Co/Mn recovery | Direct algorithm precedent for one of the planned models | Strong conceptual benchmark for KRR; request/verify raw records before reproduction or integration. |
| 14 | Kang et al. (2025), chelating extraction from LTO cathodes | Expands chemistry and chelant process knowledge | Separate LTO chemistry/process group; do not pool with NMC/LCO without demonstrated support. |
| 15 | Fatriansyah et al. (2026), ensemble ML for bioleaching, Li/Co/Ni per tracker | Adds biological extraction as a distinct recovery route | Keep bioleaching separate from acid leaching; transfer learning/domain-shift study only if data support it. |
| 16 | Hu et al. (2026), NCM recovery ML with lab and pilot/industrial data | Important scale-up/generalization context | Potential external validation source; preserve scale and process IDs and test transfer from lab to pilot separately. |
| 17 | Feng et al. (2025), LFP oxidative leaching, Li/Fe and sustainability | Covers a major cathode chemistry omitted by NMC-focused data | Separate LFP task, especially because Co/Ni/Mn targets differ; do not treat absent metals as zero. |
| 18 | Ren et al. (2025), 4,356 organic-acid NMC metal-specific records and inverse design | Largest current project dataset and central organic-acid corpus | Main source for organic-acid modeling; group the four metal rows belonging to one experiment and retain citation provenance. |
| 19 | Valizadeh et al. (2024), methodological review/taxonomy on battery-recycling ML | Supports choices about modeling, features, and evaluation pitfalls | Use for rationale, not training records. |
| 20 | Ebrahimzade et al. (2018), genetic programming for cobalt leaching | Another Co-only symbolic-regression benchmark; closely related author/process family to Paper 08 | Check overlap with Papers 07/08 before adding; near-duplicate experiments across papers are a leakage risk. |
| 21 | Daware et al. (2025), cobalt recovery with ML and multi-objective optimization (SSRN preprint per tracker) | Shows yield-versus-reagent-cost optimization direction | Treat as preprint evidence; verify peer-review/publication status and whether data are experimental or simulated before relying on results. |

### Cross-paper conclusions for this project

1. **There is no scientifically defensible single table of all 21 papers.** The corpus spans direct acid leaching, roasting-water leaching, DES/chelating solvent systems, bioleaching, LFP, LTO, industrial/pilot operations, financial models, LCA benchmarks, and reviews. Their process mechanisms, feed chemistries, target definitions, and measurement units differ.
2. **The four-model comparison is still coherent.** RF, ANN, SVR, and KRR cover tree, neural, and kernel approaches, and the literature includes precedents for RF/ANN/SVR/KRR. The base paper also motivates tree boosting, so Gradient Boosting can be a paper-aligned optional reference model if the scope expands.
3. **Use process-family/source-aware validation.** Group experiments and replicates together; hold out studies/sources for transfer evaluation where enough independent sources exist. Near-related papers from the same labs and copied literature compilations require overlap checks.
4. **Keep prediction-time information only.** Feed composition and pre-leach operating conditions are plausible inputs. Post-leach product composition, final concentration, calculated recovery, or purification-stage measurements can leak the answer if prediction is intended before processing.
5. **Treat the new 4TU black-mass source as a process case study until its target mapping is proven.** Its leaching/ICP tables may permit mass-balance recovery calculations, but exact feed/product pairing, volumes, dilution, and experiment IDs must be documented first. Its electrodialysis, TGA, and XRD series are not direct leach-yield records by default.
6. **Do not use literature-reported high scores as acceptance criteria.** The project’s 90% within ±10 percentage-point objective must be measured on grouped held-out predictions. Report MAE, RMSE, R², and tolerance rate per metal and source group.

### Evidence limitations

The project tracker labels some data as “verified” and includes reported metrics, but those labels are not substitutes for checking source papers and raw tables. Papers 07–21 (except those with dedicated notes or local extracted datasets) are summarized here from tracker/audit descriptions. Some listed dates, dataset availability, and metrics may be provisional or require reconciliation. Do not cite tracker-only details as verified findings until checked against publisher records, full text, and source data.

## 12. References and evidence boundary

- Nogueira, A. et al. (2026). *An applied machine learning framework for waste lithium-ion battery leaching with integrated preliminary environmental and economic assessment*. Green Chemistry, 28, 277–294. [https://doi.org/10.1039/D5GC04752H](https://doi.org/10.1039/D5GC04752H).
- Open toolkit and data archive: [https://doi.org/10.5281/zenodo.16096943](https://doi.org/10.5281/zenodo.16096943).
- Local source materials consulted: `Attachments/Paper 01 - ML Leaching with Environmental and Economic Assessment.pdf`, `01 - Research Papers/Paper 01 - ML Leaching with Environmental and Economic Assessment.md`, `04 - Research Gap/Base Paper Selection and Justification.md`, and `00 - Project Overview/Project Scope and Objectives.md`.

This guide is an implementation plan, not a claim that all described models, tests, or deployment steps have already been completed. Exact paper-level numeric claims should be checked against the published tables and archived toolkit before being included as reproduced findings.
