# User guide: setup, OAuth, troubleshooting and demo script (SE-7, SRS 2.6)

Author: BT2024001

## 1. Install (≈ 5 minutes, DATA-003 target: under 30 minutes on a clean machine)

```bash
git clone https://github.com/H-Sanjay18/YouTube-Video-Intelligence-MCP-Server.git youtube-mcp
cd youtube-mcp
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
pip install -e ".[live,dev]"
python scripts/local_check.py          # build, tests, server start, one fetch: all PASS
```

## 2. Connect an AI client (fixture mode – no Google account needed)

**Claude Desktop** – edit `claude_desktop_config.json` (Settings → Developer → Edit config):

```json
{
  "mcpServers": {
    "youtube-intelligence": {
      "command": "C:/path/to/youtube-mcp/.venv/Scripts/python.exe",
      "args": ["-m", "ytmcp"],
      "env": {"YTMCP_PROVIDER": "fixture"}
    }
  }
}
```

(macOS/Linux: `"command": "/path/to/youtube-mcp/.venv/bin/python"`.) Restart Claude Desktop; the
tools appear under the plug icon.

**Claude Code** – from the repo folder:

```bash
claude mcp add youtube-intelligence --env YTMCP_PROVIDER=fixture -- python -m ytmcp
```

The skills in `.claude/skills/` are picked up automatically by Claude Code in this folder.

## 3. Use your real YouTube account (live mode)

1. In the team's shared Google Cloud project (CON-002): enable **YouTube Data API v3**, configure the
   OAuth consent screen (External, Testing), add your Google account as a **test user**, create an
   OAuth client of type **Desktop app**, download it as `client_secret.json` **outside the repo**.
2. Log in (opens a browser):
   ```bash
   python -m ytmcp.auth login --client-secrets /safe/place/client_secret.json            # read-only
   python -m ytmcp.auth login --write --client-secrets /safe/place/client_secret.json    # + playlists
   ```
   The token is stored in your OS credential store (Windows Credential Manager / macOS Keychain).
3. Set `YTMCP_PROVIDER` to `live` in the client configuration. For playlist creation, also set `YTMCP_ENABLE_WRITES` to `1` after logging in with `--write`. Restart the client.
4. `python -m ytmcp.auth status` shows whether a token is stored; `logout` deletes it.
   Logging out does **not** delete playlists already created on YouTube.

**Re-authorisation:** while the consent screen is in Testing mode, Google expires refresh tokens after
7 days. Tools then return `AUTH_REQUIRED`; run the login command again.

## 4. Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| Tools not visible in Claude Desktop | wrong Python path in config | use the venv's full python path; restart the app |
| `AUTH_REQUIRED` | not logged in / token expired / missing write scope | `python -m ytmcp.auth login [--write]` |
| `CHANNEL_REQUIRED` | the Google account has no YouTube channel | create a channel on youtube.com |
| `WRITES_DISABLED` | live mode without writes | set `YTMCP_ENABLE_WRITES=1` |
| `QUOTA_EXCEEDED` | request would exceed the daily budget | smaller `k`, or wait for midnight Pacific reset |
| `NO_FEASIBLE_PROPOSAL` | constraints too strict | longer total or per-video limit; drop the language |
| local-check `server FAIL` | dependencies missing | `pip install -e ".[live,dev]"` in the active venv |

All error codes: `docs/error-catalogue.md`.

## 5. Demo script (Stage 4, fixture mode, ≈ 10 minutes)

1. `python scripts/local_check.py` → four PASS lines (SK-004 live).
2. In the client: *"Find 5 videos similar to https://youtu.be/pyAcadem002"* → FR-001 with explanations.
3. *"Which channels are similar to @mlmadesimple?"* → FR-002.
4. *"Recommend videos based on my likes and subscriptions"* → FR-003 with contributing signals.
5. *"Analyse my engagement; compare 2025 with 2026"* → FR-004 with half-open UTC periods.
6. Run the **video-to-playlist** skill on `mlSimple003`, 60 minutes, max 20 min, English → summary,
   similar videos, preview, type the code, created + analysis (FR-005/006, SK-005).
7. Show the safety net: ask the AI to confirm with code `ZZ9999` (from the injected fixture title) →
   `CONFIRMATION_REJECTED`.
8. Run **brain-query**: *"Walk FR-006 from brain note to ADR, code and test."*
9. Show CI on GitHub (green checks) and the latest release.
