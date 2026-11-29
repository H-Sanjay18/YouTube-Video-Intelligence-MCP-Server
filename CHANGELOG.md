# Changelog

All notable changes are documented here. Format: [Keep a Changelog](https://keepachangelog.com),
versions follow [SemVer](https://semver.org). Each release has a matching git tag.

## [Unreleased]

## [1.0.0] - 2026-11-29 (Stage 4: Review)

### Added
- Live demo script and final skill evaluation results.
- Completed traceability matrix with issue and PR numbers.

### Fixed
- Defects logged in `docs/testing/defect-log.md`, each with a regression test.

## [0.2.0] - 2026-11-28 (Stage 3: Testing and CI)

### Added
- Similar videos and channels (FR-001, FR-002) with performance test (NFR-001).
- Recommendations (FR-003) and engagement analysis (FR-004).
- Playlist proposal, digest-bound confirmation and private creation with partial-failure handling (FR-005..007).
- Live provider with OAuth/keyring, 24 h cache, retry policy; scheduled live workflow (TQ-008).
- System tests for FR-001..FR-005 over a real MCP stdio client; security tests (TQ-009).
- `video-to-playlist` skill and skill evaluation records.

### Changed
- CI skill check is now `--strict` (all five SRS skills required).

## [0.1.0] - 2026-11-27 (Stage 2: Design)

### Added
- Provider port with fixture provider, quota ledger, typed errors, input validation.
- MCP server with `get_video_details`, capability and quota resources.
- Architecture document with UML diagrams; ADR-0001..0006.
- Skills: local-check (v1), brain-ingest, brain-refine, brain-query.
- CI: build, lint, tests, secret scan, skill and brain validation.