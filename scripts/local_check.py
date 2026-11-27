"""local-check (SK-004): prove the project works on THIS machine.

Steps, each reported PASS/FAIL separately:
    1. build      - byte-compile the package and import it
    2. tests      - run the offline test suite
    3. server     - start the MCP server over stdio (fixture mode) and initialise a session
    4. fetch      - call one read-only tool (get_video_details)

Usage:  python scripts/local_check.py [--skip-tests]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def step_build() -> tuple[bool, str]:
    proc = subprocess.run([sys.executable, "-m", "compileall", "-q", str(ROOT / "src")],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        return False, proc.stdout[-300:] + proc.stderr[-300:]
    proc = subprocess.run([sys.executable, "-c", "import ytmcp, ytmcp.server; print(ytmcp.__version__)"],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        return False, proc.stderr[-300:]
    return True, f"ytmcp {proc.stdout.strip()}"


def step_tests() -> tuple[bool, str]:
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
                          cwd=ROOT, capture_output=True, text=True)
    lines = [line for line in proc.stdout.strip().splitlines() if line.strip()]
    return proc.returncode == 0, lines[-1] if lines else proc.stderr[-300:]


async def _server_and_fetch() -> dict[str, tuple[bool, str]]:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    results: dict[str, tuple[bool, str]] = {}
    params = StdioServerParameters(command=sys.executable, args=["-m", "ytmcp"],
                                   env={"YTMCP_PROVIDER": "fixture"})
    try:
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                started = time.perf_counter()
                init = await session.initialize()
                tools = await session.list_tools()
                results["server"] = (True, f"{init.serverInfo.name}: {len(tools.tools)} tools, "
                                           f"{(time.perf_counter() - started) * 1000:.0f} ms")
                reply = await session.call_tool("get_video_details", {"video": "pyAcadem002"})
                data = json.loads(reply.content[0].text)
                ok = data.get("status") == "ok" and data["video"]["id"] == "pyAcadem002"
                results["fetch"] = (ok, data.get("summary", str(data))[:120])
    except Exception as exc:  # noqa: BLE001 - report, don't crash
        results.setdefault("server", (False, repr(exc)[:200]))
        results.setdefault("fetch", (False, "not run: server did not start"))
    return results


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-tests", action="store_true")
    args = parser.parse_args()

    report: dict[str, tuple[bool, str]] = {"build": step_build()}
    report["tests"] = (True, "skipped (--skip-tests)") if args.skip_tests else step_tests()
    report.update(asyncio.run(_server_and_fetch()))

    print("\nlocal-check report")
    print("-" * 72)
    for name in ("build", "tests", "server", "fetch"):
        ok, detail = report[name]
        print(f"{name:<8} {'PASS' if ok else 'FAIL':<5} {detail}")
    print("-" * 72)
    all_ok = all(ok for ok, _ in report.values())
    print(f"OVERALL  {'PASS' if all_ok else 'FAIL'}  ({sys.platform}, Python {sys.version.split()[0]})")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
