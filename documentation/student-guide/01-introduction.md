---
title: "Chapter 1 Introduction"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, battery-recovery]
sources:
  - "mini-project_synopsis.docx, Chapter 1"
  - "REVIEW-1.pptx, slide 4"
  - "ML based_Lithium_Battery_Recycling_outline.pptx, slides 2 and 4"
  - "../01-data/Data and Targets.md"
status: documented
---

# Chapter 1 Introduction

## Why leaching is a prediction problem

Recycling can recover metals from spent lithium-ion batteries. After upstream processing, the remaining active material is called black mass. Its composition varies with the battery feed and how it was prepared. During hydrometallurgical leaching, reagents dissolve metals from the solids into a liquid. This project predicts the amount transferred into solution. Product purity is a separate downstream outcome and needs its own measurement and target definition. [Data and targets](../01-data/Data%20and%20Targets.md)

| Process input | What students should record |
|---|---|
| Feed | Battery chemistry, feed description, composition and measurement basis, and pretreatment if available |
| Acid | Reagent identity, final or initial concentration according to the source, and concentration unit |
| Reducing agent | Identity and dose, including the concentration basis and whether a blank means unreported |
| Temperature and time | Reaction temperature and elapsed time at sampling, with units |
| Liquid and solids | The ratio direction and whether the denominator uses dry feed mass or another basis |

In a dataset, several process inputs may change together. A model can learn their associations, but that does not show that changing one variable caused a particular result. Use controlled experiments within a defined process domain to test cause and effect. [Synopsis, Chapter 1](07-references.md#project-materials) · [Outline, slide 4](07-references.md#project-materials)

## What a recovery target means

When the experiment defines recovery as metal transferred to the leach liquid relative to the amount initially in the feed, the target is `100 × metal mass in leach liquid ÷ initial mass of that metal in the feed`. Check the source’s formula, analytical method, and sample basis before using the percentage. An assay concentration alone needs the applicable liquid volume and feed information to support a mass-balance calculation. A recorded zero is an observed outcome. A blank indicates an unavailable value and must remain blank in the curated target column. [Data and targets](../01-data/Data%20and%20Targets.md)

## Student exercise

For one published experiment, identify the feed, the leachant, the metal, the response definition, and the sampling time. Mark which measurements would already be available when a scientist asks the model to predict recovery. Use that list to decide which fields can be predictors. [Dataset preparation](05a-data-preparation.md)
