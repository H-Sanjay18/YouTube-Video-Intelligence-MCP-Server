# Brain schema (read me first)

This folder is our team's **second brain**: an [Obsidian](https://obsidian.md) vault. Open the
`brain/` folder (not the repo root) as a vault in Obsidian to get links, backlinks and graph view.
AI agents read this file before running `brain-ingest`, `brain-refine` or `brain-query`.

## Folders (PARA)

| Folder       | Put a note here when…                                              | Examples                          |
|--------------|--------------------------------------------------------------------|-----------------------------------|
| `inbox/`     | it is new and not yet sorted (brain-ingest always writes here)     | fresh research summary            |
| `projects/`  | it belongs to an active deliverable with a deadline                | project hub, stage reviews, meetings |
| `areas/`     | it is an ongoing responsibility with no end date                   | testing strategy, security, workflow |
| `resources/` | it is reference material we will look up again                     | API quota table, TF-IDF notes     |
| `archive/`   | it is no longer active (superseded, merged, finished)              | merged duplicates                 |

`index.md` is the entry point. `log.md` records every skill run on the brain (SK-001).

## Frontmatter (checked by `scripts/check_brain.py` in CI)

```yaml
---
type: research | distilled | ai-session | review | meeting | project | area | decision
author: BT2024xxx        # roll number of the person who wrote it (SB-6), or "team"
created: YYYY-MM-DD
tags: [quota, fr-005]     # optional
requirements: [FR-005]    # optional: requirement IDs this note supports (SB-1)
source: https://...       # research/distilled notes
---
```

Required sections by type:

- `research`: `## Source`, `## Summary` (plus `## Implications`, `## Limits`, `## Links` recommended)
- `distilled`: `## Source`, `## Implications` — a *distilled note* is a source-linked synthesis with
  implications, limits and linked decisions. **Every ADR and every skill cites at least one** (SB-3).
- `ai-session`: `## Goal`, `## What worked`, `## What failed`, `## Human corrections`, `## Verification`
- `review`: `## What worked`, `## What did not`, `## What to change` (one per stage, SB-2)

## Linking rules

- Link notes with `[[note-file-name]]` (no `.md`). Links resolve by file name, so **do not rename
  files**; moving between folders is fine.
- Mention requirement IDs (`FR-001`), issues (`#12`) and PRs (`PR #15`) in the text (SB-1).
- Every change to `brain/` goes through a pull request (SB-5).

## Naming

`kebab-case-title.md`. AI sessions: `ai-session-YYYY-MM-DD-<topic>.md`.
Reviews: `stage-N-review.md`. Meetings: `meeting-YYYY-MM-DD-<topic>.md`.
