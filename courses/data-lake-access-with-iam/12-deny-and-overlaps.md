---
title: Deny and overlaps
image: assets/deny.png
image_alt: Two doorways side by side; one person walks through an open pale door while another heads into a red one.
---
# Deny wins, from any group

Policy `DatalakeNoTransactions` denies `listDataset`, `getDataset` and
`query` on seven transaction datasets by exact id, including the main
transactions dataset.

```mermaid
flowchart LR
  A[Allow: East partitions of transactions] --> E{Evaluate}
  D[Deny: transactions dataset] --> E
  E -->|deny wins| X[No access at all]
```

A *Region East* member who is also in a group holding the deny loses even
their own partitions. Pattern B survives, because the East copy is not in
the deny list.

<!-- ds-course-column:2 type=markdown -->

## Write denies that hold

- Deny by dataset or partition path, never by name: datasets are
  addressed by id, and partial wildcards (`xledger_*`) do not exist.
- A deny keyed to a partition position (`gold/<id>/*/department=people/**`)
  stops matching files written after a `partition_keys` reorder. Re-check
  denies after any partition change.
- Check every group a person belongs to:
  `cat /iam/principals/<email>/policies` shows all their allows and
  denies together.
