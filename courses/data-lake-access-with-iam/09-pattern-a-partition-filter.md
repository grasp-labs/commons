---
title: 'Pattern A: partition filter'
---
# One dataset, rows by cost centre

Policy `DatalakeRegionEast`, bound to the group *Region East*:

```json
{"name": "DatalakeRegionEast", "status": "active", "statements": [
  {"sid": "BrowseCatalogue", "effect": "allow",
   "actions": ["fetch:listDataset", "fetch:getDataset"],
   "resources": ["crn:aic::fetch::dataset:**"]},
  {"sid": "EastTransactions", "effect": "allow",
   "actions": ["fetch:query"],
   "resources": ["crn:aic::fetch::dataset:gold/<transactions-id>/**"],
   "conditions": {"StringEquals": {"resource.path[3]": [
     "glObject1DbId=50600",
     "glObject1DbId=50690"]}}}]}
```

The real policy repeated the same filter for the receivable and payable
transaction datasets.

<!-- ds-course-column:2 type=markdown -->

## How it is evaluated

```mermaid
flowchart TD
  Q[fetch:query on transactions] --> C{path 3 in the allowed list?}
  C -->|yes| R[File read]
  C -->|no| X[File skipped]
```

- Fetch supports only `resource.path[N]` with `StringEquals` as a
  condition. Any other condition answers 403 before reading.
- The same grant without a condition, one resource per value:
  `gold/<transactions-id>/*/glObject1DbId=50600/**`. The `*` is the
  owner segment.
- Files without the key at `path[3]` never match, so the filter fails
  closed.
