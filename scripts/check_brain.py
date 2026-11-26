"""CI check (TQ-005, SE-004, SB-1/2/6): validate the Obsidian second brain in brain/.

  * PARA folders + index.md + log.md exist
  * every note (except index/log/templates) has frontmatter: type, author, created
  * type is one of the allowed values; author is a roll number (BT2024xxx) or 'team'
  * required headings per type (e.g. review notes: What worked / What did not / What to change)
  * every [[wikilink]] resolves to a note in the vault (no broken links)
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRAIN = ROOT / "brain"
PARA = ["inbox", "projects", "areas", "resources", "archive"]
SKIP_DIRS = {"_templates", ".obsidian"}
EXEMPT = {"index.md", "log.md", "README.md"}
ALLOWED_TYPES = {"research", "distilled", "ai-session", "review", "meeting", "project", "area", "decision"}
AUTHOR_RE = re.compile(r"^(BT\d{7}|team)$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
CODE_RE = re.compile(r"```.*?```|`[^`\n]*`", re.DOTALL)  # examples inside code are not real links
REQUIRED_HEADINGS = {
    "review": ["What worked", "What did not", "What to change"],
    "ai-session": ["Goal", "What worked", "What failed", "Human corrections", "Verification"],
    "research": ["Source", "Summary"],
    "distilled": ["Source", "Implications"],
}


def frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    meta = {}
    for line in text[3:end].strip().splitlines() if end != -1 else []:
        if ":" in line and not line.startswith((" ", "-")):
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip().strip('"')
    return meta


def notes() -> list[Path]:
    return [p for p in BRAIN.rglob("*.md") if not SKIP_DIRS & set(p.relative_to(BRAIN).parts)]


def main() -> int:
    problems: list[str] = []
    for folder in PARA:
        if not (BRAIN / folder).is_dir():
            problems.append(f"missing PARA folder brain/{folder}/")
    for required in ("index.md", "log.md"):
        if not (BRAIN / required).is_file():
            problems.append(f"missing brain/{required}")

    all_notes = notes()
    names = {p.stem.lower() for p in all_notes}
    authors = set()
    for path in all_notes:
        rel = path.relative_to(ROOT)
        text = path.read_text(encoding="utf-8")
        if path.name not in EXEMPT:
            meta = frontmatter(text)
            for key in ("type", "author", "created"):
                if key not in meta:
                    problems.append(f"{rel}: missing frontmatter '{key}'")
            if meta.get("type") and meta["type"] not in ALLOWED_TYPES:
                problems.append(f"{rel}: type '{meta['type']}' not in {sorted(ALLOWED_TYPES)}")
            if meta.get("author") and not AUTHOR_RE.match(meta["author"]):
                problems.append(f"{rel}: author must be a roll number like BT2024001 or 'team'")
            if meta.get("created") and not DATE_RE.match(meta["created"]):
                problems.append(f"{rel}: created must be YYYY-MM-DD")
            authors.add(meta.get("author"))
            for heading in REQUIRED_HEADINGS.get(meta.get("type", ""), []):
                if not re.search(rf"^##\s+{re.escape(heading)}", text, re.MULTILINE | re.IGNORECASE):
                    problems.append(f"{rel}: '{meta['type']}' note needs a '## {heading}' section")
        for link in WIKILINK_RE.findall(CODE_RE.sub("", text)):
            target = link.strip().split("/")[-1].lower()
            if target not in names:
                problems.append(f"{rel}: broken link [[{link}]]")

    for problem in problems:
        print(f"FAIL {problem}")
    authors.discard(None)
    print(f"\n{len(all_notes)} notes, {len(authors)} distinct authors, {len(problems)} problem(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
