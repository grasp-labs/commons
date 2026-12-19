---
title: Statements and CRNs
---
# Anatomy of a statement

```json
{"sid": "ReadGold", "effect": "allow",
 "actions": ["fetch:listDataset", "fetch:getDataset", "fetch:query"],
 "resources": ["crn:aic::fetch::dataset:gold/**"]}
```

- **Actions** come from the catalogue: `find /iam/actions
  where={"service_name": "fetch"}`. Never invent one.
- **Resources** are CRN patterns.
- **Conditions** (optional) narrow further; every service supports only
  the keys it documents.

<!-- ds-course-column:2 type=markdown -->

## The CRN: always seven fields

`crn:{tenant}:{scope}:{service}:{region}:{type}:{resource}`

| Field | In a Fetch CRN |
|---|---|
| tenant | `aic` = your own tenant |
| scope | empty |
| service | `fetch` |
| region | empty |
| type | `dataset` |
| resource | `gold/<id>/owner_id=…/…` |

- `*` matches one segment, `**` zero or more.
- Values match literally: `*` inside a value is not a wildcard.
- Fetch keeps the owner in the **path**, not in scope.
  `crn:aic:<owner>:fetch::dataset:**` matches nothing.
