---
title: LLM Wiki Method for the Battery Recovery Project
created: 2026-11-07
updated: 2026-11-07
tags: [llm-wiki, documentation-method, provenance]
sources: ["../LLM-Wiki/llm-wiki.md", "../LLM-Wiki/LLM_WIKI_DOCUMENTATION.md"]
status: active
---

# LLM Wiki Method for the Battery Recovery Project

## Summary

The wiki keeps original research files and datasets as source material. The notes in this folder link evidence and decisions, and are maintained through source-based intake, queries, and reviews.

## Three-layer organization

1. **Raw sources:** Research papers, dataset files, and existing project documents outside this wiki. Treat them as read-only.
2. **Project wiki:** The linked Markdown notes in this folder. They summarize evidence, decisions, and unresolved questions without replacing the sources.
3. **Schema:** `AGENTS.md` defines how a future LLM agent should cite, update, and review this wiki.

## Ingest workflow

When adding a paper, dataset, or project decision:

1. Identify its source path, version/date, and access/license notes.
2. Search `index.md` and existing pages for related content.
3. Create or update a source note; cite page, table, sheet, or row locations where possible.
4. Update synthesis pages only where the new evidence changes or clarifies the project understanding.
5. Record conflicts and uncertainty instead of silently resolving them.
6. Update `index.md`, append a dated entry to `log.md`, and report changed pages for human review.

## Query workflow

Start at `index.md`, read relevant synthesis pages, and follow source paths for important claims. Answer with links and distinguish what the source states from project interpretation. If a reusable answer is added as a new page, update the index and log.

## Lint workflow

Review internal links, missing citations, unsupported metrics, outdated decisions, duplicate notes, chemistry/process compatibility, and whether each important page appears in the index. Lint findings are recommendations; do not rewrite broad sections without evidence.

## How this differs from query-only RAG

Retrieval-Augmented Generation (RAG) searches source passages when a question is asked. This wiki keeps reviewed summaries and links between sources. RAG can supplement it as the source collection grows, while provenance and human review remain necessary.

## Supervision

Use close human review when ingesting a new source family, changing target definitions, reconciling conflicts, or modifying project scope. Routine index/log maintenance can be delegated after review rules are established. Do not automate scientific compatibility decisions from filenames alone.

## Tooling notes

Obsidian is an optional viewer for backlinks and graph navigation. Git history is the change audit. Additional search tools or plugins are optional and should be introduced only when the wiki index is no longer adequate.
