# Battery recovery LLM Wiki rules

This wiki documents the college project predicting Li, Co, Ni, and Mn recovery from spent lithium-ion batteries.

## Evidence rules
- Treat raw datasets and source quotations as read-only evidence. A user-requested Humanizer pass may revise prose in Markdown reports, including source-adjacent reports, while preserving their claims and evidence.
- Cite every factual claim with a relative source path and section/table when available.
- Mark conclusions as `documented`, `analysis`, or `open question` where provenance may otherwise be unclear.
- Do not turn model scores from papers into expected project performance.
- Keep different feed chemistries and process families separate unless compatibility is demonstrated.
- Never describe SOH/RUL prediction as metal-recovery prediction.
- Do not invent experimental records, units, or target definitions.

## Operations
- Before ingesting, search `index.md` and existing notes to avoid duplicates.
- On ingest, create/update a source note, update relevant synthesis notes, update `index.md`, and append to `log.md`.
- On query, answer from wiki notes and follow citations to the project source files when needed.
- On lint, check links, claims without citations, conflicts, stale decisions, and source-group compatibility.
- Report proposed or completed changes and preserve raw project data.
- Use close human review for new source families, target-definition changes, conflicts, and scope changes; do not automate compatibility judgments from filenames.

## Page format
Use frontmatter with title, created, updated, tags, sources, and status. Use Summary, Evidence, Implications, and Open questions sections where relevant.

## Writing style
- Use the Humanizer skill at `.agents/skills/humanizer/SKILL.md` when drafting or revising project documentation and other prose in this repository.
- Write in plain, direct language for the intended reader. Keep technical meaning, evidence, citations, and uncertainty intact.
- Treat code, commands, paths, YAML frontmatter, tables of measured data, and source quotations as fixed unless the task asks to change them.
