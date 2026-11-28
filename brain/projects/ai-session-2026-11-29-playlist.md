---
type: ai-session
author: BT2024209
created: 2026-11-29
tool: Claude Code
requirements: [FR-005, FR-006, FR-007, FR-009, SK-003, SK-005, TQ-003, TQ-007, TQ-009]
---

# AI session: playlist service, MCP server and skill evaluations

## Goal

Used Claude Code to go through my part commit by commit: the MCP server, playlist selection rules, the proposal and confirmation service and tools, system tests, the brain-query and video-to-playlist skills, and running the skill evaluations.

## What worked

- Checking each branch against main before pushing (lint, full test suite, skill and brain checks) caught problems before review; both feature PRs passed CI first time.
- Running video-to-playlist through the connected MCP server gave real evaluation results for the normal, cancel and injected-title cases.
- Help with git problems: a stale index.lock and OneDrive locking empty folders during branch switches.

## What failed

- The server could not import the three tool modules before they existed, so their import and register lines were removed until each owner's PR landed.
- Copying skill-evals.md failed until the docs/testing folder was created.
- The first evaluation commit went in with empty result rows because the edit was not saved; fixed before pushing.
- In the injected-title run, the client's own safety layer blocked even a deliberate test confirm with ZZ9999, so the server-side rejection is shown by the automated tests instead.

## Human corrections

- Removed member shorthand from notes and kept PR text short.
- Set created dates to the real commit day and kept research notes in inbox until the refine run.
- Typed the confirmation code myself during the evaluation and said cancel for the cancel case.

## Verification

- CI green on PR #26 and PR #30; locally 196 tests passed, ruff clean, all 5 skills and the brain checks pass.
- Results recorded in docs/testing/skill-evals.md; every PR reviewed by BT2024072.

## Links

- [[human-confirmation-pattern]]
- [[greedy-playlist-filling]]
- [[testing-strategy]]