---
name: local-check
description: Confirm the YouTube MCP project works on this machine by building it, running the offline test suite, starting the MCP server, and calling one read-only tool, then report PASS/FAIL for each step. Use when a team member says "local check", "does it work on my machine", before a demo, or before opening a PR.
---

# local-check

Requirement: **SK-004**. Owner: BT2024192. Script: `scripts/local_check.py`.

## Preconditions

- Python 3.11 or newer is installed (`python --version`).
- You are in the repository root (the folder that contains `pyproject.toml`).
- A virtual environment is active and dependencies are installed:
  `pip install -e ".[live,dev]"`.
- No YouTube login is needed: the check runs in **fixture mode** (offline).

## Steps

1. Run `python scripts/local_check.py`. It performs, in order:
   1. **build** – byte-compiles `src/` and imports `ytmcp`.
   2. **tests** – runs `pytest` (offline fixtures only, live tests are excluded).
   3. **server** – starts `python -m ytmcp` over stdio and initialises an MCP session.
   4. **fetch** – calls the read-only tool `get_video_details` for fixture video `pyAcadem002`.
2. Read the report table. Each step shows `PASS` or `FAIL` with a one-line detail.
3. If any step fails, copy the failing line and the last 20 lines of output into the report.
4. Record the outcome in `docs/testing/skill-evals.md` (date, machine/OS, result) when it is a
   stage submission run (TQ-007).

## Stop conditions

- `python` is missing or older than 3.11 → stop and report "environment not ready".
- **build** fails → stop; later steps cannot be trusted. Report the import/compile error.
- Do not "fix" failing tests by editing or skipping them; report them instead.
- Never switch to live mode (`YTMCP_PROVIDER=live`) during a local check.

## Expected output

```
local-check report
------------------------------------------------------------------------
build    PASS  ytmcp 0.1.0
tests    PASS  196 passed, 3 deselected in 22s
server   PASS  youtube-intelligence: 8 tools, 600 ms
fetch    PASS  'Python Lists and List Comprehensions Explained' by Python Academy (15:10) ...
------------------------------------------------------------------------
OVERALL  PASS  (win32, Python 3.12.x)
```

Exit code is `0` when every step passes, otherwise `1`.

## Sources

- [[mcp-protocol-basics]] – why the server talks stdio and how a client initialises a session.
- [[provider-port-pattern]] – why fixture mode lets the check run offline.
