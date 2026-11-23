# Development plan and task breakdown (SE-4)

Author: BT2024192 · Agreed by all members at the kickoff meeting.
Schedule: 9 days, Day 1 = Sun 22 Nov 2026 → Day 9 = Mon 30 Nov 2026.

## 1. Work breakdown (four near-equal parts, minimal dependencies)

The architecture (MCP adapter → services → provider port) lets each person own a vertical slice.
The fixture provider means nobody needs another person's feature or a Google login to work.

| | BT2024192 | BT2024072 | BT2024001 | BT2024209 |
|---|---|---|---|---|
| **Theme** | Foundation, provider port, quota, DevOps/release | Input parsing, similarity engine, design docs, CI validators | Account features, OAuth, live API, brain keeper | Playlist curation, MCP server, end-to-end tests |
| **Requirements** | FR-008, NFR-007/009/010/011/012, TQ-005/006 | FR-001, FR-002, NFR-001, NFR-005, SE-2, SE-5, SK-006 | FR-003, FR-004, NFR-003/004/008, DATA-001/002/003, TQ-008 | FR-005/006/007, FR-009, NFR-002, NFR-006, NFR-013, TQ-003, TQ-009 |
| **Code** | `config`, `text`, `errors`, `models`, `quota`, `tooling`, `providers/base.py`, `providers/fixture.py`, fixture data | `durations`, `validation`, `services/similarity.py`, `tools/similarity_tools.py` | `auth.py`, `providers/youtube_api.py`, `services/recommend.py`, `services/analytics.py`, `tools/account_tools.py` | `server.py`, `services/playlist_rules.py`, `services/playlist.py`, `tools/playlist_tools.py` |
| **Tests** | contract, fixture contract, errors, tooling, quota, config | durations, validation, similarity, perf, system FR-001/002 | fake API, live provider, OAuth security, recommend, analytics, system FR-003/004, live smoke | system harness + core, playlist rules, playlist flow, confirmation security, system FR-005/006 |
| **Scripts / CI** | `ci.yml` (build/lint/test, gitleaks), `local_check.py` | `check_skills.py`, `check_brain.py`, CI validation job | `live-api.yml` | – |
| **Skills** | local-check | brain-ingest | brain-refine | video-to-playlist, brain-query |
| **ADRs** | 0001, 0004 | 0002, 0005 | 0006 | 0003 |
| **Docs** | README, AGENTS.md, this plan, branching, error catalogue, test plan, CHANGELOG + tags | SRS, architecture (UML), traceability matrix | user guide, defect log, `.env.example` | tool reference, skill evaluations |
| **Brain** | 3 research notes, project hub, team workflow, stage-1 review | 3 research notes, stage-2 review | vault setup + schema, 3 research notes, security area, stage-3 review | 3 research notes, AI-session note, kickoff meeting, testing area, stage-4 review |

## 2. Milestones

| Day | Date | Stage | Milestone |
|-----|------|-------|-----------|
| 1–2 | 22–23 Nov | 1 Requirements | Repo + CI skeleton, AGENTS.md, vault, brain-ingest, ≥ 12 research notes, stage-1 review |
| 3–4 | 24–25 Nov | 2 Design | Architecture + UML, ADR-0001..0006, foundation code, MCP server core, brain-refine, brain-query, local-check v1 → **tag v0.1.0** |
| 5–7 | 26–28 Nov | 3 Testing & CI | All FRs implemented with unit/integration/system/security tests, live workflow, video-to-playlist → **tag v0.2.0** |
| 8 | 29 Nov | 3 wrap-up | Skill evaluations, defect log, AI-session notes, stage-3 review |
| 9 | 30 Nov | 4 Review | Demo rehearsal, traceability complete, stage-4 review → **tag v1.0.0** |

## 3. Critical dependencies (merge these first on their day)

| Day | Must merge early | Needed by |
|-----|------------------|-----------|
| 2 | BT2024192 `errors.py` | BT2024072 validation, BT2024001 auth |
| 3 | BT2024192 models → quota/port → fixture provider | everyone's services |
| 4 | BT2024192 `tooling.py` | BT2024209 server |
| 4 | BT2024209 `server.py` | BT2024192 local-check; BT2024072/BT2024001/BT2024209 tool registration later |
| 2 (end) | all research notes | BT2024072's brain validator (Day 3) checks links |

## 4. Risks

| Risk | Mitigation |
|------|------------|
| OAuth/quota problems block work | Everything runs on fixtures; live is optional for the demo |
| Merge conflicts in shared files (`server.py`, `ci.yml`, `brain/index.md`) | Each person adds only their own lines; small PRs; pull `main` before branching |
| Someone cannot explain merged code in the viva | "I can explain every line" PR checkbox; reviewers ask questions; viva prep on Day 9 |
| Testing-mode token expires during demo | Re-run `python -m ytmcp.auth login` before the demo; fixture fallback |
