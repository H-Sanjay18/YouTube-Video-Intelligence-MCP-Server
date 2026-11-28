# Defect log

## Archived research note failed vault validation (SK-002)

The three-note evaluation reproduced a missing Summary error when an archived duplicate contained only a merge pointer. The checker validates archived research notes too. The refinement instructions now retain the required headings and frontmatter. Regression check: archive a duplicate research note, then run `python scripts/check_brain.py`. The isolated vault passed with 26 notes after the correction.

Tracking: discovered and corrected on account-testing-notes. A GitHub issue and fix PR URL are pending publication.
