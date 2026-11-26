"""CI check (TQ-005, SK-006): validate every .claude/skills/<name>/SKILL.md.

Rules (agentskills.io format + our SRS section 4.7.1):
  * YAML frontmatter with `name` and `description`
  * name: lowercase letters/digits/hyphens, <= 64 chars, equal to the folder name
  * description: 1..1024 chars
  * required sections: Preconditions, Steps, Stop conditions, Expected output, Sources
  * Sources cite at least one [[brain note]] that exists in brain/
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / ".claude" / "skills"
BRAIN_DIR = ROOT / "brain"
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
REQUIRED_SECTIONS = ["Preconditions", "Steps", "Stop conditions", "Expected output", "Sources"]
REQUIRED_SKILLS = {"brain-ingest", "brain-refine", "brain-query", "local-check", "video-to-playlist"}


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Minimal parser for `key: value` frontmatter (no external YAML dependency)."""
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    meta = {}
    for line in text[3:end].strip().splitlines():
        if ":" in line and not line.startswith(" "):
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip().strip('"').strip("'")
    return meta, text[end + 4:]


def brain_note_names() -> set[str]:
    return {p.stem.lower() for p in BRAIN_DIR.rglob("*.md")}


def check_skill(path: Path, notes: set[str]) -> list[str]:
    errors = []
    meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
    folder = path.parent.name
    name, description = meta.get("name", ""), meta.get("description", "")
    if not name:
        errors.append("missing frontmatter 'name'")
    elif not NAME_RE.match(name) or len(name) > 64:
        errors.append(f"invalid name '{name}' (lowercase, digits, hyphens, max 64)")
    elif name != folder:
        errors.append(f"name '{name}' does not match folder '{folder}'")
    if not 1 <= len(description) <= 1024:
        errors.append("description must be 1..1024 characters")
    for section in REQUIRED_SECTIONS:
        if not re.search(rf"^##\s+{re.escape(section)}\s*$", body, re.MULTILINE | re.IGNORECASE):
            errors.append(f"missing section '## {section}'")
    sources = body.split("## Sources", 1)[-1] if "## Sources" in body else ""
    cited = [link.strip().lower() for link in WIKILINK_RE.findall(sources)]
    if not cited:
        errors.append("Sources must cite at least one [[brain note]] (SK-006)")
    for link in cited:
        if link.split("/")[-1] not in notes:
            errors.append(f"cited note [[{link}]] does not exist in brain/")
    return errors


def main() -> int:
    # --strict (enabled in CI from Stage 3): all five SRS skills must exist.
    strict = "--strict" in sys.argv
    notes = brain_note_names()
    skill_files = sorted(SKILLS_DIR.glob("*/SKILL.md"))
    failures = 0
    found = set()
    for path in skill_files:
        found.add(path.parent.name)
        errors = check_skill(path, notes)
        status = "OK  " if not errors else "FAIL"
        print(f"{status} {path.relative_to(ROOT)}")
        for err in errors:
            print(f"     - {err}")
        failures += bool(errors)
    missing = REQUIRED_SKILLS - found
    for name in sorted(missing):
        print(f"{'FAIL' if strict else 'WARN'} missing required skill: {name}")
    total_fail = failures + (len(missing) if strict else 0)
    print(f"\n{len(skill_files)} skills checked, {total_fail} problem(s).")
    return 1 if total_fail else 0


if __name__ == "__main__":
    sys.exit(main())
