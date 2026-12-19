---
title: Prism partitions are the access keys
image: assets/partitions.png
image_alt: A person holds a key to some drawers of a cabinet while other drawers stay locked.
---
# The partition path is the resource

A Prism writes each gold file under its partitions: `owner_id` first, then
the dataset's `partition_keys` in order. Fetch turns that path into the
CRN resource.

```text
gold/<transactions-id>/owner_id=<owner>/glObject1DbId=50620/part-….parquet
 [0]       [1]               [2]                [3]
```

`resource.path[3]` is `glObject1DbId=50620`. That is what a policy pins.

<!-- ds-course-column:2 type=markdown -->

## Design partitions for access

- IAM filters **files**, so only partition columns can limit rows. Pick
  the access attribute (company, cost centre, department) as a
  `partition_key` when you design the gold dataset.
- Put the access key **first** in `partition_keys`, so it is always at
  `path[3]`.
- A partition key must be a column of the silver output and cannot be
  in `primary_key_fields`.
- Prefer few distinct values. Every value is a folder of files.
- Different owners writing one gold dataset each get their own
  `owner_id=` partition: one grant per owner.
- **Never reorder** `partition_keys` once data exists. Old files keep
  the old layout, and every `path[N]` rule shifts.
