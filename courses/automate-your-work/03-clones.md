---
title: Clones
---
# Clones

**Orchestration → Clones → New**: pick a source dataset, a target dataset
and the column mappings.

| Conflict policy | Each run |
|---|---|
| `overwrite` | Empties the target, then writes every row |
| `delta` | Compares with the last run by an id column: adds, updates, deletes |

- Every run reads the whole source. With `delta`, a row missing from one read
  is deleted from the target.
- Retries start again immediately, and with `overwrite` each retry empties
  the target again. Prefer `delta`, or no retries.
- The `id_column` must be unique and never empty.
