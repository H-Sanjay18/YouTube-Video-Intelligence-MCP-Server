---
type: distilled
author: BT2024001
created: 2026-11-22
tags: [second-brain, process]
requirements: [SB-1, SB-2, SB-5, SB-6, SK-001, SK-002, SK-003]
source: https://fortelabs.com/blog/para/
---

# PARA method and an AI-maintained second brain

## Source

Sources checked on 2026-11-22.

- Tiago Forte, "The PARA Method" (fortelabs.com).
- "How I Built My Second Brain with Obsidian + Claude Code" (course reference): an agent ingests,
  structures and queries a vault guided by a schema file.
- Course SDLC brief section 1.

## Summary

- PARA sorts notes by **actionability**: Projects (deadline), Areas (ongoing), Resources
  (reference), Archive (inactive). New material lands in an Inbox first.
- A **schema file** tells the AI agent the folder rules, note types and frontmatter, so its
  output is consistent and checkable.
- Three workflows keep the vault healthy: **ingest** (add), **refine** (sort, merge, fix links),
  **query** (answer with citations).
- Links (`[[wikilinks]]`) matter more than folders: the graph shows how knowledge connects.

- Review the Inbox regularly so useful material reaches the project or area that needs it.

## Implications

- Our schema file is `brain/README.md`; skills `brain-ingest`, `brain-refine`, `brain-query`
  follow it; `scripts/check_brain.py` enforces it in CI.
- Every brain change goes through a PR (SB-5), and every note has an `author` roll number so
  contributions are visible (SB-6).
- During the viva, `brain-query` walks a requirement from note → ADR → code → test.

## Limits

- An AI can produce plausible but wrong summaries; the human reviewer of the PR must check sources.

## Links

- [[index]] lists the vault’s active notes and unsorted inbox entries.
