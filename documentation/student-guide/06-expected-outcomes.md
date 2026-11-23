---
title: "Chapter 6 Expected Outcomes"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, battery-recovery]
sources:
  - "mini-project_synopsis.docx, Chapter 6"
  - "REVIEW-1.pptx, slides 15\u201316"
  - "ML based_Lithium_Battery_Recycling_outline.pptx, slides 6\u20138"
  - "../../README.md"
  - "../02-modeling/Exploratory Model Results.md"
status: documented
---

# Chapter 6 Expected Outcomes

## Expected deliverables and current evidence

| Synopsis outcome | Evidence available and work to complete |
|---|---|
| Experimental leaching dataset | Existing source-specific preparation and literature intake support initial work. A new black-mass study should record feed and batch IDs, operating conditions, measured targets, and assay provenance. |
| Predictive models and comparison | The repository contains the five comparison candidates, a median baseline, exploratory evaluations, and saved-pipeline prediction code. Independent validation is a follow-up step. |
| Important process parameters | Plan held-out feature-importance analysis or SHAP where the method fits the model. Report how correlated inputs and cohort coverage affect the interpretation. |
| Optimized conditions | Define a feasible candidate search domain and explicit objectives. A GA or NSGA-II study can compare trade-offs across lithium recovery, co-leaching, and process inputs. |
| Laboratory validation | Freeze the model and candidate settings. Record new batches and assays independently, then compare predicted and observed recoveries by metal. |
| Sustainability assessment | Record reagent quantities, reaction time, energy use and the basis for the comparison. Carry measured and estimated quantities with their units and uncertainty. |
| Decision support | Bundle the data dictionary, split manifest, metrics, model, and operating domain so another student can reproduce and interpret the results. |

[Synopsis, Chapter 6 and outline, slide 8](07-references.md#project-materials) · [Exploratory results](../02-modeling/Exploratory%20Model%20Results.md) · [Development roadmap](../00-project/Development%20and%20Deployment%20Roadmap.md)

## From initial prediction to a follow-up experiment

1. Identify conditions with poor coverage or large held-out errors. Select a question about a defined feed, acid, and response that can be tested in the lab.
2. Define feasible bounds from the approved experimental domain. Specify a lithium objective and a selectivity criterion, such as minimum Li recovery with limits on specific co-leached metals, when all targets have adequate evidence.
3. Compare candidate conditions and document disagreements between the objectives. A Pareto set can show which conditions require sacrificing one outcome to improve another.
4. Record the model version, expected outcomes, and limitations before getting measurements. Keep the new experimental group separate from development until the frozen-model comparison is complete.
5. Document deviations, observed recovery by metal, absolute error, and measured process inputs. Use the results to decide where more coverage is needed.

[Outline, slides 3 and 6–8](07-references.md#project-materials) · [Model evaluation plan](../02-modeling/Model%20Evaluation%20Plan.md)

### Interpret and compare candidate conditions

Start with a model that has acceptable held-out evidence in the intended domain. An importance analysis can rank features by how much the fitted model uses them. For a local explanation, SHAP can show which features contribute to an individual prediction relative to its reference value. Check whether correlated variables share or exchange importance across folds. Use the result to formulate a question for an experiment. [Outline, slides 5–6](07-references.md#project-materials)

In a follow-up search, write each candidate as a combination of process inputs within the allowed domain. A genetic algorithm can search a single objective or an aggregate score. NSGA-II can maintain candidates that trade off separate objectives, such as estimated lithium recovery and reagent demand. Report how each objective was measured or estimated. For resource comparisons, choose a shared basis such as per unit of dry feed and record which process stages count toward energy and chemical use. [Synopsis, Sections 3.2 and 6 and outline, slides 5–8](07-references.md#project-materials)

## Review milestones

| Milestone | Evidence for a student review |
|---|---|
| Literature and requirements | Cite the chosen studies, target definitions, and approved scope. |
| Data intake and coverage | Show the data contract, counts per metal and group, and eligibility decisions. |
| Model comparison | Present the split design, baseline, error metrics, and example predictions. |
| Demonstration | Run a reproducible command with one reviewed conditions CSV and explain the supported domain. |
| Follow-up validation | Present a plan for freeze, independent measurements, and resource reporting. |

Progress for this guide is grounded in the repository’s battery project files. The project review materials also supply an outline for communicating milestones. [Review 1, slides 14–15](07-references.md#project-materials) · [Repository workflow](../../README.md)

## Sustainable Development Goals

- **SDG 12 · Responsible Consumption and Production, target 12.5.** Screening recovery conditions can support research on recycling and resource recovery. Measure material recovery and track reagent and energy inputs to assess the relevance of a specific experiment. [UN Goal 12](https://sdgs.un.org/goals/goal12)
- **SDG 9 · Industry, Innovation and Infrastructure, target 9.5.** A reproducible dataset and model comparison contribute to research capacity in battery recycling. The evidence at mini-project scale is the documented research workflow and its results. [UN Goal 9](https://sdgs.un.org/goals/goal9)

[Review 1, slide 16](07-references.md#project-materials)
