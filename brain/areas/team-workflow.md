---
type: area
author: BT2024192
created: 2026-11-22
tags: [process, git]
requirements: [CON-003, SE-001]
---

# Team workflow

Full rules: `docs/branching-strategy.md`. Summary:

- `main` is protected: no direct pushes, every change via PR, ≥ 1 approval from a **non-author**
  (CON-003), CI must be green.
- One GitHub Issue per task or defect. Branch name: `<type>/<issue-no>-<short-name>`, e.g.
  `feat/12-similar-videos`, `brain/20-ingest-quota`, `docs/31-adr-0003`, `fix/40-quota-leak`.
- Commit messages follow Conventional Commits and mention requirement IDs:
  `feat(similarity): rank by TF-IDF cosine (FR-001)`.
- PRs use the template: linked issue, requirement IDs, tests, AI assistance used and how it was
  verified, checklist ("I can explain every line").
- Merge with **"Create a merge commit"** so every individual commit stays visible in history (SB-6).
- After merging, update `docs/traceability.csv` with the PR number.
- Significant AI sessions → an `ai-session` note (template in `brain/_templates/`).

## Links

- [[para-second-brain-method]]
- [[testing-strategy]]
- [[youtube-mcp-project]]
