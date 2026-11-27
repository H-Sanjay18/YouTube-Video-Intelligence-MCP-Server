---
name: brain-query
description: Answer a question, or draft SRS/ADR text, using only what is recorded in the brain/ Obsidian vault, citing the supporting notes with wikilinks and listing explicit unknowns. Use when someone asks "what do we know about...", "why did we decide...", "draft an ADR for...", or during the viva walkthrough from a requirement to its notes, ADR, code and tests.
---

# brain-query

Requirement: **SK-003**. Owner: BT2024209.

## Preconditions

- The question is clear. If it is ambiguous, ask one clarifying question first.
- You can read `brain/`, `docs/adr/` and `docs/traceability.csv`.

## Steps

1. Read `brain/index.md` to find candidate notes for the question.
2. Search the vault for keywords and requirement IDs:
   `grep -ril "<keyword or FR-00x>" brain/ docs/adr/`.
3. Open each relevant note and collect the facts that answer the question.
4. Write the answer:
   - every factual sentence ends with the note it came from, e.g. `... 100 units [[youtube-quota-costs]]`;
   - if the question is about a requirement, follow the trace in `docs/traceability.csv`
     (requirement → issue → PR → test → skill → brain note) and show each hop;
   - add a section **Unknowns** listing anything the vault does not answer. Never guess.
5. When drafting an ADR, copy `docs/adr/0000-template.md`, fill Context / Decision / Consequences
   from the notes, and cite at least one distilled note (SB-3).
6. If the answer is worth keeping, save it as `brain/inbox/query-<topic>.md` (type `distilled`) and
   append a row to `brain/log.md`:
   `| YYYY-MM-DD | brain-query | <roll no> | <question> | answered / partially answered |`

## Stop conditions

- No note supports an answer → reply "The brain does not record this" plus the unknowns; do not invent.
- Notes contradict each other → show both with links and flag the conflict for brain-refine.
- The question asks for secrets or personal data → refuse.

## Expected output

- A short answer where every claim has a `[[note]]` citation.
- An explicit **Unknowns** list (may be "none").
- For requirement walkthroughs: a chain such as
  `FR-006 → [[human-confirmation-pattern]] → ADR-0003 → services/playlist.py → tests/security/test_confirmation_security.py → video-to-playlist skill`.

## Sources

- [[para-second-brain-method]] – where to look for which kind of knowledge.
- [[human-confirmation-pattern]] – example of a distilled note behind an ADR.
