---
type: research
author: BT2024209
created: 2026-11-25
tags: [algorithms, playlist]
requirements: [FR-005]
source: https://en.wikipedia.org/wiki/Knapsack_problem
---

# Filling a playlist under a time budget

## Source

- "Knapsack problem", Wikipedia (0/1 knapsack, greedy approximation).
- Cormen et al., *Introduction to Algorithms*, greedy algorithms chapter.

## Summary

- Picking videos whose durations fit a total budget is a **0/1 knapsack** problem
  (weight = duration, value = relevance). The exact solution needs dynamic programming.
- A **greedy** approach (sort by value, add each item if it still fits) is simple, fast, and
  usually close to optimal when items are small relative to the budget.

## Implications

- FR-005 selection in `services/playlist_rules.py`:
  1. reject videos failing a hard constraint (unknown duration, too long, wrong/unknown language,
     topic mismatch) and count the reasons;
  2. sort by relevance (topic words in title ×2 + tags), keeping search order for ties;
  3. add each video if `total + duration ≤ budget`, max 20 items.
- The result never exceeds the budget; an underfilled playlist reports its **unused budget**
  (the SRS does not promise an exact fill).
- No feasible video → `NO_FEASIBLE_PROPOSAL` with the rejection counts.

## Limits

- Greedy may leave a few minutes unused where DP would fill them; acceptable and easier to explain.

## Links

- [[human-confirmation-pattern]]
- [[tf-idf-cosine-similarity]]
