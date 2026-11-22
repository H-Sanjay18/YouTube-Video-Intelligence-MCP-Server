---
name: brain-ingest
description: Add new source material (a web page, API doc, lecture, meeting or AI session) to the brain/ Obsidian vault as a source-linked summary note, connect it with wikilinks, and append the run outcome to brain/log.md. Use when someone says "ingest this", "add this to the brain", or shares notes or a link worth remembering.
---

# brain-ingest

Requirement: **SK-001**. Owner: BT2024072.

## Preconditions

- You are on a branch named `brain/<short-topic>`, never on `main` (SB-5: brain changes go through PRs).
- The source is available (URL, file or pasted text) and contains **no secrets or personal data**.
- You have read `brain/README.md` (the vault schema) and `brain/index.md`.
- You know the author's roll number (e.g. `BT2024072`) for the `author` field.

## Steps

1. Read `brain/README.md` and `brain/index.md` to learn the schema and see which notes already exist.
   Search for an existing note on the same topic first (`grep -ril "<keyword>" brain/`).
2. Pick a note type: `research` (summary of one source) or `distilled` (a synthesis of several sources
   with implications for our design). Copy the matching file from `brain/_templates/`.
3. Save it as `brain/inbox/<kebab-case-title>.md`. Fill the frontmatter:
   `type`, `author`, `created` (YYYY-MM-DD), `source`, `tags`, `requirements` (e.g. `[FR-001]`).
4. Write the body in your own words:
   - `## Source` – URL or reference and the date you accessed it.
   - `## Summary` – 5–10 bullet points.
   - `## Implications` – what this means for our project, citing requirement IDs.
   - `## Limits` – what the source does not tell us / open questions.
   - `## Links` – related notes.
5. Add at least one `[[wikilink]]` to a related existing note (SB-1) and, if useful, a backlink there.
6. List the new note under **Inbox** in `brain/index.md`.
7. Append one row to `brain/log.md`:
   `| YYYY-MM-DD | brain-ingest | <roll no> | [[note-name]] | success / failed: reason |`
8. Run `python scripts/check_brain.py` and fix every reported problem.
9. Commit with `brain: ingest <title>` and open a PR; ask a teammate to review.

## Stop conditions

- The source cannot be opened or its content is unclear → write nothing; log `failed: source unavailable`.
- The material contains tokens, passwords or identifiable personal data → stop and do not ingest it.
- A note on the same topic already exists → update that note instead of creating a duplicate.
- `check_brain.py` still fails after one fix attempt → stop and report the error.

## Expected output

- One new note in `brain/inbox/` with valid frontmatter and at least one wikilink.
- `brain/index.md` lists it; `brain/log.md` has a row with the **actual** outcome.
- `python scripts/check_brain.py` prints `0 problem(s)`.
- A PR link for review.

## Sources

- [[para-second-brain-method]] – how notes flow from inbox to PARA folders.
- [[agent-skills-format]] – the SKILL.md format this skill follows.
