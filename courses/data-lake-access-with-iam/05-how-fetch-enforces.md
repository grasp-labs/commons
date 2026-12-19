---
title: How Fetch enforces access
---
# Three layers, before any row is read

```mermaid
flowchart TD
  T[Token tenant] -->|only this tenant's lake| D{Dataset granted?}
  D -->|no| U[unknown_dataset]
  D -->|yes| P{Each file's partition path allowed and not denied?}
  P -->|no| S[File skipped]
  P -->|yes| R[Rows reach your SQL]
```

Fetch holds no permissions of its own. It asks IAM, then hides every
file you may not read **before** DuckDB opens it.

<!-- ds-course-column:2 type=markdown -->

## What that means in practice

- **Same SQL, different rows.** Two users running one query get
  different answers. Nobody sees "the whole dataset" by default.
- `WHERE owner_id = '<someone else>'` returns **0 rows**, not an error.
- A dataset you are not granted answers `unknown_dataset`, exactly like
  one that does not exist. Names cannot be probed.
- Columns never depend on grants. Row counts in `preview` cover only
  the files you may read.
- Cached results are keyed by your effective grants, so a cache never
  serves rows across grant sets.
