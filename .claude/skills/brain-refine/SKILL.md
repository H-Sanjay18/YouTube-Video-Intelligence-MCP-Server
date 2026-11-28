---
name: brain-refine
description: Tidy the brain/ Obsidian vault - move notes out of brain/inbox into the right PARA folder (projects, areas, resources, archive), merge duplicate notes, and repair broken wikilinks, all through a reviewed pull request. Use when the inbox has piled up, before a stage submission, or when someone says "refine the brain" or "clean up the notes".
---

# brain-refine

Requirement: **SK-002**. Owner: BT2024001.

## Preconditions

- You are on a branch named `brain/refine-<date>` (SB-5).
- `python scripts/check_brain.py` has been run once so you know the starting problems.
- You have read `brain/README.md` (PARA rules and frontmatter schema).

## Steps

1. List inbox notes: `ls brain/inbox/`. For each note decide its PARA home using the rule in
   `brain/README.md`:
   - **projects/** – tied to an active deliverable with a deadline (a stage, a feature, a demo).
   - **areas/** – ongoing responsibility with no end date (testing, security, team workflow).
   - **resources/** – reference material useful later (API facts, algorithms, formats).
   - **archive/** – no longer active (superseded decisions, finished stages).
2. Move each note with `git mv` (keeps history). Obsidian resolves links by file name, so links
   still work as long as the **file name does not change**.
3. Find duplicates: notes with the same topic or near-identical titles
   (`grep -ril "<keyword>" brain/`). Merge the content into the better note, keep every source,
   and preserve the duplicate’s frontmatter and required section headings, add a pointer `Merged into [[kept-note]]` and move it to
   `archive/` (never silently delete knowledge).
4. Run `python scripts/check_brain.py`; fix every broken link by pointing it at the correct note.
5. Update `brain/index.md` so every moved note is listed under its new section.
6. Append a row to `brain/log.md`:
   `| YYYY-MM-DD | brain-refine | <roll no> | moved N, merged M, fixed K links | success / failed |`
7. Commit with `brain: refine inbox (<N> moved, <M> merged)` and open a PR. The reviewer checks each
   move/merge decision (SK-002 requires a reviewed PR).

## Stop conditions

- Unsure where a note belongs → leave it in `inbox/` and list it in the PR description as a question.
- A merge would drop a source or an author's contribution → stop and ask the note's author.
- A rename would be needed → avoid it; if unavoidable, update every link to it in the same commit.
- `check_brain.py` fails after fixes → do not open the PR; report remaining problems.

## Expected output

- `brain/inbox/` contains only notes you could not classify (listed in the PR).
- `python scripts/check_brain.py` prints `0 problem(s)`.
- `brain/index.md` and `brain/log.md` updated; a PR describing every move and merge.

## Sources

- [[para-second-brain-method]] – the PARA rules used for classification.
- [[agent-skills-format]] – structure of this skill file.
