# Branching strategy and team workflow

Author: BT2024192

## Branches

- `main` – always releasable. **Protected**: no direct pushes, PR required, 1 approving review from
  someone other than the author (CON-003), all CI checks must pass, branch must be up to date.
- Short-lived topic branches, one per GitHub Issue:

| Prefix | Use | Example |
|--------|-----|---------|
| `feat/` | new code | `feat/14-similar-videos` |
| `fix/` | defect fix (+ regression test) | `fix/41-digest-order` |
| `test/` | tests only | `test/22-system-playlist` |
| `docs/` | docs, ADRs | `docs/18-adr-0002` |
| `brain/` | brain notes (SB-5) | `brain/9-ingest-quota-costs` |
| `skill/` | Agent Skills | `skill/25-video-to-playlist` |
| `ci/` | workflows | `ci/3-secret-scan` |

## Flow

1. Create/assign an Issue (template: Task or Defect).
2. `git switch main && git pull` → `git switch -c feat/<issue>-<name>`.
3. Commit small, meaningful steps (Conventional Commits, requirement IDs in the message):
   `feat(playlist): greedy selection under time budget (FR-005)`.
4. `git push -u origin <branch>` → open PR with the template, link `Closes #<issue>`.
5. Request review from the agreed reviewer (rotation below). Reviewer checks code, tests, and that
   the author can explain it. Address comments with new commits.
6. When CI is green and approved → **"Create a merge commit"** (do not squash, so each person's
   commits stay visible in history, SB-6). Delete the branch.
7. Update `docs/traceability.csv` with the PR number.

## Review rotation

| Author | Default reviewer |
|--------|------------------|
| BT2024192 | BT2024001 |
| BT2024072 | BT2024209 |
| BT2024001 | BT2024192 |
| BT2024209 | BT2024072 |

## Releases

- Tags follow SemVer: `v0.1.0` (end of Stage 2), `v0.2.0` (Stage 3), `v1.0.0` (Stage 4).
- Every release adds a section to `CHANGELOG.md` and a GitHub Release with notes.
