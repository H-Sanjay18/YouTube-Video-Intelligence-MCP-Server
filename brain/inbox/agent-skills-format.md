---
type: research
author: BT2024072
created: 2026-11-22
tags: [skills, ai-workflow]
requirements: [SK-001, SK-002, SK-003, SK-004, SK-005, SK-006, TQ-005]
source: https://agentskills.io/specification
---

# Agent Skills format (SKILL.md)

## Source

- Agent Skills specification, agentskills.io/specification.
- Claude Code documentation on skills (`.claude/skills/<name>/SKILL.md`).

## Summary

- A skill is a **folder** containing `SKILL.md` (plus optional scripts/resources).
- `SKILL.md` starts with YAML frontmatter: `name` (lowercase letters, digits, hyphens, ≤ 64 chars,
  must match the folder name) and `description` (what it does **and when to use it**, ≤ 1024 chars).
- The body is Markdown instructions the agent follows. Only name/description are loaded up front;
  the body is read when the skill is triggered ("progressive disclosure").

## Implications

- Our skills live in `.claude/skills/` so Claude Code discovers them automatically.
- SRS 4.7.1 adds our own required sections: Preconditions, Steps, Stop conditions, Expected output,
  Sources (citing a distilled brain note, SK-006).
- `scripts/check_skills.py` enforces all of this in CI (TQ-005).

## Limits

- Other AI hosts may install skills in different paths; the content stays the same.

## Links

- [[para-second-brain-method]]
- [[index]]