# 21-paper data intake register

The project IDs below number the base paper first and the twenty supporting papers after it. This is an initial screen based on the supplied citations, existing local files and the checks noted below. A candidate status does not establish access to usable experimental rows.

| ID | Source | Initial data decision |
|---|---|---|
| 01 | [Nogueira](https://doi.org/10.1039/D5GC04752H) | Local experimental workbook and cleaned CSV. Li/Co/Ni/Mn, feed and leaching conditions. Batch mapping unresolved. |
| 02 | [Niu](https://doi.org/10.1016/j.jclepro.2023.137188) | Priority candidate. Locate paired conditions and measured yields with underlying study IDs. |
| 03 | [E](https://doi.org/10.1039/D4GC05967K) | Roasting and water leaching. Screen separately from direct HCl. |
| 04 | [Zhou](https://doi.org/10.1039/D4GC01418A) | Deep eutectic solvents. Separate domain and verify target definition. |
| 05 | [Vijayaraghavan](https://doi.org/10.1016/j.fub.2026.100221) | Local descriptive statistics only. Look for original ultrasound-assisted runs. |
| 06 | [Korde](https://doi.org/10.1016/j.rser.2025.116180) | Review. Use to trace primary experiments. |
| 07 | [Ebrahimzade (kinetics)](https://doi.org/10.1007/s10163-018-0766-x) | Candidate kinetic series. Recover raw points and group related time observations. |
| 08 | [Ebrahimzade (PSO–ANN)](https://doi.org/10.1007/s10163-019-00933-2) | Cobalt candidate. Check overlap with Papers 07, 09 and 20. |
| 09 | [Ebrahimzade (Mn)](https://doi.org/10.1007/s10163-021-01285-6) | Manganese candidate. Check overlap with the other studies by this team. |
| 10 | [Huang](https://doi.org/10.1016/j.jece.2026.125583) | Lithium candidate. Sulfuric acid/peroxide is separate from HCl. |
| 11 | [Wagner-Wenz](https://doi.org/10.1557/s43581-022-00053-9) | Review with local aggregate tables. Trace primary sources. |
| 12 | [Eray](https://doi.org/10.5281/zenodo.16885948) | Zenodo files list one article PDF and no separate row-level file. Candidate for citation tracing and overlap audit. |
| 13 | [Wilamowska-Zawłocka](https://doi.org/10.1016/j.wasman.2025.115286) | Glycine/ascorbic acid. Candidate distinct process. Seek measured rows. |
| 14 | [Kang](https://doi.org/10.1007/s12613-025-3216-5) | LTO chelation. Separate feedstock and process. |
| 15 | [Fatriansyah](https://doi.org/10.1016/j.rineng.2026.111649) | Bioleaching. Separate process. |
| 16 | [Hu](https://doi.org/10.1016/j.wasman.2025.115265) | Priority candidate. Seek measured NCM runs and lab/pilot identifiers. |
| 17 | [Feng](https://doi.org/10.1016/j.seppur.2025.133334) | LFP candidate. Check whether Fe recovery is measured and retain as a separate cohort. |
| 18 | [Ren](https://doi.org/10.1021/acs.est.5c08681) | Local experimental workbook and cleaned CSV. Metal-specific Li/Co/Ni/Mn observations, organic-acid conditions. Groups semantics unresolved. |
| 19 | [Valizadeh](https://doi.org/10.1016/j.compchemeng.2024.108623) | Local contextual tables. Verify any row-level data before admitting records. |
| 20 | [Ebrahimzade (genetic programming)](https://doi.org/10.1016/j.jece.2018.05.045) | Cobalt candidate. Check overlap with Paper 08 and related series. |
| 21 | [Daware](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5143351) | Preprint candidate. Separate measured experiments from model-generated optimization outputs. |

## Row intake and evaluation

Record each source DOI, table or figure and original row, measured versus digitized status, feed composition and basis, process route, leachant, temperature, duration, acid and reductant dosage, solids loading, measured recovery and units, and any experiment, batch, or study IDs. Keep unavailable values blank. Store derived data separately from the raw source files.

Check new records against both existing compilations before adding them. Keep related measurements together. Audit measurement definitions and process compatibility before pooling. Reserve independent batches or studies before tuning. Fit preprocessing and any pairwise augmentation inside development training folds. Evaluate once on the reserved real measurements and report MAE and the percentage within ±10 recovery points per metal.

The existing two cleaned files provide Li, Co, Ni, and Mn labels. Mg and Fe need their own measured labels. No new experimental rows have been admitted by this initial screen.
