---
title: "Chapter 2 Literature Survey"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, battery-recovery]
sources:
  - "mini-project_synopsis.docx, Chapter 2 and References"
  - "REVIEW-1.pptx, slides 5\u20139 and 17"
  - "ML based_Lithium_Battery_Recycling_outline.pptx, slides 2, 5 and 7"
  - "../03-research/Harvard References.md"
status: documented
---

# Chapter 2 Literature Survey

## 2.1 Existing systems

Read across process families to understand what each methodology can teach. When writing your literature matrix, capture the feed, leachant, targets, data source, split strategy, and scope of experimental verification. A paper’s accuracy tells you about its own test protocol. [Synopsis, Chapter 2 and Review 1, slides 5–8](07-references.md#project-materials)

| Research thread | Examples from the materials | What to examine |
|---|---|---|
| Multi-metal leaching regression | Nogueira et al. and Niu et al. | Whether data span several feed compositions or acids, how predictions are evaluated, and which economic or environmental quantities are estimated. |
| Organic acid prediction and inverse design | Ren et al. | How acid descriptors and operating conditions support candidate selection for ternary battery material. |
| Neural and symbolic prediction | Ebrahimzade et al. studies | Which metals and leaching systems the models cover. Check whether kinetics and final recovery share a target definition. |
| Small-cohort and specialized methods | Eray, Wilamowska-Zawłocka et al., and Vijayaraghavan et al. | How NMC scope, kernel models, or ultrasound-assisted conditions affect comparisons with the project data. |
| Different process families | Zhou et al. on deep eutectic solvents, Kang et al. on chelating extraction, and Fatriansyah et al. on bioleaching | Which operating variables and target definitions would have to agree before reuse in acid-leaching models. |
| Optimization and environmental assessment | E et al., Daware et al., and Wagner-Wenz et al. | The objectives, optimization constraints, validation evidence, and the boundary used for impact reporting. |
| Interpretable models and mechanism studies | Huang et al. and Hu et al. | How sulfuric acid–peroxide inputs or kinetic information inform the model, and what inputs would be available at prediction time. |
| Reviews and chemistry-specific studies | Korde et al. on AI across recycling routes, Feng et al. on LFP leaching, and Valizadeh et al. on lithium recycling prediction | Which findings are secondary evidence and which are specific to a chemistry, process, or target. |

See [Paper 01, the base paper](07-references.md#base-paper), [Papers 02–21, the supporting papers](07-references.md#supporting-papers), and the [21-paper intake register](../03-research/21-Paper%20Data%20Intake%20Register.md).

## 2.2 Research gaps and project response

| Research gap | Project response | Evidence a student should produce |
|---|---|---|
| Literature observations span incompatible feeds, units, and leaching routes. | Audit the source and preserve a separate cohort until compatibility is established. | Source register, data dictionary, and inclusion or exclusion decisions. |
| Related experiments can leak across train and test. | Group rows by study or batch where traceable and label proxy groups explicitly. | Split manifest with group definitions and no overlap across partitions. |
| A pooled score can hide weak performance for a metal or acid. | Compare regressors and a baseline on shared folds, and report errors by metal and source. | Score tables with denominators and error plots. |
| Model associations leave questions about which process variables matter. | Plan importance analysis for supported inputs and targeted tests for candidate effects. | Feature analysis linked to held-out performance and a bounded follow-up experiment proposal. |
| Selecting a promising condition requires considering multiple outcomes. | Propose a constrained search for higher Li recovery, suitable co-leaching, and lower resource use. | Objective definitions, feasible search space, candidate trade-offs, and a validation plan. |

[Synopsis, Sections 2.2 and 3.2 and outline, slides 5–7](07-references.md#project-materials)

### Before comparing published methods

The outline discusses Taguchi L25 and grey relational analysis in a separate leaching study. Taguchi L25 refers to a 25-run design in that source context. Grey relational analysis combines multiple responses into a comparison score. The deck uses that study to motivate a follow-up prediction and optimization workflow. Keep it distinct from Nogueira et al., the synopsis’s base ML paper. Verify the underlying study citation before quoting the design in a report. [Outline, slides 2 and 7](07-references.md#project-materials) · [Nogueira et al.](https://pubs.rsc.org/en/content/articlehtml/2026/gc/d5gc04752h)

Review 1 proposes investigating the pairwise difference approach from the base paper. In this approach a model learns differences in response between pairs of observations. A known reference response can then anchor an estimate for a new condition. To evaluate it, split the original experiments first and construct fitting pairs from training observations only. Compare it with direct regression on the same held-out original groups. [Review 1, slides 3 and 5](07-references.md#project-materials) · [Nogueira et al., methodology](https://pubs.rsc.org/en/content/articlehtml/2026/gc/d5gc04752h)
