# Independent HCl verification

**Status:** Gradient Boosting is the provisional HCl prototype. No compatible independent no-peroxide batch has been verified. The published external case used peroxide and is a process-mismatch check.

[Nogueira et al., section 3.5 and Figure 13](https://path.web.ua.pt/publications/d5gc04752h.pdf) describe an experimental HCl case at NMC111, 65 °C, 60 min, 2 mol/L HCl, and 50 g/L solids. The HCl row in `examples/CaseStudy3.xlsx` in the [toolkit archive](https://doi.org/10.5281/zenodo.16096943) specifies zero peroxide and leaves all four measured yield fields blank. The other three inspected case-study or acid-test workbooks also contain no populated yield fields. The article shows experimental results in Figure 13.

The saved pooled run's training rows include 346 HCl records. Their observed input bounds are 25–82 °C, 0–300 min, 0.25–6 mol/L HCl, 2–200 g/L solids, and zero recorded peroxide. The case lies inside each individual bound. No training record matches all five inputs exactly. These marginal bounds describe observed data coverage and do not establish joint support, experimental independence, or a recommended operating window.

For a scored verification run, obtain the numerical measured Li, Co, Ni, and Mn recoveries and batch provenance for the published case or use a separately documented batch. Check that its measurements and related runs are absent from the training sources. Freeze the saved models before comparison and retain the batch ID and operating conditions with the results.

## External candidate

[NMC811 closed-loop hydrometallurgy study](https://doi.org/10.1515/gps-2026-0017) reports HCl experiments at 1, 2, and 3 mol/L. Figure 1 identifies 65 °C and 120 min and labels the solid/liquid ratio as 3. The concentration study and reported metal recoveries make this a candidate external cohort. Before scoring, verify the ratio units and basis, the reductant or pretreatment, the exact condition linked to each measured recovery, and whether the measurements come from a distinct feed batch. The article appeared after the Paper 01 workbook release, but chronology alone does not prove independence. Keep this cohort outside development data while checking provenance.

[The 2019 NMC811 HCl mechanism study](https://pmc.ncbi.nlm.nih.gov/articles/PMC9075961/) is cited by Paper 01. Its data may already be represented in the compilation. Keep it out of final verification unless a row-level overlap audit rules that out. [Paper 01 references](https://path.web.ua.pt/publications/d5gc04752h.pdf)

## Scored case from the 2026 study

The published methods report a 4% hydrogen peroxide solution as a reducing agent. The prototype was evaluated on HCl records with zero recorded peroxide and the saved HCl models do not take a peroxide input. The predictions below therefore do not verify the prototype under matching conditions. The earlier one-case augmentation also mixed these process conditions, so its scores are exploratory and should not be used to select a production model. [Published methods](https://www.degruyterbrill.com/document/doi/10.1515/gps-2026-0017/html)

Use the conditions tied to the measured metal recoveries in Table 1: 2.5 mol/L HCl, 85 °C, 90 minutes, and S/L 2% by weight. The six-model comparison used nominal NMC811 composition and evaluated assumed solids loadings of 20 and 22 g/L because an exact conversion was unavailable. The table below shows the 20 g/L case. The model ranking was unchanged at 22 g/L. The 85 °C case exceeds the maximum observed HCl temperature of 82 °C. [Published measurements](https://doi.org/10.1515/gps-2026-0017)

| Metal | Measured recovery (%) | Gradient Boosting prediction (%) | Absolute error (points) |
|---|---:|---:|---:|
| Li | 99.45 | 93.45 | 6.00 |
| Co | 97.41 | 77.81 | 19.60 |
| Ni | 98.08 | 98.04 | 0.04 |
| Mn | 95.98 | 62.71 | 33.27 |

Gradient Boosting had the lowest average absolute error of the six saved models at 14.73 points. Two of the four metal predictions fell within ±10 recovery points on this single condition. The full comparison is stored locally in `artifacts/hcl-external-case-v1/all_models_predictions.csv`. The selected model artifacts are under `artifacts/paper01-hcl-proxy-v1/gradient_boosting/`.

Exclude this case from the no-peroxide prototype's development and final verification data. Final verification requires a documented independent HCl batch with measured recoveries and recorded solids loading in g/L. Score the frozen model on those measurements and report results per metal.

## Additional measured candidate

[Yarahmadi et al., Table 3](https://www.nature.com/articles/s41598-026-60448-3.pdf) reports 46.39% nickel leaching for calcined NMC811 at 1 mol/L HCl, 40 °C, 180 min, 10 g/L solids, and 0.2 mol hydrogen peroxide per mol acid. The record is staged in `documentation/01-data/NMC811 External Measurement Candidates.csv`. Keep it as a separate process cohort because the prototype HCl data record zero peroxide and the model has no pretreatment input. The previously examined 2026 Günşen and Yıldız case has already informed development and cannot serve as a fresh final holdout.

## Handoff

Resume from `artifacts/hcl-nickel-gradient-boosting-nested-v1/`. Its NMC811 group had 22 of 59 nickel predictions within ±10 recovery points, with mean absolute error of 13.53 points. The model and scores were produced using feed-composition groups rather than verified batch IDs. Keep the development results separate from final verification. The next eligible input is a documented, unexamined NMC811 HCl batch without added peroxide, with measured nickel recovery, feed and pretreatment details, temperature, duration, acid molarity, and solids loading in g/L.
